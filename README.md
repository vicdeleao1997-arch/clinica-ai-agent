# clinica-ai-agent

Production AI agent for clinics on WhatsApp: answers patients 24/7 with RAG over clinic documents, books appointments with human approval, and proves quality with measured evals.

## Problem
39% of clinic contacts arrive while the clinic is closed. Unanswered patients book elsewhere.

## Architecture
WhatsApp (official API) → FastAPI (422/502 validation) → LangGraph agent
(understand → RAG search → decide → human approval → book)
→ pgvector → calendar/CRM via MCP. Logs, tracing, cache, rate limits.

## Metrics
Coming in week 4: golden dataset accuracy + cost per conversation.

## Run
```bash
pip install fastapi uvicorn pydantic
uvicorn main:app --reload
```
