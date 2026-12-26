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


def test_pergunta_curta():
    r = cliente.post("/perguntar", json={"pergunta": "oi"})
    assert r.status_code == 422


def test_temperatura_invalida():
    r = cliente.post("/perguntar", json={"pergunta": "quanto custa?", "temperatura": 3.0})
    assert r.status_code == 422
