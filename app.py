from pathlib import Path

import streamlit as st

from src import config
from src.export import export_pdf
from src.generator import generate_quiz
from src.ingestion import read_files, split_documents
from src.repository import QuizRepository

st.set_page_config(page_title="Quiz generator", page_icon=":material/quiz:")

SIDEBAR_WIDTH = 320

st.markdown(
    f"""
    <style>
    /* the sidebar has a fixed width while it is open */
    section[data-testid="stSidebar"][data-collapsed="false"] {{
        width: {SIDEBAR_WIDTH}px !important;
        min-width: {SIDEBAR_WIDTH}px !important;
        max-width: {SIDEBAR_WIDTH}px !important;
    }}
    /* hide the handle used to drag the edge of the sidebar */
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
st.session_state.setdefault("generating", False)
generating = st.session_state["generating"]


def open_quiz(quiz_id: int, questions, title: str) -> None:
    """Puts a quiz in session_state, ready for a new attempt."""
    st.session_state["quiz"] = questions
    st.session_state["quiz_title"] = title
    st.session_state["quiz_id"] = quiz_id
    st.session_state["attempt"] = 0
    st.session_state["submitted"] = False


def notify(kind: str, text: str) -> None:
    """Keeps a message so it is still shown after st.rerun()."""
    st.session_state.setdefault("messages", []).append((kind, text))


def safe_filename(title: str) -> str:
    """Turns the quiz title into a safe file name."""
    clean = "".join(c if c.isalnum() or c in " -_" else "_" for c in title).strip()
    return clean or "quiz"


def default_title(file_names: list[str]) -> str:
    names = [Path(n).stem for n in file_names]
    title = ", ".join(names)
    return title if len(title) <= 60 else title[:57] + "..."


def run_generation(files, title: str, num_questions: int) -> None:
    """Reads the files, generates the quiz, saves it and opens it."""
    try:
        with st.status("Generating the quiz...", expanded=True) as status:
            st.write("Reading the files...")
            documents, warnings = read_files([(f.name, f.getvalue()) for f in files])
            for warning in warnings:
                st.warning(warning)
                notify("warning", warning)

            chunks = split_documents(documents)
            if not chunks:
                notify("error", "No text was found in the uploaded files.")
                return

            st.write(f"Read {len(documents)} documents ({len(chunks)} chunks of text).")
            bar = st.progress(0.0)
            quiz = generate_quiz(
                chunks,
                num_questions,
                progress=lambda fraction, message: bar.progress(fraction, text=message),
            )
            if not quiz:
                notify("error", "No questions could be generated.")
                return

            final_title = title.strip() or default_title([f.name for f in files])
            quiz_id = repo.add(final_title, quiz)
            status.update(label="Done", state="complete")

        open_quiz(quiz_id, quiz, final_title)
        notify("success", f"Quiz saved: {final_title} ({len(quiz)} questions)")
    except Exception as e:
        notify("error", f"Generation failed: {e}")
    finally:
        st.session_state["generating"] = False


# ------------------------------------------------------------ sidebar

with st.sidebar:
    st.header("My quizzes")
    saved = repo.list_all()
    if not saved:
        st.caption("No saved quizzes yet.")

    for q in saved:
        col_open, col_delete = st.columns([5, 1])
        label = f"{q['title']}  \n{q['question_count']} questions · {q['created_at']}"
        if col_open.button(
            label, key=f"open_{q['id']}", use_container_width=True, disabled=generating
        ):
            open_quiz(q["id"], repo.get(q["id"]), q["title"])
            st.rerun()
        if col_delete.button(
            "",
            icon=":material/close:",
            key=f"delete_{q['id']}",
            help="Delete the quiz",
            disabled=generating,
        ):
            repo.delete(q["id"])
            if st.session_state.get("quiz_id") == q["id"]:
                st.session_state.pop("quiz", None)
                st.session_state.pop("quiz_id", None)
            st.rerun()


# ------------------------------------------------------------ upload and generation

st.title("Quiz generator from courses")

for kind, text in st.session_state.pop("messages", []):
    getattr(st, kind)(text)

files = st.file_uploader(
    "Upload the courses (PDF or ZIP archive)",
    type=["pdf", "zip"],
    accept_multiple_files=True,
    key="files",
    disabled=generating,
)
title = st.text_input(
    "Quiz title (optional)",
    placeholder="Generated from the file names",
    key="title",
    disabled=generating,
)

col_count, col_button = st.columns([3, 1], vertical_alignment="bottom")
num_questions = col_count.slider(
    "Number of questions",
    min_value=5,
    max_value=30,
    value=10,
    step=1,
    key="num_questions",
    disabled=generating,
)

if not generating:
    if col_button.button(
        "Generate quiz", type="primary", disabled=not files, use_container_width=True
    ):
        st.session_state["generating"] = True
        st.rerun()
else:
    if col_button.button("Cancel", icon=":material/close:", use_container_width=True):
        st.session_state["generating"] = False
        notify("info", "Generation was cancelled.")
        st.rerun()

    run_generation(files, title, num_questions)
    st.rerun()


# ------------------------------------------------------------ the quiz

quiz = st.session_state.get("quiz")

if quiz:
    st.divider()
    quiz_id = st.session_state["quiz_id"]
    attempt = st.session_state["attempt"]
    quiz_title = st.session_state["quiz_title"]

    col_title, col_pdf = st.columns([3, 1], vertical_alignment="center")
    col_title.subheader(quiz_title)
    col_pdf.download_button(
        "Download PDF",
        data=export_pdf(quiz_title, quiz),
        file_name=f"{safe_filename(quiz_title)}.pdf",
        mime="application/pdf",
        icon=":material/picture_as_pdf:",
        use_container_width=True,
    )

    with st.form(f"form_{quiz_id}_{attempt}"):
        choices = []
        for nr, q in enumerate(quiz, start=1):
            options = [f"{chr(65 + i)}. {o}" for i, o in enumerate(q.options)]
            choice = st.radio(
                f"**{nr}. {q.question}**",
                options,
                index=None,
                key=f"q{quiz_id}_{attempt}_{nr}",
            )
            choices.append(None if choice is None else options.index(choice))

        submitted = st.form_submit_button("Check answers")

    if submitted:
        st.session_state["submitted"] = True
        st.session_state["choices"] = choices

    if st.session_state.get("submitted"):
        choices = st.session_state["choices"]
        correct = sum(1 for q, a in zip(quiz, choices) if a == q.correct_index)
        st.metric("Score", f"{correct} / {len(quiz)}", f"{correct / len(quiz):.0%}")

        for nr, (q, a) in enumerate(zip(quiz, choices), start=1):
            correct_answer = f"{chr(65 + q.correct_index)}. {q.options[q.correct_index]}"
            if a == q.correct_index:
                st.success(f"**{nr}. Correct!** {correct_answer}")
            elif a is None:
                st.warning(f"**{nr}. No answer.** The correct answer was: {correct_answer}")
            else:
                st.error(f"**{nr}. Wrong.** The correct answer was: {correct_answer}")
            st.caption(f"{q.explanation}  \nSource: {q.source}")

        if st.button("Retake the quiz", icon=":material/replay:"):
            st.session_state["attempt"] += 1
            st.session_state["submitted"] = False
            st.rerun()