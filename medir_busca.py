"""Antes e depois da busca: mesmas 40 perguntas, mesmos 30 trechos, mesmo k.

antes  = palavra-chave e hibrida com vetor TF (rag.py)
depois = embedding multilingue + pgvector (busca_vetorial.py)
"""
import json
import platform
import statistics
import time
from datetime import datetime
from pathlib import Path

import busca_vetorial
import rag

RAIZ = Path(__file__).parent
K = 3


def avaliar(buscar, perguntas: list[dict]) -> dict:
    """buscar(pergunta) devolve a lista de fontes, da melhor para a pior."""
    posicoes, tempos, erros = [], [], []
    for p in perguntas:
        inicio = time.perf_counter()
        fontes = buscar(p["pergunta"])
        tempos.append((time.perf_counter() - inicio) * 1000)
        posicoes.append(fontes.index(p["fonte"]) + 1 if p["fonte"] in fontes else 0)
        if not posicoes[-1]:
            erros.append(p["pergunta"])

    def resumo(ids):
        n = len(ids)
        return {"n": n, "acerto_1": sum(posicoes[i] == 1 for i in ids),
                f"acerto_{K}": sum(posicoes[i] > 0 for i in ids),
                f"mrr_{K}": round(sum(1 / posicoes[i] for i in ids if posicoes[i]) / n, 3)}

    todos = range(len(perguntas))
    return {"total": resumo(list(todos)),
            **{t: resumo([i for i in todos if perguntas[i]["tipo"] == t])
               for t in ("literal", "parafrase")},
            "mediana_ms": round(statistics.median(tempos), 2), "fora_do_top": erros}


def main() -> dict:
    docs = busca_vetorial.documentos_exemplo()
    perguntas = json.loads((RAIZ / "dados" / "perguntas.json").read_text(encoding="utf-8"))
    trechos = [d["trecho"] for d in docs]
    fonte = {d["trecho"]: d["fonte"] for d in docs}
    con = busca_vetorial.conectar()
    busca_vetorial.indexar(con, "medicao", docs)
    busca_vetorial.buscar(con, "medicao", "aquecimento", K)
    r = {
        "quando": datetime.now().astimezone().isoformat(timespec="seconds"),
        "maquina": platform.platform(), "k": K, "trechos": len(docs),
        "embedding": busca_vetorial.MODELO_EMBEDDING,
        "postgres": con.execute("SHOW server_version").fetchone()[0],
        "pgvector": con.execute(
            "SELECT extversion FROM pg_extension WHERE extname = 'vector'").fetchone()[0],
        "antes_palavra_chave": avaliar(
            lambda q: [fonte[t] for t in rag.buscar(q, trechos, K)], perguntas),
        "antes_hibrida_tf": avaliar(
            lambda q: [fonte[t] for t in rag.buscar_hibrido(q, trechos, K)], perguntas),
        "depois_pgvector": avaliar(
            lambda q: [x["fonte"] for x in busca_vetorial.buscar(con, "medicao", q, K)], perguntas),
    }
    con.close()
    return r


if __name__ == "__main__":
    r = main()
    destino = RAIZ / "resultados" / "busca.json"
    destino.parent.mkdir(exist_ok=True)
    destino.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"k={K} | {r['trechos']} trechos | Postgres {r['postgres']} | pgvector {r['pgvector']}")
    print(f"{'':20}{'acerto@1':>10}{'acerto@3':>10}{'literal':>10}{'parafrase':>11}{'MRR@3':>8}{'mediana':>10}")
    for nome in ("antes_palavra_chave", "antes_hibrida_tf", "depois_pgvector"):
        x = r[nome]
        t, chave = x["total"], f"acerto_{K}"
        print(f"{nome:20}{t['acerto_1']:>7}/40{t[chave]:>7}/40{x['literal'][chave]:>7}/20"
              f"{x['parafrase'][chave]:>8}/20{t[f'mrr_{K}']:>8}{x['mediana_ms']:>7} ms")
