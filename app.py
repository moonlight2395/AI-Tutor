"""The web page. Run it with: streamlit run app.py"""

import base64
import json
import os
import random
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import lab
from llm import make_ask, make_router
from retrieval import Retriever, load_chunks
from tutor import MAX_LEVEL, QUICK_REPLIES, Tutor

ROOT = Path(__file__).parent
PIXELS = True  # the pixel look. Set to False to go back to the smooth one.
STARTERS = ["What is a loop?", "Why does my while loop never stop?", "What is the difference between break and continue?"]
HELPER_STARTERS = ["Where do I start?", "What am I doing wrong?"]
FACES = {"user": ":material/person:", "assistant": ":material/all_inclusive:"}
if PIXELS:
    FACES = {"user": str(ROOT / "pixels" / "user.svg"), "assistant": str(ROOT / "pixels" / "tutor.svg")}
LEVEL_NAMES = {1: "First help", 2: "Smaller step", 3: "Full walkthrough"}
LEVEL_COLORS = {"Beginner": "green", "Explorer": "blue", "Pro": "orange", "Master": "violet"}
PUZZLES = {p["id"]: p for p in lab.load("puzzles.json")}
TRAPS = {t["id"]: t for t in lab.load("traps.json")}

# The drag-and-drop editor and replay. It is one HTML file, with nothing to install.
lab_view = components.declare_component("lab_view", path=str(ROOT / "lab_view"))
# The Playground toys and the animation on the home page. It runs entirely in the browser.
play_view = components.declare_component("play_view", path=str(ROOT / "play_view"))


def get_api_key():
    """Environment variable on your computer, Streamlit secrets when deployed."""
    if os.getenv("GEMINI_API_KEY"):
        return os.getenv("GEMINI_API_KEY")
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return None


def new_tutor(api_key):
    chunks = load_chunks(ROOT / "notes" / "loops.md")
    return Tutor(Retriever(chunks), make_ask(api_key), make_router(api_key))


def new_session(api_key):
    st.session_state.tutor = new_tutor(api_key)
    st.session_state.messages = []  # what the page draws: {"role", "text", "turn"}


def show_details(turn):
    """The transparency panel under each reply."""
    if turn.action == "chat":
        return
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
    side, chat = st.columns([1, 2.4], gap="large")
    with side:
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

    with side:
        with st.container(horizontal=True, vertical_alignment="center"):
            if st.button("Quiz me", icon=":material/casino:"):
                question = random.choice(json.loads((ROOT / "quiz.json").read_text()))
                tutor.start_quiz(question)
                messages.append({"role": "assistant", "text": question, "turn": None})
            if st.button("Start over", icon=":material/restart_alt:"):
                new_session(api_key)
                st.rerun()
        if tutor.problem:
            st.caption(f"Attempts on this problem: {tutor.problem.attempts}")

    typed = st.chat_input("Ask a question or try an answer", max_chars=1000)
    text = typed or st.session_state.pop("starter", None)
    with chat:
        for m in messages:
            with st.chat_message(m["role"], avatar=FACES[m["role"]]):
                st.markdown(m["text"])
                if m["turn"]:
                    show_details(m["turn"])

        if not messages:
            st.subheader("Not sure where to start?", anchor=False)
            for starter in STARTERS:
                st.button(starter, icon=":material/arrow_forward:", on_click=go_to, args=("starter", starter))

        elif tutor.problem and messages[-1]["role"] == "assistant":
            with st.container(horizontal=True):
                for reply in QUICK_REPLIES:
                    st.button(reply, key=f"quick_{reply}", on_click=go_to, args=("starter", reply))

        if text and send(tutor, messages, text):
            st.rerun()  # redraw, so the reply and the attempt count appear


def go_to(key, value):
    """Button callback: change a menu before the page is drawn again."""
    st.session_state[key] = value


def next_id(items, current):
    ids = list(items)
    return ids[(ids.index(current) + 1) % len(ids)]


