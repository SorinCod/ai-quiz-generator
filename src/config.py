import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

# Modele
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")
GROQ_MODEL_VERIFICARE = os.getenv("GROQ_MODEL_VERIFICARE", "openai/gpt-oss-20b")
TEMPERATURE = 0.3

# Împărțirea textului
CHUNK_SIZE = 3000
CHUNK_OVERLAP = 200
MIN_CHUNK_CHARS = 300

# OCR
TESSERACT_CMD = os.getenv("TESSERACT_CMD", r"C:\Program Files\Tesseract-OCR\tesseract.exe")
OCR_LANG = "ron+eng"
OCR_DPI = 200
MIN_TEXT_PER_PAGE = 50

# Cache
ROOT = Path(__file__).resolve().parent.parent
CACHE_DIR = ROOT / "data" / "cache"

DB_PATH = ROOT / "data" / "quiz.db"