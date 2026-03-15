from transformers import pipeline

print("Loading toxicity model...")
tox = pipeline("text-classification", model="unitary/toxic-bert")

print("Loading sentiment model...")
sent = pipeline("text-classification", model="cardiffnlp/twitter-roberta-base-sentiment-latest", top_k=None)

print("Loading emotion model...")
emo = pipeline("text-classification", model="j-hartmann/emotion-english-distilroberta-base", top_k=None)

print("All models loaded.")
samples = [
    "Thanks for the contribution, this looks good overall.",
    "Please add tests and fix the failing checks.",
    "This implementation is wrong and breaks existing behavior.",
    "I do not think this approach is acceptable.",
]

print("\nTOXICITY:")
for s in samples:
    print(s)
    print(tox(s))
    print()

print("\nSENTIMENT:")
for s in samples:
    print(s)
    print(sent(s))
    print()

print("\nEMOTION:")
for s in samples:
    print(s)
    print(emo(s))
    print()