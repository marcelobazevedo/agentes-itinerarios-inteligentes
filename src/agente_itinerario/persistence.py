from __future__ import annotations
import os
import json
from datetime import datetime
from pathlib import Path
from contextlib import contextmanager
from typing import Iterator, Any, TYPE_CHECKING
if TYPE_CHECKING:
    from agente_itinerario.graph import ItineraryAgent

import psycopg

from agente_itinerario.config import settings
from agente_itinerario.state import AgentState


# Definição do esquema da tabela no PostgreSQL.
# Armazena metadados da viagem e o estado completo (payload JSONB).
DDL = """
CREATE TABLE IF NOT EXISTS agent_runs (
    id BIGSERIAL PRIMARY KEY,
    session_id TEXT NOT NULL,
    destination TEXT NOT NULL,
    travel_date DATE,
    attempts INTEGER NOT NULL,
    validado BOOLEAN NOT NULL,
    clima_encontrado TEXT NOT NULL,
    itinerario TEXT NOT NULL,
    payload JSONB NOT NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""

ALTERS = [
    "ALTER TABLE agent_runs ADD COLUMN IF NOT EXISTS travel_date DATE",
]


@contextmanager
def db_connection() -> Iterator[psycopg.Connection]:
    """
    Gerencia a conexão com o banco de dados.
    """
    with psycopg.connect(settings.database_url) as connection:
        yield connection


def ensure_schema() -> None:
    """
    Garante que a tabela necessária exista no banco de dados.
    """
    with db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(DDL)
            for statement in ALTERS:
                cursor.execute(statement)
        connection.commit()


def save_run(session_id: str, state: AgentState) -> None:
    """
    Persiste o roteiro final e os dados de execução no PostgreSQL.
    """
    payload = json.dumps(state, ensure_ascii=True, default=str)
    with db_connection() as connection:
        with connection.cursor() as cursor:
            cursor.execute(
                """
                INSERT INTO agent_runs (
                    session_id,
                    destination,
                    travel_date,
                    attempts,
                    validado,
                    clima_encontrado,
                    itinerario,
                    payload
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s::jsonb)
                """,
                (
                    session_id,
                    state["local"],
                    state.get("data_viagem"),
                    state["tentativas"],
                    state["validado"],
                    state["clima_encontrado"],
                    state["itinerario"],
                    payload,
                ),
            )
        connection.commit()


def save_execution_log(
    user_request: str,
    stream_events: list[dict],
    final_state: AgentState,
    log_dir: str = "logs",
) -> Path:
    """
    Salva o log completo de uma execução em um arquivo JSON.
    Gera um nome de arquivo único baseado no timestamp.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"run_{timestamp}.json"
    log_path = Path(log_dir) / filename

    # Garante que a pasta de logs existe
    log_path.parent.mkdir(parents=True, exist_ok=True)

    log_data = {
        "timestamp": datetime.now().isoformat(),
        "request": user_request,
        "stream_events": stream_events,
        "final_state": final_state,
    }

    # Escrita do arquivo
    log_path.write_text(
        json.dumps(log_data, ensure_ascii=False, indent=2, default=str), encoding="utf-8"
    )

    return log_path


def save_graph_artifacts(agent: "ItineraryAgent", docs_dir: str = "docs") -> tuple[Path, Path]:
    """
    Salva as representações visual (PNG) e textual (Mermaid) do grafo.
    Gera nomes de arquivos únicos baseados no timestamp.
    """
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    base_path = Path(docs_dir) / f"graph_{timestamp}"

    # Garante que a pasta de docs existe
    base_path.parent.mkdir(parents=True, exist_ok=True)

    # Note: agent.save_graph_image e agent.save_graph_mermaid lidam com a escrita
    image_path = agent.save_graph_image(base_path.with_suffix(".png"))
    mermaid_path = agent.save_graph_mermaid(base_path.with_suffix(".mmd"))

    return image_path, mermaid_path
