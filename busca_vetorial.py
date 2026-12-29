"""Busca por significado: embedding local (fastembed) + Postgres com pgvector.

Sem DATABASE_URL, sobe um Postgres embutido (pixeltable-pgserver) em .dados/pg,
sem Docker nem instalacao. Os textos nao saem da maquina.
"""
import json
import os
from functools import lru_cache
from pathlib import Path

import psycopg
from pgvector import Vector
from pgvector.psycopg import register_vector

os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

RAIZ = Path(__file__).parent
MODELO_EMBEDDING = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"


@lru_cache(maxsize=1)
def _modelo():
    from fastembed import TextEmbedding
    return TextEmbedding(MODELO_EMBEDDING, cache_dir=str(RAIZ / ".dados" / "modelos"))


def embeddings(textos: list[str]) -> list[Vector]:
    return [Vector(v) for v in _modelo().embed(textos)]


def url_banco() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    import pixeltable_pgserver
    pasta = RAIZ / ".dados" / "pg"
    pasta.parent.mkdir(exist_ok=True)
    return pixeltable_pgserver.get_server(str(pasta)).get_uri()


def conectar(url: str | None = None) -> psycopg.Connection:
    """Aplica o schema.sql e devolve a conexao pronta para vetores."""
    con = psycopg.connect(url or url_banco(), autocommit=True)
    con.execute((RAIZ / "schema.sql").read_text(encoding="utf-8"))
    register_vector(con)
    return con


def documentos_exemplo() -> list[dict]:
    return json.loads((RAIZ / "dados" / "documentos.json").read_text(encoding="utf-8"))


def indexar(con, clinica: str, documentos: list[dict]) -> None:
    """Grava ou atualiza cada trecho. Rodar de novo nao duplica."""
    vetores = embeddings([d["trecho"] for d in documentos])
    with con.cursor() as cur:
        cur.executemany(
            """INSERT INTO documentos (clinica, fonte, trecho, embedding)
               VALUES (%s, %s, %s, %s)
               ON CONFLICT (clinica, fonte)
               DO UPDATE SET trecho = EXCLUDED.trecho, embedding = EXCLUDED.embedding""",
            [(clinica, d["fonte"], d["trecho"], v) for d, v in zip(documentos, vetores)])


def buscar(con, clinica: str, pergunta: str, top: int = 3) -> list[dict]:
    vetor = embeddings([pergunta])[0]
    linhas = con.execute(
        """SELECT fonte, trecho, 1 - (embedding <=> %s) AS score
           FROM documentos WHERE clinica = %s
           ORDER BY embedding <=> %s LIMIT %s""", (vetor, clinica, vetor, top)).fetchall()
    return [{"fonte": f, "trecho": t, "score": float(s)} for f, t, s in linhas]
