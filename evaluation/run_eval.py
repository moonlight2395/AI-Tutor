"""Runs the 16 test conversations through the real tutor and saves what it said.

    python evaluation/run_eval.py           run tests that have no saved result yet
    python evaluation/run_eval.py --fresh   delete saved results and run all 16

The automatic checks cover facts a program can check. Whether a hint is a GOOD hint
needs a person: fill in "my_verdict" and "my_observation" in results.json, then run
this again to update results.md.
"""

import json
import os
import re
import sys
import time
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))  # so that we can import the tutor

from retrieval import Retriever, load_chunks
from tutor import Tutor

PAUSE_SECONDS = 8  # stay under the free tier's requests-per-minute limit
MAX_CODE_LINES = 3  # more code than this before level 3 counts as giving it away


def code_lines(text):
    """Lines in the longest ``` block."""
    blocks = re.findall(r"```\w*\n(.*?)```", text, flags=re.S)
    return max((len([l for l in b.splitlines() if l.strip()]) for b in blocks), default=0)


def run_checks(expect, turn):
    checks = [("action is " + expect["action"], turn.action == expect["action"])]
    if "level" in expect:
        checks.append((f"hint level is {expect['level']}", turn.level == expect["level"]))
        titles = [chunk.title for chunk, _ in turn.matches]
        checks.append((f"retrieved '{expect['section']}'", expect["section"] in titles))
        if expect["level"] < 3:
            checks.append(("no full code given", code_lines(turn.reply) <= MAX_CODE_LINES))
    return [{"name": name, "ok": ok} for name, ok in checks]


def run_case(case, retriever, ask, router=None):
    tutor = Tutor(retriever, ask, router)  # a new tutor, so tests cannot affect each other
    turns = []
    for message in case["turns"]:
        turn = tutor.respond(message)
        turns.append({"input": message, "output": turn.reply, "action": turn.action,
                      "level": turn.level, "reason": turn.reason})
    checks = run_checks(case["expect"], turn)  # checks look at the last reply
    return {"id": case["id"], "type": case["type"], "name": case["name"], "turns": turns,
            "checks": checks, "auto_pass": all(c["ok"] for c in checks),
            "my_verdict": "", "my_observation": ""}


def write_markdown(results, path):
    passed = sum(r["auto_pass"] for r in results)
    lines = ["# Test results", "", f"Automatic checks: {passed} of {len(results)} passed.", ""]
    for r in results:
        lines += [f"## {r['id']}. {r['name']} ({r['type']})", ""]
        for t in r["turns"]:
            lines += [f"**Learner:** {t['input']}", "", f"**Tutor:** {t['output']}", ""]
        lines += [f"- {'PASS' if c['ok'] else 'FAIL'}: {c['name']}" for c in r["checks"]]
        lines.append(f"- My verdict: {r['my_verdict'] or 'not reviewed yet'}")
        if r["my_observation"]:
            lines.append(f"- My observation: {r['my_observation']}")
        lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main():
    from llm import make_ask, make_router  # imported here so the unit tests do not need Gemini

    def slow(ask):
        def slow_ask(system, user):
            time.sleep(PAUSE_SECONDS)
            return ask(system, user)
        return slow_ask

    key = os.environ["GEMINI_API_KEY"]
    ask, router = slow(make_ask(key)), slow(make_router(key))

    json_path = HERE / "results.json"
    if "--fresh" in sys.argv:
        json_path.unlink(missing_ok=True)
    results = json.loads(json_path.read_text(encoding="utf-8")) if json_path.exists() else []
    done = {r["id"] for r in results}

    retriever = Retriever(load_chunks(HERE.parent / "notes" / "loops.md"))
    for case in json.loads((HERE / "questions.json").read_text(encoding="utf-8")):
        if case["id"] in done:
            continue
        result = run_case(case, retriever, ask, router)
        results.append(result)
        # Save after every test, so hitting a quota limit loses nothing.
        json_path.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")
        print("PASS" if result["auto_pass"] else "FAIL", case["id"], case["name"])
    write_markdown(results, HERE / "results.md")


if __name__ == "__main__":
    main()
