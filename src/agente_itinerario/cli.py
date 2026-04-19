from __future__ import annotations

import argparse
import json
from datetime import date
from pathlib import Path

from psycopg import OperationalError

from agente_itinerario.graph import ItineraryAgent
from agente_itinerario.persistence import (
    ensure_schema,
    save_execution_log,
    save_graph_artifacts,
)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Executa o agente de itinerario inteligente com LangGraph."
    )
    parser.add_argument(
        "pedido",
        help="Pedido do usuario. Pode ser um destino explicito ou uma preferencia de viagem.",
    )
    parser.add_argument(
        "--data-viagem",
        default=date.today().isoformat(),
        help="Data da viagem no formato YYYY-MM-DD.",
    )
    parser.add_argument(
        "--forcar-falha-inicial",
        action="store_true",
        help="Forca a primeira tentativa a falhar na validacao para demonstrar o ciclo.",
    )
    parser.add_argument(
        "--salvar-grafo",
        default="docs/grafo.png",
        help="Caminho da imagem do grafo gerada em PNG ou SVG.",
    )
    parser.add_argument(
        "--salvar-mermaid",
        default="docs/grafo.mmd",
        help="Caminho opcional do arquivo Mermaid textual gerado a partir do grafo compilado.",
    )
    parser.add_argument(
        "--salvar-logs",
        default="logs/exemplo_execucao.json",
        help="Caminho do arquivo JSON com os eventos de stream da execucao.",
    )
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    try:
        ensure_schema()
    except OperationalError as exc:
        raise SystemExit(
            "Nao foi possivel conectar ao PostgreSQL. "
            "Suba o container com `docker compose up -d` antes de executar o agente.\n"
            f"Detalhes: {exc}"
        ) from exc

    agent = ItineraryAgent(force_invalid_first_try=args.forcar_falha_inicial)
    # Salva as visualizações do grafo com timestamp
    graph_path, mermaid_path = save_graph_artifacts(agent)
    user_request = args.pedido
    stream_events, result = agent.run_with_stream(user_request, args.data_viagem)

    # Salva o log da execução em arquivo JSON na pasta logs/
    logs_path = save_execution_log(user_request, stream_events, result)

    print(f"Grafo salvo em: {graph_path}")
    print(f"Mermaid salvo em: {mermaid_path}")
    print(f"Logs salvos em: {logs_path}")
    print()
    print("Destino escolhido:")
    print(result["local"])
    print()
    print("Data da viagem:")
    print(result["data_viagem"])
    print()
    print("Sugestoes de destino:")
    print(", ".join(result.get("destinos_sugeridos", [result["local"]])))
    print()
    print("Clima encontrado:")
    print(result["clima_encontrado"])
    print()
    print("Itinerario final:")
    print(result["itinerario"])
    print()
    print("Validacao:")
    print(result["feedback_validacao"])
