"""Evals: dataset dourado com 50 casos. Medir antes de confiar."""
from agent import Estado, aprovar, propor_horario
from gateway import Gateway, _cai, _responde
from supervisor import supervisor

def casos():
    lista = []
    for i in range(15):
        livre = i % 2 == 0
        lista.append((f"agenda {i}", lambda livre=livre: propor_horario(
            Estado(dia="sabado", hora="10h"), {("sabado", "10h"): livre}).status,
            "aguardando_aprovacao" if livre else "humano"))
    for i in range(10):
        lista.append((f"aprovacao {i}", lambda i=i: aprovar(
            propor_horario(Estado(dia="sabado", hora="10h"), {("sabado", "10h"): True}),
            i % 2 == 0).status, "confirmado" if i % 2 == 0 else "humano"))
    for i, (msg, agente) in enumerate([
        ("quanto custa a consulta?", "rag"), ("qual o preco?", "rag"),
        ("valor da avaliacao", "rag"), ("custa quanto o retorno?", "rag"),
        ("quero agendar sabado", "agenda"), ("tem horario sabado?", "agenda"),
        ("agendar para amanha", "agenda"), ("horario livre?", "agenda"),
        ("preciso de ajuda", "humano"), ("quero falar com alguem", "humano"),
        ("tive um problema", "humano"), ("reclamacao", "humano"),
        ("quanto custa e agendar", "rag"), ("preco do exame", "rag"),
        ("agendar retorno", "agenda")]):
        lista.append((f"supervisor {i}", lambda msg=msg: supervisor(msg)["agente"], agente))
    for i in range(10):
        lista.append((f"gateway {i}", lambda: Gateway(
            [("a", _cai, 0.01), ("b", _responde, 0.02)]).chamar("oi")["provedor"], "b"))
    return lista

def rodar():
    ok = 0
    todos = casos()
    for nome, funcao, esperado in todos:
        passou = funcao() == esperado
        ok += passou
        if not passou:
            print(nome, "FALHOU")
    print(f"acerto: {ok}/{len(todos)}")
    return ok, len(todos)

if __name__ == "__main__":
    rodar()