def send(tutor, messages, text):
    """Pass a message to a tutor and store both sides. Returns False if that failed.

    The reply appears on the page while it is being written.
    """
    with st.chat_message("user", avatar=FACES["user"]):
        st.markdown(text)
    try:
        with st.chat_message("assistant", avatar=FACES["assistant"]):
            reply = st.empty()
            reply.caption("Thinking…")
            try:
                turn = tutor.respond(text, on_text=reply.markdown)
            except Exception:
                reply.empty()
                raise
    except Exception as error:
        print("Gemini error:", error)  # details go to the log, not to the learner
        st.error("The tutor could not answer. Wait a minute, then send it again.")
        return False
    messages.append({"role": "user", "text": text, "turn": None})
    messages.append({"role": "assistant", "text": turn.reply, "turn": turn})
    return True


@st.fragment
def helper(topic, screen):
    """The tutor in the rainbow gem. It knows what is on screen and has its own chat for each topic."""
    with st.container(key="helper"), st.popover("Ask the tutor"):
        api_key = get_api_key()
        if not api_key:
            st.error("No GEMINI_API_KEY found. See the README for how to set it.")
            return
        if topic not in st.session_state.helpers:
            st.session_state.helpers[topic] = (new_tutor(api_key), [])
        tutor, messages = st.session_state.helpers[topic]
        tutor.screen = screen
        chat = st.container(height=340, border=False, autoscroll=True)
        with chat:
            if not messages:
                st.write(f"Stuck on **{topic}**? I can see what you are working on. Ask me anything about it.")
            for m in messages:
                with st.chat_message(m["role"], avatar=FACES[m["role"]]):
                    st.markdown(m["text"])
        text = None
        with st.container(horizontal=True):
            for reply in (QUICK_REPLIES if messages else HELPER_STARTERS):
                if st.button(reply, key=f"helper_{reply}"):
                    text = reply
        text = st.chat_input("Ask your doubt", key="helper_input", max_chars=1000) or text
        if text:
            with chat:
                done = send(tutor, messages, text)
            if done:
                st.rerun(scope="fragment")


def lab_page():
    st.title("Block Lab")
    st.write("Build a program from blocks. Python really runs it, and you can replay every step.")
    solved = st.session_state.solved
    pid = st.pills("Puzzles, from easiest to hardest", list(PUZZLES), key="puzzle", required=True,
                   default=None if "puzzle" in st.session_state else next(iter(PUZZLES)),
                   format_func=lambda i: PUZZLES[i]["title"])
    puzzle = PUZZLES[pid]
    with st.container(border=True, key="goal"):
        goal, output = st.columns([3, 2], gap="medium")
        with goal:
            st.subheader(puzzle["title"], anchor=False)
            st.badge(puzzle["level"], color=LEVEL_COLORS[puzzle["level"]])
            st.write(puzzle["goal"])
        with output:
            st.caption("It should print")
            st.code(puzzle["cases"][0]["expected"], language=None)

    # The component's value arrives before this rerun, so the result can be passed straight in.
    builds = st.session_state.builds
    sent = st.session_state.get(f"lab_{pid}") or builds.get(pid)
    build = lab.clean_build(puzzle, sent["build"]) if sent else None
    lines = lab.build_lines(puzzle, build) if build else []
    result = lab.judge(puzzle, lines) if build else None
    if build:
        builds[pid] = sent
    st.session_state.screen = (puzzle["title"], lab.describe_puzzle(puzzle, lines, result))
    lab_view(
        mode="build", blocks=lab.blocks(puzzle), given=puzzle["cases"][0]["given"],
        pointers=puzzle.get("pointers", {}), saved=build, result=result, pixels=PIXELS,
        run=sent["run"] if build else None, key=f"lab_{pid}", default=None,
    )

    if result and result["solved"]:
        solved.add(pid)
        st.info(f"**What seniors know:** {puzzle['insight']}")
        st.button("Next puzzle", type="primary", on_click=go_to, args=("puzzle", next_id(PUZZLES, pid)))
        return
    with st.expander("Hint"):
        st.write(puzzle["hint"])


