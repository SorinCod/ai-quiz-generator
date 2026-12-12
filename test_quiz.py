import sys
from collections import Counter
from pathlib import Path

from src.generator import genereaza_quiz
from src.ingestion import citeste_pdf, imparte_in_bucati

cale = Path(sys.argv[1])
bucati = imparte_in_bucati(citeste_pdf(cale.read_bytes()))
print(f"Am {len(bucati)} bucăți.\n")

quiz = genereaza_quiz(bucati, total=10)
print(f"\nQuiz cu {len(quiz)} întrebări:\n")

for nr, q in enumerate(quiz, start=1):
    print(f"{nr}. {q.enunt}")
    for i, varianta in enumerate(q.variante):
        marcaj = "✓" if i == q.index_corect else " "
        print(f"   [{marcaj}] {chr(65 + i)}. {varianta}")
    print()

pozitii = Counter(chr(65 + q.index_corect) for q in quiz)
print("Distribuția răspunsurilor corecte:", dict(sorted(pozitii.items())))