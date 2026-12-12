import sys
import time
from pathlib import Path

from src.ingestion import citeste_pdf, imparte_in_bucati

cale = Path(sys.argv[1])

start = time.time()
text = citeste_pdf(cale.read_bytes())
print(f"Caractere extrase: {len(text)} în {time.time() - start:.1f} secunde")

bucati = imparte_in_bucati(text)
print(f"Număr de bucăți: {len(bucati)}")

for i, bucata in enumerate(bucati[:2], start=1):
    print(f"\n--- Bucata {i} ({len(bucata)} caractere) ---")
    print(bucata[:400], "...")