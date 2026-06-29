# 📊 AI Market Research Agent

Multi-agent market research system powered by **CrewAI**, **LangChain**, and **Streamlit**.

## Architecture

```
User → Streamlit UI → FastAPI → Celery (Redis) → CrewAI Crew
                                                      ├── Researcher Agent (Tavily search)
                                                      ├── Analyst Agent   (SWOT + math)
                                                      └── Writer Agent    (Markdown report)
                                                               ↓
                                                         RAG Pipeline (ChromaDB)
                                                               ↓
                                                         Email via SendGrid
```

## Quick Start

### Option A – Docker (recommended)
```bash
cp .env.example .env
# Fill in your API keys in .env

docker-compose up --build
# Streamlit UI: http://localhost:8501
# FastAPI docs: http://localhost:8000/docs
```

### Option B – Local development

**Prerequisites:** Python 3.11+, Redis running locally

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Configure environment
cp .env.example .env
# Edit .env with your keys

# 3. Start Redis
redis-server

# 4. Start FastAPI backend (terminal 1)
uvicorn api.main:app --port 8000 --reload

# 5. Start Celery worker (terminal 2)
celery -A tasks.celery_app.celery_app worker --loglevel=info

# 6. Start Streamlit (terminal 3)
streamlit run app.py
```

Open **http://localhost:8501**

## Required API Keys

| Key | Purpose | Get it |
|-----|---------|--------|
| `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` | LLM backbone | anthropic.com / platform.openai.com |
| `TAVILY_API_KEY` | Web search | tavily.com (free tier available) |
| `SENDGRID_API_KEY` | Email delivery | sendgrid.com (optional) |

## Project Structure

```
ai_market_research/
├── app.py                  ← Streamlit UI (main entry point)
├── api/main.py             ← FastAPI REST + SSE endpoints
├── agents/crew.py          ← CrewAI orchestration (3 agents)
├── tasks/celery_app.py     ← Async task queue
├── tools/
│   ├── search_tool.py      ← Tavily web search
│   └── math_tool.py        ← Safe Python math calculator
├── rag/pipeline.py         ← ChromaDB / Pinecone RAG
├── guardrails/validators.py← Loop detection, content safety
├── utils/email_sender.py   ← SendGrid email
├── config/
│   ├── settings.py         ← Pydantic settings from .env
│   └── llm_factory.py      ← Anthropic / OpenAI factory
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Features

- ✅ **3 Specialized Agents** – Researcher, Analyst, Writer in sequence
- ✅ **RAG Pipeline** – Upload PDFs/DOCX for private document context
- ✅ **Live Activity Log** – Real-time agent status via SSE + polling
- ✅ **Loop Guard** – Detects & aborts runaway agent loops
- ✅ **Math Tool** – Precise CAGR, % change, projections (no hallucinated numbers)
- ✅ **Async Processing** – Celery + Redis, non-blocking UI
- ✅ **Email Delivery** – Sends formatted HTML report via SendGrid
- ✅ **Dark UI** – Premium Streamlit frontend with DM Sans typography
- ✅ **Multi-provider** – Switch between Anthropic and OpenAI in .env

## Extending

**Add Pinecone instead of ChromaDB:**
```bash
VECTOR_STORE=pinecone
PINECONE_API_KEY=your-key
PINECONE_INDEX=market-research
```

**Add a 4th agent (e.g., Data Visualizer):**
```python
# In agents/crew.py, add:
visualizer = Agent(role="Data Visualization Expert", ...)
t4 = Task(description="Create a chart description...", agent=visualizer, context=[t3])
```

**Persist history to PostgreSQL:**
```python
# Add to tasks/celery_app.py after SUCCESS:
from utils.db import save_report
save_report(task_id, topic, report_markdown)
```
