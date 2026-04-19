# Agente de Itinerário Inteligente

### Participantes do grupo:
#### - Alex Pereira Maranhão
#### - Marcelo Barros de Azevedo Vieira
#### - Murilo Vieira Aguiar


Projeto final da disciplina de Agentes de IA utilizando `LangGraph`, `Python 3.13` e `uv`. O sistema planeja viagens integrando previsões climáticas em tempo real e auto-correção de roteiros.

## Principais Diferenciais

- **Detecção Inteligente de Destino**: O agente identifica automaticamente se o usuário informou uma cidade específica ou um desejo vago (ex: "litoral"), sugerindo a melhor opção sem necessidade de botões extras.
- **Alternância Dinâmica de Modelos**: Suporte nativo para **Ollama** (local) e **OpenAI** (cloud), configurável via `.env`.
- **Auditoria e Histórico**: Cada execução é única. O sistema salva logs JSON e imagens do grafo com timestamps em pastas separadas para rastreabilidade total.
- **Resiliência Climática**: Validação determinística que garante roteiros 100% indoor em dias de chuva/neve e prioriza atividades ao ar livre em dias de sol.
- **Gestão de Erros Amigável**: Informativos claros sobre limites técnicos, como a restrição de 15 dias para previsões meteorológicas gratuitas.

---

## Gerenciamento com UV

Este projeto utiliza o [**uv**](https://github.com/astral-sh/uv) para um gerenciamento de ambiente ultrarrápido e consistente.

**Comandos Essenciais:**
- `uv sync`: Prepara o ambiente virtual e instala todas as dependências.
- `uv run <comando>`: Executa scripts (CLI ou Streamlit) no contexto do projeto.

---

## Configuração e Execução

### 1. Preparação
```bash
cp .env.example .env
```
Configure o arquivo `.env` para escolher entre `MODELO_LOCAL=true` (Ollama) ou `false` (OpenAI + API Key).

### 2. Execução (Docker Compose)
A forma recomendada de rodar o projeto é via Docker, que já configura o banco de dados PostgreSQL.
```bash
docker compose up -d --build
```
- **Interface Web**: [http://localhost:8501](http://localhost:8501)
- **Logs de Auditoria**: Verifique a pasta `logs/` após cada execução.
- **Visualização do Fluxo**: Verifique a pasta `docs/` para ver o grafo daquela rodada.

## Demonstração em Vídeo

Para uma explicação detalhada sobre como configurar e utilizar a ferramenta, assista ao vídeo no link abaixo:

👉 [**Vídeo de Demonstração e Uso**](https://drive.google.com/file/d/1Gow7qGU_WHlc2HRzkSdWZLy6Z7btaaBO/view?usp=sharing)

---

## Interfaces Disponíveis

### Interface Web (Streamlit)
Ideal para demonstrações visuais. Permite digitar o destino, escolher a data e até **"Forçar falha inicial"** para observar o agente detectando um erro climático e refazendo o roteiro automaticamente.

### Linha de Comando (CLI)
Para execuções rápidas e automação:
```bash
uv run itinerario-cli "João Pessoa" --data-viagem 2026-04-25
```

---

## Estrutura do Projeto

- `src/agente_itinerario/`:
    - `graph.py`: Orquestração do LangGraph e definição dos nós.
    - `suggester.py`: Inteligência de identificação de destinos.
    - `weather.py`: Integração com Open-Meteo e geocodificação.
    - `planner.py`: Geração de roteiros via LLM.
    - `validator.py`: Lógica de verificação clima vs roteiro.
    - `persistence.py`: Gerenciamento de banco de dados e logs de auditoria.

---
*Desenvolvido para a disciplina de Agentes de IA - Especialização em IA Aplicada (IFG).*
