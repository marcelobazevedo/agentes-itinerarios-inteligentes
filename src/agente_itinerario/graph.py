from __future__ import annotations

from datetime import date
from pathlib import Path
from typing import Any

from graphviz import Digraph
from langgraph.graph import END, START, StateGraph

from agente_itinerario.persistence import save_run
from agente_itinerario.planner import build_itinerary
from agente_itinerario.state import AgentState
from agente_itinerario.suggester import suggest_destination
from agente_itinerario.validator import validate_itinerary
from agente_itinerario.weather import fetch_weather


class ItineraryAgent:
    """
    Agente responsável por coordenar o fluxo de criação de itinerários de viagem.
    Utiliza LangGraph para gerenciar os estados e as transições entre os nós.
    """
    def __init__(self, force_invalid_first_try: bool = False):
        self.force_invalid_first_try = force_invalid_first_try
        # Compila o grafo definido na classe
        self.graph = self._build_graph().compile()

    def _log(self, state: AgentState, message: str) -> list[str]:
        return [*state.get("logs_execucao", []), message]

    def suggester_node(self, state: AgentState) -> AgentState:
        """
        Nó Sugeridor: Analisa o pedido do usuário e decide o destino final.
        Se o usuário já informou um destino, ele é preservado. Caso contrário, um é sugerido via LLM.
        """
        suggestion = suggest_destination(state["pedido_usuario"])
        log = (
            f"[Sugeridor] Destino escolhido: {suggestion['local']} | "
            f"Sugestoes: {', '.join(suggestion['destinos_sugeridos'])}"
        )
        return {
            "local": str(suggestion["local"]),
            "destinos_sugeridos": list(suggestion["destinos_sugeridos"]),
            "justificativa_destino": str(suggestion["justificativa_destino"]),
            "destino_informado": bool(suggestion["destino_informado"]),
            "logs_execucao": self._log(state, log),
        }

    def researcher_node(self, state: AgentState) -> AgentState:
        """
        Nó Pesquisador: Resolve as coordenadas geográficas do destino e
        consulta a API de clima para a data da viagem.
        """
        weather = fetch_weather(state["local"], state["data_viagem"])
        log = (
            f"[Pesquisador] Local resolvido: {weather.local_resolvido} | "
            f"Data: {weather.data_viagem} | "
            f"Clima: {weather.clima_encontrado} | Temp media: {weather.temperatura_c} C"
        )
        return {
            "local": weather.local_resolvido,
            "data_viagem": weather.data_viagem,
            "latitude": weather.latitude,
            "longitude": weather.longitude,
            "weather_code": weather.weather_code,
            "temperatura_c": weather.temperatura_c,
            "is_day": weather.is_day,
            "clima_encontrado": weather.clima_encontrado,
            "indoor_obrigatorio": weather.indoor_obrigatorio,
            "logs_execucao": self._log(state, log),
        }

    def planner_node(self, state: AgentState) -> AgentState:
        """
        Nó Planejador: Cria o roteiro detalhado (manhã, tarde, noite)
        utilizando LLM, considerando as condições climáticas recebidas.
        """
        next_attempt = state.get("tentativas", 0) + 1
        itinerary = build_itinerary(
            {**state, "tentativas": next_attempt},
            force_invalid_first_try=self.force_invalid_first_try,
        )
        log = f"[Planejador] Tentativa {next_attempt} gerou roteiro."
        return {
            "tentativas": next_attempt,
            "itinerario": itinerary,
            "logs_execucao": self._log(state, log),
        }

    def validator_node(self, state: AgentState) -> AgentState:
        """
        Nó Validador: Verifica se o roteiro gerado respeita as restrições climáticas.
        (ex: se estiver chovendo, o roteiro não deve ter atividades ao ar livre).
        """
        validado, feedback = validate_itinerary(state)
        log = (
            f"[Validador] Tentativa {state['tentativas']} "
            f"{'aprovada' if validado else 'reprovada'}: {feedback}"
        )
        return {
            "validado": validado,
            "feedback_validacao": feedback,
            "logs_execucao": self._log(state, log),
        }

    def route_after_validation(self, state: AgentState) -> str:
        """
        Lógica Condicional: Define o próximo passo após a validação.
        - Se validado: segue para persistência.
        - Se inválido e < 3 tentativas: volta para o planejador.
        - Se inválido mas atingiu 3 tentativas: segue para persistência (limite de loop).
        """
        if state["validado"]:
            return "persist"
        if state["tentativas"] >= 3:
            return "persist"
        return "planner"

    def persistence_node(self, state: AgentState) -> AgentState:
        """
        Nó de Persistência: Salva o estado final da execução no banco de dados PostgreSQL.
        """
        session_id = (
            state["local"]
            .lower()
            .replace(",", "")
            .replace(" ", "-")
        )
        save_run(session_id=session_id, state=state)
        log = "[Persistencia] Execucao salva no PostgreSQL."
        return {"logs_execucao": self._log(state, log)}

    def _build_graph(self) -> StateGraph:
        """
        Constrói a estrutura do grafo com nós, arestas e lógica condicional.
        """
        workflow = StateGraph(AgentState)

        # Adição dos nós ao grafo
        workflow.add_node("suggester", self.suggester_node)
        workflow.add_node("researcher", self.researcher_node)
        workflow.add_node("planner", self.planner_node)
        workflow.add_node("validator", self.validator_node)
        workflow.add_node("persist", self.persistence_node)

        # Definição das arestas sequenciais iniciais
        workflow.add_edge(START, "suggester")
        workflow.add_edge("suggester", "researcher")
        workflow.add_edge("researcher", "planner")
        workflow.add_edge("planner", "validator")

        # Configuração da lógica condicional de loop (Validador -> Planejador ou Persistência)
        workflow.add_conditional_edges(
            "validator",
            self.route_after_validation,
            {
                "planner": "planner",
                "persist": "persist",
            },
        )

        workflow.add_edge("persist", END)
        return workflow

    def invoke(self, user_request: str, travel_date: date | str) -> AgentState:
        initial_state: AgentState = {
            "pedido_usuario": user_request,
            "data_viagem": travel_date,
            "tentativas": 0,
            "logs_execucao": [],
            "feedback_validacao": "Sem feedback anterior.",
        }
        return self.graph.invoke(initial_state)

    def stream(self, user_request: str, travel_date: date | str) -> list[dict[str, Any]]:
        initial_state: AgentState = {
            "pedido_usuario": user_request,
            "data_viagem": travel_date,
            "tentativas": 0,
            "logs_execucao": [],
            "feedback_validacao": "Sem feedback anterior.",
        }
        return list(self.graph.stream(initial_state, stream_mode="updates"))

    def run_with_stream(
        self,
        user_request: str,
        travel_date: date | str,
    ) -> tuple[list[dict[str, Any]], AgentState]:
        initial_state: AgentState = {
            "pedido_usuario": user_request,
            "data_viagem": travel_date,
            "tentativas": 0,
            "logs_execucao": [],
            "feedback_validacao": "Sem feedback anterior.",
        }
        updates = list(self.graph.stream(initial_state, stream_mode="updates"))
        merged_state: AgentState = dict(initial_state)
        for event in updates:
            for node_update in event.values():
                merged_state.update(node_update)
        return updates, merged_state

    def save_graph_mermaid(self, path: str | Path) -> Path:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(self.graph.get_graph().draw_mermaid(), encoding="utf-8")
        return output_path

    def save_graph_image(self, path: str | Path) -> Path:
        output_path = Path(path)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        target_format = output_path.suffix.removeprefix(".") or "png"
        render_base = output_path.with_suffix("")

        dot = Digraph("agente_itinerario", format=target_format)
        dot.attr(rankdir="LR")
        dot.attr("node", shape="box", style="rounded,filled", fillcolor="#eef6ff", color="#7aa2f7")

        dot.node("start", "Inicio")
        dot.node("suggester", "Sugeridor")
        dot.node("researcher", "Pesquisador")
        dot.node("planner", "Planejador")
        dot.node("validator", "Validador")
        dot.node("persist", "Persistencia")
        dot.node("end", "Fim")

        dot.edge("start", "suggester")
        dot.edge("suggester", "researcher")
        dot.edge("researcher", "planner")
        dot.edge("planner", "validator")
        dot.edge("validator", "planner", label="revisar")
        dot.edge("validator", "persist", label="validado ou 3 tentativas")
        dot.edge("persist", "end")

        rendered_path = Path(dot.render(filename=render_base.name, directory=render_base.parent, cleanup=True))
        return rendered_path
