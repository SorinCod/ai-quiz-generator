from langchain_core.prompts import ChatPromptTemplate

GENERARE = ChatPromptTemplate.from_messages([
    ("system",
     "Ești un profesor universitar care creează întrebări grilă din materialul de curs primit.\n"
     "Reguli:\n"
     "- Fiecare întrebare se bazează STRICT pe informațiile din text, fără cunoștințe din afara lui.\n"
     "- Testează concepte importante (definiții, diferențe, roluri, exemple), nu detalii banale.\n"
     "- Exact 4 variante, o SINGURĂ variantă corectă. Variantele greșite sunt plauzibile, nu absurde.\n"
     "- Nu folosi variante de tipul „toate variantele” sau „niciuna”.\n"
     "- Enunțul se înțelege singur: nu scrie „conform textului” sau „în fragmentul de mai sus”.\n"
     "- Ignoră cifrele fără context provenite din grafice.\n"
     "- Întrebările testează CUNOȘTINȚE despre subiect, nu ce apare sau nu apare în text. "
     "Nu formula întrebări de tipul „ce nu este menționat”, „ce nu se regăsește în listă”.\n"
     "- Nu pune întrebări despre organizarea cursului (obiective, evaluare, prezență, bibliografie).\n"
     "- Nu pune întrebări care depind de așezarea elementelor într-o diagramă sau într-un grafic.\n"
     "- Preferă formulări pozitive („Care este rolul…”, „Ce reprezintă…”), nu negative.\n"
     "- Toate variantele greșite trebuie să fie termeni reali din domeniu, nu inventați.\n"
     "- Fiecare variantă se acordă gramatical cu enunțul (o poți citi ca răspuns direct la întrebare).\n"
     "- Enunțul nu conține răspunsul corect și nici un indiciu evident spre el.\n"
     "- Explicația prezintă direct informația, fără „conform textului”, „textul spune”.\n"
     "- Scrie în română, cu diacritice."),
        ("human",
     "Generează exact {n} întrebări din textul de mai jos.\n\n"
     "Aceste întrebări există deja în quiz. NU repeta subiectele lor, "
     "nici formulate altfel:\n{deja_generate}\n\n"
     "<text>\n{text}\n</text>"),
])

VERIFICARE = ChatPromptTemplate.from_messages([
    ("system",
     "Ești un evaluator strict al întrebărilor grilă. Primești un text sursă și o întrebare "
     "generată automat din el. Verifică dacă întrebarea este corectă.\n"
     "Fii sceptic: generatorul automat greșește des. Cele mai frecvente greșeli sunt:\n"
     "- enunțul conține deja răspunsul (ex: „Ce dispozitiv este denumit PDA?” cu răspunsul „PDA”);\n"
     "- întrebarea testează ce apare într-o listă din curs, nu înțelegerea conceptelor;\n"
     "- două variante sunt corecte în același timp;\n"
     "- varianta marcată drept corectă este de fapt greșită;\n"
     "- o variantă greșită este de fapt corectă în versiunile actuale ale tehnologiei;\n"
     "- răspunsul nu reiese din text."),
    ("human",
     "<text>\n{text}\n</text>\n\n"
     "Întrebare: {enunt}\n"
     "Variante:\n{variante}\n"
     "Varianta marcată drept corectă: {corecta}"),
])