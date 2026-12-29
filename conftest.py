import pytest


@pytest.fixture(autouse=True)
def sem_provedor_pago(monkeypatch):
    """Teste nunca gasta: a chave real some do ambiente em todo teste."""
    for nome in ("OPENAI_API_KEY", "MODELO", "MODELO_URL"):
        monkeypatch.delenv(nome, raising=False)
