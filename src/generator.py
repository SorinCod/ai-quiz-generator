import random
from typing import Callable

from groq import RateLimitError

from src import config, prompts
from src.ingestion import Bucata
from src.llm import get_llm
from src.schemas import Intrebare, IntrebareQuiz, SetIntrebari, Verdict

FRAZE_INTERZISE = (
    "conform textului",
    "în textul de mai sus",
    "în fragmentul",
    "din text",
    "menționat în text",
    "menționată în text",
    "menționate în text",
    "nu este menționat",
    "nu este menționată",
    "nu se regăsește",
    "nu este enumerat",
    "nu este enumerată",
    "nu sunt enumerate",
)


def construieste_chain():
    llm = get_llm()
    llm_structurat = llm.with_structured_output(SetIntrebari)
    return prompts.GENERARE | llm_structurat


def construieste_verificator():
    llm = get_llm(temperature=0, model=config.GROQ_MODEL_VERIFICARE)
    return prompts.VERIFICARE | llm.with_structured_output(Verdict)


def genereaza_intrebari(text: str, n: int = 3) -> SetIntrebari:
    """O singură bucată de text -> n întrebări (folosită în test_generare.py)."""
    chain = construieste_chain()
    return chain.invoke({"text": text, "n": n, "deja_generate": "(niciuna încă)"})


def planifica(bucati: list[Bucata], total: int) -> list[tuple[Bucata, int]]:
    """Alege uniform bucățile din tot materialul și împarte întrebările între ele."""
    k = min(len(bucati), total)
    pas = len(bucati) / k
    alese = [bucati[int((i + 0.5) * pas)] for i in range(k)]

    baza, rest = divmod(total, k)
    return [(b, baza + (1 if i < rest else 0)) for i, b in enumerate(alese)]


def amesteca(q: IntrebareQuiz, rng: random.Random) -> IntrebareQuiz:
    """Amestecă variantele și recalculează unde a ajuns răspunsul corect."""
    ordine = list(range(len(q.variante)))
    rng.shuffle(ordine)
    return q.model_copy(
        update={
            "variante": [q.variante[i] for i in ordine],
            "index_corect": ordine.index(q.index_corect),
        }
    )


def are_fraze_interzise(q: Intrebare) -> bool:
    """Filtru ieftin, fără LLM: prinde formulările interzise care au scăpat de prompt."""
    enunt = q.enunt.lower()
    return any(fraza in enunt for fraza in FRAZE_INTERZISE)


def verifica(verificator, q: Intrebare, text: str) -> Verdict:
    """Al doilea LLM judecă întrebarea."""
    return verificator.invoke(
        {
            "text": text,
            "enunt": q.enunt,
            "variante": "\n".join(f"{chr(65 + i)}. {v}" for i, v in enumerate(q.variante)),
            "corecta": f"{chr(65 + q.index_corect)}. {q.variante[q.index_corect]}",
        }
    )


def genereaza_quiz(
    bucati: list[Bucata],
    total: int,
    progres: Callable[[float, str], None] | None = None,
) -> list[IntrebareQuiz]:
    """Tot materialul -> quiz cu `total` întrebări verificate.

    Întrebările sunt fără duplicate și au variantele amestecate.
    `progres(fractie, mesaj)` e apelată după fiecare bucată; implicit afișează în terminal.
    """
    if progres is None:

        def progres(fractie: float, mesaj: str) -> None:
            print(mesaj)

    chain = construieste_chain().with_retry(stop_after_attempt=3)
    verificator = construieste_verificator().with_retry(stop_after_attempt=2)
    rng = random.Random()
    quiz: list[IntrebareQuiz] = []
    vazute: set[str] = set()
    respinse = 0
    restanta = 0

    plan = planifica(bucati, total)
    for i, (bucata, n) in enumerate(plan, start=1):
        n_tinta = n + restanta
        progres(
            (i - 1) / len(plan),
            f"[{i}/{len(plan)}] Generez {n_tinta} întrebări din {bucata.sursa}...",
        )
        try:
            deja = "\n".join(f"- {q.enunt}" for q in quiz) or "(niciuna încă)"
            rezultat = chain.invoke({"text": bucata.text, "n": n_tinta + 1, "deja_generate": deja})
        except RateLimitError:
            progres(i / len(plan), "Limita Groq a fost atinsă. Mă opresc aici.")
            restanta = n_tinta
            break
        except Exception as e:
            print(f"   Eroare, sar peste această bucată: {e}")
            restanta = n_tinta
            continue

        acceptate = 0
        for q in rezultat.intrebari:
            if acceptate == n_tinta:
                break

            cheie = " ".join(q.enunt.lower().split())
            if cheie in vazute:
                continue

            if are_fraze_interzise(q):
                respinse += 1
                print(f"   ✗ Respinsă (formulare): {q.enunt}")
                continue

            try:
                verdict = verifica(verificator, q, bucata.text)
            except Exception:
                verdict = None

            if verdict is not None and not verdict.acceptata:
                respinse += 1
                print(f"   ✗ Respinsă (verificare): {q.enunt}\n     Motiv: {verdict.motiv}")
                continue

            vazute.add(cheie)
            intrebare_quiz = IntrebareQuiz(**q.model_dump(), sursa=bucata.sursa)
            quiz.append(amesteca(intrebare_quiz, rng))
            acceptate += 1

        restanta = n_tinta - acceptate

    progres(1.0, f"Gata: {len(quiz)} întrebări ({respinse} respinse la verificare).")
    return quiz