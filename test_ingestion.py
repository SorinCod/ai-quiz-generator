import sys
import time
from pathlib import Path

from src.ingestion import read_pdf, split_into_chunks

path = Path(sys.argv[1])

start = time.time()
text = read_pdf(path.read_bytes())
print(f"Characters extracted: {len(text)} in {time.time() - start:.1f} seconds")

chunks = split_into_chunks(text)
print(f"Number of chunks: {len(chunks)}")

for i, chunk in enumerate(chunks[:2], start=1):
    print(f"\n--- Chunk {i} ({len(chunk)} characters) ---")
    print(chunk[:400], "...")