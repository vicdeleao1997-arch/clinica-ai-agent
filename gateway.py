"""LLM gateway: uma porta para todos os modelos.

- orcamento maximo por dia (corta antes de gastar)
- limite de chamadas por minuto
- failover: provedor A caiu, tenta o B
Provedores aqui sao stubs; trocar pelas chamadas reais.
"""
import time

class Gateway:
    def __init__(self, provedores, orcamento_dia=10.0, limite_minuto=20):
        self.provedores = provedores  # [(nome, funcao, custo_por_chamada)]
        self.orcamento_dia = orcamento_dia
        self.limite_minuto = limite_minuto
        self.gasto = 0.0
        self.chamadas = []

    def chamar(self, prompt: str) -> dict:
        agora = time.time()
        self.chamadas = [t for t in self.chamadas if agora - t < 60]
        if len(self.chamadas) >= self.limite_minuto:
            return {"ok": False, "erro": "limite por minuto"}
        if self.gasto >= self.orcamento_dia:
            return {"ok": False, "erro": "orcamento do dia acabou"}
        for nome, funcao, custo in self.provedores:
            try:
                resposta = funcao(prompt)
            except Exception:
                continue  # failover para o proximo
            self.gasto += custo
            self.chamadas.append(agora)
            return {"ok": True, "provedor": nome, "resposta": resposta,
                    "gasto_total": round(self.gasto, 4)}
        return {"ok": False, "erro": "todos os provedores cairam"}

def _cai(prompt):
    raise RuntimeError("provedor fora do ar")

def _responde(prompt):
    return f"resposta para: {prompt}"

if __name__ == "__main__":
    gw = Gateway([("modelo-a", _cai, 0.01), ("modelo-b", _responde, 0.02)])
    print(gw.chamar("quanto custa a consulta?"))
