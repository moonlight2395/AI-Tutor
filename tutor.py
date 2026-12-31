"""The tutor's decisions. Plain Python decides; the language model only writes the words.

What happens to each message:
  1. ROUTE     Is it about the current problem, a new question, or off topic?
               Common questions have a saved answer, and the steps end here.
  2. RETRIEVE  For a new question, find matching notes. No match means refuse.
  3. LEVEL     Work out the hint level from the number of attempts.
  4. GENERATE  Ask the model for a reply, giving it only those notes and that level.
"""

import queue
import random
import re
import threading
from dataclasses import dataclass, field

import prompts
from slang import plain_words

MIN_SCORE = 0.10  # below this, a question counts as "not in the notes"
CLEAR_SCORE = 0.20  # from here on, a first question is clearly about loops, so no sorting is needed
MAX_LEVEL = 3
SECTIONS = 3      # how many sections of the notes the model gets to read
SMALL_TALK = re.compile(r"(hi+|hey+|hello|sup|wass?up|good (morning|evening)|(ok )?thanks?|thank you|(ok(ay)? )?bet|ok(ay)?|(ok(ay)? )?cool|nice|say less|got it)( there| so much| a lot)?[\s!.,?]*", re.I)

# "Quiz me", "hit me up with a question", "ask me another one".
QUIZ_REQUEST = re.compile(r"((can|could|will) you )?(please |just |now )*(quiz me|test me|(hit|give|ask|throw|send|drop)( me)?( up)?( with)?"
                          r"( a| an| some| one| another| the)?( new| random| quiz| practice| next| more)*( questions?| quiz| one| something))"
                          r"( (about|on) (python )?loops)?( please| now| again)*[\s!.?]*", re.I)
EXPLAIN = re.compile(r"^((can|could) you )?(please )?(explain|teach me|tell me about)( to me)? ")  # "explain while loops"
SAVED_REASON = "This is a common question, so the answer was written in advance."

# The page's own buttons. They are always about what is going on now, so no sorting is needed.
QUICK_REPLIES = ["I'm stuck", "Explain it another way", "Show me an example"]
HELPER_STARTERS = ["Where do I start?", "What am I doing wrong?"]
# Messages that are clear without a model. Every model call that is skipped makes the reply come sooner.
CLEAR_DEMAND = re.compile(r"(please |just )*(give|show|tell|write|send|drop|spill)( me)? (the |a )?(full |whole |complete |final )*(code|answer|solution)( now| please)*[\s!.]*", re.I)
CLEAR_CONTINUE = re.compile(r"(i )?(really )?(don'?t|do not) (know|understand|get it)|idk|no idea|not sure|yes|yeah|yep|no|nope|help( me)?|"
                            r"(i'?m )?(still |so |totally )*(stuck|lost|confused)|[\d\s,.]+|(wait )?(what|huh)( do you mean( by (that|this))?)?|"
                            r"(can you )?(explain|say)( (it|that|this))?( (again|better|simpler|in simple words))*", re.I)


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


@dataclass
class Plan:
    """What to ask the model for, worked out before it is called."""
    problem: Problem
    attempts: int
    level: int
    prompt: str


class Dropped(Exception):
    """Stops a guess that is no longer needed."""


class Guess:
    """A reply that is being written in the background, before it is certain that it is the right one.

    The background thread only fills a queue. The page is updated in finish(), by the thread that owns the page.
    """

    def __init__(self, ask, prompt):
        self.prompt = prompt
        self.dropped = False
        self.news = queue.Queue()  # ("text", so far), then ("done", reply) or ("failed", error)
        threading.Thread(target=self._write, args=(ask,), daemon=True).start()

    def _write(self, ask):
        try:
            self.news.put(("done", ask(prompts.TUTOR_RULES, self.prompt, self._keep)))
        except Exception as error:
            self.news.put(("failed", error))

    def _keep(self, text):
        if self.dropped:
            raise Dropped  # leaves the stream, so the model stops writing
        self.news.put(("text", text))

    def drop(self):
        self.dropped = True

    def finish(self, on_text):
        """Pass on what has been written so far, and the rest as it arrives."""
        try:
            while True:
                kind, value = self.news.get()
                if kind == "done":
                    return value
                if kind == "failed":
                    raise value
                on_text(value)
        finally:
            self.drop()


def tidy(question):
    """'What is a loop?!' -> 'what is a loop'"""
    return " ".join(re.sub(r"[^\w\s]", "", question.lower()).split())


def load_saved(entries):
    """{question: reply} from the list in saved_answers.json."""
    return {tidy(question): entry["reply"] for entry in entries for question in entry["questions"]}


