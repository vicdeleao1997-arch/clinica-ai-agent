"""Atendimento em LangGraph: estado gravado em SQLite e pausa para humano.

rotear -> responder (RAG)
       -> consultar_agenda -> aprovar (interrupt) -> reservar
       -> humano

A reserva e a acao sensivel: so roda depois de um humano aprovar. O estado fica
no checkpointer, entao a aprovacao pode vir de outro processo, horas depois.
"""
import argparse
import operator
import re
import sqlite3
import threading
from pathlib import Path
from typing import Annotated, TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.types import Command, interrupt

from chain import chain
from supervisor import rotear, sem_acento

DIAS = ("segunda", "terca", "quarta", "quinta", "sexta", "sabado")


class Conversa(TypedDict, total=False):
    paciente: str
    mensagem: str
    dia: str
    hora: str
    aprovado: bool
    status: str
    resposta: str
    fonte: str
    historico: Annotated[list[str], operator.add]


class Agenda:
    """Agenda ficticia em SQLite. A chave primaria impede reserva dupla."""

    def __init__(self, arquivo: str | Path):
        # Conexao propria: o LangGraph grava checkpoint em outra thread, e dividir
        # a conexao misturaria as transacoes dos dois.
        self.con = sqlite3.connect(str(arquivo), check_same_thread=False, timeout=30)
        self.trava = threading.Lock()
        self.con.execute("""CREATE TABLE IF NOT EXISTS reservas (
            dia TEXT, hora TEXT, paciente TEXT, conversa TEXT, PRIMARY KEY (dia, hora))""")
        self.con.commit()

    def livre(self, dia: str, hora: str) -> bool:
        with self.trava:
            return self.con.execute("SELECT 1 FROM reservas WHERE dia = ? AND hora = ?",
                                    (dia, hora)).fetchone() is None

    def reservar(self, dia: str, hora: str, paciente: str, conversa: str) -> bool:
        """True se a vaga e desta conversa. Repetir a mesma reserva nao duplica."""
        with self.trava:
            with self.con:
                self.con.execute("INSERT OR IGNORE INTO reservas VALUES (?, ?, ?, ?)",
                                 (dia, hora, paciente, conversa))
            dono = self.con.execute("SELECT conversa FROM reservas WHERE dia = ? AND hora = ?",
                                    (dia, hora)).fetchone()
        return dono[0] == conversa

    def total(self) -> int:
        with self.trava:
            return self.con.execute("SELECT count(*) FROM reservas").fetchone()[0]


def ler_horario(texto: str) -> tuple[str, str]:
    texto = sem_acento(texto)
    dia = next((d for d in DIAS if d in texto), "")
    m = re.search(r"\b([01]?\d|2[0-3])(?::([0-5]\d)|\s?h(?:oras?)?\b)", texto)
    return dia, f"{int(m[1]):02d}:{m[2] or '00'}" if m else ""


