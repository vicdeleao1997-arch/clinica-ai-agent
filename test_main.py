from fastapi.testclient import TestClient

from main import app

cliente = TestClient(app)


def test_saude():
    r = cliente.get("/saude")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_pergunta_valida():
    r = cliente.post("/perguntar", json={"pergunta": "O que é RAG?"})
    assert r.status_code == 200
    assert "RAG" in r.json()["resposta"]


def test_pergunta_curta_rejeitada():
    r = cliente.post("/perguntar", json={"pergunta": "oi"})
    assert r.status_code == 422


def test_temperatura_invalida():
    r = cliente.post("/perguntar", json={"pergunta": "quanto custa?", "temperatura": 3.0})
    assert r.status_code == 422


def test_chunking_e_busca():
    from rag import chunk_text, buscar
    doc = "Consulta custa R$ 250.\n\n" + " ".join(["palavra"] * 300)
    chunks = chunk_text(doc)
    assert len(chunks) >= 2
    assert "R$ 250" in buscar("quanto custa a consulta?", chunks)[0]


def test_cosseno():
    from rag import cosseno
    assert cosseno([1, 0], [1, 0]) == 1.0
    assert cosseno([1, 0], [0, 1]) == 0.0


def test_agente_propoe_e_humano_aprova():
    from agent import Estado, aprovar, propor_horario

    e = Estado(paciente="Ana", dia="sabado", hora="10h")
    e = propor_horario(e, {("sabado", "10h"): True})
    assert e.status == "aguardando_aprovacao"
    e = aprovar(e, True)
    assert e.status == "confirmado"


def test_agente_sem_vaga_chama_humano():
    from agent import Estado, propor_horario

    e = Estado(paciente="Ana", dia="sabado", hora="10h")
    e = propor_horario(e, {("sabado", "10h"): False})
    assert e.status == "humano"


def test_gateway_failover_e_orcamento():
    from gateway import Gateway, _cai, _responde
    gw = Gateway([("a", _cai, 0.01), ("b", _responde, 0.02)], orcamento_dia=0.02)
    r = gw.chamar("oi")
    assert r["ok"] and r["provedor"] == "b"
    assert gw.chamar("de novo")["ok"] is False


def test_supervisor_roteia():
    from supervisor import supervisor
    assert supervisor("quanto custa?")["agente"] == "rag"
    assert supervisor("quero agendar sabado")["status"] == "aguardando_aprovacao"
    assert supervisor("preciso de ajuda")["agente"] == "humano"


def test_chain_cita_fonte():
    from chain import chain
    r = chain("quanto custa a consulta?")
    assert r["fonte"] and "250" in r["trecho"]


def test_supervisor_entende_acento():
    from supervisor import supervisor
    assert supervisor("Qual o PREÇO?")["agente"] == "rag"
    assert supervisor("tem horário no sábado?")["agente"] == "agenda"


def test_evals_todos_verdes():
    import evals
    acertos, total = evals.rodar()
    assert acertos == total == 50


def test_health_para_nuvem():
    r = cliente.get("/health")
    assert r.status_code == 200
    assert r.json() == {"ok": True}


def test_langchain_lcel_real():
    from chain import construir_chain
    resposta = construir_chain().invoke("quanto custa a consulta?")
    assert isinstance(resposta, str) and resposta
