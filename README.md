# AI Quiz Generator

Turn course PDFs into multiple-choice quizzes. Upload lecture slides or a ZIP archive, and the app extracts the text (with OCR for scanned slides), generates questions with an LLM, and has a second LLM review them before they reach the quiz.

Built with Python, LangChain, Groq and Streamlit.

## Features

- **PDF and ZIP upload**, including several files at once
- **OCR for image-only pages** with Tesseract, cached on disk so a file is only processed once
- **Two-model pipeline**: one model writes the questions, another checks them against the source text
- **Interactive quiz** with scoring, explanations and the source file of each question
- **Saved quizzes** in a local SQLite database, to reopen, retake or delete
- **PDF export** with the correct answers included
- **Multilingual**: questions are written in the language of the course material (OCR is set up for Romanian and English)

## How it works

```mermaid
flowchart LR
    A[PDF / ZIP] --> B[Text extraction]
    B -->|page without text| C[Tesseract OCR]
    B --> D[Chunking]
    C --> D
    D --> E[Generator LLM]
    E --> F[Duplicate and wording filters]
    F --> G[Verifier LLM]
    G -->|accepted| H[(SQLite)]
    H --> I[Quiz UI / PDF export]
```

1. **Extraction.** PyMuPDF reads each page. Pages with almost no text are rendered as images and sent through OCR.
2. **Planning.** The text is split into chunks, and questions are spread evenly across the whole material rather than taken from the first pages.
3. **Generation.** The model returns structured output validated with Pydantic: exactly four options and one correct index. Existing questions are included in the prompt to avoid repeated topics.
4. **Filtering.** Exact duplicates and phrases such as "according to the text" are rejected without an LLM call.
5. **Verification.** A second model checks that there is a single correct answer, that the marked answer is right, that the text supports it, and that the question does not give it away. A question that cannot be verified is never added. Rejected questions are made up for in the next chunks.
6. **Shuffling.** Options are shuffled in code, so the position of the correct answer does not depend on the model.

## Tech stack

| Area | Tools |
| --- | --- |
| LLM orchestration | LangChain, Pydantic structured output |
| Models | Groq API: `openai/gpt-oss-120b` (generation), `openai/gpt-oss-20b` (verification) |
| Document processing | PyMuPDF, Tesseract OCR, Pillow |
| Interface | Streamlit |
| Storage | SQLite |

## Getting started

### Prerequisites

- Python 3.11 or newer
- A [Groq API key](https://console.groq.com/keys)
- [Tesseract OCR](https://tesseract-ocr.github.io/tessdoc/Installation.html) with the Romanian (`ron`) and English (`eng`) language data

### Installation

```bash
git clone https://github.com/SorinCod/ai-quiz-generator.git
cd ai-quiz-generator
python -m venv .venv
```

Activate the virtual environment:

```bash
.venv\Scripts\activate         # Windows
source .venv/bin/activate      # macOS / Linux
```

Install the dependencies:

```bash
pip install -r requirements.txt
```

Copy `.env.example` to `.env` and add your API key:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=openai/gpt-oss-120b
GROQ_VERIFIER_MODEL=openai/gpt-oss-20b
```

On Windows, Tesseract is expected in `C:\Program Files\Tesseract-OCR`. If it is installed elsewhere, set `TESSERACT_CMD` in `.env`. On macOS and Linux it is found through `PATH`.

### Run

```bash
streamlit run app.py
```

## Configuration

Chunk size, OCR language, OCR resolution and temperature are set in `src/config.py`. To use other course languages with OCR, install their Tesseract data and change `OCR_LANG`.

## Project structure

```text
├── app.py                 # Streamlit interface
├── list_models.py         # Lists the models available on Groq
├── src/
│   ├── config.py          # Settings and environment variables
│   ├── ingestion.py       # PDF/ZIP reading, OCR, caching, chunking
│   ├── llm.py             # Groq client
│   ├── prompts.py         # Generation and verification prompts
│   ├── schemas.py         # Pydantic models
│   ├── generator.py       # Generation and verification pipeline
│   ├── repository.py      # SQLite access
│   └── export.py          # PDF export
└── test_*.py              # Manual check scripts for each component
```

## Limitations

- Extracted course text is sent to the Groq API, so avoid uploading confidential documents.
- A quiz can have fewer questions than requested if the rate limit is reached, a request fails or too many questions are rejected.
- LLM review reduces mistakes but does not eliminate them.
