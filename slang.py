"""Turns casual chat into plain words, so that "bro wdym" is understood as "what do you mean".

Only the tutor's own decisions use the result: the patterns, the search and the saved answers.
The model always gets the message exactly as the learner typed it.
"""

import re

# Words that add a mood but no meaning.
FILLER = """bro bruh bruv dude fam sis bestie yo ayo ngl tbh fr frfr lol lmao lmfao rofl omg istg pls plz
lowkey highkey deadass "no cap" "on god" "for real" "my guy" """
MEANINGS = {
    "wdym": "what do you mean", "wym": "what do you mean", "idk": "i don't know", "idek": "i don't know",
    "idgi": "i don't get it", "hmu": "hit me up", "gimme": "give me", "lemme": "let me", "u": "you", "ur": "your",
    "wut": "what", "wat": "what", "whats": "what is", "what's": "what is", "wanna": "want to", "gonna": "going to",
    "cuz": "because", "coz": "because", "tho": "though", "rn": "now", "diff": "difference",
    "ty": "thanks", "tysm": "thanks", "thx": "thanks", "cooked": "stuck",
}
FILLER_WORDS = [quoted or word for quoted, word in re.findall(r'"([^"]+)"|(\S+)', FILLER)]


def whole_words(words):
    return re.compile(r"(?<![\w'])(" + "|".join(map(re.escape, sorted(words, key=len, reverse=True))) + r")(?![\w'])", re.I)


FILLER_PATTERN, MEANING_PATTERN = whole_words(FILLER_WORDS), whole_words(MEANINGS)


def plain_words(message):
    """'bro wdym??' -> 'what do you mean??'. A message that is only filler becomes ''."""
    text = message.replace("’", "'")
    text = re.sub(r"\bbro+\b", "bro", text, flags=re.I)  # "brooo"
    text = MEANING_PATTERN.sub(lambda m: MEANINGS[m.group().lower()], text)
    text = FILLER_PATTERN.sub("", text)
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\s+(?=[,.!?])", "", text)
    text = re.sub(r"^[\s,.!?]+|[\s,]+$", "", text)
    return text if re.search(r"\w", text) else ""
