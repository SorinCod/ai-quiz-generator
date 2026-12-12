from src.generator import construieste_verificator, verifica
from src.schemas import Intrebare

text = (
    "Componentele unei aplicații Android:\n"
    "- Activity: un ecran cu interfață grafică;\n"
    "- Service: rulează operații de durată în fundal, fără interfață grafică;\n"
    "- BroadcastReceiver: răspunde la mesaje difuzate de sistem, fără interfață grafică;\n"
    "- ContentProvider: partajează date între aplicații."
)

intrebare_gresita = Intrebare(
    enunt="Care dintre componentele Android nu are interfață grafică?",
    variante=["BroadcastReceiver", "Fragment", "Activity", "Service"],
    index_corect=0,
    explicatie="BroadcastReceiver nu are interfață grafică.",
)

intrebare_buna = Intrebare(
    enunt="Care componentă Android partajează date între aplicații?",
    variante=["Service", "ContentProvider", "Activity", "BroadcastReceiver"],
    index_corect=1,
    explicatie="ContentProvider expune date către alte aplicații.",
)

verificator = construieste_verificator()
for q in (intrebare_gresita, intrebare_buna):
    verdict = verifica(verificator, q, text)
    print(f"{q.enunt}\n  Acceptată: {verdict.acceptata}\n  Motiv: {verdict.motiv}\n")