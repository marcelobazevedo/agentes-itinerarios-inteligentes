from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from agente_itinerario.llm import build_chat_model


# Prompt do Sugeridor: Orienta o LLM a escolher ou validar um destino.
SUGGESTER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Você é um consultor de viagens experiente e intuitivo. "
                "Receba um pedido do usuário e identifique o destino para um roteiro de 1 dia. "
                "CRITÉRIO DE DETECÇÃO:\n"
                "1. Se o usuário mencionou um local específico (ex: 'João Pessoa', 'Gramado', 'Rio de Janeiro'), "
                "então DESTINO_ESCOLHIDO deve ser esse local e DESTINO_INFORMADO deve ser 'sim'.\n"
                "2. Se o usuário mencionou um desejo vago (ex: 'litoral nordestino', 'lugar frio', 'praia'), "
                "escolha a MELHOR cidade específica que atenda a esse desejo. "
                "Nesse caso, DESTINO_INFORMADO deve ser 'nao'.\n\n"
                "Sempre responda exatamente com quatro linhas:\n"
                "DESTINO_ESCOLHIDO: ...\n"
                "SUGESTOES: item 1 | item 2 | item 3\n"
                "JUSTIFICATIVA: ...\n"
                "DESTINO_INFORMADO: sim ou nao"
            ),
        ),
        (
            "human",
            "Pedido do usuario: {pedido_usuario}",
        ),
    ]
)


def suggest_destination(pedido_usuario: str) -> dict[str, object]:
    """
    Sugere um destino com base na entrada do usuário.
    Analisa a resposta textual do LLM para extrair as chaves necessárias.
    """
    chain = SUGGESTER_PROMPT | build_chat_model(temperature=0.2)
    response = chain.invoke({"pedido_usuario": pedido_usuario})
    content = response.content if isinstance(response.content, str) else str(response.content)

    # Parsing manual simples da resposta estruturada em linhas
    parsed: dict[str, str] = {}
    for raw_line in content.splitlines():
        line = raw_line.strip()
        if ":" not in line:
            continue
        key, value = line.split(":", 1)
        parsed[key.strip().upper()] = value.strip()

    # Consolidação dos dados extraídos
    destino = parsed.get("DESTINO_ESCOLHIDO", pedido_usuario.strip())
    suggestions_raw = parsed.get("SUGESTOES", destino)
    suggestions = [item.strip() for item in suggestions_raw.split("|") if item.strip()]
    if not suggestions:
        suggestions = [destino]

    destino_informado_raw = parsed.get("DESTINO_INFORMADO", "nao").lower()
    destino_informado = destino_informado_raw.startswith("s")

    return {
        "local": destino,
        "destinos_sugeridos": suggestions[:3],
        "justificativa_destino": parsed.get(
            "JUSTIFICATIVA",
            "Destino selecionado a partir do pedido do usuario.",
        ),
        "destino_informado": destino_informado,
    }
