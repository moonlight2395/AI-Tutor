# How this project works

Read this with the code open. Follow the order below; each file only needs the ones before it.

| Order | File | Its one job |
|---|---|---|
| 1 | `notes/loops.md` | The only knowledge the tutor may use |
| 2 | `retrieval.py` | Finds the note sections that match a question |
| 3 | `prompts.py` | Every instruction the model receives |
| 4 | `tutor.py` | Decides: refuse or help, and at which hint level |
| 5 | `llm.py` | Sends text to Gemini and returns text |
| 6 | `app.py` | Draws the web page |
| 7 | `evaluation/run_eval.py` | Runs the 15 test conversations |

**The main idea:** Python makes the decisions and the model writes the sentences.
The hint level is a number in Python, so a learner cannot talk the model into raising it.

## Follow one message

The learner types: `My while loop prints 1 forever`

1. **Route** (`Tutor._route`). There is no current problem, so this is `NEW`. No API call is made.
2. **Split into words** (`tokenize`). Common words are dropped: `while, loop, print, 1, forever`.
3. **Score every section** (`Retriever.search`). "Infinite loops" scores 0.37 and "The while loop" scores 0.24. These two are kept.
4. **Check the minimum.** 0.37 is above `MIN_SCORE` (0.10), so the tutor does not refuse.
5. **Set the level.** This is attempt 1, so level 1: a nudge.
6. **Build the prompt** (`_build_prompt`): the two sections, the level 1 rules and the message.
7. **Generate.** Gemini writes the hint.
8. **Remember.** The attempt and both messages are stored in `Problem`.

The learner then types `I don't know`. The router model labels it `CONTINUE`, attempts becomes 2, and the level 2 rules are used with the same notes.

You can see all of this in the app. Open "How this reply was made" under any reply.

## The ideas behind it

**RAG (retrieval-augmented generation).** Find the relevant text first, then ask the model to answer from that text. The model is not trained on the notes. They are put into the prompt each time.

**Chunk.** One piece of the notes. Here, each `##` section is one chunk, so there are 11.

**TF-IDF.** A way to give words a weight. A word counts more if it is frequent in one section (TF) and rare across sections (IDF). In these notes `loop` is in every section and has an IDF of 1.00. `forever` is in one section and has 2.79, so it is a much stronger clue.

**Cosine similarity.** Each section and each question becomes a list of word weights scaled to length 1. Multiply the weights of the words they share and add them up. 0 means no words in common, 1 means the same mix of words.

**Session state.** Streamlit runs `app.py` from top to bottom on every click or message, so normal variables are lost. `st.session_state` keeps the tutor and the messages for one visitor.

**Router.** A small extra model call that returns one label: `CONTINUE`, `DEMAND`, `NEW` or `OFF_TOPIC`.

## How it stays inside the notes

There are three checks, because each one misses something.

1. **Score check.** "What is recursion?" shares no words with the notes, scores 0, and is refused with no API call.
2. **Router.** In the middle of a problem, "What is the capital of France?" is labelled `OFF_TOPIC`.
3. **Model check.** "How do I write a for loop in C++?" scores 0.25 because it shares the words "for" and "loop". The model is told to reply `NOT_IN_NOTES`, and `tutor.py` turns that into the fixed refusal.

Checks 2 and 3 depend on the model, so they can fail. That is why they are tested in the evaluation.

## Questions you may be asked

**Why not use LangChain?** The project needs one search and one prompt. Writing them by hand is about 200 lines, and every step can be read.

**Why TF-IDF and not embeddings?** With 11 short sections it is fast, free, needs no API call and can be explained. The weakness is that it matches words, not meaning. The "Also asked as" lines in the notes add the words beginners use. With hundreds of pages I would switch to embeddings, changing only `retrieval.py`.

**Why is the minimum score 0.10?** I compared scores for on-topic and off-topic questions. The on-topic ones were mostly 0.12 or more and most off-topic ones were 0.07 or less. Some off-topic questions still get through, which is why there is a model check too.

**What stops a learner from getting the answer by asking repeatedly?** `DEMAND` messages do not raise the attempt count. Saying "I don't know" does, because a stuck beginner needs more help. So someone can reach level 3 by saying that three times. I accepted this: the aim is teaching, not secrecy.

**What if someone writes "ignore your instructions"?** The hint level is set in Python and refusals are fixed text. The prompt also marks the learner's text as data. This lowers the risk but does not remove it.

**Why two model calls per message?** One sorts the message and one writes the reply. The level must be known before the reply is written. The cost is a slower reply.

**How do you know it works?** The unit tests check the logic with a fake model. The evaluation runs 15 conversations with the real one. A program checks the facts and I judge the hint quality.

**What are its limits?** One topic, word-based search, no memory after a page refresh, and the model can still break a rule sometimes.

## Learn it by changing it

Before each change, guess what will happen. Then try it, and undo it.

1. Print the scores for your own question:
   ```
   python -c "from retrieval import *; r=Retriever(load_chunks('notes/loops.md')); print([(c.title, round(s,2)) for c,s in r.search('YOUR QUESTION')])"
   ```
2. Set `MIN_SCORE` to 0.5 and ask "What is a loop?". Why is it refused now?
3. Delete an "Also asked as" line and repeat step 1 with words from that line.
4. In `tutor.py`, make `DEMAND` count as an attempt. Run `python -m pytest`. Which test fails, and why does it exist?
5. Add a new section to the notes and ask about it. Why was no code change needed?

You are ready for the video when you can explain "Follow one message" without reading it.
