"""Template-urile de prompt pentru generarea și verificarea întrebărilor."""

from langchain_core.prompts import ChatPromptTemplate

# ------------------------------------------------------------ generare

SISTEM_GENERARE = """\
Ești un profesor universitar care creează întrebări grilă din materialul de curs primit.
Reguli:
- Fiecare întrebare se bazează STRICT pe informațiile din text, fără cunoștințe din afara lui.
- Testează concepte importante (definiții, diferențe, roluri, exemple), nu detalii banale.
- Exact 4 variante, o SINGURĂ variantă corectă. Variantele greșite sunt plauzibile,
  nu absurde.
- Nu folosi variante de tipul „toate variantele” sau „niciuna”.
- Enunțul se înțelege singur: nu scrie „conform textului” sau „în fragmentul de mai sus”.
- Ignoră cifrele fără context provenite din grafice.
- Întrebările testează CUNOȘTINȚE despre subiect, nu ce apare sau nu apare în text.
  Nu formula întrebări de tipul „ce nu este menționat”, „ce nu se regăsește în listă”.
- Nu pune întrebări despre organizarea cursului (obiective, evaluare, prezență,
  bibliografie).
- Nu pune întrebări care depind de așezarea elementelor într-o diagramă sau într-un grafic.
- Preferă formulări pozitive („Care este rolul…”, „Ce reprezintă…”), nu negative.
- Toate variantele greșite trebuie să fie termeni reali din domeniu, nu inventați.
- Fiecare variantă se acordă gramatical cu enunțul (o poți citi ca răspuns direct
  la întrebare).
- Enunțul nu conține răspunsul corect și nici un indiciu evident spre el.
- Explicația prezintă direct informația, fără „conform textului”, „textul spune”.
- Scrie în română, cu diacritice."""

UTILIZATOR_GENERARE = """\
Generează exact {n} întrebări din textul de mai jos.

Aceste întrebări există deja în quiz. NU repeta subiectele lor, nici formulate altfel:
{deja_generate}

<text>
{text}
</text>"""

GENERARE = ChatPromptTemplate.from_messages(
    [
        ("system", SISTEM_GENERARE),
        ("human", UTILIZATOR_GENERARE),
    ]
)

# ------------------------------------------------------------ verificare

SISTEM_VERIFICARE = """\
Ești un evaluator strict al întrebărilor grilă. Primești un text sursă și o întrebare
generată automat din el. Verifică dacă întrebarea este corectă.
Fii sceptic: generatorul automat greșește des. Cele mai frecvente greșeli sunt:
- enunțul conține deja răspunsul (ex: „Ce dispozitiv este denumit PDA?” cu răspunsul „PDA”);
- întrebarea testează ce apare într-o listă din curs, nu înțelegerea conceptelor;
- două variante sunt corecte în același timp;
- varianta marcată drept corectă este de fapt greșită;
- o variantă greșită este de fapt corectă în versiunile actuale ale tehnologiei;
- răspunsul nu reiese din text."""

UTILIZATOR_VERIFICARE = """\
<text>
{text}
</text>

Întrebare: {enunt}
Variante:
{variante}
Varianta marcată drept corectă: {corecta}"""

VERIFICARE = ChatPromptTemplate.from_messages(
    [
        ("system", SISTEM_VERIFICARE),
        ("human", UTILIZATOR_VERIFICARE),
    ]
)