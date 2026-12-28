"""Semana 3 - agente da clinica com aprovacao humana.

Estado guarda a conversa. Ferramentas agem. Loop tem limite.
Nada e confirmado sem humano aprovar.
"""
from dataclasses import dataclass, field

MAX_VOLTAS = 5


@dataclass
class Estado:
    paciente: str = ""
    dia: str = ""
    hora: str = ""
    status: str = "novo"  # novo -> aguardando_aprovacao -> confirmado / humano
    voltas: int = 0
    historico: list = field(default_factory=list)


def consultar_agenda(dia: str, hora: str, agenda: dict) -> bool:
    """Ferramenta: True se o horario esta livre."""
    return agenda.get((dia, hora), False)


def propor_horario(estado: Estado, agenda: dict) -> Estado:
    """Loop limitado: tenta ate MAX_VOLTAS, depois chama humano."""
    while estado.voltas < MAX_VOLTAS:
        estado.voltas += 1
        if consultar_agenda(estado.dia, estado.hora, agenda):
            estado.status = "aguardando_aprovacao"
            estado.historico.append(f"proposto {estado.dia} {estado.hora}")
            return estado
        estado.historico.append("horario ocupado, tentando de novo")
        break
    estado.status = "humano"
    estado.historico.append("sem vaga ou limite atingido: chamar humano")
    return estado


def aprovar(estado: Estado, aprovado: bool) -> Estado:
    """Human-in-the-loop: so confirma com aprovacao."""
    if estado.status != "aguardando_aprovacao":
        return estado
    estado.status = "confirmado" if aprovado else "humano"
    estado.historico.append("aprovado pelo humano" if aprovado else "recusado pelo humano")
    return estado
