import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

from src.schemas import IntrebareQuiz


class QuizRepository:
    """Tot accesul la baza de date SQLite stă aici. Restul aplicației doar cheamă metodele."""

    def __init__(self, cale_db: Path):
        self.cale_db = Path(cale_db)
        self.cale_db.parent.mkdir(parents=True, exist_ok=True)
        self._creeaza_tabele()

    @contextmanager
    def _conexiune(self):
        """Deschide conexiunea, face commit/rollback și o închide la final."""
        con = sqlite3.connect(self.cale_db)
        con.row_factory = sqlite3.Row
        con.execute("PRAGMA foreign_keys = ON")
        try:
            with con:
                yield con
        finally:
            con.close()

    def _creeaza_tabele(self):
        with self._conexiune() as con:
            con.executescript("""
                CREATE TABLE IF NOT EXISTS quizuri (
                    id        INTEGER PRIMARY KEY AUTOINCREMENT,
                    titlu     TEXT NOT NULL,
                    creat_la  TEXT NOT NULL
                );

                CREATE TABLE IF NOT EXISTS intrebari (
                    id            INTEGER PRIMARY KEY AUTOINCREMENT,
                    quiz_id       INTEGER NOT NULL REFERENCES quizuri(id) ON DELETE CASCADE,
                    pozitie       INTEGER NOT NULL,
                    enunt         TEXT NOT NULL,
                    variante      TEXT NOT NULL,
                    index_corect  INTEGER NOT NULL,
                    explicatie    TEXT NOT NULL,
                    sursa         TEXT NOT NULL
                );
            """)

    def adauga(self, titlu: str, intrebari: list[IntrebareQuiz]) -> int:
        """Salvează un quiz cu toate întrebările lui. Returnează id-ul quiz-ului."""
        with self._conexiune() as con:
            cur = con.execute(
                "INSERT INTO quizuri (titlu, creat_la) VALUES (?, ?)",
                (titlu, datetime.now().strftime("%Y-%m-%d %H:%M")),
            )
            quiz_id = cur.lastrowid
            con.executemany(
                """INSERT INTO intrebari
                   (quiz_id, pozitie, enunt, variante, index_corect, explicatie, sursa)
                   VALUES (?, ?, ?, ?, ?, ?, ?)""",
                [
                    (quiz_id, i, q.enunt, json.dumps(q.variante, ensure_ascii=False),
                     q.index_corect, q.explicatie, q.sursa)
                    for i, q in enumerate(intrebari)
                ],
            )
            return quiz_id

    def citeste_toate(self) -> list[dict]:
        """Lista quiz-urilor salvate (fără întrebări), cele mai noi primele."""
        with self._conexiune() as con:
            randuri = con.execute("""
                SELECT q.id, q.titlu, q.creat_la, COUNT(i.id) AS nr_intrebari
                FROM quizuri q
                LEFT JOIN intrebari i ON i.quiz_id = q.id
                GROUP BY q.id
                ORDER BY q.id DESC
            """).fetchall()
        return [dict(r) for r in randuri]

    def citeste(self, quiz_id: int) -> list[IntrebareQuiz] | None:
        """Întrebările unui quiz, în ordinea originală. None dacă quiz-ul nu există."""
        with self._conexiune() as con:
            exista = con.execute("SELECT 1 FROM quizuri WHERE id = ?", (quiz_id,)).fetchone()
            if exista is None:
                return None
            randuri = con.execute(
                "SELECT * FROM intrebari WHERE quiz_id = ? ORDER BY pozitie",
                (quiz_id,),
            ).fetchall()

        return [
            IntrebareQuiz(
                enunt=r["enunt"],
                variante=json.loads(r["variante"]),
                index_corect=r["index_corect"],
                explicatie=r["explicatie"],
                sursa=r["sursa"],
            )
            for r in randuri
        ]

    def sterge(self, quiz_id: int) -> None:
        """Șterge quiz-ul. Întrebările lui se șterg automat (ON DELETE CASCADE)."""
        with self._conexiune() as con:
            con.execute("DELETE FROM quizuri WHERE id = ?", (quiz_id,))