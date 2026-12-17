"""Small hand-written practice set, separate from the training sentences."""
from model import predict

TEST = {
    "help": ["show me the format","can you give an example","how do i enter this","what details are required"],
    "repeat": ["say the question again","could you say that again","one more time please","repeat it"],
    "defer": ["i prefer to skip","can we do this later","can't remember","let me check tomorrow"],
    "answer": ["my contact number","this is my email","my name","i live here"]
}

if __name__=="__main__":
    correct = total = 0
    for target, examples in TEST.items():
        for text in examples:
            guess,score = predict(text)
            print(f"{text:32} expected={target:8} predicted={guess:8} top={score:.2f}")
            correct += guess==target
            total += 1
    print(f"{correct}/{total} correct on this small illustrative set (unknown counts as a miss)")
