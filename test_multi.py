import sys
import time
from collections import Counter
from pathlib import Path

from src.generator import generate_quiz
from src.ingestion import read_files, split_documents

files = [(Path(path).name, Path(path).read_bytes()) for path in sys.argv[1:]]

start = time.time()
documents, warnings = read_files(files)
chunks = split_documents(documents)
print(f"{len(documents)} documents read in {time.time() - start:.1f} seconds")

for warning in warnings:
    print(f"⚠ {warning}")

for source, count in Counter(c.source for c in chunks).items():
    print(f"   {source}: {count} chunks")
print()

quiz = generate_quiz(chunks, total=10)

print(f"\nQuiz with {len(quiz)} questions:")
for nr, q in enumerate(quiz, start=1):
    print(f"\n{nr}. {q.question}")
    print(f"   (source: {q.source})")
    for i, option in enumerate(q.options):
        mark = "✓" if i == q.correct_index else " "
        print(f"   [{mark}] {chr(65 + i)}. {option}")