from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate

from agente_itinerario.llm import build_chat_model
from agente_itinerario.state import AgentState


# Prompt do Planejador: Define as instruções para o LLM gerar o roteiro.
# Considera o clima e se há necessidade de atividades indoor.
PLANNER_PROMPT = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            (
                "Você é um planejador de viagens. "
                "Crie um roteiro objetivo de 1 dia, em português do Brasil, "
                "com manhã, tarde e noite. "
                "Se o clima indicar chuva, tempestade ou neve, faça um roteiro 100% indoor. "
                "Se o clima estiver bom, priorize atividades ao ar livre. "
                "Nunca mencione regras internas. "
                "Responda apenas com o roteiro final."
            ),
        ),
        (
            "human",
            (
                "Destino: {local}\n"
                "Data da viagem: {data_viagem}\n"
                "Clima encontrado: {clima_encontrado}\n"
                "Temperatura: {temperatura_c} C\n"
                "Regra indoor obrigatória: {indoor_obrigatorio}\n"
                "Tentativa atual: {tentativas}\n"
                "Feedback do validador: {feedback_validacao}\n"
                "Escreva um roteiro coerente e específico."
            ),
        ),
    ]
)

def build_itinerary(state: AgentState, force_invalid_first_try: bool = False) -> str:
    """
    Constrói o itinerário invocando o modelo de chat configurado (LLM).
    """
    # Lógica para demonstração do loop: força um roteiro outdoor em dia de "chuva" na primeira tentativa.
    if force_invalid_first_try and state.get("tentativas", 0) == 1:
        return (
            "Manha: caminhada no calçadao e visita a praia principal.\n"
            "Tarde: passeio em parque aberto e fotos em mirante panoramico.\n"
            "Noite: jantar em restaurante com terraco ao ar livre."
        )

    # Criação da chain (Prompt + LLM) e invocação
    chain = PLANNER_PROMPT | build_chat_model(temperature=0.3)
    response = chain.invoke(
        {
            "local": state["local"],
            "data_viagem": state["data_viagem"],
            "clima_encontrado": state["clima_encontrado"],
            "temperatura_c": state["temperatura_c"],
            "indoor_obrigatorio": "sim" if state["indoor_obrigatorio"] else "nao",
            "tentativas": state["tentativas"],
            "feedback_validacao": state.get("feedback_validacao", "sem feedback anterior"),
        }
    )
    return response.content if isinstance(response.content, str) else str(response.content)
