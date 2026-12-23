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
class Chunk:
    text: str
    source: str  # which file it comes from, e.g. "courses.zip/Course3.pdf"


# ------------------------------------------------------------ a single PDF


def read_pdf(data: bytes) -> str:
    """Extracts the text from a PDF. Pages without text (images) go through OCR."""
    pages = []
    with pymupdf.open(stream=data, filetype="pdf") as doc:
        for page in doc:
            text = page.get_text().strip()
            if len(text) < config.MIN_TEXT_PER_PAGE:
                text = ocr_page(page)
            pages.append(text)
    return "\n\n".join(pages)


def ocr_page(page: pymupdf.Page) -> str:
    """Renders the page as an image and reads it with Tesseract."""
    pix = page.get_pixmap(dpi=config.OCR_DPI)
    image = Image.open(io.BytesIO(pix.tobytes("png")))
    return pytesseract.image_to_string(image, lang=config.OCR_LANG).strip()


def read_pdf_cached(data: bytes) -> str:
    """Like read_pdf, but saves the result to disk so the OCR is not redone."""
    fingerprint = hashlib.sha256(data).hexdigest()
    cache_file = config.CACHE_DIR / f"{fingerprint}.txt"

    if cache_file.exists():
        return cache_file.read_text(encoding="utf-8")

    text = read_pdf(data)
    config.CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_file.write_text(text, encoding="utf-8")
    return text


# ------------------------------------------------------------ several files


def read_files(
    files: list[tuple[str, bytes]],
) -> tuple[list[tuple[str, str]], list[str]]:
    """Takes (name, content) for each file.

    Returns the documents read and the list of warnings.
    """
    documents: list[tuple[str, str]] = []
    warnings: list[str] = []
    for name, data in files:
        _add_file(name, data, documents, warnings, in_archive=False)
    return documents, warnings


def _add_file(name, data, documents, warnings, in_archive):
    extension = Path(name).suffix.lower()

    if extension == ".pdf":
        try:
            text = read_pdf_cached(data)
        except Exception as e:
            warnings.append(f"{name}: could not be read ({e}).")
            return
        if len(text.strip()) < config.MIN_CHUNK_CHARS:
            warnings.append(f"{name}: almost no text, skipped.")
            return
        documents.append((name, text))

    elif extension == ".zip":
        if in_archive:
            warnings.append(f"{name}: archive inside an archive, skipped.")
            return
        _open_zip(name, data, documents, warnings)

    else:
        warnings.append(f"{name}: unsupported format, skipped.")


def _open_zip(name, data, documents, warnings):
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile:
        warnings.append(f"{name}: corrupt archive or not a .zip.")
        return

    with archive:
        for info in sorted(archive.infolist(), key=lambda i: i.filename):
            if info.is_dir() or info.filename.startswith("__MACOSX"):
                continue
            _add_file(
                f"{name}/{info.filename}",
                archive.read(info),
                documents,
                warnings,
                in_archive=True,
            )


# ------------------------------------------------------------ splitting into chunks


def split_into_chunks(text: str) -> list[str]:
    """Cuts the text into chunks of ~CHUNK_SIZE characters."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=config.CHUNK_SIZE,
        chunk_overlap=config.CHUNK_OVERLAP,
    )
    chunks = splitter.split_text(text)
    return [c for c in chunks if len(c) >= config.MIN_CHUNK_CHARS]


def split_documents(documents: list[tuple[str, str]]) -> list[Chunk]:
    """All the documents -> a single list of chunks, each with its source."""
    return [
        Chunk(text=chunk, source=name)
        for name, text in documents
        for chunk in split_into_chunks(text)
    ]