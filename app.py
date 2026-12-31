"""The web page. Run it with: streamlit run app.py"""

import json
import os
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

import lab
from llm import make_ask, make_router
from retrieval import Retriever, load_chunks
from tutor import HELPER_STARTERS, MAX_LEVEL, QUICK_REPLIES, Tutor, load_saved

ROOT = Path(__file__).parent
PIXELS = True  # the pixel look. Set to False to go back to the smooth one.
STARTER = "What is a loop?"
# Every practice page: (what it is, what to do).
GUIDE = {
    "Study notes": ("Short lessons on 19 loop topics, each with an example.",
                    "Pick a topic and read it. Then switch on **Watch it run** to see Python go through the code line by line."),
    "Playground": ("Three toys that show what loops do. You cannot break anything.",
                   "Choose a toy, then change its numbers or its code and watch what happens."),
    "Block Lab": ("Puzzles where you build a small program from ready-made blocks.",
                  "Read the goal, put the blocks in order, and indent the lines that belong inside a loop. Then press **Run program**."),
    "Loop Traps": ("Short programs that do something surprising.",
                   "Read the code, choose what you think it prints, and lock in your answer. Then watch what really happens."),
}
FACES = {"user": ":material/person:", "assistant": ":material/all_inclusive:"}
if PIXELS:
    FACES = {"user": str(ROOT / "pixels" / "user.svg"), "assistant": str(ROOT / "pixels" / "tutor.svg")}
LEFT_EARLY = "*You left before I finished. Ask again to get the whole reply.*"
LEVEL_NAMES = {1: "First help", 2: "Smaller step", 3: "Full walkthrough"}
LEVEL_COLORS = {"Beginner": "green", "Explorer": "blue", "Pro": "orange", "Master": "violet"}
PUZZLES = {p["id"]: p for p in lab.load("puzzles.json")}
TRAPS = {t["id"]: t for t in lab.load("traps.json")}

# The drag-and-drop editor and replay. It is one HTML file, with nothing to install.
lab_view = components.declare_component("lab_view", path=str(ROOT / "lab_view"))
# The Playground toys. They run entirely in the browser.
play_view = components.declare_component("play_view", path=str(ROOT / "play_view"))


def get_api_key():
    """Environment variable on your computer, Streamlit secrets when deployed."""
    if os.getenv("GEMINI_API_KEY"):
        return os.getenv("GEMINI_API_KEY")
    try:
        return st.secrets["GEMINI_API_KEY"]
    except (KeyError, FileNotFoundError):
        return None


@st.cache_resource
def get_models(api_key):
    """One connection for all visitors, so that nobody waits for a new one."""
    return remember(make_ask(api_key)), make_router(api_key)


def remember(ask):
    """Keep replies. The same prompt, such as a starter question, is then answered at once."""
    replies = {}

    def quick_ask(system, user, on_text=None):
        if (system, user) not in replies:
            if len(replies) >= 300:
                replies.clear()
            replies[system, user] = ask(system, user, on_text)
        elif on_text:
            on_text(replies[system, user])
        return replies[system, user]

    return quick_ask


def new_session(api_key):
    chunks = load_chunks(ROOT / "notes" / "loops.md")
    quiz, saved = (json.loads((ROOT / name).read_text(encoding="utf-8")) for name in ("quiz.json", "saved_answers.json"))
    st.session_state.tutor = Tutor(Retriever(chunks), *get_models(api_key), quiz, load_saved(saved))
    # One conversation for the whole site: {"role", "text", "turn", "about", "seconds"}
    st.session_state.messages = []


def get_tutor(topic, screen):
    """The visitor's tutor and conversation, or None if there is no key."""
    api_key = get_api_key()
    if not api_key:
        st.error("No GEMINI_API_KEY found. See the README for how to set it.")
        return None
    if "tutor" not in st.session_state:
        new_session(api_key)
    st.session_state.tutor.look_at(topic, screen)
    return st.session_state.tutor, st.session_state.messages


def draw_messages(messages, details):
    place = ""
    for m in messages:
        if m["about"] != place:
            place = m["about"]
            st.caption(f"About: {place or 'loops in general'}")
        with st.chat_message(m["role"], avatar=FACES[m["role"]]):
            st.markdown(m["text"])
            if details and m["turn"]:
                show_details(m["turn"], m["seconds"])