class Tutor:
    def __init__(self, retriever, ask, router=None, quiz=(), saved=None):
        """ask is a function: ask(system, user) -> str. Tests pass in a fake one.

        router is an optional second one, faster and cheaper, for sorting messages.
        quiz is a list of questions, and saved is {question: ready-made reply}.
        """
        self.retriever = retriever
        self.ask = ask
        self.router = router
        self.quiz = quiz
        self.saved = saved or {}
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

    def ask_quiz(self):
        """Pick a quiz question, but not the one being worked on."""
        current = self.problem.question if self.problem else None
        question = random.choice([q for q in self.quiz if q != current])
        self.start_quiz(question)
        return question

    def respond(self, message, on_text=None):
        """on_text is an optional function that is given the reply so far, while it is being written."""
        plain = plain_words(message)
        if not plain or SMALL_TALK.fullmatch(plain):
            return self._chat()
        if self.quiz and QUIZ_REQUEST.fullmatch(plain):
            return Turn(self.ask_quiz(), "quiz", "The learner asked for a question.")

        saved = self._saved_answer(plain)
        if saved:
            problem = Problem(message, self.retriever.search(plain, SECTIONS), 1)
            self._remember(problem, message, saved)
            return Turn(saved, "hint", SAVED_REASON, 1, problem.matches)

        label, guess = self._easy_label(plain), None
        if not label and not self.problem and not self.screen:
            return self._chat()  # "wdym" as the very first message: there is nothing to explain yet
        if not label:
            # Sorting needs a model. On the web page, start writing the most likely reply in the meantime.
            if self.router and on_text:
                likely = "CONTINUE" if self.problem else "NEW"
                guess = Guess(self.ask, self._prepare(likely, message, plain).prompt)
            try:
                label = self._ask_router(message)
            except BaseException:
                if guess:
                    guess.drop()
                raise

        plan = None if label == "OFF_TOPIC" else self._prepare(label, message, plain)
        if guess and not (plan and plan.prompt == guess.prompt):
            guess.drop()
            guess = None
        if label == "OFF_TOPIC":
            return self._refuse("The router labelled this message off topic.")
        if plan is None:
            return self._refuse(f"The best match in the notes scored below the minimum of {MIN_SCORE:.2f}.")

        def show(text):
            # Wait until it is clear that this is a real reply and not the refusal word.
            if not prompts.NOT_IN_NOTES.startswith(text.strip()[:len(prompts.NOT_IN_NOTES)]):
                on_text(text)
        if guess:
            reply = guess.finish(show)
        elif on_text:
            reply = self.ask(prompts.TUTOR_RULES, plan.prompt, show)
        else:
            reply = self.ask(prompts.TUTOR_RULES, plan.prompt)
        reply = reply.strip()

        if prompts.NOT_IN_NOTES in reply:
            return self._refuse("The model found no answer in the retrieved notes.")

        # Memory changes only after success, so a failed API call costs no attempt.
        plan.problem.attempts = plan.attempts
        self._remember(plan.problem, message, reply)

        action = "demand" if label == "DEMAND" else "hint"
        return Turn(reply, action, f"Message labelled {label}.", plan.level, plan.problem.matches, plan.prompt)

    def _remember(self, problem, message, reply):
        problem.history += [("Learner", message), ("Tutor", reply)]
        self.problem = problem

    def _saved_answer(self, plain):
        """The ready-made first answer to a common question, or None.

        Asking the same thing again means that the first answer did not help, so then the model writes a new one.
        """
        question = EXPLAIN.sub("", tidy(plain))
        asks = question != tidy(plain) or question.startswith(("what", "how", "when", "difference"))
        if self.problem and not asks:
            return None  # "while loop" may be the learner's answer to the tutor's question
        answer = self.saved.get(question)
        if self.problem and answer == self.saved.get(tidy(plain_words(self.problem.question))):
            return None
        return answer

    def _prepare(self, label, message, plain):
        """Everything the model needs for a reply. None means that the notes do not cover the message."""
        problem = self.problem
        if label == "NEW" or problem is None:
            matches = self.retriever.search(plain, SECTIONS)
            if matches[0][1] < MIN_SCORE:
                if not self.screen:
                    return None
                # "Why does it not work?" shares no words with the notes. The screen does.
                matches = self.retriever.search(self.screen, SECTIONS)
            problem = Problem(message, matches)

        # Asking for the answer is not an attempt, so it does not raise the level.
        # Otherwise "give me the code" sent three times would unlock the answer.
        attempts = problem.attempts if label == "DEMAND" else problem.attempts + 1
        level = min(max(attempts, 1), MAX_LEVEL)
        return Plan(problem, attempts, level, self._build_prompt(problem, level, message))

    def _easy_label(self, plain):
        """The label, if it is clear without a model. Otherwise None."""
        if self.problem is None and not self.screen:
            vague = CLEAR_CONTINUE.fullmatch(plain.rstrip(" .!?")) or CLEAR_DEMAND.fullmatch(plain)
            return None if vague else "NEW"
        if plain in QUICK_REPLIES + HELPER_STARTERS:
            return "CONTINUE"
        if CLEAR_DEMAND.fullmatch(plain):
            return "DEMAND"
        if self.problem and CLEAR_CONTINUE.fullmatch(plain.rstrip(" .!?")):
            return "CONTINUE"
        if self.problem is None and self.retriever.search(plain, 1)[0][1] >= CLEAR_SCORE:
            return "NEW"
        return None

    def _ask_router(self, message):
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
