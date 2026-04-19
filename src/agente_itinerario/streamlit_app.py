from __future__ import annotations

from datetime import date
from pathlib import Path

import streamlit as st
from psycopg import OperationalError

from agente_itinerario.graph import ItineraryAgent
from agente_itinerario.persistence import ensure_schema, save_execution_log, save_graph_artifacts


def main() -> None:
    st.set_page_config(page_title="Agente de Itinerário Inteligente", layout="wide")
    st.title("Agente de Itinerário Inteligente")
    st.caption("LangGraph + Multi-Model (Ollama/OpenAI) + Open-Meteo + PostgreSQL")

    with st.sidebar:
        st.header("Entrada")
        pedido = st.text_area(
            "Pedido do usuário",
            value="Defina seu destino",
            height=120,
        )
        data_viagem = st.date_input("Data da viagem", value=date.today())
        forcar_falha = st.checkbox("Forçar falha inicial", value=False)
        executar = st.button("Executar agente", use_container_width=True)

    if not executar:
        st.info("Preencha o pedido, escolha a data da viagem e clique em 'Executar agente'.")
        return

    try:
        ensure_schema()
    except OperationalError as exc:
        st.error(
            "Não foi possível conectar ao PostgreSQL. "
            "Suba o container com `docker compose up -d` antes de usar a interface."
        )
        st.code(str(exc))
        return

    user_request = pedido
    agent = ItineraryAgent(force_invalid_first_try=forcar_falha)

    try:
        # Salva as visualizações do grafo com timestamp
        graph_path, mermaid_path = save_graph_artifacts(agent)
        stream_events, result = agent.run_with_stream(user_request, data_viagem.isoformat())
        # Salva o log da execução em arquivo JSON na pasta logs/
        log_file = save_execution_log(user_request, stream_events, result)
    except Exception as exc:
        msg = str(exc)
        if "15 dias no futuro" in msg or "fora do alcance" in msg:
            st.warning("📅 **Data fora do alcance da previsão**")
            st.info(msg)
        else:
            st.error("A execução do agente falhou.")
            st.code(msg)
        return

    st.subheader("Resumo")
    metric1, metric2, metric3, metric4 = st.columns(4)
    metric1.metric("Destino", result["local"])
    metric2.metric("Data", str(result["data_viagem"]))
    metric3.metric("Clima", result["clima_encontrado"])
    metric4.metric("Tentativas", str(result["tentativas"]))

    st.write(f"**Temperatura média:** {result['temperatura_c']:.1f} C")
    st.write(f"**Status:** {'Validado' if result['validado'] else 'Não validado'}")
    st.write("**Sugestões de destino:** " + ", ".join(result.get("destinos_sugeridos", [])))
    st.write("**Justificativa do destino:** " + result.get("justificativa_destino", ""))

    st.subheader("Itinerário final")
    st.text(result["itinerario"])

    st.subheader("Feedback do validador")
    st.write(result["feedback_validacao"])

    st.subheader("Eventos de execução")
    st.json(stream_events, expanded=False)

    st.subheader("Logs consolidados")
    for log_line in result.get("logs_execucao", []):
        st.code(log_line)

    st.subheader("Visualização do grafo")
    if Path(graph_path).exists():
        st.image(str(graph_path), caption="Grafo do agente", use_container_width=True)
    st.caption(f"Imagem: {graph_path}")
    st.caption(f"Mermaid: {mermaid_path}")
    st.caption(f"Log JSON: {log_file}")


if __name__ == "__main__":
    main()
