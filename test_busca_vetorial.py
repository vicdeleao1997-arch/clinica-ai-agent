"""Embedding real e pgvector real, com o schema.sql do repo."""
import json

import numpy as np
import pytest

import busca_vetorial as bv
import medir_busca


@pytest.fixture(scope="module")
def con():
    con = bv.conectar()
    yield con
    con.execute("DELETE FROM documentos WHERE clinica LIKE 'teste-%'")
    con.close()


def test_acha_por_significado_sem_palavra_em_comum(con):
    bv.indexar(con, "teste-a", bv.documentos_exemplo())
    fontes = [x["fonte"] for x in bv.buscar(con, "teste-a", "onde deixo o carro?")]
    assert "estacionamento" in fontes


def test_uma_clinica_nao_ve_documento_da_outra(con):
    bv.indexar(con, "teste-b", [{"fonte": "segredo", "trecho": "A consulta custa 999 reais."}])
    achados = bv.buscar(con, "teste-a", "quanto custa a consulta?", top=30)
    assert achados and "segredo" not in [x["fonte"] for x in achados]


def test_indexar_de_novo_atualiza_sem_duplicar(con):
    for preco in ("100", "120"):
        bv.indexar(con, "teste-c", [{"fonte": "preco", "trecho": f"Custa {preco} reais."}])
    linhas = con.execute("SELECT trecho FROM documentos WHERE clinica = 'teste-c'").fetchall()
    assert linhas == [("Custa 120 reais.",)]


def test_conjunto_de_perguntas_valido():
    perguntas = json.loads((bv.RAIZ / "dados/perguntas.json").read_text(encoding="utf-8"))
    fontes = {d["fonte"] for d in bv.documentos_exemplo()}
    assert len(perguntas) == 40 and {p["fonte"] for p in perguntas} <= fontes


def test_pgvector_nao_fica_atras_da_busca_antiga():
    r = medir_busca.main()
    depois = r["depois_pgvector"]["total"]["acerto_3"]
    assert depois >= r["antes_palavra_chave"]["total"]["acerto_3"]
    assert depois >= r["antes_hibrida_tf"]["total"]["acerto_3"]


def test_busca_igual_ao_calculo_exato_com_varias_clinicas(con):
    """Regressao: com HNSW, trechos de outras clinicas tiravam o certo do top 3."""
    docs = bv.documentos_exemplo()
    for i in range(4):
        bv.indexar(con, f"teste-vizinha-{i}", docs)
    bv.indexar(con, "teste-a", docs)
    perguntas = json.loads((bv.RAIZ / "dados/perguntas.json").read_text(encoding="utf-8"))
    matriz = np.array([v.to_list() for v in bv.embeddings([d["trecho"] for d in docs])])
    matriz /= np.linalg.norm(matriz, axis=1, keepdims=True)
    for p in perguntas:
        vetor = np.array(bv.embeddings([p["pergunta"]])[0].to_list())
        exato = [docs[i]["fonte"] for i in np.argsort(-(matriz @ vetor))[:3]]
        assert [x["fonte"] for x in bv.buscar(con, "teste-a", p["pergunta"])] == exato
