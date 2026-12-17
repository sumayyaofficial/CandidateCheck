"""Train a tiny multinomial Naive Bayes classifier locally."""
import math
import re
from collections import Counter

TRAIN = {
    "repeat": ["repeat that", "say it again", "please repeat the question",
               "ask again", "could you repeat", "what did you say", "one more time"],
    "help": ["help me", "show an example", "what format", "how to enter",
             "give me an example", "what is required", "explain the format"],
    "defer": ["skip this", "prefer not to share", "i refuse", "later please",
              "i don't know", "i forgot", "i cannot remember", "ask hr", "unsure"],
    "answer": ["my name is", "my phone number is", "email address", "i live in",
               "my contact", "use this number", "here is my address", "my email"]
}

def tokens(text):
    return re.findall(r"[a-z']+", text.lower())

def train(data):
    counts = {}
    for label, examples in data.items():
        counts[label] = Counter(w for line in examples for w in tokens(line))
    return counts

COUNTS = train(TRAIN)
VOCAB = set().union(*COUNTS.values())

def predict(text):
    words = [w for w in tokens(text) if w in VOCAB]
    if not words:
        return "unknown", 0
    scores = {}
    for label, counts in COUNTS.items():
        # Equal class priors. Add one so an unseen word never has probability zero.
        denominator = sum(counts.values()) + len(VOCAB)
        scores[label] = sum(math.log((counts[w]+1)/denominator) for w in words)
    best = max(scores, key=scores.get)
    probability = 1 / sum(math.exp(s-scores[best]) for s in scores.values())
    return (best if probability >= .45 else "unknown"), probability
