"""LangChain em miniatura: prompt -> retriever -> modelo.

Mesma ideia do LCEL: pecas ligadas em fila, cada uma com
entrada e saida claras. Trocar pelas pecas reais do
langchain-core e o proximo passo.
"""
from rag import buscar, chunk_text

DOC_CLINICA = """Consulta custa 250 reais.
Atendemos de segunda a sabado, das 9h as 18h.
Aceitamos Pix e cartao."""

def retriever(pergunta: str) -> str:
    chunks = chunk_text(DOC_CLINICA)
    achados = buscar(pergunta, chunks)
    return achados[0] if achados else "nao achei no documento"

def prompt(pergunta: str, contexto: str) -> str:
    return f"Contexto: {contexto}\nPergunta: {pergunta}\nResponda so com o contexto."

def modelo(texto: str) -> str:
    # Stub: trocar pela chamada real ao provedor.
    return f"[resposta baseada no contexto] {texto.splitlines()[0]}"

def chain(pergunta: str) -> dict:
    contexto = retriever(pergunta)
    return {"resposta": modelo(prompt(pergunta, contexto)),
            "fonte": "documento da clinica", "trecho": contexto}

if __name__ == "__main__":
    print(chain("quanto custa a consulta?"))
