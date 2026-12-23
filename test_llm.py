from src.llm import get_llm

llm = get_llm()

response = llm.invoke("What is database normalization? Answer in 2 sentences.")

print(type(response))
print(response.content)