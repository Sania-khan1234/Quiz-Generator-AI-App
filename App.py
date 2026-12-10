import json
import os
import streamlit as st
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

st.set_page_config(page_title="AI Quiz Generator", page_icon="🧠", layout="centered")
st.title("🧠 AI Quiz Generator")
st.caption("Powered by Groq API free tier")

# Allow key from .env / environment variable or sidebar input
env_key = os.getenv("GROQ_API_KEY", "")
with st.sidebar:
    st.header("Settings")
    api_key = st.text_input(
        "Groq API Key",
        value=env_key,
        type="password",
        help="Get a free API key from console.groq.com",
    )
    model = st.selectbox(
        "Model",
        options=["openai/gpt-oss-20b", "qwen/qwen3.8-27b"],
        index=0,
        help="Check console.groq.com/docs/models for current free-tier models and limits.",
    )
    num_questions = st.slider("Number of Questions", min_value=2, max_value=10, value=5)
    difficulty = st.selectbox("Difficulty", ["Easy", "Medium", "Hard"], index=1)

topic = st.text_input("Enter a quiz topic", placeholder="e.g., Python programming, World History, Solar System")


def generate_quiz(client: Groq, model_name: str, quiz_topic: str, count: int, level: str) -> list[dict]:
    prompt = f"""Create {count} multiple-choice quiz questions about "{quiz_topic}" at a {level} difficulty level.

Return ONLY valid JSON matching this exact structure (no markdown fences, no extra text):
{{
  "questions": [
    {{
      "question": "Question text here?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "answer": "Option A",
      "explanation": "Short explanation of why this option is correct."
    }}
  ]
}}

Rules:
- Each question must have exactly 4 options.
- "answer" must match one of the 4 strings in "options" character-for-character.
"""
    completion = client.chat.completions.create(
        model=model_name,
        messages=[
            {"role": "system", "content": "You are a helpful quiz generator that outputs strict JSON."},
            {"role": "user", "content": prompt},
        ],
        temperature=0.5,
        response_format={"type": "json_object"},
    )
    raw = completion.choices[0].message.content or "{}"
    data = json.loads(raw)
    questions = data.get("questions", [])
    if not isinstance(questions, list) or not questions:
        raise ValueError("Model returned an empty or invalid quiz structure.")
    return questions


if st.button("Generate Quiz", type="primary"):
    if not api_key:
        st.error("Please enter your `GROQ_API_KEY` in the sidebar or a `.env` file.")
    elif not topic.strip():
        st.error("Please enter a quiz topic.")
    else:
        try:
            with st.spinner("Generating your quiz..."):
                groq_client = Groq(api_key=api_key.strip())
                st.session_state.quiz_questions = generate_quiz(
                    groq_client, model, topic.strip(), num_questions, difficulty
                )
                st.session_state.submitted = False
        except Exception as exc:
            st.error(f"Could not generate quiz: {exc}")

if "quiz_questions" in st.session_state and st.session_state.quiz_questions:
    st.divider()
    user_answers = {}

    for idx, q in enumerate(st.session_state.quiz_questions):
        st.subheader(f"Question {idx + 1}")
        st.write(q["question"])
        user_answers[idx] = st.radio(
            "Choose an answer:",
            options=q["options"],
            key=f"q_{idx}",
            index=None,
        )

    if st.button("Submit Answers"):
        st.session_state.submitted = True

    if st.session_state.get("submitted"):
        score = 0
        st.divider()
        st.subheader("Results")
        for idx, q in enumerate(st.session_state.quiz_questions):
            chosen = user_answers.get(idx)
            correct = q["answer"]
            if chosen == correct:
                score += 1
                st.success(f"Q{idx + 1}: Correct ({correct})")
            else:
                st.error(f"Q{idx + 1}: Your answer: {chosen or 'None'} | Correct: {correct}")
            if q.get("explanation"):
                st.caption(f"Explanation: {q['explanation']}")

        total = len(st.session_state.quiz_questions)
        st.info(f"Final Score: **{score} / {total}**")