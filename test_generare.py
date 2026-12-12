import sys
from pathlib import Path

from src.generator import genereaza_intrebari
from src.ingestion import citeste_pdf, imparte_in_bucati

cale = Path(sys.argv[1])
bucati = imparte_in_bucati(citeste_pdf(cale.read_bytes()))
print(f"Am {len(bucati)} bucăți. Generez întrebări din bucata 4...\n")

rezultat = genereaza_intrebari(bucati[3], n=3)

for nr, q in enumerate(rezultat.intrebari, start=1):
    print(f"{nr}. {q.enunt}")
    for i, varianta in enumerate(q.variante):
        marcaj = "✓" if i == q.index_corect else " "
        print(f"   [{marcaj}] {chr(65 + i)}. {varianta}")
    print(f"   Explicație: {q.explicatie}\n")