"""API do agente da clinica (FastAPI + Pydantic): validar, logar, tratar erro."""
import logging
import time

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from modelo import chamar_modelo_real, tem_chave

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger("clinica")

app = FastAPI(title="clinica-ai-agent")


class Pergunta(BaseModel):
    pergunta: str = Field(min_length=3, max_length=2000)
    temperatura: float = Field(default=0.2, ge=0.0, le=2.0)


class Resposta(BaseModel):
    resposta: str
    tempo_ms: int


def chamar_modelo(pergunta: str, temperatura: float) -> str:
    """Modelo real com OPENAI_API_KEY no ambiente; sem chave, resposta simulada."""
    if tem_chave():
        return chamar_modelo_real(pergunta, temperatura)
    if "erro" in pergunta.lower():
        raise RuntimeError("provedor indisponível (simulado)")
    return f"[resposta simulada, temp={temperatura}] Você perguntou: {pergunta}"


@app.get("/saude")
def saude() -> dict:
    return {"ok": True}


@app.post("/perguntar", response_model=Resposta)
def perguntar(dados: Pergunta) -> Resposta:
    inicio = time.time()
    log.info("pergunta recebida: %s", dados.pergunta[:80])
    try:
        texto = chamar_modelo(dados.pergunta, dados.temperatura)
    except RuntimeError as exc:
        log.exception("falha no provedor")
        raise HTTPException(status_code=502, detail="Provedor de IA indisponível") from exc
    tempo_ms = int((time.time() - inicio) * 1000)
    log.info("resposta em %d ms", tempo_ms)
    return Resposta(resposta=texto, tempo_ms=tempo_ms)
