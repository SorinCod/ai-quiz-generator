"""One-time migration: copies the quizzes from the old Romanian tables into the new ones.

Old tables: quizuri (id, titlu, creat_la)
            intrebari (id, quiz_id, pozitie, enunt, variante, index_corect, explicatie, sursa)
New tables: quizzes (id, title, created_at)
            questions (id, quiz_id, position, question, options, correct_index, explanation, source)

- Makes a backup of the database before changing anything.
- Keeps the ids, so the order of the quizzes and the question -> quiz links stay the same.
- Never deletes the old tables.
- Does nothing if there are no old tables or if the new tables already contain quizzes,
  so running it twice is safe.

Usage: python migrate_db.py [path/to/quiz.db]   (default: data/quiz.db)
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from src import config
from src.repository import QuizRepository


def table_exists(con: sqlite3.Connection, name: str) -> bool:
    row = con.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?", (name,)
    ).fetchone()
    return row is not None


def count(con: sqlite3.Connection, table: str) -> int:
    return con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]


def backup(db_path: Path) -> Path:
    """Copies the database with SQLite's backup API (safe even if the app has it open)."""
    backup_path = db_path.with_name(f"{db_path.stem}.backup-{datetime.now():%Y%m%d-%H%M%S}{db_path.suffix}")
    src = sqlite3.connect(db_path)
    dst = sqlite3.connect(backup_path)
    try:
        src.backup(dst)
    finally:
        dst.close()
        src.close()
    return backup_path


def migrate(db_path: Path) -> None:
    if not db_path.exists():
        print(f"{db_path} does not exist. Nothing to migrate.")
        return

    con = sqlite3.connect(db_path)
    try:
        if not (table_exists(con, "quizuri") and table_exists(con, "intrebari")):
            print("The old tables (quizuri, intrebari) are not there. Nothing to migrate.")
            return
        if table_exists(con, "quizzes") and count(con, "quizzes") > 0:
            print("The new table 'quizzes' already contains data. Already migrated, nothing to do.")
            return
    finally:
        con.close()

    print(f"Backup: {backup(db_path)}")

    QuizRepository(db_path)  # creates the new tables with exactly the schema the app uses

    con = sqlite3.connect(db_path)
    try:
        con.execute("PRAGMA foreign_keys = ON")
        with con:  # one transaction: either everything is copied or nothing is
            con.execute(
                """INSERT INTO quizzes (id, title, created_at)
                   SELECT id, titlu, creat_la FROM quizuri ORDER BY id"""
            )
            con.execute(
                """INSERT INTO questions
                   (id, quiz_id, position, question, options, correct_index, explanation, source)
                   SELECT id, quiz_id, pozitie, enunt, variante, index_corect, explicatie, sursa
                   FROM intrebari ORDER BY id"""
            )

        print(f"{'table':<10} {'rows':>6}")
        for table in ("quizuri", "quizzes", "intrebari", "questions"):
            print(f"{table:<10} {count(con, table):>6}")
    finally:
        con.close()


if __name__ == "__main__":
    migrate(Path(sys.argv[1]) if len(sys.argv) > 1 else config.DB_PATH)