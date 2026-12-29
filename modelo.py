"""Chamada real ao modelo quando OPENAI_API_KEY existe no ambiente.
Sem chave, cai para stub explicito. Chave nunca vai para o Git: .env fora."""
import json, os, urllib.request

def chamar_modelo_real(prompt: str) -> str:
    chave = os.environ.get("OPENAI_API_KEY")
    if not chave:
        return "[stub sem OPENAI_API_KEY] " + prompt[:120]
    corpo = json.dumps({"model": os.environ.get("MODELO", "gpt-4o-mini"),
        "messages": [{"role": "user", "content": prompt}]}).encode()
    req = urllib.request.Request("https://api.openai.com/v1/chat/completions",
        data=corpo, headers={"Authorization": f"Bearer {chave}",
        "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)["choices"][0]["message"]["content"]
