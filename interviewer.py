import json
import re
import requests

OLLAMA_URL = "http://localhost:11434/api/chat"

class Interviewer:
    def __init__(self, model="llama3.2"):
        self.model = model
        self.session = requests.Session()
        self._check_connection()

    def _check_connection(self):
        try:
            response = self.session.get("http://localhost:11434/api/tags", timeout=5)
            response.raise_for_status()
            models = [m.get("name", "") for m in response.json().get("models", [])]
            if not any(name == self.model or name.startswith(self.model + ":") for name in models):
                installed = ", ".join(models) if models else "none"
                raise RuntimeError(
                    f"Model '{self.model}' is not installed. Installed models: {installed}. "
                    f"Run: ollama pull {self.model}"
                )
        except requests.RequestException as exc:
            raise RuntimeError(
                "Cannot connect to Ollama at http://localhost:11434. "
                "Start Ollama and try again."
            ) from exc

    def _chat(self, messages, temperature=0.4):
        response = self.session.post(
            OLLAMA_URL,
            json={
                "model": self.model,
                "messages": messages,
                "stream": False,
                "options": {"temperature": temperature}
            },
            timeout=180
        )
        response.raise_for_status()
        return response.json()["message"]["content"].strip()

    def start_interview(self, mode, role, level, question_count):
        prompt = f"""
You are a professional, realistic interviewer conducting a {mode}.
Candidate target role: {role}. Difficulty: {level}. Planned main questions: {question_count}.
Introduce yourself in one short sentence, then ask exactly ONE appropriate opening question.
Do not provide the answer. Be professional and concise.
"""
        return self._chat([{"role": "user", "content": prompt}], temperature=0.5)

    @staticmethod
    def _extract_json(text):
        text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.I)
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", text, flags=re.S)
            if match:
                return json.loads(match.group(0))
            raise ValueError("The AI did not return valid JSON. Please submit your answer again.")

    def evaluate_answer(self, mode, role, level, history, question_number, total_questions, answer):
        conversation = "\n".join(
            f"{m['role'].upper()}: {m['content']}" for m in history[-8:]
        )
        prompt = f"""
You are an experienced and fair interviewer. Evaluate the candidate's latest answer.
Interview: {mode}; target role: {role}; difficulty: {level}.
Question number: {question_number} of {total_questions}.
Conversation:
{conversation}

Latest candidate answer:
{answer}

Assess the answer based on correctness, relevance, completeness, and clarity.
For HR answers, assess relevance, specificity, structure, and professionalism.
For technical answers, assess technical correctness, reasoning, and practical understanding.
Do not reward confident but incorrect claims. Do not infer personality or actual confidence from text.
Give a score from 0 to 100. Be constructive and specific.

Return ONLY valid JSON with this exact structure:
{{
  "evaluation": {{
    "question": "the question being answered",
    "score": 0,
    "strengths": "brief specific feedback",
    "improvements": "specific gaps or corrections",
    "suggested_answer": "a concise outline of a stronger answer, not fabricated personal experience"
  }},
  "next_message": "short interviewer response followed by exactly one next question, or a polite closing if complete",
  "finished": false
}}
Set finished to true after the final planned answer. Otherwise false.
"""
        raw = self._chat([{"role": "user", "content": prompt}], temperature=0.2)
        data = self._extract_json(raw)
        ev = data.get("evaluation", {})
        ev.setdefault("question", "Interview question")
        ev.setdefault("score", 0)
        ev.setdefault("strengths", "No strengths returned.")
        ev.setdefault("improvements", "Review the answer for completeness.")
        ev.setdefault("suggested_answer", "Answer directly and support your points with an example.")
        ev["score"] = max(0, min(100, int(float(ev["score"]))))
        data["next_message"] = data.get("next_message", "Thank you for your answer.")
        data["finished"] = bool(data.get("finished", question_number >= total_questions))
        if question_number >= total_questions:
            data["finished"] = True
        return data

    def generate_report(self, config, evaluations):
        prompt = f"""
Create a concise, honest mock interview report.
Configuration: {json.dumps(config)}
Evaluations: {json.dumps(evaluations)}
Return ONLY valid JSON:
{{
 "overall_score": 0,
 "recommendation": "Needs practice",
 "category_scores": {{"Answer quality": 0, "Relevance": 0, "Clarity": 0}},
 "strengths": ["item"],
 "improvements": ["item"],
 "action_plan": ["specific next step"]
}}
Use only evidence in the evaluations. Overall score should be consistent with question scores.
Recommendation must be one of: "Strong", "Good", "Needs practice".
"""
        raw = self._chat([{"role": "user", "content": prompt}], temperature=0.2)
        data = self._extract_json(raw)
        data["overall_score"] = max(0, min(100, int(float(data.get("overall_score", 0)))))
        data.setdefault("recommendation", "Needs practice")
        data.setdefault("category_scores", {})
        data.setdefault("strengths", [])
        data.setdefault("improvements", [])
        data.setdefault("action_plan", [])
        return data
