# clinica-ai-agent

AI agent for clinics on WhatsApp: answers patients 24/7 with RAG over clinic documents, books appointments with human approval, and proves quality with measured evals. Portfolio project and MAYAA Studio product base.

## Problem
39% of clinic contacts arrive while the clinic is closed (North Clinic CRM study, 46,547 contacts). Unanswered patients book elsewhere.

## What exists today
- `main.py` FastAPI API with validation (422) and provider error handling (502)
- `rag.py` chunking, keyword search and cosine similarity (embeddings + pgvector next)
- `agent.py` booking agent: explicit state, tools, loop limit, human approval before confirming
- `evals.py` measured evals, run before trusting a change
- `Dockerfile` runs the same anywhere

## Metrics (measured)
- Evals: 3/3 initial cases passing, run 2026-12-28 with `python3 evals.py`. Target: 50 golden cases. Target is not a result.
- Tests: validation and agent tests in `test_main.py`.

## Run
```bash
docker build -t clinica-ai-agent .
docker run -p 8000:8000 clinica-ai-agent
# or locally
pip install -r requirements.txt
uvicorn main:app --reload
python3 evals.py
```

## Roadmap
Embeddings + pgvector, LangGraph, WhatsApp official API, calendar/CRM via MCP, cost per conversation measured.
