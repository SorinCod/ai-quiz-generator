"""Exporting a quiz to PDF."""

import html
import io

import pymupdf

from src.schemas import QuizQuestion

LETTERS = "ABCD"


# ------------------------------------------------------------ PDF

PAGE = pymupdf.paper_rect("a4")
AREA = PAGE + (50, 50, -50, -50)  # 50-point margins
BLOCK_GAP = 14  # space between questions, in points

PDF_STYLE = """
body { margin: 0; }
h1 { font-size: 18pt; margin-top: 0; margin-bottom: 4pt; }
p.info { font-size: 9pt; color: #666666; margin: 0; }
p.question { font-weight: bold; margin-top: 0; margin-bottom: 4pt; }
p.option { margin: 0 0 0 14pt; }
p.answer { margin: 4pt 0 0 14pt; font-weight: bold; color: #1b7a3d; }
"""


def _header_html(title: str, question_count: int) -> str:
    return f'<h1>{html.escape(title)}</h1><p class="info">{question_count} questions</p>'


def _question_html(nr: int, q: QuizQuestion) -> str:
    parts = [f'<p class="question">{nr}. {html.escape(q.question)}</p>']
    for letter, option in zip(LETTERS, q.options):
        parts.append(f'<p class="option">{letter}. {html.escape(option)}</p>')
    correct = f"{LETTERS[q.correct_index]}. {html.escape(q.options[q.correct_index])}"
    parts.append(f'<p class="answer">Correct answer: {correct}</p>')
    return "\n".join(parts)


def export_pdf(title: str, questions: list[QuizQuestion]) -> bytes:
    """The quiz as a PDF: each question with its options and, below them, the correct answer.

    A question that does not fit in the space left on a page moves to the next one.
    """
    blocks = [_header_html(title, len(questions))]
    blocks += [_question_html(nr, q) for nr, q in enumerate(questions, start=1)]

    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    device = writer.begin_page(PAGE)
    top = AREA.y0

    for block in blocks:
        if top >= AREA.y1:
            writer.end_page()
            device = writer.begin_page(PAGE)
            top = AREA.y0

        story = pymupdf.Story(html=block, user_css=PDF_STYLE)
        more_text = True
        while more_text:
            more_text, filled = story.place(pymupdf.Rect(AREA.x0, top, AREA.x1, AREA.y1))
            if more_text and top > AREA.y0:
                # it does not fit in what is left of this page: retry on a new one
                story.reset()
            else:
                story.draw(device)
                top = pymupdf.Rect(filled).y1 + BLOCK_GAP
            if more_text:
                writer.end_page()
                device = writer.begin_page(PAGE)
                top = AREA.y0

    writer.end_page()
    writer.close()
    return buffer.getvalue()
