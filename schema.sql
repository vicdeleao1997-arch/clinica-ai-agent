-- pgvector: documentos da clinica com embedding para busca por significado
-- 384 = dimensao do paraphrase-multilingual-MiniLM-L12-v2 (busca_vetorial.py)
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS documentos (
  id bigserial PRIMARY KEY,
  clinica text NOT NULL,
  fonte text NOT NULL,
  trecho text NOT NULL,
  embedding vector(384) NOT NULL,
  UNIQUE (clinica, fonte)
);
-- Busca exata dentro da clinica, pelo indice do UNIQUE (clinica, fonte).
-- HNSW e aproximado e filtra a clinica so depois de escolher os candidatos: em
-- 29/12/2026 ele achou 31/40 onde a busca exata achou 33/40. So vale medir de novo
-- quando uma clinica tiver milhares de trechos.
DROP INDEX IF EXISTS documentos_embedding_idx;
-- busca top-k: SELECT fonte, trecho, 1 - (embedding <=> $1) AS score
-- FROM documentos WHERE clinica = $2 ORDER BY embedding <=> $1 LIMIT 5;
