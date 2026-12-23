"""Exporting a quiz to PDF."""

import html
import io

import pymupdf

from src.schemas import QuizQuestion

LETTERS = "ABCD"


# ------------------------------------------------------------ PDF

PDF_STYLE = """
h1 { font-size: 18pt; margin-bottom: 4pt; }
p.info { font-size: 9pt; color: #666666; }
p.question { font-weight: bold; margin-top: 14pt; margin-bottom: 4pt; }
p.option { margin: 0 0 0 14pt; }
p.answer { margin: 4pt 0 0 14pt; font-weight: bold; color: #1b7a3d; }
"""


def _quiz_html(title: str, questions: list[QuizQuestion]) -> str:
    parts = [f"<h1>{html.escape(title)}</h1>", f'<p class="info">{len(questions)} questions</p>']
    for nr, q in enumerate(questions, start=1):
        parts.append(f'<p class="question">{nr}. {html.escape(q.question)}</p>')
        for letter, option in zip(LETTERS, q.options):
            parts.append(f'<p class="option">{letter}. {html.escape(option)}</p>')
        correct = f"{LETTERS[q.correct_index]}. {html.escape(q.options[q.correct_index])}"
        parts.append(f'<p class="answer">Correct answer: {correct}</p>')
    return "\n".join(parts)


def export_pdf(title: str, questions: list[QuizQuestion]) -> bytes:
    """The quiz as a PDF: each question with its options and, below them, the correct answer."""
    story = pymupdf.Story(html=_quiz_html(title, questions), user_css=PDF_STYLE)
    page = pymupdf.paper_rect("a4")
    area = page + (50, 50, -50, -50)  # 50-point margins

    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    more_text = True
    while more_text:
        device = writer.begin_page(page)
        more_text, _ = story.place(area)
        story.draw(device)
        writer.end_page()
    writer.close()
    return buffer.getvalue()