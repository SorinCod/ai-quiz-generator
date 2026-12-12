from pathlib import Path

import streamlit as st

from src import config
from src.export import exporta_pdf
from src.generator import genereaza_quiz
from src.ingestion import citeste_fisiere, imparte_documente
from src.repository import QuizRepository

st.set_page_config(page_title="Generator de quiz-uri", page_icon=":material/quiz:")

LATIME_SIDEBAR = 320

st.markdown(
    f"""
    <style>
    /* bara laterală are lățime fixă cât timp e deschisă */
    section[data-testid="stSidebar"][data-collapsed="false"] {{
        width: {LATIME_SIDEBAR}px !important;
        min-width: {LATIME_SIDEBAR}px !important;
        max-width: {LATIME_SIDEBAR}px !important;
    }}
    /* ascundem „mânerul” cu care se trage de marginea barei laterale */
    div:has(> [data-testid="stSidebarResizeHandle"]) {{
        display: none !important;
    }}
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource
def get_repo() -> QuizRepository:
    return QuizRepository(config.DB_PATH)


repo = get_repo()
st.session_state.setdefault("generare_in_curs", False)
in_curs = st.session_state["generare_in_curs"]


def deschide_quiz(quiz_id: int, intrebari, titlu: str) -> None:
    """Pune un quiz în session_state, pregătit pentru o încercare nouă."""
    st.session_state["quiz"] = intrebari
    st.session_state["quiz_titlu"] = titlu
    st.session_state["quiz_id"] = quiz_id
    st.session_state["incercare"] = 0
    st.session_state["trimis"] = False


def anunta(tip: str, text: str) -> None:
    """Păstrează un mesaj ca să fie afișat și după st.rerun()."""
    st.session_state.setdefault("mesaje", []).append((tip, text))


def nume_fisier(titlu: str) -> str:
    """Transformă titlul quiz-ului într-un nume de fișier sigur."""
    curat = "".join(c if c.isalnum() or c in " -_" else "_" for c in titlu).strip()
    return curat or "quiz"


def titlu_automat(nume_fisiere: list[str]) -> str:
    nume = [Path(n).stem for n in nume_fisiere]
    titlu = ", ".join(nume)
    return titlu if len(titlu) <= 60 else titlu[:57] + "..."


def ruleaza_generarea(fisiere, titlu: str, numar_intrebari: int) -> None:
    """Citește fișierele, generează quiz-ul, îl salvează și îl deschide."""
    try:
        with st.status("Generez quiz-ul...", expanded=True) as status:
            st.write("Citesc fișierele...")
            documente, avertismente = citeste_fisiere([(f.name, f.getvalue()) for f in fisiere])
            for avertisment in avertismente:
                st.warning(avertisment)
                anunta("warning", avertisment)

            bucati = imparte_documente(documente)
            if not bucati:
                anunta("error", "Nu am găsit text în fișierele încărcate.")
                return

            st.write(f"Am citit {len(documente)} documente ({len(bucati)} bucăți de text).")
            bara = st.progress(0.0)
            quiz = genereaza_quiz(
                bucati,
                numar_intrebari,
                progres=lambda fractie, mesaj: bara.progress(fractie, text=mesaj),
            )
            if not quiz:
                anunta("error", "Nu s-a putut genera nicio întrebare.")
                return

            titlu_final = titlu.strip() or titlu_automat([f.name for f in fisiere])
            quiz_id = repo.adauga(titlu_final, quiz)
            status.update(label="Gata", state="complete")

        deschide_quiz(quiz_id, quiz, titlu_final)
        anunta("success", f"Quiz salvat: {titlu_final} ({len(quiz)} întrebări)")
    except Exception as e:
        anunta("error", f"Generarea a eșuat: {e}")
    finally:
        st.session_state["generare_in_curs"] = False


# ------------------------------------------------------------ bara laterală

with st.sidebar:
    st.header("Quiz-urile mele")
    salvate = repo.citeste_toate()
    if not salvate:
        st.caption("Niciun quiz salvat încă.")

    for q in salvate:
        col_deschide, col_sterge = st.columns([5, 1])
        eticheta = f"{q['titlu']}  \n{q['nr_intrebari']} întrebări · {q['creat_la']}"
        if col_deschide.button(
            eticheta, key=f"deschide_{q['id']}", use_container_width=True, disabled=in_curs
        ):
            deschide_quiz(q["id"], repo.citeste(q["id"]), q["titlu"])
            st.rerun()
        if col_sterge.button(
            "",
            icon=":material/close:",
            key=f"sterge_{q['id']}",
            help="Șterge quiz-ul",
            disabled=in_curs,
        ):
            repo.sterge(q["id"])
            if st.session_state.get("quiz_id") == q["id"]:
                st.session_state.pop("quiz", None)
                st.session_state.pop("quiz_id", None)
            st.rerun()


# ------------------------------------------------------------ încărcare și generare

st.title("Generator de quiz-uri din cursuri")

for tip, text in st.session_state.pop("mesaje", []):
    getattr(st, tip)(text)

fisiere = st.file_uploader(
    "Încarcă cursurile (PDF sau arhivă ZIP)",
    type=["pdf", "zip"],
    accept_multiple_files=True,
    key="fisiere",
    disabled=in_curs,
)
titlu = st.text_input(
    "Titlul quiz-ului (opțional)",
    placeholder="Se generează din numele fișierelor",
    key="titlu",
    disabled=in_curs,
)

col_numar, col_buton = st.columns([3, 1], vertical_alignment="bottom")
numar_intrebari = col_numar.slider(
    "Număr de întrebări",
    min_value=5,
    max_value=30,
    value=10,
    step=1,
    key="numar_intrebari",
    disabled=in_curs,
)

if not in_curs:
    if col_buton.button(
        "Generează quiz", type="primary", disabled=not fisiere, use_container_width=True
    ):
        st.session_state["generare_in_curs"] = True
        st.rerun()
else:
    if col_buton.button("Anulează", icon=":material/close:", use_container_width=True):
        st.session_state["generare_in_curs"] = False
        anunta("info", "Generarea a fost anulată.")
        st.rerun()

    ruleaza_generarea(fisiere, titlu, numar_intrebari)
    st.rerun()


# ------------------------------------------------------------ quiz-ul

quiz = st.session_state.get("quiz")

if quiz:
    st.divider()
    quiz_id = st.session_state["quiz_id"]
    incercare = st.session_state["incercare"]
    titlu_quiz = st.session_state["quiz_titlu"]

    col_titlu, col_pdf = st.columns([3, 1], vertical_alignment="center")
    col_titlu.subheader(titlu_quiz)
    col_pdf.download_button(
        "Descarcă PDF",
        data=exporta_pdf(titlu_quiz, quiz),
        file_name=f"{nume_fisier(titlu_quiz)}.pdf",
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
        use_container_width=True,
    )

    with st.form(f"formular_{quiz_id}_{incercare}"):
        alegeri = []
        for nr, q in enumerate(quiz, start=1):
            optiuni = [f"{chr(65 + i)}. {v}" for i, v in enumerate(q.variante)]
            alegere = st.radio(
                f"**{nr}. {q.enunt}**",
                optiuni,
                index=None,
                key=f"q{quiz_id}_{incercare}_{nr}",
            )
            alegeri.append(None if alegere is None else optiuni.index(alegere))

        trimis = st.form_submit_button("Verifică răspunsurile")

    if trimis:
        st.session_state["trimis"] = True
        st.session_state["alegeri"] = alegeri

    if st.session_state.get("trimis"):
        alegeri = st.session_state["alegeri"]
        corecte = sum(1 for q, a in zip(quiz, alegeri) if a == q.index_corect)
        st.metric("Scor", f"{corecte} / {len(quiz)}", f"{corecte / len(quiz):.0%}")

        for nr, (q, a) in enumerate(zip(quiz, alegeri), start=1):
            raspuns_corect = f"{chr(65 + q.index_corect)}. {q.variante[q.index_corect]}"
            if a == q.index_corect:
                st.success(f"**{nr}. Corect!** {raspuns_corect}")
            elif a is None:
                st.warning(f"**{nr}. Fără răspuns.** Corect era: {raspuns_corect}")
            else:
                st.error(f"**{nr}. Greșit.** Corect era: {raspuns_corect}")
            st.caption(f"{q.explicatie}  \nSursa: {q.sursa}")

        if st.button("Reia quiz-ul", icon=":material/replay:"):
            st.session_state["incercare"] += 1
            st.session_state["trimis"] = False
            st.rerun()