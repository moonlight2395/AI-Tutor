# Python Loops Tutor

A web app that teaches Python loops to beginners. It answers only from the notes in `notes/loops.md` and gives hints before answers.

See [HOW_IT_WORKS.md](HOW_IT_WORKS.md) for the design.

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

The default model is in `llm.py`. To use another, set `GEMINI_MODEL`.

## Test it

```
python -m pytest                  # logic tests, no key needed
python evaluation/run_eval.py     # 15 conversations with the real model
```

The evaluation writes `evaluation/results.json` and `evaluation/results.md`. If it stops at a quota limit, run it again and it continues. After changing the notes, prompts or code, use `--fresh`.

## Deploy it

1. Push this folder to GitHub. Never commit your key.
2. On [Streamlit Community Cloud](https://share.streamlit.io), create an app from the repository with `app.py` as the main file.
3. In the app's settings, open Secrets and add `GEMINI_API_KEY = "your-key"`.

Everyone who opens the link uses your key's quota.

## Use your own notes

Replace `notes/loops.md`. Start each topic with a `## ` heading, and add an "Also asked as:" line with words a beginner might use. Then update `quiz.json` and `evaluation/questions.json`. For a topic other than loops, also change the wording in `prompts.py`, the refusal in `tutor.py` and the titles in `app.py`.
