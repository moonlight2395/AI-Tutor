"""The tutor's decisions. Plain Python decides; the language model only writes the words.

What happens to each message:
  1. ROUTE     Is it about the current problem, a new question, or off topic?
  2. RETRIEVE  For a new question, find matching notes. No match means refuse.
  3. LEVEL     Work out the hint level from the number of attempts.
  4. GENERATE  Ask the model for a reply, giving it only those notes and that level.
"""

import re
from dataclasses import dataclass, field

import prompts

MIN_SCORE = 0.10  # below this, a question counts as "not in the notes"
MAX_LEVEL = 3


@dataclass
class Problem:
    """What the learner is working on now. This is the tutor's whole memory."""
    question: str
    matches: list                                # [(chunk, score), ...]
    attempts: int = 0
    history: list = field(default_factory=list)  # [(speaker, text), ...]


@dataclass
class Turn:
    """One reply, plus the facts the web page shows about how it was made."""
    reply: str
    action: str                                  # "hint", "demand" or "refused"
    reason: str
    level: int = 0
    matches: list = field(default_factory=list)
    prompt: str = ""


class Tutor:
    def __init__(self, retriever, ask):
        """ask is a function: ask(system, user) -> str. Tests pass in a fake one."""
        self.retriever = retriever
        self.ask = ask
        self.problem = None

    def start_quiz(self, question):
        """The tutor asks first. The learner's next message is attempt 1."""
        self.problem = Problem(question, self.retriever.search(question))
        self.problem.history.append(("Tutor", question))

    def respond(self, message):
        label = self._route(message)

        if label == "OFF_TOPIC":
            return self._refuse("The router labelled this message off topic.")

        if label == "NEW":
            matches = self.retriever.search(message)
            best = matches[0][1]
            if best < MIN_SCORE:
                return self._refuse(
                    f"Best match in the notes scored {best:.2f}. The minimum is {MIN_SCORE:.2f}."
                )
            problem = Problem(message, matches)
        else:
            problem = self.problem

        # Asking for the answer is not an attempt, so it does not raise the level.
        # Otherwise "give me the code" sent three times would unlock the answer.
        attempts = problem.attempts if label == "DEMAND" else problem.attempts + 1
        level = min(max(attempts, 1), MAX_LEVEL)

        prompt = self._build_prompt(problem, level, message)
        reply = self.ask(prompts.TUTOR_RULES, prompt).strip()

        if prompts.NOT_IN_NOTES in reply:
            return self._refuse("The model found no answer in the retrieved notes.")

        # Memory changes only after success, so a failed API call costs no attempt.
        problem.attempts = attempts
        problem.history += [("Learner", message), ("Tutor", reply)]
        self.problem = problem

        action = "demand" if label == "DEMAND" else "hint"
        return Turn(reply, action, f"Message labelled {label}.", level, problem.matches, prompt)

    def _route(self, message):
        """With no current problem, every message is a new question: no API call needed."""
        if self.problem is None:
            return "NEW"
        last_reply = self.problem.history[-1][1]
        answer = self.ask(
            prompts.ROUTER_RULES,
            prompts.ROUTER_INPUT.format(
                problem=self.problem.question, last_reply=last_reply, message=message
            ),
        )
        found = re.search(r"CONTINUE|DEMAND|NEW|OFF_TOPIC", answer.upper())
        return found.group() if found else "CONTINUE"

    def _build_prompt(self, problem, level, message):
        notes = "\n\n".join(f"## {c.title}\n{c.text}" for c, _ in problem.matches)
        recent = problem.history[-6:]  # enough context, without an endless prompt
        return prompts.TUTOR_INPUT.format(
            notes=notes,
            hint_level=prompts.HINT_LEVELS[level],
            problem=problem.question,
            conversation="\n".join(f"{who}: {text}" for who, text in recent) or "(none yet)",
            message=message,
        )

    def _refuse(self, reason):
        """Fixed text, not model text, so a refusal can never leak an answer."""
        reply = "I haven't been trained on that material yet. I can only help with Python loops."
        if self.problem:
            reply += f"\n\nLet's go back to what we were working on:\n\n{self.problem.question}"
        else:
            reply += " You could ask how `range` works, or why a `while` loop never stops."
        return Turn(reply, "refused", reason)
