"""Runs a small program and records every step, so the page can replay it.

It only ever runs programs made from our own blocks in puzzles.json and traps.json.
Never pass it text that a visitor typed: this is a recorder, not a secure sandbox.
"""

import sys

MAX_STEPS = 1000   # a program still running after this many lines is called endless
FILENAME = "<lab>"

# The only built-in functions a program can use.
ALLOWED = {f.__name__: f for f in (enumerate, iter, len, list, range, sum, zip)}


class TooManySteps(Exception):
    pass


def snapshot(variables):
    """Copy the variables as text, because the program will go on to change them."""
    shown = {}
    for name, value in variables.items():
        if name.startswith((".", "__")) or callable(value):
            continue
        if isinstance(value, list):
            shown[name] = [repr(v) if not callable(v) else "function" for v in value]
        elif hasattr(value, "__next__"):
            shown[name] = "an iterator"  # its real repr is a meaningless memory address
        else:
            shown[name] = repr(value)[:60]
    return shown


def run(code):
    """Return {"steps", "output", "error", "error_line", "endless"}.

    A step is the moment BEFORE a line runs: its number, the variables, and how many
    characters have been printed so far. The last step has line 0: program finished.
    """
    steps, printed = [], []
    result = {"steps": steps, "output": "", "error": None, "error_line": None, "endless": False}

    def fake_print(*values, sep=" ", end="\n"):
        printed.append(sep.join(str(v) for v in values) + end)

    def record(line, frame_vars, where):
        steps.append({"line": line, "vars": snapshot(frame_vars), "where": where,
                      "out": sum(map(len, printed))})

    def trace(frame, event, arg):
        if frame.f_code.co_filename != FILENAME:
            return None
        if event == "line":
            if len(steps) >= MAX_STEPS:
                raise TooManySteps
            name = frame.f_code.co_name
            record(frame.f_lineno, frame.f_locals, name if name.isidentifier() else "")
        return trace

    variables = {"__builtins__": {**ALLOWED, "print": fake_print}}
    try:
        program = compile(code, FILENAME, "exec")
    except SyntaxError as error:
        result["error"], result["error_line"] = error.msg, error.lineno
        return result

    previous = sys.gettrace()
    sys.settrace(trace)
    try:
        exec(program, variables)
    except TooManySteps:
        result["endless"] = True
    except Exception as error:
        result["error"] = f"{type(error).__name__}: {error}"
        result["error_line"] = steps[-1]["line"] if steps else None
    finally:
        sys.settrace(previous)

    if not result["endless"] and not result["error"]:
        record(0, variables, "")
    result["output"] = "".join(printed)
    return result
