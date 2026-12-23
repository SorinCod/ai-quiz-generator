import random
from typing import Callable

from groq import AuthenticationError, NotFoundError, PermissionDeniedError, RateLimitError

from src import config, prompts
from src.ingestion import Chunk
from src.llm import get_llm
from src.schemas import Question, QuizQuestion, QuestionSet, Verdict

# Errors that would hit every request, so there is no point in trying the next chunk.
STOP_ERRORS = (RateLimitError, AuthenticationError, PermissionDeniedError, NotFoundError)

FORBIDDEN_PHRASES = (
    # Romanian (the quiz follows the language of the source text)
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
    # English
    "according to the text",
    "in the text above",
    "in the passage",
    "from the text",
    "mentioned in the text",
    "is not mentioned",
    "are not mentioned",
    "is not found",
    "is not listed",
    "are not listed",
)


def build_chain():
    llm = get_llm()
    structured_llm = llm.with_structured_output(QuestionSet)
    return prompts.GENERATION_PROMPT | structured_llm


def build_verifier():
    llm = get_llm(temperature=0, model=config.GROQ_VERIFIER_MODEL)
    return prompts.VERIFICATION_PROMPT | llm.with_structured_output(Verdict)


def generate_questions(text: str, n: int = 3) -> QuestionSet:
    """A single chunk of text -> n questions (used in test_generation.py)."""
    chain = build_chain()
    return chain.invoke({"text": text, "n": n, "existing_questions": "(none yet)"})


def plan(chunks: list[Chunk], total: int) -> list[tuple[Chunk, int]]:
    """Picks chunks evenly from all the material and splits the questions between them."""
    k = min(len(chunks), total)
    step = len(chunks) / k
    picked = [chunks[int((i + 0.5) * step)] for i in range(k)]

    base, remainder = divmod(total, k)
    return [(c, base + (1 if i < remainder else 0)) for i, c in enumerate(picked)]


def shuffle_options(q: QuizQuestion, rng: random.Random) -> QuizQuestion:
    """Shuffles the options and recomputes where the correct answer ended up."""
    order = list(range(len(q.options)))
    rng.shuffle(order)
    return q.model_copy(
        update={
            "options": [q.options[i] for i in order],
            "correct_index": order.index(q.correct_index),
        }
    )


def has_forbidden_phrases(q: Question) -> bool:
    """Cheap filter, no LLM: catches forbidden wording that slipped past the prompt."""
    question = q.question.lower()
    return any(phrase in question for phrase in FORBIDDEN_PHRASES)


def verify(verifier, q: Question, text: str) -> Verdict:
    """A second LLM judges the question."""
    return verifier.invoke(
        {
            "text": text,
            "question": q.question,
            "options": "\n".join(f"{chr(65 + i)}. {o}" for i, o in enumerate(q.options)),
            "marked_correct": f"{chr(65 + q.correct_index)}. {q.options[q.correct_index]}",
        }
    )


def generate_quiz(
    chunks: list[Chunk],
    total: int,
    progress: Callable[[float, str], None] | None = None,
) -> list[QuizQuestion]:
    """All the material -> a quiz with `total` verified questions.

    The questions have no duplicates and their options are shuffled. A question that
    could not be verified is never added to the quiz.
    Raises an error if nothing could be generated because of a failure.
    `progress(fraction, message)` is called after each chunk; by default it prints to the terminal.
    """
    if progress is None:

        def progress(fraction: float, message: str) -> None:
            print(message)

    chain = build_chain().with_retry(stop_after_attempt=3)
    verifier = build_verifier().with_retry(stop_after_attempt=2)
    rng = random.Random()
    quiz: list[QuizQuestion] = []
    seen: set[str] = set()
    rejected = 0
    carry_over = 0
    last_error: Exception | None = None

    chunk_plan = plan(chunks, total)
    try:
        for i, (chunk, n) in enumerate(chunk_plan, start=1):
            n_target = n + carry_over
            progress(
                (i - 1) / len(chunk_plan),
                f"[{i}/{len(chunk_plan)}] Generating {n_target} questions from {chunk.source}...",
            )
            existing = "\n".join(f"- {q.question}" for q in quiz) or "(none yet)"
            try:
                result = chain.invoke(
                    {"text": chunk.text, "n": n_target + 1, "existing_questions": existing}
                )
            except STOP_ERRORS:
                raise
            except Exception as e:
                print(f"   Error, skipping this chunk: {e}")
                last_error = e
                carry_over = n_target
                continue

            accepted = 0
            for q in result.questions:
                if accepted == n_target:
                    break

                key = " ".join(q.question.lower().split())
                if key in seen:
                    continue

                if has_forbidden_phrases(q):
                    rejected += 1
                    print(f"   ✗ Rejected (wording): {q.question}")
                    continue

                try:
                    verdict = verify(verifier, q, chunk.text)
                except STOP_ERRORS:
                    raise
                except Exception as e:
                    rejected += 1
                    print(f"   ✗ Rejected (could not be verified): {q.question}\n     Error: {e}")
                    last_error = e
                    continue

                if not verdict.accepted:
                    rejected += 1
                    print(f"   ✗ Rejected (verification): {q.question}\n     Reason: {verdict.reason}")
                    continue

                seen.add(key)
                quiz_question = QuizQuestion(**q.model_dump(), source=chunk.source)
                quiz.append(shuffle_options(quiz_question, rng))
                accepted += 1

            carry_over = n_target - accepted
    except RateLimitError as e:
        print("   Groq rate limit reached, stopping here.")
        last_error = e

    if not quiz and last_error is not None:
        raise last_error

    progress(1.0, f"Done: {len(quiz)} questions ({rejected} rejected during verification).")
    return quiz
