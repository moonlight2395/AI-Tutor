# Where AI was used

**In the product**
- Gemini writes the hints and labels follow-up messages.
- The first answers to 12 common questions were written in advance with Claude.
- Retrieval, hint levels, attempt counts and refusal text are plain Python.

**In building it**
- Claude wrote the first version of the code, the notes, and the documents, from my project brief.

**What I did myself**

I decided how the tutor should behave and look, and directed the work.

*My idea: learning should never feel monotonous.* I wanted the site to be fun and good to look at, so that a beginner wants to keep exploring. That idea shaped the main parts:

- The bat is a friendly companion, not just a chat box. It is on every page, and no question about loops is too basic to ask. It understands common slang too.
- The Playground lets students get close to code and see what it can do. They change a condition and watch the picture change.
- The code animation shows Python going through a program line by line, so a loop is something you can watch and not only read about.
- The cave, the torch and the pixel style make it feel more like a game than a lesson.

It teaches loops today, but I see it as a format that could make other topics interesting too. The tutor can be given new notes, and the puzzles and toys would be made to fit the new topic.

I used the tutor the way a learner would and had what felt wrong fixed:

- It refused fair questions, such as "what can I use instead of a loop?", and many more, so I had related topics added to the notes.
- It didn't understand how people my age type. "Bro what is a loop" was refused, so I asked for slang support.
- Replies being slow was a mjor issue. I asked for options and chose two: preparing answers to common questions in advance, and starting the reply while the message is still being sorted.
- I preferred an animated home page, so I directed this design alongside the bat, and had it disappear once the chat starts.

I also deployed the app, and worked closely with the ai agents to get a good grasp of how it works.
