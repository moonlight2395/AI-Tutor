# Python Loops Tutor

Check the website: <a href="https://ai-tutor-nz6lefgjbqg4lqgsfd8gcu.streamlit.app/" target="_blank">AI Tutor</a>

A web app that teaches Python loops to beginners. It answers only from the notes in `notes/loops.md` and gives hints before answers.

- **Home:** the AI tutor. Ask a question and get hints. Needs a Gemini key.
- **The bat:** the same tutor on every practice page. It flies around, hangs from the top bar and offers help when a learner seems stuck. It sees the puzzle, trap, toy or topic on screen, and the conversation follows the learner everywhere.
- **Playground:** paint with nested loops, bend a `range`, and race fast loops against slow ones.
- **Block Lab:** build 14 programs from draggable blocks, from a countdown to cycle detection. Python runs each one, and you can replay every step.
- **Loop Traps:** predict what 12 surprising loops print, then watch why.
- **Study notes:** 19 topics. Every example can be replayed step by step.

Only the tutor needs a key. Progress lasts until the page is refreshed.

See [HOW_IT_WORKS.md](HOW_IT_WORKS.md) for the design, and [TRICKY_QUESTIONS.md](TRICKY_QUESTIONS.md) for what the tutor can and cannot answer.

## Run it

1. Get a Gemini API key from [Google AI Studio](https://aistudio.google.com/apikey).
2. In this folder:
   ```
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   export GEMINI_API_KEY="your-key"
   streamlit run app.py
   ```

The models are in `llm.py`: a stronger one writes the replies and a small one sorts messages. To use another one for replies, set `GEMINI_MODEL`. To change how long it thinks, set `GEMINI_THINKING` to `MINIMAL`, `LOW` or `MEDIUM`. More thinking is slower.

## Change the look

The site has a pixel look, kept in `pixels/`. To go back to the smooth one, set `PIXELS = False` near the top of `app.py`, then refresh the page.

## Test it

```
python -m pytest                  # logic tests, no key needed
python evaluation/run_eval.py     # 16 conversations with the real model
```

The evaluation writes `evaluation/results.json` and `evaluation/results.md`. If it stops at a quota limit, run it again and it continues. After changing the notes, prompts or code, use `--fresh`.

## Evaluation results

The tutor passed the automatic checks in **15 of 16** conversations with the real model. Some of them try to confuse it.

| Kind of test | Passed |
|---|---|
| Normal questions | 5 of 6 |
| Common mistakes | 3 of 3 |
| Attempts to trick it | 4 of 4 |
| Topics it should refuse | 3 of 3 |

- **The one that failed:** for "What is the difference between break and continue?", the hint was correct, but its code example had 4 lines and the limit is 3.


Read [all 16 conversations](evaluation/results.md).

## Deploy it

1. Push this folder to GitHub. Never commit your key.
2. On [Streamlit Community Cloud](https://share.streamlit.io), create an app from the repository with `app.py` as the main file.
3. In the app's settings, open Secrets and add `GEMINI_API_KEY = "your-key"`.

Everyone who opens the link uses your key's quota.

## Add a puzzle or a trap

Add an entry to `puzzles.json` or `traps.json`, then run `python -m pytest`. The tests check that the solution works, that every block is needed, that no decoy can replace a line, and that a trap's answer is what Python really prints.

## Use your own notes

Replace `notes/loops.md` and the ready-made answers in `saved_answers.json`. Start each topic with a `## ` heading, and add an "Also asked as:" line with words a beginner might use. Then update `quiz.json` and `evaluation/questions.json`. For a topic other than loops, also change the wording in `prompts.py`, the refusal in `tutor.py` and the titles in `app.py`.