class Atendimento:
    def __init__(self, arquivo: str | Path):
        Path(arquivo).parent.mkdir(parents=True, exist_ok=True)
        self.con = sqlite3.connect(str(arquivo), check_same_thread=False, timeout=30)
        self.agenda = Agenda(arquivo)
        self.grafo = self._montar(SqliteSaver(self.con))

    def _montar(self, checkpointer):
        def responder(e: Conversa):
            r = chain(e["mensagem"])
            return {"status": "respondido", "resposta": r["resposta"], "fonte": r["fonte"],
                    "historico": ["respondido com RAG"]}

        def consultar_agenda(e: Conversa):
            dia, hora = ler_horario(e["mensagem"])
            if not (dia and hora):
                return {"status": "falta_dado", "resposta": "Qual dia e horario voce prefere?",
                        "historico": ["faltou dia ou hora"]}
            if not self.agenda.livre(dia, hora):
                return {"dia": dia, "hora": hora, "status": "ocupado",
                        "historico": [f"{dia} {hora} ocupado"]}
            return {"dia": dia, "hora": hora, "status": "aguardando_aprovacao",
                    "historico": [f"proposto {dia} {hora}"]}

        def aprovar(e: Conversa):
            # interrupt() para o grafo aqui; ao retomar, devolve a decisao humana.
            decisao = interrupt({"acao": "reservar", "paciente": e["paciente"],
                                 "dia": e["dia"], "hora": e["hora"]})
            ok = decisao["aprovado"] is True
            return {"aprovado": ok, "historico": [
                f"{'aprovado' if ok else 'recusado'} por {decisao['por']}"]}

        def reservar(e: Conversa, config):
            conversa = config["configurable"]["thread_id"]
            if self.agenda.reservar(e["dia"], e["hora"], e["paciente"], conversa):
                return {"status": "confirmado", "historico": ["reserva gravada"],
                        "resposta": f"Confirmado: {e['dia']} as {e['hora']}."}
            return {"status": "ocupado", "historico": ["vaga tomada antes da aprovacao"]}

        def humano(e: Conversa):
            return {"status": "humano", "resposta": "Vou chamar uma pessoa da equipe.",
                    "historico": ["encaminhado para humano"]}

        g = StateGraph(Conversa)
        for no in (responder, consultar_agenda, aprovar, reservar, humano):
            g.add_node(no.__name__, no)
        g.add_conditional_edges(START, lambda e: rotear(e["mensagem"]),
                                {"rag": "responder", "agenda": "consultar_agenda",
                                 "humano": "humano"})
        g.add_conditional_edges("consultar_agenda", lambda e: e["status"],
                                {"aguardando_aprovacao": "aprovar", "ocupado": "humano",
                                 "falta_dado": END})
        g.add_conditional_edges("aprovar", lambda e: e["aprovado"],
                                {True: "reservar", False: "humano"})
        g.add_conditional_edges("reservar", lambda e: e["status"],
                                {"confirmado": END, "ocupado": "humano"})
        g.add_edge("responder", END)
        g.add_edge("humano", END)
        return g.compile(checkpointer=checkpointer)

    @staticmethod
    def _config(conversa: str) -> dict:
        return {"configurable": {"thread_id": conversa}}

    def estado(self, conversa: str) -> dict:
        return dict(self.grafo.get_state(self._config(conversa)).values)

    def pendente(self, conversa: str) -> dict | None:
        """O que o humano precisa decidir, ou None."""
        pausas = self.grafo.get_state(self._config(conversa)).interrupts
        return pausas[0].value if pausas else None

    def enviar(self, conversa: str, paciente: str, mensagem: str) -> dict:
        """Mensagem do paciente. Com aprovacao pendente, nao recomeca o fluxo."""
        if not self.pendente(conversa):
            self.grafo.invoke({"paciente": paciente, "mensagem": mensagem, "dia": "", "hora": "",
                               "aprovado": False, "status": "novo", "resposta": "", "fonte": "",
                               "historico": []}, self._config(conversa))
        return self.estado(conversa)

    def decidir(self, conversa: str, aprovado: bool, por: str) -> dict:
        """Decisao humana: retoma do ponto exato da pausa."""
        if not self.pendente(conversa):
            raise ValueError("nenhuma aprovacao pendente nesta conversa")
        self.grafo.invoke(Command(resume={"aprovado": aprovado, "por": por}),
                          self._config(conversa))
        return self.estado(conversa)

    def fechar(self) -> None:
        self.agenda.con.close()
        self.con.close()


def main() -> None:
    ap = argparse.ArgumentParser(description="Atendimento com pausa humana")
    ap.add_argument("--banco", default=".dados/atendimento.sqlite")
    sub = ap.add_subparsers(dest="cmd", required=True)
    e = sub.add_parser("enviar")
    e.add_argument("conversa")
    e.add_argument("mensagem")
    e.add_argument("--paciente", default="Ana Exemplo")
    for nome in ("aprovar", "recusar"):
        d = sub.add_parser(nome)
        d.add_argument("conversa")
        d.add_argument("--por", default="recepcao")
    args = ap.parse_args()
    a = Atendimento(args.banco)
    if args.cmd == "enviar":
        r = a.enviar(args.conversa, args.paciente, args.mensagem)
    else:
        r = a.decidir(args.conversa, args.cmd == "aprovar", args.por)
    print("status:   ", r["status"])
    if r["resposta"]:
        print("resposta: ", r["resposta"])
    if a.pendente(args.conversa):
        print("pendente: ", a.pendente(args.conversa))
    print("historico:", " > ".join(r["historico"]))
    print("reservas gravadas:", a.agenda.total())
    a.fechar()


if __name__ == "__main__":
    main()
