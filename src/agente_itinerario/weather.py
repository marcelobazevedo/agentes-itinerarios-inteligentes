from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import httpx

from agente_itinerario.config import settings


# Lista de códigos WMO (World Meteorological Organization) que indicam chuva e exigem roteiro indoor.
RAINY_CODES = {
    51, 53, 55, 56, 57, 61, 63, 65, 66, 67, 71, 73, 75, 77, 80, 81, 82, 85, 86, 95, 96, 99
}


@dataclass(slots=True)
class WeatherSnapshot:
    local_resolvido: str
    data_viagem: str
    latitude: float
    longitude: float
    weather_code: int
    temperatura_c: float
    is_day: bool
    clima_encontrado: str
    indoor_obrigatorio: bool


def weather_code_to_text(weather_code: int) -> str:
    """
    Traduz o código numérico da Open-Meteo em uma descrição amigável em português.
    """
    descriptions = {
        0: "ceu limpo",
        1: "predominantemente limpo",
        2: "parcialmente nublado",
        3: "nublado",
        45: "nevoeiro",
        48: "nevoeiro com geada",
        51: "chuvisco leve",
        53: "chuvisco moderado",
        55: "chuvisco intenso",
        56: "chuvisco congelante leve",
        57: "chuvisco congelante intenso",
        61: "chuva leve",
        63: "chuva moderada",
        65: "chuva forte",
        66: "chuva congelante leve",
        67: "chuva congelante forte",
        71: "neve leve",
        73: "neve moderada",
        75: "neve forte",
        77: "graos de neve",
        80: "pancadas de chuva leves",
        81: "pancadas de chuva moderadas",
        82: "pancadas de chuva violentas",
        85: "pancadas de neve leves",
        86: "pancadas de neve fortes",
        95: "tempestade",
        96: "tempestade com granizo leve",
        99: "tempestade com granizo forte",
    }
    return descriptions.get(weather_code, "clima desconhecido")


def _resolve_destination(local: str) -> tuple[str, float, float]:
    """
    Utiliza a API de Geocodificação da Open-Meteo para obter latitude e longitude.
    Tenta o nome completo e, em caso de falha, tenta apenas a primeira parte (antes da vírgula).
    """

    def call_geocoding(name: str) -> list[dict]:
        params = {"name": name, "count": 1, "language": "pt", "format": "json"}
        with httpx.Client(timeout=20.0) as client:
            response = client.get(settings.open_meteo_geocoding_url, params=params)
            response.raise_for_status()
            return response.json().get("results") or []

    # 1. Tenta a busca com o nome completo
    results = call_geocoding(local)

    # 2. Se falhar e houver uma vírgula, tenta apenas o que vem antes da vírgula
    if not results and "," in local:
        clean_local = local.split(",")[0].strip()
        results = call_geocoding(clean_local)

    if not results:
        raise ValueError(
            f"Nao foi possivel localizar '{local}' na API de geocodificacao."
        )

    best_match = results[0]
    # Monta o label completo do destino encontrado
    label = ", ".join(
        part
        for part in [
            best_match.get("name"),
            best_match.get("admin1"),
            best_match.get("country"),
        ]
        if part
    )
    return label, float(best_match["latitude"]), float(best_match["longitude"])


def fetch_weather(local: str, data_viagem: date | str) -> WeatherSnapshot:
    """
    Consulta a previsão do tempo para uma data específica no destino informado.
    """
    # 1. Resolve geolocalização
    local_resolvido, latitude, longitude = _resolve_destination(local)
    
    # Validação da janela de tempo da API (Open-Meteo Free permite até 16 dias)
    # Usamos 15 para ter uma margem de segurança.
    hoje = date.today()
    alvo = data_viagem if isinstance(data_viagem, date) else date.fromisoformat(str(data_viagem))
    delta = (alvo - hoje).days
    
    if delta < 0:
        raise ValueError(f"A data da viagem ({alvo}) nao pode ser no passado.")
    if delta > 15:
        raise ValueError(
            f"A API de clima gratuito so permite previsoes ate 15 dias no futuro. "
            f"A data {alvo} esta a {delta} dias de hoje."
        )

    travel_date = alvo.isoformat()

    # 2. Chama a API de forecast
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "daily": "weather_code,temperature_2m_max,temperature_2m_min",
        "start_date": travel_date,
        "end_date": travel_date,
        "timezone": "auto",
    }
    
    try:
        with httpx.Client(timeout=20.0) as client:
            response = client.get(settings.open_meteo_base_url, params=params)
            response.raise_for_status()
            payload = response.json()
    except httpx.HTTPStatusError as exc:
        if exc.response.status_code == 400:
            raise ValueError(
                f"Erro na API de Clima: A data {travel_date} pode estar fora do alcance permitido."
            ) from exc
        raise ValueError(f"Erro ao consultar a API de clima: {exc}") from exc

    # 3. Processamento da resposta
    daily = payload.get("daily")
    if not daily:
        raise ValueError("A resposta da API Open-Meteo nao trouxe o bloco 'daily'.")

    weather_codes = daily.get("weather_code") or []
    max_temps = daily.get("temperature_2m_max") or []
    min_temps = daily.get("temperature_2m_min") or []
    if not weather_codes or not max_temps or not min_temps:
        raise ValueError("A previsao retornada pela Open-Meteo veio incompleta para a data escolhida.")

    weather_code = int(weather_codes[0])
    clima_encontrado = weather_code_to_text(weather_code)
    temperatura_media = (float(max_temps[0]) + float(min_temps[0])) / 2

    # Retorna o snapshot com a indicação se o roteiro deve ser indoor ou não
    return WeatherSnapshot(
        local_resolvido=local_resolvido,
        data_viagem=travel_date,
        latitude=latitude,
        longitude=longitude,
        weather_code=weather_code,
        temperatura_c=temperatura_media,
        is_day=True,
        clima_encontrado=clima_encontrado,
        indoor_obrigatorio=weather_code in RAINY_CODES,
    )
