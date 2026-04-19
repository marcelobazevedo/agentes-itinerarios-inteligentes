from __future__ import annotations

from langchain_ollama import ChatOllama
from langchain_openai import ChatOpenAI

from agente_itinerario.config import settings


def build_chat_model(temperature: float = 0.3) -> ChatOllama | ChatOpenAI:
    """
    Fábrica de modelos de linguagem: decide entre Ollama (local) ou OpenAI (cloud).
    """
    if settings.modelo_local:
        return ChatOllama(
            model=settings.ollama_model,
            base_url=settings.ollama_base_url,
            temperature=temperature,
        )

    return ChatOpenAI(
        model=settings.openai_model,
        openai_api_key=settings.openai_api_key,
        temperature=temperature,
    )
