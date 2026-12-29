"""Tests for the Block Lab and Loop Traps. No API key needed."""

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

import lab
from tracer import MAX_STEPS, run

PUZZLES = lab.load("puzzles.json")
TRAPS = lab.load("traps.json")
by_id = pytest.mark.parametrize("puzzle", PUZZLES, ids=lambda p: p["id"])


@by_id
def test_solution_is_accepted(puzzle):
    result = lab.judge(puzzle, puzzle["solution"])
    assert result["solved"], result["message"]


@by_id
def test_every_block_is_needed(puzzle):
    for i in range(len(puzzle["solution"])):
        shorter = puzzle["solution"][:i] + puzzle["solution"][i + 1:]
        assert not lab.judge(puzzle, shorter)["solved"], f"works without: {puzzle['solution'][i]}"


@by_id
def test_decoys_do_not_work(puzzle):
    """Swap each decoy in for each line. None of the results may pass."""
    for decoy in puzzle["decoys"]:
        for i, line in enumerate(puzzle["solution"]):
            indent = line[:len(line) - len(line.lstrip())]
            swapped = puzzle["solution"][:i] + [indent + decoy] + puzzle["solution"][i + 1:]
            assert not lab.judge(puzzle, swapped)["solved"], f"{decoy} works in place of {line}"


@pytest.mark.parametrize("trap", TRAPS, ids=lambda t: t["id"])
def test_trap_answer_is_what_python_does(trap):
    result, answer = lab.trap_result(trap), trap["choices"][trap["answer"]]
    assert result["error"] is None
    if result["endless"]:
        assert answer == "It never ends"
    else:
        assert lab.tidy(result["output"]) == answer.split("\n")


def test_endless_loop_is_stopped():
    result = run("while True:\n    pass")
    assert result["endless"] and len(result["steps"]) == MAX_STEPS


def test_steps_keep_old_values():
    lists = [s["vars"].get("a") for s in run("a = []\nfor i in range(2):\n    a.append(i)")["steps"]]
    assert lists[0] is None and lists[1] == [] and lists[-1] == ["0", "1"]


def test_errors_are_reported_with_a_line():
    assert run("x = 1\nprint(y)")["error_line"] == 2
    assert run("for i in range(3):\nprint(i)")["error_line"] == 2


def test_programs_cannot_open_files():
    assert "NameError" in run("open('x')")["error"]


@pytest.mark.parametrize("build", [
    None, 5, "x", [[0]], [[0, 0], [0, 0]], [[99, 0]], [[-1, 0]], [[0, 99]], [["print(1)", 0]], [[True, 0]],
])
def test_bad_builds_from_the_browser_are_rejected(build):
    assert lab.clean_build(PUZZLES[0], build) is None


def test_hidden_test_failure_names_the_input():
    puzzle = next(p for p in PUZZLES if p["id"] == "binary")
    lines = [line.replace("lo <= hi", "lo < hi") for line in puzzle["solution"]]
    assert "hidden test" in lab.judge(puzzle, lines)["message"]


def test_corner_tutor_sees_the_program(monkeypatch):
    from streamlit.testing.v1 import AppTest

    import llm

    prompts_sent = []
    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setattr(llm, "make_ask", lambda key: lambda system, user, on_text=None: prompts_sent.append(user) or "A clear hint.")
    monkeypatch.setattr(llm, "make_router", lambda key: lambda system, user: "CONTINUE")
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    block = lab.blocks(PUZZLES[0]).index("print(n)")
    app.session_state["builds"] = {"liftoff": {"run": 1, "build": [[block, 0]]}}
    app.session_state["page"] = "Block Lab"
    app.run()
    next(b for b in app.button if b.label == "What am I doing wrong?").click().run()
    assert not app.exception
    assert "NameError" in prompts_sent[0] and "Count down 3, 2, 1" in prompts_sent[0]


def test_trap_answer_is_kept_secret_until_answered():
    trap = TRAPS[0]
    assert "secret" in lab.describe_trap(trap, False) and trap["why"] not in lab.describe_trap(trap, False)
    assert trap["why"] in lab.describe_trap(trap, True)


def test_every_note_example_runs():
    from retrieval import load_chunks

    for chunk in load_chunks(ROOT / "notes" / "loops.md"):
        for kind, part in lab.split_notes(chunk.text):
            if kind == "code":
                assert lab.replay(part)["error"] is None, chunk.title


@pytest.mark.parametrize("page", ["Home", "Playground", "Block Lab", "Loop Traps", "Study notes", "Test results"])
def test_page_opens_without_an_error(page):
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    app.session_state["page"] = page
    app.run()
    assert not app.exception


def test_starter_question_and_quick_reply_reach_the_tutor(monkeypatch):
    from streamlit.testing.v1 import AppTest

    import llm

    monkeypatch.setenv("GEMINI_API_KEY", "fake")
    monkeypatch.setattr(llm, "make_ask", lambda key: lambda system, user, on_text=None: "A clear hint.")
    monkeypatch.setattr(llm, "make_router", lambda key: lambda system, user: "CONTINUE")
    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20)
    app.session_state["page"] = "Tutor"
    app.run()
    next(b for b in app.button if b.label == "What is a loop?").click().run()
    assert not app.exception
    assert app.session_state["tutor"].problem.attempts == 1
    next(b for b in app.button if b.label == "I'm stuck").click().run()
    assert app.session_state["tutor"].problem.attempts == 2


def test_home_page_leads_to_the_tutor():
    from streamlit.testing.v1 import AppTest

    app = AppTest.from_file(str(ROOT / "app.py"), default_timeout=20).run()
    app.button[0].click().run()
    assert not app.exception and app.title[0].value == "Python Loops Tutor"


def test_background_script_has_no_raw_tags():
    """Streamlit silently drops a script that contains something like a tag."""
    import re

    script = (ROOT / "background.html").read_text(encoding="utf-8").split("<script>")[1].split("</script>")[0]
    assert not re.search(r"<[/\w!]", script)
