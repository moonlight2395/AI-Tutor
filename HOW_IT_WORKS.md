# How this project works

This website teaches Python loops to beginners. Its tutor gives hints before answers and only uses the project's own notes. Around the tutor are puzzles, traps and toys that need no AI at all.

**The main idea: Python makes the decisions, and the language model writes the sentences.** Whether to refuse, which notes to use and how big a hint to give are all decided by ordinary code that you can read and test. The model only turns those decisions into friendly words.

**Contents**

1. [The big picture](#1-the-big-picture)
2. [Follow one message](#2-follow-one-message)
3. [Finding the right notes](#3-finding-the-right-notes)
4. [Choosing the hint level](#4-choosing-the-hint-level)
5. [Staying inside the notes](#5-staying-inside-the-notes)
6. [Talking to Gemini, quickly](#6-talking-to-gemini-quickly)
7. [Block Lab and Loop Traps](#7-block-lab-and-loop-traps)
8. [The Playground](#8-the-playground)
9. [The bat](#9-the-bat)
10. [The web page and its look](#10-the-web-page-and-its-look)
11. [How it is tested](#11-how-it-is-tested)
12. [Limits](#12-limits)
13. [Questions you may be asked](#13-questions-you-may-be-asked)
14. [Learn it by changing it](#14-learn-it-by-changing-it)

## 1. The big picture

There are two separate halves. The tutor uses a language model. The lab, traps, replays and toys do not.

```mermaid
flowchart LR
    L[Learner] --> A["app.py<br>draws the page"]
    A --> T["tutor.py<br>decides"]
    T --> R["retrieval.py<br>finds notes"]
    R --> N["notes/loops.md"]
    T --> P["prompts.py<br>instructions"]
    T --> M["llm.py<br>calls Gemini"]
    A --> B["lab.py<br>builds and judges"]
    B --> C["tracer.py<br>runs and records"]
```

To read the code, follow this order. Each file mostly needs only the ones above it.

| Order | File | Its one job |
|---|---|---|
| 1 | `notes/loops.md` | The 19 topics the tutor may teach from |
| 2 | `retrieval.py` | Finds the topics that match a question |
| 3 | `prompts.py` | Holds every instruction the model receives |
| 4 | `tutor.py` | Decides: refuse or help, and at which hint level |
| 5 | `llm.py` | Sends text to Gemini and returns text |
| 6 | `tracer.py` | Runs a small program and records every step |
| 7 | `lab.py` | Turns blocks into a program and judges it |
| 8 | `app.py` | Draws the pages and connects everything |
| 9 | `lab_view/index.html` | The drag-and-drop editor and the replay |
| 10 | `play_view/` | The Playground toys |
| 11 | `background.html` | The cave wall, the gems and the torch |
| 12 | `pixels/` | The pixel style, logo and avatars |
| 13 | `evaluation/run_eval.py` | Runs 16 test conversations with the real model |

The content is kept apart from the code: `puzzles.json` has 14 puzzles, `traps.json` has 12 traps and `quiz.json` has the "Quiz me" questions.

## 2. Follow one message

On the home page, a learner types: `My while loop prints 1 forever`

| Step | What happens | Where |
|---|---|---|
| 1. Route | There is no current problem, so this must be a new question. No model call is needed. | `Tutor._route` |
| 2. Retrieve | "Infinite loops" scores 0.35 and "The while loop" scores 0.20. The best three topics are kept. | `Retriever.search` |
| 3. Check | 0.35 is above the minimum of 0.10, so the tutor does not refuse. | `Tutor.respond` |
| 4. Level | This is attempt 1, so hint level 1. | `Tutor.respond` |
| 5. Prompt | The three topics, the level 1 rules and the message are put into one text. | `Tutor._build_prompt` |
| 6. Generate | Gemini writes a hint. It appears on the page while it is being written. | `llm.py` |
| 7. Remember | The attempt and both messages are saved. | `Problem` |

Next, the learner types `I don't know`. This is clearly about the current problem, so it is labelled `CONTINUE`. The attempt count becomes 2, and the tutor gives a level 2 hint using the same notes.

You can see this for yourself: open **How this reply was made** under any reply on the home page. It shows the notes, their scores, the exact prompt and how long the reply took.

## 3. Finding the right notes

This technique is called **RAG**, retrieval-augmented generation: first find relevant text, then ask the model to answer from it. The model is not trained on the notes. They are pasted into the prompt each time.

`retrieval.py` does it in four steps:

1. **Split the notes into chunks.** Each `## ` heading starts a new chunk, so one chunk is one topic.
2. **Turn text into words.** Common words such as "the" and "what" are dropped, and "loops" and "looping" both become "loop". The example above becomes `while, loop, print, 1, forever`.
3. **Give each word a weight.** This is **TF-IDF**. A word matters more if it is frequent in one chunk and rare in the others. `loop` is in every chunk, so its rarity weight is only 1.00. `forever` is in one chunk, so its weight is 3.30. It is a much better clue.
4. **Compare.** This is **cosine similarity**. The question and each chunk become lists of weights, scaled to the same length. Multiply the weights of the words they share and add them up. 0 means no shared words, and 1 means the same mix of words.

Words that are not in the notes at all get the highest weight. They match nothing, so they pull down the score of an off-topic question.

## 4. Choosing the hint level

| Level | For a concept, such as "What is a loop?" | For a problem, such as "Print 1 to 5" |
|---|---|---|
| 1. First help | A short explanation, an example and a question | The key idea and a question, but no solution |
| 2. Smaller step | A different explanation or comparison | The next small step, with a blank to fill in |
| 3. Full walkthrough | The full answer, step by step | The full answer, step by step |

The level is the number of attempts, up to 3. It is a number in Python, so nobody can talk the model into raising it.

From the second message on, each message gets one label. Clear ones, such as "I don't know" or "just give me the code", are recognised by simple patterns in `tutor.py`. A small model called the **router** sorts the rest:

| Label | Meaning | Effect |
|---|---|---|
| `CONTINUE` | An answer, a guess or "I don't know" | One more attempt |
| `DEMAND` | "Just give me the code" | Helps, but does not count as an attempt |
| `NEW` | A different question about loops | Starts again at level 1 |
| `OFF_TOPIC` | Anything else | Refuses and returns to the problem |

Attempts are only saved after a reply succeeds, so a failed call to Gemini never costs the learner an attempt.

## 5. Staying inside the notes

There are three checks, because each one misses something.

1. **The score.** "What is recursion?" shares no words with the notes. It scores 0 and is refused without calling the model.
2. **The router.** In the middle of a problem, "What is the capital of France?" is labelled `OFF_TOPIC`.
3. **The model.** "How do I write a for loop in C++?" scores 0.24, because "for" and "loop" are in the notes. The model is told to reply with only `NOT_IN_NOTES` when the notes do not cover something. `tutor.py` then replaces that with the refusal.

The refusal is fixed text written by us, so it can never leak an answer. Checks 2 and 3 depend on a model and can be wrong, which is why the evaluation tests them.

## 6. Talking to Gemini, quickly

Only `llm.py` knows about Gemini. It gives the rest of the program a simple function, `ask(system, user)`, that takes text and returns text. To change provider, change this one file.

There are two models. A stronger one writes the replies. A small, fast one does the sorting, and replaces the stronger one if it fails.

Six things keep the wait short:

- **Streaming.** The reply is shown while it is being written. The text is held back until it is clear that it is not `NOT_IN_NOTES`, so the learner never sees that word appear.
- **Less thinking.** The main model uses the level `MINIMAL`, the fastest. `LOW` and `MEDIUM` are slower but more careful. Set `GEMINI_THINKING` to try them.
- **Fewer calls.** The page's own buttons, such as "I'm stuck", always mean `CONTINUE`, and messages such as "idk" are recognised without a model. A first question on a practice page that clearly matches the notes (a score of 0.20 or more) needs no sorting either. All of these skip the router. Greetings and thanks use no model at all.
- **Remembering replies.** If exactly the same prompt was answered before, such as a starter question, the saved reply is shown at once.
- **One shared connection.** All visitors use the same connection to Gemini, so nobody waits for a new one.
- **Resting after a failure.** If the main model fails, usually because of a quota limit, it is skipped for 60 seconds. Otherwise every message would wait for it to fail again.

## 7. Block Lab and Loop Traps

No language model is used here, so results are instant, free and never made up.

1. **Build.** The browser sends block numbers and indents, such as `[[2, 0], [0, 1]]`. It never sends code.
2. **Check.** `clean_build` rejects unknown or repeated blocks. Only text from our own files can ever run.
3. **Run and record.** `tracer.run` uses `sys.settrace`, Python's hook for debuggers. Before each line runs, Python calls our function, which saves the line number and a copy of the variables. After 1000 steps, the program is stopped and called endless.
4. **Judge.** `judge` compares what was printed with what was expected, and most puzzles have hidden tests too. It never compares the blocks with a stored solution, so any program that works is accepted.
5. **Replay.** The page moves through the saved steps, up to 200 of them. Going backwards is easy, because nothing is run again.

Loop Traps and the examples in Study notes use the same recorder and replay.

## 8. The Playground

In "Pixel loops", the learner types a condition such as `(row + col) % 2 == 0`. `play_view/expr.js` turns it into a function, inside the browser:

1. **Tokens.** Split the text into numbers, names and symbols. Anything unknown is an error.
2. **Parsing.** One small function handles each level of precedence, from `or` down to `*`. This is a **recursive descent parser**, an approach many real languages use.
3. **Running.** Two loops call the result for all 256 squares.

The text is never run as code, so typing something harmful only gives an error message.

**Take the challenge** empties the box and shows a target picture. The page counts how many of the 256 squares match, so any condition that paints the picture is accepted.

"Range explorer" shows where a `range` lands. "Loop race" compares how many steps fast and slow loops need.

## 9. The bat

The bat is the same tutor as on the home page. One `Tutor` and one list of messages are shared by the whole site, so the conversation follows the learner. Each place still keeps its own problem and attempts (`Tutor.look_at`), so being stuck on one puzzle does not raise the hint level on the next.

**What it sees.** Each practice page writes a short description into `st.session_state.screen`, such as the puzzle's goal, the learner's last program and what went wrong. That text is added to the prompt.

- "Why does it not work?" shares no words with the notes. Here, the tutor searches with the words on the screen instead of refusing.
- A first typed question goes to the router unless it clearly matches the notes, so off-topic questions are still refused.
- In Loop Traps, the answer is marked as secret until the learner has answered.

**When it offers help.** It flies around and shows a speech bubble when a program fails, a trap catches the learner, a Playground challenge is not solved after 30 seconds, or 45 seconds pass on a practice page without asking it anything. This is a guess based on simple rules, not a measurement of how the learner feels.

**Leaving early.** A question is saved before its reply arrives. If the learner opens another page in the meantime, the question and any text so far are kept.

## 10. The web page and its look

**Streamlit** runs `app.py` from top to bottom after nearly every click or message. Normal variables are lost each time, so anything that must last, such as the messages and solved puzzles, is kept in `st.session_state`. It lasts until the page is refreshed.

Streamlit has no drag-and-drop editor, so `lab_view` and `play_view` are small web pages placed inside the main one. They exchange messages with Python.

The cave is in `background.html`:

- **The wall** is drawn by the graphics card. For each point, it works out how much light arrives from the torch.
- **The fire** on the chosen menu item is a grid of heat values. Each step, heat moves up one row and cools a little. Early DOOM games used this trick.
- **The torch** is a cursor picture, so the computer moves it and it cannot lag behind. Its light on the wall is drawn by the page. The light goes out when the learner switches windows and returns with the cursor.
- **The bat** is drawn from small grids of letters, one letter for each pixel.
- **Loop tips** are carved at the sides, if the window is about 1500 pixels wide or more.

The pixel look is added on top. Set `PIXELS = False` in `app.py` to go back to the smooth one.

## 11. How it is tested

**Unit tests** (`python -m pytest`) need no key and take a few seconds. A fake model stands in for Gemini, so they test our logic and not the model's mood. They also check the content: every puzzle's solution works, every block is needed, and every trap's answer is what Python really prints.

**The evaluation** (`python evaluation/run_eval.py`) runs 16 conversations with the real model. A program checks facts, such as the hint level, the topic found and whether too much code was given away. Whether a hint is a *good* hint needs a person, so there is space for a verdict and an observation on each one.

Run the evaluation again after changing the prompts, the notes, the models or the thinking level. Use `--fresh` to replace the old results.

## 12. Limits

- It teaches one topic.
- The search matches words, not meaning. The "Also asked as" lines in the notes help by adding words beginners use.
- Progress is lost when the page is refreshed.
- The model can still break a rule sometimes.
- A learner can reach the full answer by saying "I don't know" three times. This is on purpose: a stuck beginner needs more help.

## 13. Questions you may be asked

**Why not use LangChain?** The project needs one search and one prompt. Written by hand, they are short and every step can be read.

**Why TF-IDF and not embeddings?** With 19 short topics it is fast, free, needs no API call and can be explained. With hundreds of pages I would switch to embeddings, and only `retrieval.py` would need to change.

**Why is the minimum score 0.10?** I compared scores for on-topic and off-topic questions. Most on-topic ones scored 0.12 or more, and most off-topic ones 0.07 or less. Some off-topic questions still get through, which is why there are two more checks.

**Why two model calls for one message?** The level must be known before the reply is written, so sorting comes first. The cost is a slightly longer wait.

**What if someone writes "ignore your instructions"?** The level is set in Python and refusals are fixed text, so neither can be talked away. The prompt also marks the learner's text as data. This lowers the risk but does not remove it.

**Is it safe to run the learner's programs?** They are built only from our own blocks, and the browser sends numbers instead of code. The recorder is not a secure sandbox, so it must never be given text that a visitor typed.

**How do you know it works?** The unit tests check the logic, and the evaluation checks the behaviour with the real model.

## 14. Learn it by changing it

Before each change, guess what will happen. Then try it, and undo it.

1. Print the scores for your own question:
   ```
   python -c "from retrieval import *; r=Retriever(load_chunks('notes/loops.md')); print([(c.title, round(s,2)) for c,s in r.search('YOUR QUESTION')])"
   ```
2. Set `MIN_SCORE` to 0.5 and ask "What is a loop?". Why is it refused now?
3. Delete an "Also asked as" line and repeat step 1 with words from that line.
4. In `tutor.py`, make `DEMAND` count as an attempt. Run `python -m pytest`. Which test fails, and why does it exist?
5. Add a new section to the notes and ask about it. Why was no code change needed?
6. In `tracer.py`, set `MAX_STEPS` to 20. Which puzzles can no longer be solved, and why?

You understand the project when you can explain section 2 without reading it.
