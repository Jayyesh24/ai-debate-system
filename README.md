# ⚖️ Multi-Agent AI Debate System

An autonomous debate platform where multiple LLM-powered agents argue opposing positions over configurable rounds, with a separate judge agent scoring the debate on coherence, evidence, persuasiveness, and overall winner.

Built with **Python · OpenAI API · Streamlit · Pydantic**

---

## Features

- **Multi-agent orchestration** — Pro and Con agents with configurable personas debate autonomously over N rounds
- **Structured JSON outputs** — all agent responses and judge verdicts are machine-readable Pydantic-validated JSON
- **Judge evaluation** — separate judge agent scores each side on coherence, evidence, persuasiveness, rebuttal quality, and overall performance
- **Live Streamlit UI** — watch the debate unfold in real-time, round by round
- **Transcript export** — download the full debate as plain text, JSON, or Markdown
- **Robust parsing** — multi-strategy JSON extraction with fallbacks for malformed model outputs
- **Persona injection** — customize each agent's debate style (e.g. "Formal policy expert", "Aggressive litigator")

---

## Project Structure

```
ai-debate-system/
├── config/
│   └── settings.py          # Centralized config, reads from .env
├── debate_engine/
│   ├── agent.py             # DebateAgent: argument generation
│   ├── judge.py             # JudgeAgent: verdict evaluation
│   ├── orchestrator.py      # DebateOrchestrator: lifecycle management
│   ├── prompts.py           # All prompt templates and builders
│   └── schemas.py           # Pydantic models (AgentResponse, JudgeVerdict, etc.)
├── ui/
│   └── app.py               # Streamlit frontend
├── utils/
│   ├── export.py            # txt / JSON / Markdown export
│   ├── openai_client.py     # OpenAI SDK wrapper with retry logic
│   └── parser.py            # Robust JSON extraction with fallbacks
├── .env.example
├── requirements.txt
└── README.md
```

---

## Quick Start

### 1. Clone & install

```bash
git clone https://github.com/YOUR_USERNAME/ai-debate-system.git
cd ai-debate-system
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
```

### 2. Set up environment

```bash
cp .env.example .env
# Edit .env and add your OpenAI API key
```

### 3. Run

```bash
streamlit run ui/app.py
```

Open [http://localhost:8501](http://localhost:8501) in your browser.

---

## Usage

1. Enter a debate topic (e.g. *"AI will do more harm than good to society"*)
2. Choose number of rounds (1–6) and model
3. Optionally set personas for each agent
4. Click **Start Debate** and watch the agents argue in real-time
5. View the judge's verdict, scores, and reasoning
6. Export the full transcript in your preferred format

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | — | Required. Your OpenAI API key |
| `DEFAULT_MODEL` | `gpt-4o-mini` | Model used for agents and judge |
| `DEFAULT_TEMPERATURE` | `0.8` | Creativity of agent responses |
| `MAX_ROUNDS` | `6` | Maximum rounds allowed in UI |
| `REQUEST_TIMEOUT` | `60` | Seconds before API timeout |

---

## Architecture & Data Flow

```
User Input (topic, rounds, personas)
        │
        ▼
DebateOrchestrator
        │
        ├─► Round 1
        │     ├─► ProAgent.argue()  ──► OpenAI API ──► parse_agent_response() ──► AgentResponse
        │     └─► ConAgent.argue()  ──► OpenAI API ──► parse_agent_response() ──► AgentResponse
        │              (sees Pro's argument in history)
        │
        ├─► Round 2 ... Round N  (same pattern)
        │
        └─► JudgeAgent.evaluate()  ──► OpenAI API ──► parse_judge_verdict() ──► JudgeVerdict
                        │
                        ▼
                  DebateState (complete)
                        │
                 Streamlit renders verdict + export
```

Each agent call returns structured JSON that is validated by Pydantic schemas before being stored in `DebateState`. The orchestrator yields events for real-time UI updates.

---

## Stretch Features (Ideas)

1. **Debate history persistence** — save past debates to SQLite and browse them
2. **Side-by-side score chart** — Plotly bar chart comparing agent scores visually
3. **Multi-agent mode** — 3+ agents with a moderator managing turn order
4. **Configurable judging rubric** — let users weight scoring criteria
5. **Streaming responses** — stream each agent's response token-by-token for more live feel

---

## Resume / Interview Talking Points

- Designed autonomous multi-agent orchestration pipeline with clean separation of concerns across agent, judge, and orchestrator layers
- Implemented structured LLM interaction using prompt templates that enforce JSON output, validated by Pydantic models
- Engineered robust JSON parsing with multi-strategy fallback (direct parse → strip fences → regex extraction → safe defaults)
- Built real-time Streamlit frontend with live round-by-round visualization and multi-format transcript export
- Applied retry logic and error isolation to ensure resilience against OpenAI API transient failures

---

## License

MIT
