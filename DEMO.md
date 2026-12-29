# Demo de 2 minutos

Vídeo: https://github.com/vicdeleao1997-arch/clinica-ai-agent/releases/download/demo-2026-12-29/demo.mp4

Os comandos abaixo rodam de verdade durante a gravação (`python demo/gravar.py`).
O vídeo encurta as esperas e mostra na tela o tempo real de cada comando.

1. `python supervisor.py`: preço vai para o RAG com fonte, agendar aguarda aprovação, o resto vai para humano.
2. `python medir_busca.py`: busca antiga contra embedding com pgvector, nas mesmas 40 perguntas.
3. `python grafo.py enviar c1 "quero agendar sábado às 10h"`: o LangGraph para antes de reservar.
4. `python grafo.py aprovar c1`: outro processo retoma e grava a reserva.
5. `python grafo.py enviar c2 "quero agendar terça às 9h"` e `python grafo.py recusar c2`: recusado não reserva.
6. `python gateway.py`: modelo A cai, B responde, gasto registrado (provedores simulados).
7. `python medir_modelo.py --local qwen3:4b-instruct`: 10 chamadas em modelo local.
8. `python evals.py`: acerto no conjunto dourado.
9. `python -m pytest -q`: testes verdes.
