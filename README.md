# clinica-ai-agent

AI agent for clinics on WhatsApp. Answers patients 24/7 with RAG over clinic documents, books appointments only with human approval, controls model cost through a gateway, and proves quality with measured evals.

Portfolio project and product base for MAYAA Studio.

## Problem
39% of clinic contacts arrive while the clinic is closed (North Clinic CRM study, 46,547 contacts, 66 clinics). Unanswered patients book elsewhere.

## Architecture
```
WhatsApp -> FastAPI (validation 422, provider error 502, logs, latency)
         -> Supervisor (routes each message)
              |- price question -> RAG chain (chunking, retrieval, citation)
              |- booking        -> Agent (state, tools, loop limit,
              |                          human approval before confirming)
              '- anything else  -> Human handoff
         -> LLM Gateway (daily budget, rate limit, provider failover)
         -> Evals (golden dataset, measured before shipping)
```

LangChain pattern: prompt, retriever and model as a chain (`chain.py`).
LangGraph pattern: stateful flow with decision and human pause (`agent.py`, `supervisor.py`).

## Files
- `main.py` FastAPI API with Pydantic validation and provider error handling
- `rag.py` chunking, keyword retrieval, cosine similarity
- `chain.py` RAG chain returning answer, source and cited excerpt
- `agent.py` booking agent: explicit state, tools, loop limit, human approval
- `supervisor.py` routes to RAG, booking agent or human
- `gateway.py` LLM gateway: daily budget, per-minute limit, failover
- `evals.py` measured evals over a golden dataset
- `test_main.py` 11 tests: API, RAG, agent, gateway, supervisor, citations

## Metrics (measured, not promised)
- Tests: 11 passing, run 2026-12-29 with `pytest -q`
- Evals: 50/50 golden cases, run 2026-12-29 with `python3 evals.py`

## Run
```bash
pip install -r requirements.txt
uvicorn main:app --reload
python3 evals.py
python3 supervisor.py
# or
docker build -t clinica-ai-agent .
docker run -p 8000:8000 clinica-ai-agent
```

## Honest limits
WhatsApp is a stub today. `modelo.py` calls a real model when OPENAI_API_KEY is set, explicit stub otherwise. Embeddings are TF vectors with hybrid search today; `schema.sql` is the pgvector design for production. Next: LangGraph runtime, WhatsApp official API, calendar/CRM via MCP.
