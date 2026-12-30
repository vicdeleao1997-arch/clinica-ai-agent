"""LangChain (LCEL): retriever -> prompt -> modelo -> parser.

BUSCA=pgvector usa embedding real e Postgres (busca_vetorial.py) sobre
dados/documentos.json. Sem isso, busca por palavra-chave no DOC_CLINICA.
Com OPENAI_API_KEY o modelo e real; sem chave, resposta simulada e rotulada.
"""
import os
from functools import lru_cache

from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

from modelo import chamar_modelo_real, tem_chave
from rag import buscar, chunk_text

DOC_CLINICA = """Consulta custa 250 reais.
Atendemos de segunda a sabado, das 9h as 18h.
Aceitamos Pix e cartao."""

@lru_cache(maxsize=1)
def _banco():
    import busca_vetorial as bv
    con = bv.conectar()
    bv.indexar(con, "exemplo", bv.documentos_exemplo())
    return con

def retriever(pergunta: str) -> tuple[str, str]:
    """Devolve (fonte, trecho)."""
    if os.environ.get("BUSCA") == "pgvector":
        import busca_vetorial as bv
        achado = bv.buscar(_banco(), "exemplo", pergunta, 1)[0]
        return achado["fonte"], achado["trecho"]
    achados = buscar(pergunta, chunk_text(DOC_CLINICA))
    return "documento da clinica", achados[0] if achados else "nao achei no documento"

def prompt(pergunta: str, contexto: str) -> str:
    return f"Contexto: {contexto}\nPergunta: {pergunta}\nResponda so com o contexto."

def modelo(texto: str) -> str:
    if tem_chave():
        return chamar_modelo_real(texto)
    return f"[resposta simulada] {texto.splitlines()[0]}"

PROMPT = ChatPromptTemplate.from_template(
    "Contexto: {contexto}\nPergunta: {pergunta}\n"
    "Responda so com o contexto. Se nao estiver no contexto, diga que nao sabe."
)


def construir_chain():
    """Chain LCEL real: as pecas se ligam com o operador |."""
    return (
        {"contexto": RunnableLambda(lambda q: retriever(q)[1]),
         "pergunta": RunnablePassthrough()}
        | PROMPT
        | RunnableLambda(lambda mensagens: modelo(mensagens.to_string()))
        | StrOutputParser()
    )


def chain(pergunta: str) -> dict:
    fonte, contexto = retriever(pergunta)
    return {"resposta": construir_chain().invoke(pergunta),
            "fonte": fonte, "trecho": contexto}

if __name__ == "__main__":
    print(chain("quanto custa a consulta?"))
