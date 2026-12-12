"""Exportul unui quiz în PDF."""

import html
import io

import pymupdf

from src.schemas import IntrebareQuiz

LITERE = "ABCD"


# ------------------------------------------------------------ PDF

STIL_PDF = """
h1 { font-size: 18pt; margin-bottom: 4pt; }
p.info { font-size: 9pt; color: #666666; }
p.enunt { font-weight: bold; margin-top: 14pt; margin-bottom: 4pt; }
p.varianta { margin: 0 0 0 14pt; }
p.raspuns { margin: 4pt 0 0 14pt; font-weight: bold; color: #1b7a3d; }
"""


def _html_quiz(titlu: str, intrebari: list[IntrebareQuiz]) -> str:
    parti = [f"<h1>{html.escape(titlu)}</h1>", f'<p class="info">{len(intrebari)} întrebări</p>']
    for nr, q in enumerate(intrebari, start=1):
        parti.append(f'<p class="enunt">{nr}. {html.escape(q.enunt)}</p>')
        for litera, varianta in zip(LITERE, q.variante):
            parti.append(f'<p class="varianta">{litera}. {html.escape(varianta)}</p>')
        corect = f"{LITERE[q.index_corect]}. {html.escape(q.variante[q.index_corect])}"
        parti.append(f'<p class="raspuns">Răspuns corect: {corect}</p>')
    return "\n".join(parti)


def exporta_pdf(titlu: str, intrebari: list[IntrebareQuiz]) -> bytes:
    """Quiz-ul ca PDF: fiecare întrebare cu variantele și, dedesubt, răspunsul corect."""
    story = pymupdf.Story(html=_html_quiz(titlu, intrebari), user_css=STIL_PDF)
    pagina = pymupdf.paper_rect("a4")
    zona = pagina + (50, 50, -50, -50)  # margini de 50 de puncte

    buffer = io.BytesIO()
    writer = pymupdf.DocumentWriter(buffer)
    mai_e_text = True
    while mai_e_text:
        dispozitiv = writer.begin_page(pagina)
        mai_e_text, _ = story.place(zona)
        story.draw(dispozitiv)
        writer.end_page()
    writer.close()
    return buffer.getvalue()