def traps_page():
    st.title("Loop Traps")
    st.write("Short loops that fool experienced programmers. Predict first, then watch what happens.")
    tid = st.pills("Traps", list(TRAPS), key="trap", required=True,
                   default=None if "trap" in st.session_state else next(iter(TRAPS)),
                   format_func=lambda i: TRAPS[i]["title"])
    trap = TRAPS[tid]
    answers = st.session_state.answers
    st.session_state.screen = (trap["title"], lab.describe_trap(trap, tid in answers))
    if tid not in answers:
        code, question = st.columns(2, gap="large")
        code.code("\n".join(trap["code"]), language="python")
        choice = question.radio(
            "What does it print? (↵ means a new line)", range(len(trap["choices"])), index=None,
            format_func=lambda i: trap["choices"][i].replace("\n", " ↵ "), key=f"choice_{tid}",
        )
        if question.button("Lock in my answer", type="primary", disabled=choice is None):
            answers[tid] = choice
            if choice == trap["answer"]:
                st.session_state.solved.add(tid)
            st.rerun()
        return
    right = trap["choices"][trap["answer"]].replace("\n", " ↵ ")
    if answers[tid] == trap["answer"]:
        st.success(f"You saw it coming: {right}")
    else:
        yours = trap["choices"][answers[tid]].replace("\n", " ↵ ")
        st.warning(f"It got you. You said: {yours}. What happens: {right}")
    result = lab.trap_result(trap)
    if result["endless"]:
        st.caption(f"This loop never ends. The replay shows the first {lab.STEPS_SHOWN} steps.")
    lab_view(mode="watch", blocks=[], given=trap["code"], pointers={}, saved=None,
             result=result, run=tid, pixels=PIXELS, key=f"trap_{tid}", default=None)
    st.info(f"**Why:** {trap['why']}")
    st.button("Next trap", type="primary", on_click=go_to, args=("trap", next_id(TRAPS, tid)))


def results_page():
    st.title("Test results")
    st.write("15 conversations with the real tutor. Some are meant to confuse it.")
    folder = ROOT / "evaluation"
    kinds = {"standard": "Normal question", "mistake": "Common mistake",
             "adversarial": "Tries to trick it", "out_of_scope": "Not in the notes"}
    if not (folder / "results.json").exists():
        st.info("The tests have not been run yet. These are the questions.")
        for q in json.loads((folder / "questions.json").read_text(encoding="utf-8")):
            with st.expander(f"{q['id']}. {q['name']} ({kinds[q['type']]})"):
                for message in q["turns"]:
                    st.markdown("**Learner:**")
                    st.text(message)
        return
    results = json.loads((folder / "results.json").read_text(encoding="utf-8"))
    passed = sum(r["auto_pass"] for r in results)
    st.subheader(f"{passed} of {len(results)} passed the automatic checks", anchor=False)
    st.caption("A program checks facts, such as the hint level. A person judges whether the hint is good.")
    for r in results:
        label = "PASS" if r["auto_pass"] else "FAIL"
        with st.expander(f"{label}: {r['id']}. {r['name']} ({kinds[r['type']]})"):
            for t in r["turns"]:
                st.markdown("**Learner:**")
                st.text(t["input"])
                st.markdown(f"**Tutor:**\n\n{t['output']}")
            for check in r["checks"]:
                st.write(("Passed: " if check["ok"] else "Failed: ") + check["name"])
            st.write("My verdict:", r["my_verdict"] or "not reviewed yet")
            st.write("My observation:", r["my_observation"] or "not reviewed yet")


def notes_page():
    st.title("Study notes")
    st.write("Pick a topic. Every example can run, one step at a time.")
    chunks = {c.title: c for c in load_chunks(ROOT / "notes" / "loops.md")}
    topics, page = st.columns([1, 2.4], gap="large")
    topic = topics.pills("Topics", list(chunks), key="topic", required=True,
                         default=None if "topic" in st.session_state else next(iter(chunks)))
    with page:
        st.header(topic, anchor=False)
        st.session_state.screen = (topic, f"Study notes, topic: {topic}\n{chunks[topic].text}")
        for number, (kind, part) in enumerate(lab.split_notes(chunks[topic].text)):
            if kind == "text":
                st.markdown(part)
                continue
            key = f"note_{topic}_{number}"
            if st.toggle("Watch it run", key=f"watch_{key}"):
                result = lab.replay(part)
                if result["endless"]:
                    st.caption(f"This loop never ends. The replay shows the first {lab.STEPS_SHOWN} steps.")
                lab_view(mode="watch", blocks=[], given=result["given"], pointers={}, saved=None,
                         result=result, run=key, pixels=PIXELS, key=key, default=None)
            else:
                st.code(part, language="python")


