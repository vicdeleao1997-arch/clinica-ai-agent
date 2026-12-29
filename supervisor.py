"""Supervisor: decide quem responde, nao faz tudo sozinho."""
import unicodedata

from chain import chain
from agent import Estado, propor_horario

def sem_acento(texto: str) -> str:
    """Paciente escreve "preço" e "sábado": compara sem acento e sem caixa."""
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower())
                   if not unicodedata.combining(c))

def rotear(mensagem: str) -> str:
    texto = sem_acento(mensagem)
    if "preco" in texto or "custa" in texto or "valor" in texto:
        return "rag"
    if "agendar" in texto or "sabado" in texto or "horario" in texto:
        return "agenda"
    return "humano"

def supervisor(mensagem: str) -> dict:
    rota = rotear(mensagem)
    if rota == "rag":
        return {"agente": "rag", **chain(mensagem)}
    if rota == "agenda":
        estado = Estado(paciente="paciente", dia="sabado", hora="10:00")
        propor_horario(estado, {("sabado", "10:00"): True})
        return {"agente": "agenda", "status": estado.status}
    return {"agente": "humano", "status": "encaminhado"}

if __name__ == "__main__":
    print(supervisor("quanto custa a consulta?"))
    print(supervisor("quero agendar sabado"))
    print(supervisor("preciso falar com alguem"))
