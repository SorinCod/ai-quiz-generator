import hashlib
import io
import zipfile
from dataclasses import dataclass
from pathlib import Path

import pymupdf
import pytesseract
from langchain_text_splitters import RecursiveCharacterTextSplitter
from PIL import Image

from src import config

if Path(config.TESSERACT_CMD).exists():
    pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD


@dataclass
class Bucata:
    text: str
    sursa: str  # din ce fișier vine, ex: "cursuri.zip/Curs3.pdf"


# ------------------------------------------------------------ un singur PDF


def citeste_pdf(date: bytes) -> str:
    """Extrage textul din PDF. Paginile fără text (imagini) trec prin OCR."""
    pagini = []
    with pymupdf.open(stream=date, filetype="pdf") as doc:
        for pagina in doc:
            text = pagina.get_text().strip()
            if len(text) < config.MIN_TEXT_PER_PAGE:
                text = ocr_pagina(pagina)
            pagini.append(text)
    return "\n\n".join(pagini)


def ocr_pagina(pagina: pymupdf.Page) -> str:
    """Transformă pagina în imagine și o citește cu Tesseract."""
    pix = pagina.get_pixmap(dpi=config.OCR_DPI)
    imagine = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(imagine, lang=config.OCR_LANG).strip()


def citeste_pdf_cu_cache(date: bytes) -> str:
    """Ca citeste_pdf, dar salvează rezultatul pe disc ca să nu refacem OCR-ul."""
    amprenta = hashlib.sha256(date).hexdigest()
    fisier_cache = config.CACHE_DIR / f"{amprenta}.txt"

    if fisier_cache.exists():
        return fisier_cache.read_text(encoding="utf-8")

    text = citeste_pdf(date)
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    fisier_cache.write_text(text, encoding="utf-8")
    return text


# ------------------------------------------------------------ mai multe fișiere


def citeste_fisiere(
    fisiere: list[tuple[str, bytes]],
) -> tuple[list[tuple[str, str]], list[str]]:
    """Primește (nume, conținut) pentru fiecare fișier.

    Returnează documentele citite și lista de avertismente.
    """
    documente: list[tuple[str, str]] = []
    avertismente: list[str] = []
    for nume, date in fisiere:
        _adauga_fisier(nume, date, documente, avertismente, in_arhiva=False)
    return documente, avertismente


def _adauga_fisier(nume, date, documente, avertismente, in_arhiva):
    extensie = Path(nume).suffix.lower()

    if extensie == ".pdf":
        try:
            text = citeste_pdf_cu_cache(date)
        except Exception as e:
            avertismente.append(f"{nume}: nu a putut fi citit ({e}).")
            return
        if len(text.strip()) < config.MIN_CHUNK_CHARS:
            avertismente.append(f"{nume}: aproape fără text, ignorat.")
            return
        documente.append((nume, text))

    elif extensie == ".zip":
        if in_arhiva:
            avertismente.append(f"{nume}: arhivă în arhivă, ignorată.")
            return
        _deschide_zip(nume, date, documente, avertismente)

    else:
        avertismente.append(f"{nume}: format nesuportat, ignorat.")


def _deschide_zip(nume, date, documente, avertismente):
    try:
        arhiva = zipfile.ZipFile(io.BytesIO(date))
    except zipfile.BadZipFile:
        avertismente.append(f"{nume}: arhivă coruptă sau nu e .zip.")
        return

    with arhiva:
        for info in sorted(arhiva.infolist(), key=lambda i: i.filename):
            if info.is_dir() or info.filename.startswith("__MACOSX"):
                continue
            _adauga_fisier(
                f"{nume}/{info.filename}",
                arhiva.read(info),
                documente,
                avertismente,
                in_arhiva=True,
            )


# ------------------------------------------------------------ împărțire în bucăți


def imparte_in_bucati(text: str) -> list[str]:
    """Taie textul în bucăți de ~CHUNK_SIZE caractere."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    bucati = splitter.split_text(text)
    return [b for b in bucati if len(b) >= config.MIN_CHUNK_CHARS]


def imparte_documente(documente: list[tuple[str, str]]) -> list[Bucata]:
    """Toate documentele -> o singură listă de bucăți, fiecare cu sursa ei."""
    return [
        Bucata(text=bucata, sursa=nume)
        for nume, text in documente
        for bucata in imparte_in_bucati(text)
    ]