"""Cliente do modelo e script de medicao, com um provedor falso em HTTP local."""
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import pytest
from fastapi.testclient import TestClient

import medir_modelo
import modelo

CHAVE_FALSA = "chave-falsa-de-teste"


@pytest.fixture
def provedor(monkeypatch):
    class Falso(BaseHTTPRequestHandler):
        recebidos, status = [], 200

        def do_POST(self):
            corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            Falso.recebidos.append((self.headers.get("Authorization"), corpo))
            self.send_response(Falso.status)
            self.end_headers()
            self.wfile.write(json.dumps({
                "model": corpo["model"],
                "choices": [{"message": {"content": "250 reais"}}],
                "usage": {"prompt_tokens": 100, "completion_tokens": 10,
                          "prompt_tokens_details": {"cached_tokens": 40}}}).encode())

        def log_message(self, *a):
            pass

    srv = HTTPServer(("127.0.0.1", 0), Falso)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    url = f"http://127.0.0.1:{srv.server_port}/v1"
    monkeypatch.setattr(modelo, "URL_OPENAI", url)  # o falso faz o papel da OpenAI
    yield Falso
    srv.shutdown()


def test_sem_chave_e_stub_explicito():
    assert modelo.chamar_modelo_real("oi").startswith("[stub sem OPENAI_API_KEY]")


def test_chamada_manda_chave_e_le_tokens(provedor, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", CHAVE_FALSA)
    c = modelo.chamar("quanto custa?")
    aut, corpo = provedor.recebidos[-1]
    assert aut == f"Bearer {CHAVE_FALSA}"
    assert corpo["model"] == "gpt-6-luna" and corpo["reasoning_effort"] == "none"
    assert (c.texto, c.tokens_entrada, c.tokens_cache, c.tokens_saida) == ("250 reais", 100, 40, 10)


def test_custo_pela_tabela():
    c = modelo.Chamada("", 1_000_000, 0, 1_000_000, "gpt-6-luna")
    assert modelo.custo_usd(c, "gpt-6-luna") == pytest.approx(0.60)
    assert modelo.custo_usd(c, "modelo-desconhecido") is None


def test_erro_do_provedor_nao_vaza_chave(provedor, monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", CHAVE_FALSA)
    provedor.status = 401
    with pytest.raises(RuntimeError) as exc:
        modelo.chamar("oi")
    assert "401" in str(exc.value) and CHAVE_FALSA not in str(exc.value)


def test_chave_nao_vai_para_outro_endereco(provedor, monkeypatch):
    outro = modelo.URL_OPENAI
    monkeypatch.setattr(modelo, "URL_OPENAI", "https://api.openai.com/v1")
    monkeypatch.setenv("OPENAI_API_KEY", CHAVE_FALSA)
    monkeypatch.setenv("MODELO_URL", outro)
    modelo.chamar("oi")
    assert provedor.recebidos[-1][0] is None


def test_medicao_de_10_chamadas(provedor, monkeypatch, tmp_path, capsys):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", CHAVE_FALSA)
    monkeypatch.setattr("sys.argv", ["medir_modelo.py"])
    antes = len(provedor.recebidos)
    assert medir_modelo.main() == 0
    assert len(provedor.recebidos) - antes == 10
    texto = (tmp_path / "resultados/modelo_api.json").read_text(encoding="utf-8")
    r = json.loads(texto)
    # 10 x (60 x 0,10 + 40 x 0,01 + 10 x 0,50) / 1 milhao
    assert r["custo_total_usd"] == pytest.approx(0.000114)
    assert r["p95_ms"] >= r["mediana_ms"] > 0
    assert CHAVE_FALSA not in texto + capsys.readouterr().out


def test_medicao_sem_chave_nao_mede(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr("sys.argv", ["medir_modelo.py"])
    assert medir_modelo.main() == 2
    assert not (tmp_path / "resultados").exists()


def test_api_usa_modelo_real_com_chave(provedor, monkeypatch):
    from main import app
    monkeypatch.setenv("OPENAI_API_KEY", CHAVE_FALSA)
    cliente = TestClient(app)
    r = cliente.post("/perguntar", json={"pergunta": "quanto custa?"})
    assert r.status_code == 200 and r.json()["resposta"] == "250 reais"
    provedor.status = 500
    assert cliente.post("/perguntar", json={"pergunta": "quanto custa?"}).status_code == 502
