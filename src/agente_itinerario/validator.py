from __future__ import annotations

from agente_itinerario.state import AgentState


# Conjunto de palavras-chave para identificar atividades ao ar livre.
OUTDOOR_KEYWORDS = {
    "praia",
    "parque",
    "trilha",
    "mirante",
    "calçadão",
    "caminhada",
    "piquenique",
    "passeio ao ar livre",
    "terraço ao ar livre",
    "bicicleta",
    "tour externo",
}

# Dicas de atividades internas para dias de chuva.
INDOOR_HINTS = {
    "museu",
    "shopping",
    "cafeteria",
    "restaurante",
    "teatro",
    "aquário",
    "galeria",
    "biblioteca",
    "centro cultural",
    "mercado municipal",
}


def validate_itinerary(state: AgentState) -> tuple[bool, str]:
    """
    Função de validação determinística: garante que o roteiro gerado
    está de acordo com as condições climáticas.
    """
    itinerary = state.get("itinerario", "").lower()
    indoor_obrigatorio = state.get("indoor_obrigatorio", False)

    # Verifica se o roteiro foi gerado
    if not itinerary.strip():
        return False, "O planejador retornou um roteiro vazio."

    # Regra 1: Se o clima exige atividades indoor, não pode haver atividades outdoor no texto.
    if indoor_obrigatorio:
        conflicts = [keyword for keyword in OUTDOOR_KEYWORDS if keyword in itinerary]
        if conflicts:
            return (
                False,
                "Clima exige atividades indoor, mas o roteiro incluiu: "
                + ", ".join(sorted(conflicts)),
            )

    # Regra 2: Se o clima está bom, o roteiro deve conter ao menos uma atividade ao ar livre.
    if not indoor_obrigatorio:
        if not any(keyword in itinerary for keyword in OUTDOOR_KEYWORDS):
            return (
                False,
                "Com clima favoravel, o roteiro deveria ter pelo menos uma atividade ao ar livre.",
            )

    # Regra 3: Validação auxiliar para garantir que atividades indoor foram mencionadas em dia de chuva.
    if indoor_obrigatorio and not any(keyword in itinerary for keyword in INDOOR_HINTS):
        return False, "Esperava atividades internas mais explicitas para um dia chuvoso."

    return True, "Roteiro validado com sucesso."
