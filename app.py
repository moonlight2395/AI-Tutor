"""The web page. Run it with: streamlit run app.py"""

import json
import os
import random
from pathlib import Path

import streamlit as st

from llm import make_ask
from retrieval import Retriever, load_chunks
from tutor import MAX_LEVEL, Tutor

ROOT = Path(__file__).parent
LEVEL_NAMES = {1: "Nudge", 2: "Smaller step", 3: "Full walkthrough"}


def get_api_key():
    """Environment variable on your computer, Streamlit secrets when deployed."""
    if os.getenv("GEMINI_API_KEY"):
        return os.getenv("GEMINI_API_KEY")
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return None


def new_session(api_key):
    chunks = load_chunks(ROOT / "notes" / "loops.md")
    st.session_state.tutor = Tutor(Retriever(chunks), make_ask(api_key))
    st.session_state.messages = []  # what the page draws: {"role", "text", "turn"}


def show_details(turn):
    """The transparency panel under each reply."""
    if turn.action == "refused":
        st.caption(f"Refused. {turn.reason}")
        return
    st.caption(f"Hint level {turn.level} of {MAX_LEVEL}: {LEVEL_NAMES[turn.level]}")
    with st.expander("How this reply was made"):
        st.write(turn.reason)
        for chunk, score in turn.matches:
            st.markdown(f"**{chunk.title}** (match score {score:.2f})")
            st.markdown(chunk.text)
        st.markdown("**Exact prompt sent to the model**")
        st.code(turn.prompt, language=None)


def tutor_page():
    st.title("Python Loops Tutor")
    st.write("Ask about loops. You get hints first, and the full answer on your third try.")

    api_key = get_api_key()
    if not api_key:
        st.error("No GEMINI_API_KEY found. See the README for how to set it.")
        return
    if "tutor" not in st.session_state:
        new_session(api_key)
    tutor = st.session_state.tutor
    messages = st.session_state.messages

    with st.sidebar:
        if st.button("Quiz me"):
            question = random.choice(json.loads((ROOT / "quiz.json").read_text()))
            tutor.start_quiz(question)
            messages.append({"role": "assistant", "text": question, "turn": None})
        if st.button("Start over"):
            new_session(api_key)
            st.rerun()
        if tutor.problem:
            st.write(f"Attempts on this problem: {tutor.problem.attempts}")

    for m in messages:
        with st.chat_message(m["role"]):
            st.markdown(m["text"])
            if m["turn"]:
                show_details(m["turn"])

    text = st.chat_input("Ask a question or try an answer", max_chars=1000)
    if text:
        with st.chat_message("user"):
            st.markdown(text)
        try:
            with st.spinner("Thinking"):
                turn = tutor.respond(text)
        except Exception as error:
            print("Gemini error:", error)  # details go to the log, not to the learner
            st.error("The tutor could not answer. Wait a minute, then send it again.")
            return
        messages.append({"role": "user", "text": text, "turn": None})
        messages.append({"role": "assistant", "text": turn.reply, "turn": turn})
        st.rerun()  # redraw, so the reply and the attempt count appear


def results_page():
    st.title("Test results")
    path = ROOT / "evaluation" / "results.json"
    if not path.exists():
        st.info("No results yet. Run: python evaluation/run_eval.py")
        return
    results = json.loads(path.read_text(encoding="utf-8"))
    passed = sum(r["auto_pass"] for r in results)
    st.write(f"{passed} of {len(results)} tests passed the automatic checks.")
    for r in results:
        label = "PASS" if r["auto_pass"] else "FAIL"
        with st.expander(f"{label}: {r['id']}. {r['name']}"):
            for t in r["turns"]:
                st.markdown(f"**Learner:** {t['input']}")
                st.markdown(f"**Tutor:** {t['output']}")
            for check in r["checks"]:
                st.write(("Passed: " if check["ok"] else "Failed: ") + check["name"])
            st.write("My verdict:", r["my_verdict"] or "not reviewed yet")
            st.write("My observation:", r["my_observation"] or "not reviewed yet")


def notes_page():
    st.markdown((ROOT / "notes" / "loops.md").read_text(encoding="utf-8"))


st.set_page_config(page_title="Python Loops Tutor")
page = st.sidebar.radio("Page", ["Tutor", "Study notes", "Test results"])
{"Tutor": tutor_page, "Study notes": notes_page, "Test results": results_page}[page]()
