import sys
import time
from collections import Counter
from pathlib import Path

from src.generator import genereaza_quiz
from src.ingestion import citeste_fisiere, imparte_documente

fisiere = [(Path(cale).name, Path(cale).read_bytes()) for cale in sys.argv[1:]]

start = time.time()
documente, avertismente = citeste_fisiere(fisiere)
bucati = imparte_documente(documente)
print(f"{len(documente)} documente citite în {time.time() - start:.1f} secunde")

for avertisment in avertismente:
    print(f"⚠ {avertisment}")

for sursa, numar in Counter(b.sursa for b in bucati).items():
    print(f"   {sursa}: {numar} bucăți")
print()

quiz = genereaza_quiz(bucati, total=10)

print(f"\nQuiz cu {len(quiz)} întrebări:")
for nr, q in enumerate(quiz, start=1):
    print(f"\n{nr}. {q.enunt}")
    print(f"   (sursa: {q.sursa})")
    for i, varianta in enumerate(q.variante):
        marcaj = "✓" if i == q.index_corect else " "
        print(f"   [{marcaj}] {chr(65 + i)}. {varianta}")