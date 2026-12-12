from src.llm import get_llm

llm = get_llm()

raspuns = llm.invoke("Ce este normalizarea unei baze de date? Răspunde în 2 propoziții.")

print(type(raspuns))
print(raspuns.content)