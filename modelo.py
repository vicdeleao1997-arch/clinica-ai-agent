"""Chamada real ao modelo quando OPENAI_API_KEY existe no ambiente.

Sem chave, cai para stub explicito. A chave so e lida do ambiente: nunca
aparece em log, em mensagem de erro nem em argumento de comando.

Variaveis: OPENAI_API_KEY, MODELO (padrao gpt-6-luna) e MODELO_URL
(padrao API da OpenAI; aceita servidor local compativel, como o Ollama).
"""
import json
import os
import urllib.error
import urllib.request
from dataclasses import dataclass

URL_OPENAI = "https://api.openai.com/v1"
MODELO_PADRAO = "gpt-6-luna"

# US$ por 1 milhao de tokens (entrada, entrada em cache, saida), tarifa Standard.
# Fonte: https://platform.openai.com/docs/pricing e paginas de cada modelo.
PRECO_LIDO_EM = "2026-12-29"
PRECOS = {
    "gpt-6-luna": (0.10, 0.01, 0.50),
    "gpt-4o-mini": (0.15, 0.075, 0.60),  # a OpenAI desliga em 14/01/2027
}


@dataclass
class Chamada:
    texto: str
    tokens_entrada: int
    tokens_cache: int
    tokens_saida: int
    modelo: str


def tem_chave() -> bool:
    return bool(os.environ.get("OPENAI_API_KEY"))


def chamar(prompt: str, temperatura: float | None = None) -> Chamada:
    """Uma chamada real. Qualquer falha vira RuntimeError sem dados da chave."""
    url = os.environ.get("MODELO_URL", URL_OPENAI).rstrip("/")
    modelo = os.environ.get("MODELO", MODELO_PADRAO)
    chave = os.environ.get("OPENAI_API_KEY")
    if not chave and url == URL_OPENAI:
        raise RuntimeError("OPENAI_API_KEY ausente no ambiente")
    corpo = {"model": modelo, "messages": [{"role": "user", "content": prompt}]}
    if url == URL_OPENAI and modelo.startswith("gpt-6"):
        corpo["reasoning_effort"] = "none"  # resposta curta: nao paga raciocinio
        corpo["max_completion_tokens"] = 300  # teto de gasto por chamada
    if temperatura is not None:
        corpo["temperature"] = temperatura
    cabecalhos = {"Content-Type": "application/json"}
    # A chave da OpenAI so viaja para a OpenAI, nunca para um MODELO_URL trocado.
    if url == URL_OPENAI:
        cabecalhos["Authorization"] = f"Bearer {chave}"
    req = urllib.request.Request(f"{url}/chat/completions",
                                 data=json.dumps(corpo).encode(), headers=cabecalhos)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            dados = json.load(r)
    except urllib.error.HTTPError as exc:
        raise RuntimeError(f"provedor respondeu HTTP {exc.code}") from None
    except (urllib.error.URLError, TimeoutError, ValueError) as exc:
        raise RuntimeError(f"falha ao chamar o provedor: {type(exc).__name__}") from None
    uso = dados.get("usage") or {}
    return Chamada(
        texto=dados["choices"][0]["message"]["content"],
        tokens_entrada=uso.get("prompt_tokens", 0),
        tokens_cache=(uso.get("prompt_tokens_details") or {}).get("cached_tokens", 0),
        tokens_saida=uso.get("completion_tokens", 0),
        modelo=dados.get("model", modelo))


def custo_usd(c: Chamada, modelo: str) -> float | None:
    """Custo pela tabela oficial. None quando o modelo nao esta na tabela."""
    if modelo not in PRECOS:
        return None
    entrada, cache, saida = PRECOS[modelo]
    return ((c.tokens_entrada - c.tokens_cache) * entrada
            + c.tokens_cache * cache + c.tokens_saida * saida) / 1_000_000


def chamar_modelo_real(prompt: str, temperatura: float | None = None) -> str:
    """Texto do modelo, ou stub explicito quando nao ha chave."""
    if not tem_chave() and "MODELO_URL" not in os.environ:
        return "[stub sem OPENAI_API_KEY] " + prompt[:120]
    return chamar(prompt, temperatura).texto
