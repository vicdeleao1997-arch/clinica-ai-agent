"""RAG simples: chunking + busca por palavras-chave (semana 2).
Semana 4 troca a busca por embeddings + pgvector."""
import re

def chunk_text(text: str, max_words: int = 120) -> list[str]:
    """Corta por parágrafos, juntando até max_words por pedaço."""
    chunks, atual = [], []
    for paragrafo in text.split("\n\n"):
        palavras = paragrafo.split()
        if len(atual) + len(palavras) > max_words and atual:
            chunks.append(" ".join(atual)); atual = []
        atual += palavras
    if atual:
        chunks.append(" ".join(atual))
    return chunks

def buscar(pergunta: str, chunks: list[str], top: int = 3) -> list[str]:
    termos = set(re.findall(r"\w+", pergunta.lower()))
    pontuados = [(len(termos & set(re.findall(r"\w+", c.lower()))), c) for c in chunks]
    return [c for pontos, c in sorted(pontuados, reverse=True) if pontos > 0][:top]

import math
def cosseno(a: list[float], b: list[float]) -> float:
    """Similaridade de cosseno: 1 = mesmo significado, 0 = nada a ver."""
    produto = sum(x * y for x, y in zip(a, b))
    norma = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return produto / norma if norma else 0.0

def embedding(texto: str, vocabulario: list[str]) -> list[float]:
    """Vetor TF simples: frequencia de cada termo do vocabulario.
    Trocar por modelo de embedding real mantendo a mesma interface."""
    termos = re.findall(r"\w+", texto.lower())
    return [termos.count(v) / max(len(termos), 1) for v in vocabulario]

def buscar_hibrido(pergunta: str, chunks: list[str], top: int = 3) -> list[str]:
    """Busca hibrida: palavra-chave + vetor com cosseno."""
    vocabulario = sorted({t for c in chunks for t in re.findall(r"\w+", c.lower())})
    vetor_pergunta = embedding(pergunta, vocabulario)
    pontuados = []
    for c in chunks:
        chave = len(set(re.findall(r"\w+", pergunta.lower())) & set(re.findall(r"\w+", c.lower())))
        vetor = cosseno(vetor_pergunta, embedding(c, vocabulario))
        pontuados.append((chave + vetor, c))
    return [c for pontos, c in sorted(pontuados, reverse=True) if pontos > 0][:top]
