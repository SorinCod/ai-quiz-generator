import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from src.schemas import QuizQuestion


class QuizRepository:
    """All access to the SQLite database lives here. The rest of the app only calls the methods."""

    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._create_tables()

    @contextmanager
    def _connect(self):
        """Opens the connection, commits/rolls back and closes it at the end."""
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            with con:
                yield con
        finally:
            con.close()

    def _create_tables(self):
        with self._connect() as con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS quizzes (
                    id          INTEGER PRIMARY KEY AUTOINCREMENT,
                    title       TEXT NOT NULL,
                    created_at  TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS questions (
                    id             INTEGER PRIMARY KEY AUTOINCREMENT,
                    quiz_id        INTEGER NOT NULL REFERENCES quizzes(id) ON DELETE CASCADE,
                    position       INTEGER NOT NULL,
                    question       TEXT NOT NULL,
                    options        TEXT NOT NULL,
                    correct_index  INTEGER NOT NULL,
                    explanation    TEXT NOT NULL,
                    source         TEXT NOT NULL
                );
            """)

    def add(self, title: str, questions: list[QuizQuestion]) -> int:
        """Saves a quiz with all its questions. Returns the quiz id."""
        with self._connect() as con:
            cur = con.execute(
                "INSERT INTO quizzes (title, created_at) VALUES (?, ?)",
                (title, datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            quiz_id = cur.lastrowid
            con.executemany(
                """INSERT INTO questions
                   (quiz_id, position, question, options, correct_index, explanation, source)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (quiz_id, i, q.question, json.dumps(q.options, ensure_ascii=False),
                     q.correct_index, q.explanation, q.source)
                    for i, q in enumerate(questions)
                ],
            )
            return quiz_id

    def list_all(self) -> list[dict]:
        """The saved quizzes (without questions), newest first."""
        with self._connect() as con:
            rows = con.execute("""
                SELECT q.id, q.title, q.created_at, COUNT(i.id) AS question_count
                FROM quizzes q
                LEFT JOIN questions i ON i.quiz_id = q.id
                GROUP BY q.id
                ORDER BY q.id DESC
            """).fetchall()
        return [dict(r) for r in rows]

    def get(self, quiz_id: int) -> list[QuizQuestion] | None:
        """A quiz's questions, in their original order. None if the quiz does not exist."""
        with self._connect() as con:
            exists = con.execute("SELECT 1 FROM quizzes WHERE id = ?", (quiz_id,)).fetchone()
            if exists is None:
                return None
            rows = con.execute(
                "SELECT * FROM questions WHERE quiz_id = ? ORDER BY position",
                (quiz_id,),
            ).fetchall()

        return [
            QuizQuestion(
                question=r["question"],
                options=json.loads(r["options"]),
                correct_index=r["correct_index"],
                explanation=r["explanation"],
                source=r["source"],
            )
            for r in rows
        ]

    def delete(self, quiz_id: int) -> None:
        """Deletes the quiz. Its questions are deleted automatically (ON DELETE CASCADE)."""
        with self._connect() as con:
            con.execute("DELETE FROM quizzes WHERE id = ?", (quiz_id,))