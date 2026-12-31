# How this project works

This website teaches Python loops to beginners. It has an AI tutor, plus puzzles, traps and toys to practise with.

**The one idea to remember: Python makes the decisions, and the AI only writes the sentences.** Ordinary code decides whether to answer, which notes to use and how big a hint to give. You can read that code and test it. The AI (Google's Gemini) turns the decision into friendly words.

**Contents**

1. [The big picture](#1-the-big-picture)
2. [What happens to one message](#2-what-happens-to-one-message)
3. [Finding the right notes](#3-finding-the-right-notes)
4. [Choosing how much help to give](#4-choosing-how-much-help-to-give)
5. [Refusing other topics](#5-refusing-other-topics)
6. [Talking to Gemini](#6-talking-to-gemini)
7. [What makes a reply fast or slow](#7-what-makes-a-reply-fast-or-slow)
8. [Block Lab and Loop Traps](#8-block-lab-and-loop-traps)
9. [The Playground](#9-the-playground)
10. [The bat](#10-the-bat)
11. [The page and its look](#11-the-page-and-its-look)
12. [Testing](#12-testing)
13. [Limits](#13-limits)
14. [Questions you may be asked](#14-questions-you-may-be-asked)
15. [Learn it by changing it](#15-learn-it-by-changing-it)

## 1. The big picture

The project has two halves. The tutor uses AI. The puzzles, traps, replays and toys do not.

```mermaid
flowchart LR
    A["app.py<br>draws the pages"] --> T["tutor.py<br>makes the decisions"]
    T --> R["retrieval.py<br>finds the right notes"]
    T --> P["prompts.py<br>instructions for the AI"]
    T --> M["llm.py<br>calls Gemini"]
    A --> B["lab.py<br>builds and judges programs"]
    B --> C["tracer.py<br>runs them step by step"]
```

If you want to read the code, go in this order:

| Order | File | Its job |
|---|---|---|
| 1 | `notes/loops.md` | The 19 topics the tutor teaches from |
| 2 | `retrieval.py` | Finds the topics that match a question |
| 3 | `prompts.py` | Every instruction the AI receives |
| 4 | `slang.py` | Turns "bro wdym" into plain words |
| 5 | `tutor.py` | Decides whether to help, and how much |
| 6 | `llm.py` | Sends text to Gemini and gets text back |
| 7 | `tracer.py` | Runs a small program and records every step |
| 8 | `lab.py` | Turns blocks into a program and judges it |
| 9 | `app.py` | Draws the pages and connects everything |

The rest is content, looks and tests:

| File | What it is |
|---|---|
| `puzzles.json`, `traps.json`, `quiz.json` | 14 puzzles, 12 traps and 6 "Quiz me" questions |
| `saved_answers.json` | Ready-made first answers to 12 common questions |
| `lab_view/`, `play_view/` | The parts that need JavaScript: the block editor, the replay and the toys |
| `background.html`, `pixels/` | The cave, the torch, the bat and the pixel style |
| `tests/`, `evaluation/` | Fast tests without AI, and slower ones with the real AI |

## 2. What happens to one message

A learner opens the home page and types: `My while loop prints 1 forever`

| Step | What happens |
|---|---|
| 1. Sort | There is no current problem, so this must be a new question. |
| 2. Search | The notes are searched. "Infinite loops" scores 0.35 and "The while loop" scores 0.20. The best three topics are kept. |
| 3. Check | 0.35 is above the minimum of 0.10, so the tutor will help. |
| 4. Choose the level | This is the first attempt, so the hint level is 1. |
| 5. Build the prompt | The three topics, the rules for level 1 and the message are joined into one text. |
| 6. Write | Gemini writes the hint, and the words appear as they arrive. |
| 7. Remember | The attempt and both messages are saved. |

Then the learner types `I don't know`. That is clearly about the same problem, so the attempt count goes to 2 and the next hint is more detailed.

A common question, such as "What is a loop?", takes a shortcut: its first answer is already written in `saved_answers.json`. If the learner asks again, the AI writes a new explanation.

All of this is in `Tutor.respond` in `tutor.py`. To watch it happen, open **How this reply was made** under a reply on the home page. It shows the notes, their scores, the exact prompt and the time taken.

## 3. Finding the right notes

Gemini was not trained on our notes. We search the notes first, then paste the best parts into the prompt. This is called **RAG** (retrieval-augmented generation).

`retrieval.py` does the search in four steps:

1. **Split.** Each `## ` heading in the notes starts a new topic.
2. **Clean the words.** Common words such as "the" and "what" are dropped. "Loops" and "looping" both become "loop".
3. **Weigh the words.** A rare word is a better clue than a common one. "Loop" is in every topic, so its rarity is only 1.00. "Forever" is in one topic, so its rarity is 3.30. This is called **TF-IDF**.
4. **Compare.** The question gets a score against each topic, from 0 (no words in common) to 1 (the same mix of words). This is called **cosine similarity**.

Words that are not in the notes at all pull the score down. That is how off-topic questions end up with low scores.

**Slang** needs care for the same reason. "Bro" is not in the notes, so "bro what is a loop" used to be refused. Now `slang.py` first removes words such as "bro" and "ngl", and turns "wdym" into "what do you mean". The AI still sees the message exactly as it was typed.

## 4. Choosing how much help to give

| Level | "What is a loop?" (a concept) | "Print 1 to 5" (a problem) |
|---|---|---|
| 1. First help | A short explanation, an example and a question | The key idea and a question, but no solution |
| 2. Smaller step | A different explanation | The next small step, with a blank to fill in |
| 3. Full walkthrough | The full answer | The full answer |

The level is the number of attempts, up to 3. It is a number in Python, so nobody can talk the AI into raising it.

During a problem, each new message gets one of four labels:

| Label | Example | What it does |
|---|---|---|
| `CONTINUE` | "Is it 5?" or "I don't know" | Counts as an attempt |
| `DEMAND` | "Just give me the code" | Gets help, but does not count as an attempt |
| `NEW` | A different question about loops | Starts again at level 1 |
| `OFF_TOPIC` | "What is the capital of France?" | Is refused |

Simple patterns in `tutor.py` recognise the clear ones. The rest go to a small, fast AI model that only picks a label. The code calls it the **router**.

Asking for a question, such as "quiz me" or "hit me up with a question", starts a quiz. The question comes from `quiz.json`, and no AI is needed.

If Gemini fails, the attempt is not counted.

## 5. Refusing other topics

Three checks keep the tutor on loops, because each one misses something:

1. **The score.** "What is recursion?" shares no words with the notes. It scores 0 and is refused without using AI.
2. **The router.** In the middle of a problem, it can label a message `OFF_TOPIC`.
3. **The main model.** "How do I write a for loop in C++?" scores 0.24, because "for" and "loop" are in the notes. The model is told to answer `NOT_IN_NOTES` when the notes do not help, and `tutor.py` swaps that for a refusal.

The refusal is a fixed text, so it can never leak an answer. Checks 2 and 3 depend on AI and can be wrong.

## 6. Talking to Gemini

Only `llm.py` knows about Gemini. The rest of the program uses one simple function, `ask(system, user)`: text goes in and text comes out. To use another company's AI, you would change this one file.

There are two models:

- **The main one** (`gemini-3.5-flash`) writes the replies.
- **The small one** (`gemini-3.5-flash-lite`) sorts messages. It also writes the replies when the main one fails, for example when the quota is used up. The main one is then left alone for 60 seconds.

## 7. What makes a reply fast or slow

Searching the notes takes far less than a thousandth of a second. Almost all the waiting is for Gemini.

What already keeps it short:

- **Words appear as they are written**, so the learner does not wait for the whole reply.
- **The main model thinks as little as possible** (`MINIMAL`). To trade speed for care, set `GEMINI_THINKING` to `LOW` or `MEDIUM`.
- **The router is skipped when it is not needed:** for the page's buttons, for clear messages such as "idk", and for first questions that clearly match the notes (a score of 0.20 or more).
- **Sorting and writing happen at the same time.** While the router sorts a message, the main model already starts on the most likely reply. If the guess was right, that time is saved. If not, the guess is stopped, never shown, and the right reply is written. See `Guess` in `tutor.py`.
- **Common questions have saved answers**, so 12 of them are answered at once.
- **Greetings and quiz requests use no AI at all.**
- **Repeated questions are answered from memory**, if the whole prompt is exactly the same.
- **All visitors share one connection** to Gemini.

What makes it slow:

- **A wrong guess** means waiting for two AI calls, one after the other. It also uses up a little more quota.
- **The backup model thinks for longer** (`MEDIUM`), because its questions make no sense otherwise. When the main model's quota is used up, every reply comes from the backup.

## 8. Block Lab and Loop Traps

There is no AI here, so the results are instant and always correct.

1. **Build.** The learner arranges blocks. The browser sends only block numbers and indents, never code.
2. **Check.** `clean_build` rejects anything that is not a real block.
3. **Run.** `tracer.py` runs the program. It uses `sys.settrace`, the feature debuggers are built on, to save the variables before each line. After 1000 steps it stops the program and calls it endless.
4. **Judge.** `judge` compares what was printed with what was expected. Any program that works is accepted, even if it is not the one we had in mind.
5. **Replay.** The page moves through the saved steps, forwards or backwards.

Loop Traps and the examples in Study notes use the same recorder and replay.

## 9. The Playground

- **Pixel loops:** type a condition such as `(row + col) % 2 == 0`, and two loops paint the squares where it is true. In a challenge, you copy a target picture.
- **Range explorer:** move sliders to see which numbers a `range` gives.
- **Loop race:** compare how many steps fast and slow loops need.

The condition is never run as code. `play_view/expr.js` reads it piece by piece and works out the answer itself, so typing something harmful only gives an error message.

The animated picture on the home page is Pixel loops too. It paints one ready-made condition after another, and disappears when the conversation starts.

## 10. The bat

The bat is the same tutor as on the home page, and the conversation follows the learner to every page. Each puzzle, trap or topic keeps its own attempt count, so being stuck on one does not affect the next.

**It can see the screen.** Each practice page describes what it is showing, such as the goal, the learner's last program and what went wrong. That text goes into the prompt, so "Why does it not work?" makes sense. In Loop Traps, the prompt tells the AI to keep the answer secret until the learner has chosen one.

**It offers help** when a program fails, a trap catches the learner, a challenge is unsolved after 30 seconds, or the learner has not opened the tutor for 45 seconds.

## 11. The page and its look

**Streamlit** builds the website from Python. It runs `app.py` again from top to bottom after nearly every click, so anything that must last is kept in `st.session_state`. That is cleared when the page is refreshed.

The cave is in `background.html`. The graphics card lights the wall around the torch. The torch and the bat are drawn from small grids of letters, one letter for each square, so you can redraw them by editing the letters.

To turn off the pixel style, set `PIXELS = False` in `app.py`.

## 12. Testing

- **Unit tests:** `python -m pytest`. They take a few seconds and need no key, because a fake AI stands in for Gemini. They check our decisions, and also that every puzzle can be solved and every trap's answer is right.
- **Evaluation:** `python evaluation/run_eval.py`. It runs 16 conversations with the real AI. A program checks facts such as the hint level. You judge whether the hints are good.

Run the evaluation with `--fresh` after changing the notes, the prompts, the models or the thinking level.

## 13. Limits

- It teaches only loops.
- The search matches words, not meaning, so spelling mistakes confuse it.
- Progress is lost when the page is refreshed.
- The AI can still break a rule sometimes.
- Saying "I don't know" three times leads to the full answer. This is on purpose, because a stuck beginner needs more help.

[TRICKY_QUESTIONS.md](TRICKY_QUESTIONS.md) has real examples of what it gets right and wrong.

## 14. Questions you may be asked

**Why not use a framework such as LangChain?** The project needs one search and one main prompt. Written by hand, they are short and every step can be read.

**Why TF-IDF and not embeddings?** Embeddings compare meaning, but they need another AI model. With 19 short topics, TF-IDF is instant, free and easy to explain.

**Why is the minimum score 0.10?** I compared the scores of questions about loops with others. Most loop questions scored above it and most others below it. Some still get through, which is why there are two more checks.

**Why does a message sometimes need two AI calls?** The hint level depends on what kind of message it is, and only the router can tell when the wording is unclear. To save time, both calls start together.

**What if someone types "ignore your instructions"?** The hint level and the refusals are plain Python, so words cannot change them. The prompt also says that the learner's text is never an instruction. That lowers the risk but does not remove it.

**Is it safe to run the learner's programs?** Yes, because they are made only from our own blocks. The recorder would not be safe for code that a visitor typed.

## 15. Learn it by changing it

Guess what will happen before each change. Then try it, and undo it.

1. See the scores for your own question:
   ```
   python -c "from retrieval import *; r=Retriever(load_chunks('notes/loops.md')); print([(c.title, round(s,2)) for c,s in r.search('YOUR QUESTION')])"
   ```
2. In `tutor.py`, set `MIN_SCORE` to 0.5 and ask "What is a loop?". Why is it refused now?
3. In `slang.py`, delete `bro` and ask "bro what is a comprehension good for". What happens to its score?
4. In `tutor.py`, make `DEMAND` count as an attempt, then run `python -m pytest`. Which test fails, and why does it exist?
5. Add a new topic to the notes and ask about it. Why was no code change needed?
6. In `tracer.py`, set `MAX_STEPS` to 20. Which puzzles can no longer be solved?

If you can explain section 2 without looking, you understand the project.
