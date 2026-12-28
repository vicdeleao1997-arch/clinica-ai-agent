"""Semana 4 - evals: medir antes de confiar."""
from agent import Estado, aprovar, propor_horario

CASOS = [
    ("vaga livre propoe", {("sabado", "10h"): True}, "aguardando_aprovacao"),
    ("sem vaga chama humano", {("sabado", "10h"): False}, "humano"),
    ("agenda vazia chama humano", {}, "humano"),
]

def rodar():
    ok = 0
    for nome, agenda, esperado in CASOS:
        e = propor_horario(Estado(dia="sabado", hora="10h"), agenda)
        passou = e.status == esperado
        ok += passou
        print(nome, "OK" if passou else f"FALHOU {e.status} != {esperado}")
    print(f"acerto: {ok}/{len(CASOS)}")
    return ok, len(CASOS)

if __name__ == "__main__":
    rodar()
