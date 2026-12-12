from pydantic import BaseModel, Field


class Intrebare(BaseModel):
    enunt: str = Field(description="Întrebarea, formulată clar și complet")
    variante: list[str] = Field(
        description="Exact 4 variante de răspuns, fără litere (A, B...) în față",
        min_length=4,
        max_length=4,
    )
    index_corect: int = Field(description="Poziția variantei corecte: 0, 1, 2 sau 3", ge=0, le=3)
    explicatie: str = Field(
        description="De ce e corectă varianta, pe baza textului, în 1-2 propoziții"
    )


class SetIntrebari(BaseModel):
    intrebari: list[Intrebare]


class Verdict(BaseModel):
    motiv: str = Field(description="Analiza pe scurt a întrebării, în română")
    un_singur_raspuns_corect: bool = Field(
        description=(
            "Exact o variantă este corectă; "
            "nicio altă variantă nu este și ea corectă sau parțial corectă"
        )
    )
    raspuns_marcat_corect: bool = Field(
        description="Varianta marcată drept corectă este într-adevăr corectă"
    )
    se_bazeaza_pe_text: bool = Field(
        description="La întrebare se poate răspunde folosind informațiile din text"
    )
    enuntul_nu_dezvaluie_raspunsul: bool = Field(
        description="Enunțul NU conține răspunsul corect sau un indiciu evident spre el"
    )

    @property
    def acceptata(self) -> bool:
        return (
            self.un_singur_raspuns_corect
            and self.raspuns_marcat_corect
            and self.se_bazeaza_pe_text
            and self.enuntul_nu_dezvaluie_raspunsul
        )


class IntrebareQuiz(Intrebare):
    """Întrebarea finală din quiz: tot ce are Intrebare, plus sursa."""

    sursa: str = ""