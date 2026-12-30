# AI Interviewer Chatbot

A local AI-powered mock interview application built with Python, Streamlit, and Ollama.

## Features
- HR and technical interview modes
- Select target role and difficulty
- One question at a time
- AI-based answer scoring and feedback
- Suggested answer direction
- Final performance report and action plan
- SQLite interview history
- Downloadable JSON report

## Requirements
- macOS
- Python 3.11 or newer
- Ollama installed and running
- A model downloaded in Ollama (default: `llama3.2`)

## Setup on macOS (VS Code)

Open the project folder in VS Code, then open Terminal:

```bash
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

Install Ollama from https://ollama.com/download/mac, then run:

```bash
ollama pull llama3.2
ollama serve
```

If Ollama is already running as a macOS application, you usually do not need to run `ollama serve` again. Keep Ollama running.

In a second VS Code terminal, from the project folder:

```bash
source .venv/bin/activate
streamlit run app.py
```

The browser should open at http://localhost:8501.

## Using another model
Download it first, for example:

```bash
ollama pull qwen2.5:3b
```

Then enter `qwen2.5:3b` in the app's Ollama model field.

## Test checklist
1. Confirm `ollama list` shows `llama3.2`.
2. Confirm `curl http://localhost:11434/api/tags` returns model information.
3. Start the app with `streamlit run app.py`.
4. Select HR Interview, Data Analyst, Beginner, and 3 questions.
5. Answer each question and check that feedback and scores appear.
6. Complete the interview and verify the final report.
7. Download the JSON report.
8. Restart the app and verify the recent interview appears on the start screen.

## Troubleshooting
- **Cannot connect to Ollama:** Open the Ollama app or run `ollama serve`.
- **Model not installed:** Run `ollama pull llama3.2`, or enter the exact model name shown by `ollama list`.
- **Slow responses:** Use a smaller model such as `qwen2.5:3b` or `llama3.2:1b` if available.
- **Port already in use:** Run `streamlit run app.py --server.port 8502`.

## Notes
- The model's evaluation is an AI-generated practice assessment, not an objective hiring decision.
- Avoid entering sensitive personal information.
- Interview sessions are stored locally in `interviews.db`.
# Ai-Interviewer-chatbot
