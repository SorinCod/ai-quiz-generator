import sys
from pathlib import Path

from src.generator import generate_questions
from src.ingestion import read_pdf, split_into_chunks

path = Path(sys.argv[1])
chunks = split_into_chunks(read_pdf(path.read_bytes()))
print(f"I have {len(chunks)} chunks. Generating questions from chunk 4...\n")

result = generate_questions(chunks[3], n=3)

for nr, q in enumerate(result.questions, start=1):
    print(f"{nr}. {q.question}")
    for i, option in enumerate(q.options):
        mark = "✓" if i == q.correct_index else " "
        print(f"   [{mark}] {chr(65 + i)}. {option}")
    print(f"   Explanation: {q.explanation}\n")