from pathlib import Path

import streamlit as st

from src import config
from src.generator import genereaza_quiz
from src.ingestion import citeste_fisiere, imparte_documente
from src.repository import QuizRepository

st.set_page_config(page_title="Generator de quiz-uri", page_icon="📝")


@st.cache_resource
def get_repo() -> QuizRepository:
    return QuizRepository(config.DB_PATH)


repo = get_repo()


def deschide_quiz(quiz_id: int, intrebari) -> None:
    """Pune un quiz în session_state, pregătit pentru o încercare nouă."""
    st.session_state["quiz"] = intrebari
    st.session_state["quiz_id"] = quiz_id
    st.session_state["incercare"] = 0
    st.session_state["trimis"] = False


def titlu_automat(nume_fisiere: list[str]) -> str:
    nume = [Path(n).stem for n in nume_fisiere]
    titlu = ", ".join(nume)
    return titlu if len(titlu) <= 60 else titlu[:57] + "..."


# ------------------------------------------------------------ bara laterală

with st.sidebar:
    st.header("Quiz-urile mele")
    salvate = repo.citeste_toate()
    if not salvate:
        st.caption("Niciun quiz salvat încă.")

    for q in salvate:
        col_deschide, col_sterge = st.columns([5, 1])
        eticheta = f"{q['titlu']}  \n{q['nr_intrebari']} întrebări · {q['creat_la']}"
        if col_deschide.button(eticheta, key=f"deschide_{q['id']}", use_container_width=True):
            deschide_quiz(q["id"], repo.citeste(q["id"]))
            st.rerun()
        if col_sterge.button("🗑️", key=f"sterge_{q['id']}", help="Șterge quiz-ul"):
            repo.sterge(q["id"])
            if st.session_state.get("quiz_id") == q["id"]:
                st.session_state.pop("quiz", None)
                st.session_state.pop("quiz_id", None)
            st.rerun()


# ------------------------------------------------------------ încărcare și generare

st.title("📝 Generator de quiz-uri din cursuri")

fisiere = st.file_uploader(
    "Încarcă cursurile (PDF sau arhivă ZIP)",
    type=["pdf", "zip"],
    accept_multiple_files=True,
)
titlu = st.text_input("Titlul quiz-ului (opțional)", placeholder="Se generează din numele fișierelor")

col_numar, col_buton = st.columns([3, 1], vertical_alignment="bottom")
numar_intrebari = col_numar.slider("Număr de întrebări", min_value=5, max_value=30, value=10, step=1)
genereaza = col_buton.button("Generează quiz", type="primary", disabled=not fisiere, use_container_width=True)

if genereaza:
    with st.status("Generez quiz-ul...", expanded=True) as status:
        st.write("Citesc fișierele (prima dată poate dura, din cauza OCR-ului)...")
        documente, avertismente = citeste_fisiere([(f.name, f.getvalue()) for f in fisiere])
        for avertisment in avertismente:
            st.warning(avertisment)

        bucati = imparte_documente(documente)
        if not bucati:
            status.update(label="Nu am găsit text în fișierele încărcate.", state="error")
            st.stop()

        st.write(f"Am citit {len(documente)} documente ({len(bucati)} bucăți de text).")
        bara = st.progress(0.0)
        quiz = genereaza_quiz(
            bucati,
            numar_intrebari,
            progres=lambda fractie, mesaj: bara.progress(fractie, text=mesaj),
        )

        if not quiz:
            status.update(label="Nu s-a putut genera nicio întrebare.", state="error")
            st.stop()

        titlu_final = titlu.strip() or titlu_automat([f.name for f in fisiere])
        quiz_id = repo.adauga(titlu_final, quiz)
        status.update(label=f"Quiz salvat: {titlu_final} ({len(quiz)} întrebări)", state="complete", expanded=False)

    deschide_quiz(quiz_id, quiz)
    st.rerun()


# ------------------------------------------------------------ quiz-ul

quiz = st.session_state.get("quiz")

if quiz:
    st.divider()
    quiz_id = st.session_state["quiz_id"]
    incercare = st.session_state["incercare"]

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
            st.caption(f"{q.explicatie}  \n📄 Sursa: {q.sursa}")

        if st.button(" Reia quiz-ul"):
            st.session_state["incercare"] += 1
            st.session_state["trimis"] = False
            st.rerun()