import json
import streamlit as st
import pandas as pd
from datetime import datetime
from pathlib import Path
from interviewer import Interviewer
from database import save_session, load_recent_sessions

st.set_page_config(page_title="AI Interviewer", page_icon="🎙️", layout="wide")

st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1100px;}
[data-testid="stChatMessage"] {border-radius: 12px;}
</style>
""", unsafe_allow_html=True)

st.title("🎙️ AI Interviewer")
st.caption("Practice realistic HR and technical interviews with a locally running AI model.")

with st.sidebar:
    st.header("Interview setup")
    mode = st.selectbox("Interview type", ["HR Interview", "Technical Interview"])
    role = st.selectbox(
        "Target role",
        ["Data Analyst", "Python Developer", "SQL Developer", "Data Scientist",
         "AI/ML Engineer", "Generative AI Engineer", "Software Engineer", "Fresher / General"]
    )
    level = st.selectbox("Difficulty", ["Beginner", "Intermediate", "Advanced"])
    question_count = st.slider("Number of main questions", 3, 15, 5)
    model = st.text_input("Ollama model", value="llama3.2")
    st.caption("The model name must match a model installed in Ollama.")
    start = st.button("Start new interview", type="primary", use_container_width=True)
    if st.button("Clear current interview", use_container_width=True):
        for key in ["interviewer", "messages", "evaluations", "config", "finished", "report"]:
            st.session_state.pop(key, None)
        st.rerun()

if start:
    st.session_state.interviewer = Interviewer(model=model)
    st.session_state.config = {
        "mode": mode, "role": role, "level": level, "question_count": question_count,
        "model": model, "started_at": datetime.now().isoformat(timespec="seconds")
    }
    st.session_state.messages = []
    st.session_state.evaluations = []
    st.session_state.finished = False
    st.session_state.report = None
    with st.spinner("Connecting to Ollama and preparing your first question..."):
        try:
            first = st.session_state.interviewer.start_interview(
                mode=mode, role=role, level=level, question_count=question_count
            )
            st.session_state.messages.append({"role": "assistant", "content": first})
        except Exception as exc:
            st.error(f"Could not start the interview: {exc}")
            st.info("Check that Ollama is running and that the selected model has been downloaded.")

if "config" not in st.session_state:
    st.info("Choose your interview settings in the sidebar, then select **Start new interview**.")
    st.subheader("How it works")
    st.write("1. Choose HR or technical interview.  2. Answer each question.  3. Receive feedback.  4. Review your final report.")
    st.subheader("Recent saved interviews")
    recent = load_recent_sessions(limit=10)
    if recent:
        st.dataframe(pd.DataFrame(recent), use_container_width=True, hide_index=True)
    else:
        st.caption("No saved interviews yet.")
    st.stop()

cfg = st.session_state.config
interviewer = st.session_state.interviewer
evaluations = st.session_state.evaluations

col1, col2, col3 = st.columns(3)
col1.metric("Interview", cfg["mode"])
col2.metric("Target role", cfg["role"])
col3.metric("Difficulty", cfg["level"])

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

if not st.session_state.finished:
    answered = len(evaluations)
    st.progress(min(answered / cfg["question_count"], 1.0), text=f"Main questions evaluated: {answered}/{cfg['question_count']}")
    user_answer = st.chat_input("Type your answer here...")
    if user_answer:
        st.session_state.messages.append({"role": "user", "content": user_answer})
        with st.chat_message("user"):
            st.markdown(user_answer)

        with st.chat_message("assistant"):
            with st.spinner("Evaluating your answer and preparing the next question..."):
                try:
                    result = interviewer.evaluate_answer(
                        mode=cfg["mode"], role=cfg["role"], level=cfg["level"],
                        history=st.session_state.messages,
                        question_number=len(evaluations) + 1,
                        total_questions=cfg["question_count"],
                        answer=user_answer
                    )
                    evaluation = result["evaluation"]
                    st.session_state.evaluations.append(evaluation)
                    feedback = (
                        f"**Score: {evaluation['score']}/100**\n\n"
                        f"**What went well:** {evaluation['strengths']}\n\n"
                        f"**Improve:** {evaluation['improvements']}\n\n"
                        f"**Suggested answer direction:** {evaluation['suggested_answer']}\n\n"
                        f"---\n\n{result['next_message']}"
                    )
                    st.markdown(feedback)
                    st.session_state.messages.append({"role": "assistant", "content": feedback})
                    if result["finished"]:
                        st.session_state.finished = True
                    st.rerun()
                except Exception as exc:
                    st.error(f"AI request failed: {exc}")
                    st.info("Your answer is still in the chat. Check Ollama and try again.")

if st.session_state.finished and st.session_state.report is None:
    with st.spinner("Generating your final interview report..."):
        try:
            report = interviewer.generate_report(
                cfg, st.session_state.evaluations
            )
            st.session_state.report = report
            save_session(cfg, st.session_state.messages, st.session_state.evaluations, report)
        except Exception as exc:
            st.error(f"Could not generate report: {exc}")

if st.session_state.report:
    report = st.session_state.report
    st.divider()
    st.header("📊 Final interview report")
    a, b, c = st.columns(3)
    a.metric("Overall score", f"{report['overall_score']}/100")
    b.metric("Questions answered", len(evaluations))
    c.metric("Recommendation", report["recommendation"])
    st.subheader("Performance by category")
    scores = report.get("category_scores", {})
    if scores:
        st.bar_chart(pd.DataFrame({"Score": scores}))
    st.subheader("Strengths")
    for item in report.get("strengths", []):
        st.markdown(f"- {item}")
    st.subheader("Areas to improve")
    for item in report.get("improvements", []):
        st.markdown(f"- {item}")
    st.subheader("Action plan")
    for item in report.get("action_plan", []):
        st.markdown(f"- {item}")
    st.subheader("Question-wise scores")
    score_rows = [
        {"Question": e.get("question", f"Question {i+1}"), "Score": e.get("score", 0),
         "Feedback": e.get("improvements", "")}
        for i, e in enumerate(evaluations)
    ]
    st.dataframe(pd.DataFrame(score_rows), use_container_width=True, hide_index=True)
    export = {
        "configuration": cfg, "messages": st.session_state.messages,
        "evaluations": evaluations, "report": report
    }
    st.download_button(
        "Download interview report (JSON)",
        data=json.dumps(export, indent=2),
        file_name=f"interview_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
        mime="application/json"
    )
    if st.button("Start another interview", type="primary"):
        for key in ["interviewer", "messages", "evaluations", "config", "finished", "report"]:
            st.session_state.pop(key, None)
        st.rerun()
