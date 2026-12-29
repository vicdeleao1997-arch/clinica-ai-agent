"""LangGraph de verdade: pausa, aprovacao, recusa e estado entre processos."""
import subprocess
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from grafo import Atendimento, ler_horario

PEDIDO = "Quero agendar sábado às 10h"


@pytest.fixture
def at(tmp_path):
    a = Atendimento(tmp_path / "at.sqlite")
    yield a
    a.fechar()


def test_pausa_antes_da_reserva(at):
    r = at.enviar("c1", "Ana", PEDIDO)
    assert r["status"] == "aguardando_aprovacao"
    assert at.pendente("c1") == {"acao": "reservar", "paciente": "Ana",
                                 "dia": "sabado", "hora": "10:00"}
    assert at.agenda.total() == 0


def test_aprovado_reserva_uma_vez(at):
    at.enviar("c1", "Ana", PEDIDO)
    r = at.decidir("c1", True, "recepcao")
    assert r["status"] == "confirmado" and at.agenda.total() == 1
    assert "aprovado por recepcao" in r["historico"]
    with pytest.raises(ValueError):
        at.decidir("c1", True, "recepcao")
    assert at.agenda.total() == 1


def test_recusado_nao_reserva(at):
    at.enviar("c1", "Ana", PEDIDO)
    r = at.decidir("c1", False, "recepcao")
    assert r["status"] == "humano" and at.agenda.total() == 0


def test_so_true_aprova(at):
    at.enviar("c1", "Ana", PEDIDO)
    assert at.decidir("c1", "nao", "recepcao")["status"] == "humano"
    assert at.agenda.total() == 0


def test_mensagem_nova_nao_derruba_a_pausa(at):
    at.enviar("c1", "Ana", PEDIDO)
    at.enviar("c1", "Ana", "quanto custa?")
    assert at.pendente("c1") and at.agenda.total() == 0


def test_duas_conversas_mesma_vaga(at):
    at.enviar("c1", "Ana", PEDIDO)
    at.enviar("c2", "Bia", PEDIDO)
    assert at.decidir("c1", True, "recepcao")["status"] == "confirmado"
    assert at.decidir("c2", True, "recepcao")["status"] == "humano"
    assert at.agenda.total() == 1


def test_estado_sobrevive_entre_processos(tmp_path):
    raiz = Path(__file__).parent

    def rodar(*args):
        p = subprocess.run([sys.executable, "grafo.py", "--banco", str(tmp_path / "x.sqlite"), *args],
                           cwd=raiz, capture_output=True, text=True, timeout=60)
        assert p.returncode == 0, p.stderr
        return p.stdout

    pausa = rodar("enviar", "c1", "quero agendar sabado 10h")
    assert "aguardando_aprovacao" in pausa and "reservas gravadas: 0" in pausa
    fim = rodar("aprovar", "c1")
    assert "confirmado" in fim and "reservas gravadas: 1" in fim


def test_rotas_sem_pausa(at):
    assert at.enviar("a", "Ana", "Qual o preço?")["status"] == "respondido"
    assert at.enviar("b", "Ana", "tive um problema")["status"] == "humano"
    assert at.enviar("c", "Ana", "quero agendar")["status"] == "falta_dado"


@pytest.mark.parametrize("texto,esperado", [
    ("sábado às 10h", ("sabado", "10:00")), ("terça 9:30", ("terca", "09:30")),
    ("sexta 14 horas", ("sexta", "14:00")), ("tenho 30 anos, quinta", ("quinta", ""))])
def test_ler_horario(texto, esperado):
    assert ler_horario(texto) == esperado


def test_rag_com_pgvector(monkeypatch):
    from chain import chain
    monkeypatch.setenv("BUSCA", "pgvector")
    r = chain("qual o valor da teleconsulta?")
    assert r["fonte"] == "teleconsulta" and "200 reais" in r["trecho"]


def test_api_pausa_e_retoma(monkeypatch, tmp_path):
    import main
    monkeypatch.setenv("ATENDIMENTO_DB", str(tmp_path / "api.sqlite"))
    main.atendimento.cache_clear()
    api = TestClient(main.app)
    r = api.post("/mensagem", json={"conversa": "c1", "paciente": "Ana", "texto": PEDIDO}).json()
    assert r["status"] == "aguardando_aprovacao" and r["pendente"]["hora"] == "10:00"
    decisao = {"conversa": "c1", "aprovado": True, "por": "recepcao"}
    assert api.post("/aprovacao", json=decisao).json()["status"] == "confirmado"
    assert api.post("/aprovacao", json=decisao).status_code == 409
    main.atendimento().fechar()
    main.atendimento.cache_clear()


def test_reserva_nao_se_perde_com_checkpoint_em_paralelo(tmp_path):
    """Regressao: agenda e checkpointer na mesma conexao perdiam a reserva."""
    raiz = Path(__file__).parent
    codigo = ("import sys; from grafo import Atendimento, DIAS\n"
              "a = Atendimento(sys.argv[1]); n = 0\n"
              "for d in DIAS:\n"
              "  for h in range(24):\n"
              "    c = f'{d}{h}'; a.enviar(c, 'Ana', f'agendar {d} {h}h')\n"
              "    n += a.decidir(c, True, 'recepcao')['status'] == 'confirmado'\n"
              "print(n, a.agenda.total())")
    p = subprocess.run([sys.executable, "-c", codigo, str(tmp_path / "x.sqlite")], cwd=raiz,
                       capture_output=True, text=True, timeout=120)
    assert p.stdout.split() == ["144", "144"], p.stderr[-500:]
