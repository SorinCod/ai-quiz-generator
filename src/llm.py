import os

from langchain_groq import ChatGroq

from src import config


def get_llm(temperature: float = config.TEMPERATURE, model: str | None = None) -> ChatGroq:
    if not os.getenv("GROQ_API_KEY"):
        raise ValueError("GROQ_API_KEY is missing from the .env file")
    return ChatGroq(model=model or config.GROQ_MODEL, temperature=temperature)