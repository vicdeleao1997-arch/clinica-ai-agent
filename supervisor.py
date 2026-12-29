"""Supervisor: decide quem responde, nao faz tudo sozinho."""
from chain import chain
from agent import Estado, propor_horario

def supervisor(mensagem: str) -> dict:
    texto = mensagem.lower()
    if "preco" in texto or "custa" in texto or "valor" in texto:
        return {"agente": "rag", **chain(mensagem)}
    if "agendar" in texto or "sabado" in texto or "horario" in texto:
        estado = Estado(paciente="paciente", dia="sabado", hora="10:00")
        propor_horario(estado, {("sabado", "10:00"): True})
        return {"agente": "agenda", "status": estado.status}
    return {"agente": "humano", "status": "encaminhado"}

if __name__ == "__main__":
    print(supervisor("quanto custa a consulta?"))
    print(supervisor("quero agendar sabado"))
    print(supervisor("preciso falar com alguem"))
