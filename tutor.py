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
CLEAR_SCORE = 0.20  # from here on, a first question is clearly about loops, so no sorting is needed
MAX_LEVEL = 3
SECTIONS = 3      # how many sections of the notes the model gets to read
SMALL_TALK = re.compile(r"(hi+|hey+|hello|yo|good (morning|evening)|thanks?|thank you|ok thanks)( there| so much| a lot)?[\s!.,]*", re.I)

# The page's own buttons. They are always about what is going on now, so no sorting is needed.
QUICK_REPLIES = ["I'm stuck", "Explain it another way", "Show me an example"]
HELPER_STARTERS = ["Where do I start?", "What am I doing wrong?"]
# Messages that are clear without a model. Every model call that is skipped makes the reply come sooner.
CLEAR_DEMAND = re.compile(r"(please |just )*(give|show|tell|write)( me)? (the |a )?(full |whole |complete |final )*(code|answer|solution)( now| please)*[\s!.]*", re.I)
CLEAR_CONTINUE = re.compile(r"(i )?(really )?(don'?t|do not) (know|understand|get it)|idk|no idea|not sure|yes|yeah|yep|no|nope|help( me)?|"
                            r"i'?m (still )?(stuck|lost|confused)|[\d\s,.]+", re.I)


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
    action: str                                  # "hint", "demand", "refused" or "chat"
    reason: str
    level: int = 0
    matches: list = field(default_factory=list)
    prompt: str = ""


class Tutor:
    def __init__(self, retriever, ask, router=None):
        """ask is a function: ask(system, user) -> str. Tests pass in a fake one.

        router is an optional second one, faster and cheaper, for sorting messages.
        """
        self.retriever = retriever
        self.ask = ask
        self.router = router
        self.problem = None
        self.topic = ""   # where the learner is, such as the name of a puzzle
        self.screen = ""  # what the learner has in front of them there
        self.problems = {}  # the problem left behind in every other place

    def look_at(self, topic, screen):
        """The learner may have moved. Each place keeps its own problem and attempts."""
        if topic != self.topic:
            self.problems[self.topic] = self.problem
            self.problem = self.problems.get(topic)
            self.topic = topic
        self.screen = screen

    def start_quiz(self, question):
        """The tutor asks first. The learner's next message is attempt 1."""
        self.problem = Problem(question, self.retriever.search(question, SECTIONS))
        self.problem.history.append(("Tutor", question))

    def respond(self, message, on_text=None):
        """on_text is an optional function that is given the reply so far, while it is being written."""
        if SMALL_TALK.fullmatch(message.strip()):
            return self._chat()

        label = self._route(message)

        if label == "OFF_TOPIC":
            return self._refuse("The router labelled this message off topic.")

        if label == "NEW" or self.problem is None:
            matches = self.retriever.search(message, SECTIONS)
            best = matches[0][1]
            if best < MIN_SCORE and self.screen:
                # "Why does it not work?" shares no words with the notes. The screen does.
                matches = self.retriever.search(self.screen, SECTIONS)
            elif best < MIN_SCORE:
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
        if on_text:
            def show(text):
                # Wait until it is clear that this is a real reply and not the refusal word.
                if not prompts.NOT_IN_NOTES.startswith(text.strip()[:len(prompts.NOT_IN_NOTES)]):
                    on_text(text)
            reply = self.ask(prompts.TUTOR_RULES, prompt, show).strip()
        else:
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
        """With no problem and nothing on screen, every message is new: no API call needed."""
        if self.problem is None and not self.screen:
            return "NEW"
        plain = message.strip().replace("’", "'")
        if plain in QUICK_REPLIES + HELPER_STARTERS:
            return "CONTINUE"
        if CLEAR_DEMAND.fullmatch(plain):
            return "DEMAND"
        if self.problem and CLEAR_CONTINUE.fullmatch(plain.rstrip(" .!?")):
            return "CONTINUE"
        if self.problem is None and self.retriever.search(plain, 1)[0][1] >= CLEAR_SCORE:
            return "NEW"
        last_reply = self.problem.history[-1][1] if self.problem else "(none yet)"
        answer = (self.router or self.ask)(
            prompts.ROUTER_RULES,
            prompts.ROUTER_INPUT.format(
                problem=self.problem.question if self.problem else "(none yet)",
                screen=self.screen or "(nothing)", last_reply=last_reply, message=message,
            ),
        )
        found = re.search(r"CONTINUE|DEMAND|NEW|OFF_TOPIC", answer.upper())
        return found.group() if found else "CONTINUE"

    def _build_prompt(self, problem, level, message):
        notes = "\n\n".join(f"## {c.title}\n{c.text}" for c, _ in problem.matches)
        recent = problem.history[-6:]  # enough context, without an endless prompt
        return prompts.TUTOR_INPUT.format(
            notes=notes,
            screen=self.screen or "(nothing)",
            hint_level=prompts.HINT_LEVELS[level],
            problem=problem.question,
            conversation="\n".join(f"{who}: {text}" for who, text in recent) or "(none yet)",
            message=message,
        )

    def _chat(self):
        """A greeting or thanks. Fixed text, and it costs no attempt."""
        if self.problem:
            reply = "Any time! Shall we carry on? Send me your next idea, or ask something new about loops."
        else:
            reply = "Hi! I'm here to help you with Python loops. What are you working on, or what would you like to understand?"
        return Turn(reply, "chat", "Small talk needs no notes and no model.")

    def _refuse(self, reason):
        """Fixed text, not model text, so a refusal can never leak an answer."""
        reply = "I haven't been trained on that material yet. I can only help with Python loops."
        if self.problem:
            reply += f"\n\nLet's go back to what we were working on:\n\n{self.problem.question}"
        elif not self.screen:
            reply += " You could ask how `range` works, or why a `while` loop never stops."
        return Turn(reply, "refused", reason)
