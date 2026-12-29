"""Mede N chamadas reais: tempo (mediana e p95), tokens e custo.

Com a chave no ambiente:  python medir_modelo.py
Modelo local (gratis):    python medir_modelo.py --local qwen3:4b-instruct
Grava em resultados/, sem guardar a chave.
"""
import argparse
import json
import math
import os
import platform
import statistics
import sys
import time
from datetime import datetime
from pathlib import Path

import modelo
from chain import DOC_CLINICA, prompt

PERGUNTAS = [
    "quanto custa a consulta?", "voces atendem sabado?", "aceita pix?",
    "que horas abre?", "posso pagar com cartao?", "atende domingo?",
    "ate que horas funciona?", "qual o valor da consulta?",
    "aceita dinheiro?", "quais dias voces atendem?",
]


def p95(valores: list[float]) -> float:
    """Posto mais proximo: com 10 chamadas, e a mais lenta."""
    return sorted(valores)[math.ceil(0.95 * len(valores)) - 1]


def medir(n: int) -> dict:
    nome = os.environ.get("MODELO", modelo.MODELO_PADRAO)
    linhas = []
    for i in range(n):
        pergunta = PERGUNTAS[i % len(PERGUNTAS)]
        inicio = time.perf_counter()
        c = modelo.chamar(prompt(pergunta, DOC_CLINICA))
        ms = (time.perf_counter() - inicio) * 1000
        linhas.append({"pergunta": pergunta, "resposta": c.texto, "ms": round(ms, 1),
                       "tokens_entrada": c.tokens_entrada, "tokens_cache": c.tokens_cache,
                       "tokens_saida": c.tokens_saida, "custo_usd": modelo.custo_usd(c, nome)})
    tempos = [x["ms"] for x in linhas]
    custos = [x["custo_usd"] for x in linhas]
    return {
        "quando": datetime.now().astimezone().isoformat(timespec="seconds"),
        "modelo": nome, "chamadas": n, "maquina": platform.platform(),
        "mediana_ms": round(statistics.median(tempos), 1), "p95_ms": round(p95(tempos), 1),
        "tokens_entrada": sum(x["tokens_entrada"] for x in linhas),
        "tokens_saida": sum(x["tokens_saida"] for x in linhas),
        "custo_total_usd": None if None in custos else round(sum(custos), 8),
        "preco_lido_em": modelo.PRECO_LIDO_EM, "linhas": linhas}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--chamadas", type=int, default=10)
    ap.add_argument("--local", metavar="MODELO", help="mede um modelo do Ollama nesta maquina")
    args = ap.parse_args()
    if args.local:
        os.environ["MODELO"] = args.local
        os.environ["MODELO_URL"] = "http://127.0.0.1:11434/v1"
    elif not modelo.tem_chave():
        print("OPENAI_API_KEY ausente no ambiente: nada foi medido.", file=sys.stderr)
        return 2
    try:
        if args.local:  # carregar o modelo na placa nao conta como chamada
            inicio = time.perf_counter()
            modelo.chamar("oi")
            aquecimento = round((time.perf_counter() - inicio) * 1000, 1)
        r = medir(args.chamadas)
    except RuntimeError as exc:
        print(f"Medicao interrompida: {exc}", file=sys.stderr)
        return 1
    r["tipo"] = "modelo local" if args.local else "API paga"
    if args.local:
        r["aquecimento_ms"] = aquecimento
    pasta = Path("resultados")
    pasta.mkdir(exist_ok=True)
    destino = pasta / ("modelo_local.json" if args.local else "modelo_api.json")
    destino.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    custo = "sem preco por token" if r["custo_total_usd"] is None else f"US$ {r['custo_total_usd']:.6f}"
    print(f"{r['tipo']}: {r['modelo']} | {r['chamadas']} chamadas | mediana {r['mediana_ms']} ms | "
          f"p95 {r['p95_ms']} ms | tokens {r['tokens_entrada']} entrada, {r['tokens_saida']} saida | {custo}")
    print(f"gravado em {destino.as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
