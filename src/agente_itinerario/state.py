from __future__ import annotations

from datetime import date
from typing import TypedDict


class AgentState(TypedDict, total=False):
    pedido_usuario: str
    data_viagem: date | str
    destino_informado: bool
    destinos_sugeridos: list[str]
    justificativa_destino: str
    local: str
    latitude: float
    longitude: float
    clima_encontrado: str
    weather_code: int
    temperatura_c: float
    is_day: bool
    indoor_obrigatorio: bool
    itinerario: str
    tentativas: int
    validado: bool
    feedback_validacao: str
    erro_planejamento: str
    logs_execucao: list[str]