def show_details(turn, seconds):
    """The transparency panel under each reply."""
    if turn.action in ("chat", "quiz"):
        return
    if turn.action == "refused":
        st.caption(f"Refused. {turn.reason}")
        return
    st.caption(f"Hint level {turn.level} of {MAX_LEVEL}: {LEVEL_NAMES[turn.level]}")
    with st.expander("How this reply was made"):
        st.write(turn.reason)
        st.write(f"The first words came after {seconds[0]:.1f} seconds, and the whole reply took {seconds[1]:.1f}.")
        for chunk, score in turn.matches:
            st.markdown(f"**{chunk.title}** (match score {score:.2f})")
            st.markdown(chunk.text)
        if turn.prompt:
            st.markdown("**Exact prompt sent to the model**")
            st.code(turn.prompt, language=None)


def home_page():
    """The tutor itself. Before the first question it is a title, a question box, the bat and a picture that loops paint."""
    found = get_tutor("", "")
    if not found:
        return
    tutor, messages = found
    text = st.session_state.pop("starter", None)
    if messages or text:
        conversation(tutor, messages, text)
        return

    # background.html hangs the big bat above the picture. Both make room once the conversation starts.
    words, picture = st.columns([1.4, 1], gap="large")
    with picture, st.container(key="picture"):
        play_view(mode="hero", pixels=PIXELS, key="hero", default=None)
    with words, st.container(key="front"):
        st.title("Stuck on a loop? Ask the bat.", anchor=False)
        st.write("I am an AI tutor for Python loops. You get a hint first, not the answer.")
        with st.container(key="ask_box"):
            typed = st.chat_input("Type your question about loops", key="first_question", max_chars=1000)
        with st.container(horizontal=True):
            st.button(STARTER, on_click=go_to, args=("starter", STARTER))
            if st.button("Quiz me", icon=":material/casino:"):
                start_quiz(tutor, messages)
    if typed:
        st.session_state.starter = typed
        st.rerun()


def start_quiz(tutor, messages):
    messages.append({"role": "assistant", "text": tutor.ask_quiz(), "turn": None, "about": "", "seconds": None})
    st.rerun()


def conversation(tutor, messages, text):
    side, chat = st.columns([1, 2.4], gap="large")
    with side:
        st.title("Your tutor", anchor=False)
        st.write("You get hints first, and the full answer on your third try. This conversation follows you to every page.")
        with st.container(horizontal=True):
            if st.button("Quiz me", icon=":material/casino:"):
                start_quiz(tutor, messages)
            if st.button("Start over", icon=":material/restart_alt:"):
                new_session(get_api_key())
                st.rerun()
        if tutor.problem:
            st.caption(f"Attempts on this problem: {tutor.problem.attempts}")
    text = st.chat_input("Ask a question or try an answer", max_chars=1000) or text
    with chat:
        draw_messages(messages, details=True)
        if tutor.problem and messages and messages[-1]["role"] == "assistant":
            with st.container(horizontal=True):
                for reply in QUICK_REPLIES:
                    st.button(reply, key=f"quick_{reply}", on_click=go_to, args=("starter", reply))
        if text and send(tutor, messages, text):
            st.rerun()  # redraw, so the reply and the attempt count appear


def guide(page):
    """Tells a newcomer what a page is for."""
    what, how = GUIDE[page]
    with st.container(key="guide"):
        columns = st.columns([1, 1.5, 1], gap="medium")
        for column, title, body in zip(columns, ("What is this?", "What do I do?", "Stuck?"),
                                       (what, how, "Click the bat. It can see your work and gives you a hint.")):
            column.markdown(f"**{title}**\n\n{body}")


def go_to(key, value):
    """Button callback: change a menu before the page is drawn again."""
    st.session_state[key] = value


def next_id(items, current):
    ids = list(items)
    return ids[(ids.index(current) + 1) % len(ids)]


