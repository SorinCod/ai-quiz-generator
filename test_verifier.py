from src.generator import build_verifier, verify
from src.schemas import Question

text = (
    "The components of an Android application:\n"
    "- Activity: a screen with a graphical interface;\n"
    "- Service: runs long operations in the background, without a graphical interface;\n"
    "- BroadcastReceiver: responds to messages broadcast by the system, without a graphical interface;\n"
    "- ContentProvider: shares data between applications."
)

bad_question = Question(
    question="Which of the Android components has no graphical interface?",
    options=["BroadcastReceiver", "Fragment", "Activity", "Service"],
    correct_index=0,
    explanation="BroadcastReceiver has no graphical interface.",
)

good_question = Question(
    question="Which Android component shares data between applications?",
    options=["Service", "ContentProvider", "Activity", "BroadcastReceiver"],
    correct_index=1,
    explanation="ContentProvider exposes data to other applications.",
)

verifier = build_verifier()
for q in (bad_question, good_question):
    verdict = verify(verifier, q, text)
    print(f"{q.question}\n  Accepted: {verdict.accepted}\n  Reason: {verdict.reason}\n")