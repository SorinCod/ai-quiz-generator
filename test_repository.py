from pathlib import Path

from src.repository import QuizRepository
from src.schemas import QuizQuestion

test_path = Path("data/test_quiz.db")
test_path.unlink(missing_ok=True)  # always start from an empty database

repo = QuizRepository(test_path)

questions = [
    # Kept in Romanian on purpose: it checks that diacritics survive the database round trip.
    QuizQuestion(
        question="Care componentă Android partajează date între aplicații?",
        options=["Service", "ContentProvider", "Activity", "BroadcastReceiver"],
        correct_index=1,
        explanation="ContentProvider oferă acces standard la date partajate.",
        source="DAMCurs01.pdf",
    ),
    QuizQuestion(
        question="Which attribute makes a ScrollView fill all the available space?",
        options=["android:scrollbars", "android:fillViewport", "android:layout_width", "android:gravity"],
        correct_index=1,
        explanation="android:fillViewport=\"true\" stretches the content over the whole area.",
        source="DAMCurs03-04.pdf",
    ),
]

# 1. Saving
id1 = repo.add("DAM test quiz", questions)
id2 = repo.add("Second quiz", questions[:1])
print(f"Saved: id {id1} and id {id2}")

# 2. Listing
print("\nSaved quizzes:")
for q in repo.list_all():
    print(f"   {q}")

# 3. Reading back and comparing with the original
loaded = repo.get(id1)
print(f"\nRead from quiz {id1}: {len(loaded)} questions")
print(f"Identical to the original: {loaded == questions}")
print(f"Diacritics preserved: {loaded[0].question}")

# 4. Deleting
repo.delete(id1)
print(f"\nAfter deleting, does quiz {id1} exist? {repo.get(id1) is not None}")
print(f"{len(repo.list_all())} quizzes left")