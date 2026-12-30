# Deploy em nuvem

O servico e um container Docker. A mesma imagem roda em qualquer
nuvem que aceite container, sem mudar o codigo:

- Render: Blueprint em `render.yaml`, health check em `/health`.
- Google Cloud Run: `gcloud run deploy --source .`
- AWS ECS/Fargate ou App Runner: imagem no ECR, porta do `PORT`.
- Azure Container Apps: imagem no ACR, ingress na porta do `PORT`.

## Regras de producao

- Porta vem da variavel `PORT` que a nuvem injeta. Nunca fixa no codigo.
- Segredo (`OPENAI_API_KEY`) vai em variavel de ambiente da nuvem,
  nunca no Git, nunca na imagem.
- Health check em `/health` para a nuvem saber se o servico vive.
- Logs vao para stdout; a nuvem coleta. Erro do provedor vira 502,
  entrada invalida vira 422, sem vazar detalhe interno.
- Escala horizontal: o servico nao guarda estado local entre
  requisicoes; estado de conversa vai para banco (pgvector/Postgres).
- Custo controlado pelo gateway: orcamento diario, limite por
  minuto e failover entre provedores.

## Rodar local igual a nuvem

```bash
docker build -t clinica-ai-agent .
docker run -p 8000:8000 -e OPENAI_API_KEY=$OPENAI_API_KEY clinica-ai-agent
curl localhost:8000/health
```
