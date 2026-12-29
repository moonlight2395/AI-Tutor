"""The Block Lab's decisions: turn blocks into a program, run it, and judge it.

A build is judged by what it DOES, not by comparing it with a stored answer. Any
arrangement that prints the right thing for every test case is correct.
"""

import json
import random
import re
from pathlib import Path

from tracer import MAX_STEPS, run

ROOT = Path(__file__).parent
MAX_INDENT = 5
STEPS_SHOWN = 200  # enough of an endless loop to see the pattern

RANKS = [(0, "Torchbearer"), (3, "Cave Scout"), (7, "Rune Reader"),
         (14, "Gem Hunter"), (26, "Keeper of Loops")]


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf-8"))


def rank(solved):
    return [title for needed, title in RANKS if solved >= needed][-1]


def blocks(puzzle):
    """All blocks without indentation, shuffled the same way every time."""
    lines = [line.strip() for line in puzzle["solution"]] + puzzle["decoys"]
    random.Random(puzzle["id"]).shuffle(lines)
    return lines


def clean_build(puzzle, build):
    """The build comes from the browser, so check it. Returns None if it is not valid."""
    count = len(blocks(puzzle))
    try:
        pairs = [(block, indent) for block, indent in build]
    except (TypeError, ValueError):
        return None
    if not all(type(n) is int for pair in pairs for n in pair):
        return None
    ids = [block for block, _ in pairs]
    if len(set(ids)) != len(ids) or not all(0 <= i < count for i in ids):
        return None
    if not all(0 <= indent <= MAX_INDENT for _, indent in pairs):
        return None
    return pairs


def build_lines(puzzle, build):
    texts = blocks(puzzle)
    return ["    " * indent + texts[block] for block, indent in build]


def tidy(output):
    """Ignore spaces at line ends, which nobody can see."""
    return [line.rstrip() for line in output.rstrip().split("\n")]


def explain(result, expected):
    """One sentence about what went wrong, or None if the output is right."""
    if result["endless"]:
        return (f"Still running after {MAX_STEPS} steps, so I stopped it. Which variable should end "
                "the loop, and does it change the right way?")
    if result["error"]:
        return f"Python stopped at line {result['error_line']}: {result['error']}."
    got, want = tidy(result["output"]), tidy(expected)
    if got == want:
        return None
    if want == [""]:
        return f"This case should print nothing, but it printed: {got[0]}"
    if got == [""]:
        return "It ran, but printed nothing."
    for number, (g, w) in enumerate(zip(got, want), start=1):
        if g != w:
            return f"Output line {number} should be “{w}”, but it is “{g}”."
    if len(got) > len(want):
        return f"The start is right, but it prints {len(got) - len(want)} line(s) too many."
    return f"The start is right, but {len(want) - len(got)} line(s) are missing."


def judge(puzzle, lines):
    """Run the lines on every test case. Show the first one that fails."""
    first = None
    for number, case in enumerate(puzzle["cases"]):
        result = run("\n".join(case["given"] + lines))
        problem = explain(result, case["expected"])
        report = {**result, "steps": result["steps"][:STEPS_SHOWN], "given": case["given"],
                  "solved": False, "message": problem}
        if problem:
            if number > 0:
                report["message"] = ("Your example works, but a hidden test breaks it: "
                                     f"{'; '.join(case['given'])}. {problem}")
            return report
        first = first or report
    tests = len(puzzle["cases"])
    first["solved"] = True
    first["message"] = "Solved!" if tests == 1 else f"Solved! It passes all {tests} tests, including the hidden ones."
    return first


def describe_puzzle(puzzle, lines, result):
    """What the tutor needs to know about the puzzle on the learner's screen."""
    code = "\n".join(puzzle["cases"][0]["given"] + lines) if lines else "(not run yet)"
    return "\n".join([
        f"Block Lab puzzle: {puzzle['title']}. The learner builds a program from ready-made blocks.",
        f"Goal: {puzzle['goal']}",
        f"Expected output:\n{puzzle['cases'][0]['expected']}",
        "Blocks to choose from (some are decoys):\n" + "\n".join(blocks(puzzle)),
        f"The program they last ran:\n{code}",
        f"Result: {result['message'] if result else '(not run yet)'}",
        f"Hint you may build on: {puzzle['hint']}",
        f"Background: {puzzle['insight']}",
    ])


def describe_trap(trap, answered):
    text = "Loop Traps. The learner predicts what this prints:\n" + "\n".join(trap["code"])
    if answered:
        return f"{text}\nThey have answered and seen the result. Why it happens: {trap['why']}"
    return (f"{text}\nThey have NOT answered yet. What it prints is secret: do not say it or confirm a guess. "
            "Explain how the parts work instead.")


def split_notes(text):
    """Cut a section of the notes into ("text", ...) and ("code", ...) parts."""
    text = re.sub(r"^Also asked as:.*\n", "", text, flags=re.M)  # those words are for the search
    parts = re.split(r"```python\n(.*?)```", text, flags=re.S)
    return [("code" if i % 2 else "text", part.strip()) for i, part in enumerate(parts) if part.strip()]


def replay(code):
    """Run one of our own examples for the page to replay."""
    lines = code.split("\n")
    result = run(code)
    return {**result, "steps": result["steps"][:STEPS_SHOWN], "given": lines, "solved": False, "message": ""}


def trap_result(trap):
    return replay("\n".join(trap["code"]))