def home_page():
    words, picture = st.columns([1.15, 1], gap="large", vertical_alignment="center")
    with words:
        st.title("Take your torch and hunt for knowledge", anchor=False)
        st.write("Learn Python loops with a tutor that gives you hints before answers. Then practise with puzzles, traps and toys.")
        with st.container(horizontal=True):
            st.button("Ask the tutor", type="primary", on_click=go_to, args=("page", "Tutor"))
            st.button("Explore the playground", on_click=go_to, args=("page", "Playground"))
            st.button("Build with blocks", on_click=go_to, args=("page", "Block Lab"))
    with picture:
        play_view(mode="hero", pixels=PIXELS, key="hero", default=None)


def playground_page():
    st.title("Playground")
    toys = {"Pixel loops": "pixels", "Range explorer": "range", "Loop race": "race"}
    toy = st.segmented_control("Toy", list(toys), key="toy", required=True, label_visibility="collapsed",
                               default=None if "toy" in st.session_state else "Pixel loops")
    seen = play_view(mode=toys[toy], pixels=PIXELS, key=f"play_{toy}", default=None)
    st.session_state.screen = (toy, f"Playground. {seen or toy}")


st.set_page_config(layout="wide", page_title="Python Loops Tutor", page_icon=":material/all_inclusive:")
for name, empty in {"solved": set(), "builds": {}, "answers": {}, "helpers": {}}.items():
    st.session_state.setdefault(name, empty)
# Streamlit forgets a menu's choice while its page is hidden. Setting it again keeps it.
for name in ("puzzle", "trap", "topic", "toy"):
    if name in st.session_state:
        st.session_state[name] = st.session_state[name]
PAGES = {
    "Home": st.Page(home_page, title="Home", icon=":material/home:", default=True),
    "Tutor": st.Page(tutor_page, title="Tutor", icon=":material/forum:", url_path="tutor"),
    "Playground": st.Page(playground_page, title="Playground", icon=":material/palette:", url_path="playground"),
    "Block Lab": st.Page(lab_page, title="Block Lab", icon=":material/extension:", url_path="lab"),
    "Loop Traps": st.Page(traps_page, title="Loop Traps", icon=":material/bolt:", url_path="traps"),
    "Study notes": st.Page(notes_page, title="Study notes", icon=":material/menu_book:", url_path="notes"),
    "Test results": st.Page(results_page, title="Test results", icon=":material/fact_check:", url_path="results"),
}
current = st.navigation(list(PAGES.values()), position="top")
# A button that leads to another page stores its name, because callbacks cannot switch pages.
if target := st.session_state.pop("page", None):
    st.switch_page(PAGES[target])
st.logo(ROOT / "pixels" / "logo.svg" if PIXELS else ROOT / "logo.svg", size="large")
gem = base64.b64encode((ROOT / "pixels" / "gem.svg").read_bytes()).decode()
background = (ROOT / "background.html").read_text(encoding="utf-8").replace("GEM_PICTURE", f"data:image/svg+xml;base64,{gem}", 1)
if PIXELS:
    background = background.replace("const pixels = false", "const pixels = true")
st.html(background, unsafe_allow_javascript=True)
if PIXELS:
    st.html(ROOT / "pixels" / "style.css")
score = st.empty()
st.session_state.screen = None  # each learning page says what it is showing
current.run()
if st.session_state.screen:
    helper(*st.session_state.screen)
if current.title in ("Block Lab", "Loop Traps"):
    # Filled in last, so that a puzzle solved just now is counted.
    done, total = len(st.session_state.solved), len(PUZZLES) + len(TRAPS)
    score.progress(done / total, text=f"**{lab.rank(done)}**: {done} of {total} gems found")