def send(tutor, messages, text):
    """Pass a message to the tutor and store both sides. Returns False if that failed.

    The reply appears on the page while it is being written.
    """
    started, first = time.monotonic(), None
    question = {"role": "user", "text": text, "turn": None, "about": tutor.topic, "seconds": None}
    answer = {**question, "role": "assistant", "text": LEFT_EARLY}
    # Stored before the reply is ready, because the learner may open another page while waiting.
    messages += [question, answer]

    def show(so_far):
        nonlocal first
        first = first or time.monotonic() - started
        answer["text"] = f"{so_far}\n\n{LEFT_EARLY}"
        reply.markdown(so_far)

    with st.chat_message("user", avatar=FACES["user"]):
        st.markdown(text)
    with st.chat_message("assistant", avatar=FACES["assistant"]):
        reply = st.empty()
        reply.caption("Thinking…")
    try:
        turn = tutor.respond(text, on_text=show)
    except Exception as error:
        print("Gemini error:", error)  # details go to the log, not to the learner
        del messages[-2:]
        reply.empty()
        st.error("The tutor could not answer. Wait a minute, then send it again.")
        return False
    total = time.monotonic() - started
    answer.update(text=turn.reply, turn=turn, seconds=(first or total, total))
    return True


@st.fragment
def helper(topic, screen):
    """The tutor behind the bat. It knows what is on screen, and carries on the same conversation."""
    with st.container(key="helper"), st.popover("Ask the tutor"):
        found = get_tutor(topic, screen)
        if not found:
            return
        tutor, messages = found
        chat = st.container(height=340, border=False, autoscroll=True)
        with chat:
            draw_messages(messages, details=False)
            if not tutor.problem:
                st.write(f"Stuck on **{topic}**? I can see what you are working on. Ask me anything about it.")
        text = None
        with st.container(horizontal=True):
            for reply in (QUICK_REPLIES if tutor.problem else HELPER_STARTERS):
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
    guide("Block Lab")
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
    guide("Loop Traps")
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
             result=result, run=tid, pixels=PIXELS, stuck=answers[tid] != trap["answer"], key=f"trap_{tid}", default=None)
    st.info(f"**Why:** {trap['why']}")
    st.button("Next trap", type="primary", on_click=go_to, args=("trap", next_id(TRAPS, tid)))


def notes_page():
    st.title("Study notes")
    guide("Study notes")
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


def playground_page():
    st.title("Playground")
    guide("Playground")
    toys = {"Pixel loops": "pixels", "Range explorer": "range", "Loop race": "race"}
    toy = st.segmented_control("Toy", list(toys), key="toy", required=True, label_visibility="collapsed",
                               default=None if "toy" in st.session_state else "Pixel loops")
    seen = play_view(mode=toys[toy], pixels=PIXELS, key=f"play_{toy}", default=None)
    st.session_state.screen = (toy, f"Playground. {seen or toy}")


st.set_page_config(layout="wide", page_title="Python Loops Tutor", page_icon=":material/all_inclusive:")
for name, empty in {"solved": set(), "builds": {}, "answers": {}}.items():
    st.session_state.setdefault(name, empty)
# Streamlit forgets a menu's choice while its page is hidden. Setting it again keeps it.
for name in ("puzzle", "trap", "topic", "toy"):
    if name in st.session_state:
        st.session_state[name] = st.session_state[name]
PAGES = {
    "Home": st.Page(home_page, title="Home", icon=":material/home:", default=True),
    "Study notes": st.Page(notes_page, title="Study notes", icon=":material/menu_book:", url_path="notes"),
    "Playground": st.Page(playground_page, title="Playground", icon=":material/palette:", url_path="playground"),
    "Block Lab": st.Page(lab_page, title="Block Lab", icon=":material/extension:", url_path="lab"),
    "Loop Traps": st.Page(traps_page, title="Loop Traps", icon=":material/bolt:", url_path="traps"),
}
current = st.navigation(list(PAGES.values()), position="top")
# The tests open a page by storing its name here.
if target := st.session_state.pop("page", None):
    st.switch_page(PAGES[target])
st.logo(ROOT / "pixels" / "logo.svg" if PIXELS else ROOT / "logo.svg", size="large")
background = (ROOT / "background.html").read_text(encoding="utf-8")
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
