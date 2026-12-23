from pydantic import BaseModel, Field


class Question(BaseModel):
    question: str = Field(description="The question, worded clearly and completely")
    options: list[str] = Field(
        description="Exactly 4 answer options, without letters (A, B...) in front",
        min_length=4,
        max_length=4,
    )
    correct_index: int = Field(description="Position of the correct option: 0, 1, 2 or 3", ge=0, le=3)
    explanation: str = Field(
        description="Why the option is correct, based on the text, in 1-2 sentences"
    )


class QuestionSet(BaseModel):
    questions: list[Question]


class Verdict(BaseModel):
    reason: str = Field(description="A brief analysis of the question, in English")
    single_correct_answer: bool = Field(
        description=(
            "Exactly one option is correct; "
            "no other option is also correct or partially correct"
        )
    )
    marked_answer_is_correct: bool = Field(
        description="The option marked as correct is indeed correct"
    )
    answerable_from_text: bool = Field(
        description="The question can be answered using the information in the text"
    )
    question_does_not_reveal_answer: bool = Field(
        description="The question does NOT contain the correct answer or an obvious hint towards it"
    )

    @property
    def accepted(self) -> bool:
        return (
            self.single_correct_answer
            and self.marked_answer_is_correct
            and self.answerable_from_text
            and self.question_does_not_reveal_answer
        )


class QuizQuestion(Question):
    """The final question in the quiz: everything Question has, plus the source."""

    source: str = ""