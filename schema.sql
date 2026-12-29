-- pgvector: documentos da clinica com embedding para busca por significado
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS documentos (
  id bigserial PRIMARY KEY,
  clinica text NOT NULL,
  fonte text NOT NULL,
  trecho text NOT NULL,
  embedding vector(1536) NOT NULL
);
CREATE INDEX IF NOT EXISTS documentos_embedding_idx
  ON documentos USING hnsw (embedding vector_cosine_ops);
-- busca top-k: SELECT fonte, trecho, 1 - (embedding <=> $1) AS score
-- FROM documentos WHERE clinica = $2 ORDER BY embedding <=> $1 LIMIT 5;
