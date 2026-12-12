from pathlib import Path

from src.repository import QuizRepository
from src.schemas import IntrebareQuiz

cale_test = Path("data/test_quiz.db")
cale_test.unlink(missing_ok=True)  # pornim mereu de la o bază goală

repo = QuizRepository(cale_test)

intrebari = [
    IntrebareQuiz(
        enunt="Care componentă Android partajează date între aplicații?",
        variante=["Service", "ContentProvider", "Activity", "BroadcastReceiver"],
        index_corect=1,
        explicatie="ContentProvider oferă acces standard la date partajate.",
        sursa="DAMCurs01.pdf",
    ),
    IntrebareQuiz(
        enunt="Ce atribut face ca ScrollView să ocupe tot spațiul disponibil?",
        variante=["android:scrollbars", "android:fillViewport", "android:layout_width", "android:gravity"],
        index_corect=1,
        explicatie="android:fillViewport=\"true\" extinde conținutul pe toată suprafața.",
        sursa="DAMCurs03-04.pdf",
    ),
]

# 1. Salvare
id1 = repo.adauga("Quiz de test DAM", intrebari)
id2 = repo.adauga("Al doilea quiz", intrebari[:1])
print(f"Salvate: id {id1} și id {id2}")

# 2. Lista
print("\nLista quiz-urilor:")
for q in repo.citeste_toate():
    print(f"   {q}")

# 3. Citire și comparare cu originalul
citite = repo.citeste(id1)
print(f"\nCitite din quiz-ul {id1}: {len(citite)} întrebări")
print(f"Identice cu originalul: {citite == intrebari}")
print(f"Diacritice păstrate: {citite[0].enunt}")

# 4. Ștergere
repo.sterge(id1)
print(f"\nDupă ștergere, quiz-ul {id1} există? {repo.citeste(id1) is not None}")
print(f"Au rămas {len(repo.citeste_toate())} quiz-uri")