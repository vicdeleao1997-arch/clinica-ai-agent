# clinica-ai-agent

AI agent for clinics on WhatsApp. It answers from clinic documents and cites the source, and it only books an appointment after a person approves.

**[Watch the 2-minute demo](https://github.com/vicdeleao1997-arch/clinica-ai-agent/releases/download/demo-2026-12-29/demo.mp4)** (real runs, captions in Portuguese, script in [DEMO.md](DEMO.md))

Portfolio project. The clinic, documents and patients are fictional.

## Problem
In a [North Clinic CRM study](https://www.northcrm.com.br/blog/tempo-de-resposta-leads-clinicas-estudo/), 39% of new contacts reached the clinic while it was closed (46,547 contacts, 66 clinics, July to November 2026). That is their number, not a result of this project.

## Architecture
```
Message -> FastAPI (validation 422, provider error 502, logs)
        -> LangGraph (state saved in SQLite, one thread per conversation)
             |- price question -> RAG: search -> model -> answer with source
             |- booking        -> check calendar -> PAUSE for human approval
             |                      approved -> booking is written
             |                      refused  -> human handoff
             '- anything else  -> human handoff
```
Retrieval and answering run as a real LangChain LCEL chain (`langchain-core`, pieces linked with `|` in `chain.py`). The pause is a LangGraph `interrupt`. State lives in the checkpointer, so another process can approve later. A primary key on the slot stops double booking.

## Results
Measured on 2026-12-29. Machine: Windows 11, Ryzen 7 5800X, 32 GB RAM, RTX 5060 Ti 8 GB, Python 3.12.

### Tests and evals
| What | Result | Command |
|---|---|---|
| Tests | 42 passed | `python -m pytest -q` |
| Evals | 50/50 | `python evals.py` |

The 50 evals cover 20 distinct cases; the rest are repeats. They check routing, approval and failover rules, not the quality of model text.

### Search, before and after
Same 40 questions, same 30 passages, k = 3. Command: `python medir_busca.py`. Raw data: [resultados/busca.json](resultados/busca.json).

| Search | Hit@1 | Hit@3 | Same words, hit@3 | Paraphrase, hit@3 | MRR@3 | Median time |
|---|---|---|---|---|---|---|
| Before: keyword | 20/40 | 25/40 | 20/20 | 5/20 | 0.55 | 0.2 ms |
| Before: keyword + TF vector | 20/40 | 22/40 | 19/20 | 3/20 | 0.525 | 5.51 ms |
| After: embeddings + pgvector | 27/40 | 33/40 | 20/20 | 13/20 | 0.738 | 4.56 ms |

Embeddings find more, mostly on paraphrases, and take longer than keyword search. They still miss 7 of 20 paraphrases. The questions were written for this project, so this is a small internal test, not a public benchmark.

Embedding: `paraphrase-multilingual-MiniLM-L12-v2`, on CPU through fastembed. Search is exact within each clinic, because an approximate index dropped correct passages when other clinics shared the table (covered by a regression test). Database: Postgres 16.15 with pgvector 0.8.7.

### Model calls
| Model | Calls | Median | p95 | Tokens in / out | Cost |
|---|---|---|---|---|---|
| Local model `qwen3:4b-instruct` (Ollama, GPU) | 10 | 112.8 ms | 183.4 ms | 667 / 129 | no price per token |
| Paid API `gpt-6-luna` | not measured yet | | | | |

Command: `python medir_modelo.py --local qwen3:4b-instruct`. Raw data: [resultados/modelo_local.json](resultados/modelo_local.json). One warm-up call runs first and is left out. With 10 calls, p95 is the slowest one.

## Targets
Not done and not measured:
- Measure 10 calls on the paid API: `python medir_modelo.py` with `OPENAI_API_KEY` set. Cost uses the [official price](https://platform.openai.com/docs/models/gpt-6-luna) read on 2026-12-29: US$ 0.10 per million input tokens and US$ 0.50 per million output tokens.
- Connect the official WhatsApp API. Messages arrive by HTTP or command line today.
- Connect a real calendar. Bookings go to a local SQLite table today.
- Require login on the approval endpoint.
- Put the gateway (budget, rate limit, failover) in front of the real model. It runs with simulated providers today.

## Run
Python 3.12. No Docker needed: Postgres with pgvector comes as a Python package.
```bash
python -m venv .venv
.venv/Scripts/activate        # Linux or macOS: source .venv/bin/activate
pip install -r requirements-dev.txt
python -m pytest -q           # first run downloads the embedding model (about 220 MB)
python evals.py
uvicorn main:app --reload     # POST /mensagem and POST /aprovacao
```
Optional settings:
- `BUSCA=pgvector`: the agent answers with embeddings. Default is keyword search on a short text.
- `DATABASE_URL`: use your own Postgres with pgvector.
- `OPENAI_API_KEY`: use the real model. Without it, answers are simulated and labelled as such.

The key is read only from the environment. Tests and evals never use it.

Cloud-ready: the Docker image reads the `PORT` injected by the cloud, exposes `/health` for health checks, and takes secrets from environment variables. `render.yaml` is a Render blueprint; the same image runs on Cloud Run, ECS/Fargate or Azure Container Apps. See [DEPLOY.md](DEPLOY.md).

## Files
- `main.py`: API
- `grafo.py`: LangGraph flow, human pause and command line
- `busca_vetorial.py`, `schema.sql`: embeddings and pgvector
- `modelo.py`, `medir_modelo.py`: model client and call measurement
- `medir_busca.py`, `dados/`: search measurement and its data
- `rag.py`, `chain.py`: chunking, keyword search and the LangChain LCEL RAG chain
- `render.yaml`, `DEPLOY.md`: cloud deploy blueprint and rules
- `supervisor.py`, `agent.py`, `gateway.py`: routing, first version of the booking agent, and the gateway
- `evals.py`, `test_*.py`: evals and tests
- `demo/gravar.py`: runs the demo commands and renders the video
