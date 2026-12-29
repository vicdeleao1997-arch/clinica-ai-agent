"""Grava a demo: roda cada comando de verdade e desenha a saida em video.

Uso: python demo/gravar.py   (precisa de ffmpeg no PATH e do Ollama para o passo 7)
Gera demo/saida/demo.mp4 e demo/saida/gravacao.json (saida bruta e tempo real).
"""
import json
import os
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

RAIZ = Path(__file__).resolve().parent.parent
SAIDA = RAIZ / "demo" / "saida"
BANCO = ".dados/demo.sqlite"
L, A, MARGEM, COLUNAS = 1920, 1080, 90, 87
FUNDO, TEXTO, FRACO, VERDE, FAIXA = "#11161a", "#e4e8e6", "#8b9894", "#7fd1a0", "#e4e8e6"

# (legenda, comando mostrado, argumentos reais, segundos de leitura no fim)
CENAS = [
    ("O supervisor escolhe a rota: preço vai para o RAG, agenda pede aprovação, o resto vai para humano.",
     "python supervisor.py", ["supervisor.py"], 9),
    ("Busca antiga e nova nas mesmas 40 perguntas. Paráfrase é a pergunta feita com outras palavras.",
     "python medir_busca.py", ["medir_busca.py"], 12),
    ("O paciente pede um horário. O LangGraph para antes de reservar: 0 reservas gravadas.",
     'python grafo.py enviar c1 "quero agendar sábado às 10h"',
     ["grafo.py", "--banco", BANCO, "enviar", "c1", "quero agendar sábado às 10h"], 8),
    ("A recepção aprova em outro processo. O estado estava salvo, e só agora a reserva é gravada.",
     "python grafo.py aprovar c1", ["grafo.py", "--banco", BANCO, "aprovar", "c1"], 8),
    ("Segundo pedido, também em pausa.",
     'python grafo.py enviar c2 "quero agendar terça às 9h"',
     ["grafo.py", "--banco", BANCO, "enviar", "c2", "quero agendar terça às 9h"], 5),
    ("Recusado: a conversa vai para uma pessoa e o total continua em 1 reserva.",
     "python grafo.py recusar c2", ["grafo.py", "--banco", BANCO, "recusar", "c2"], 7),
    ("Gateway: o provedor A cai, o B responde e o gasto fica registrado. Aqui os dois são simulados.",
     "python gateway.py", ["gateway.py"], 7),
    ("10 chamadas em um modelo local, rodando neste PC. Não é a API paga.",
     "python medir_modelo.py --local qwen3:4b-instruct",
     ["medir_modelo.py", "--local", "qwen3:4b-instruct"], 8),
    ("Evals no conjunto dourado: 50 casos, 20 deles distintos.",
     "python evals.py", ["evals.py"], 5),
    ("Testes: API, busca, pausa humana, estado entre processos e cliente do modelo.",
     "python -m pytest -q", ["-m", "pytest", "-q"], 7),
]


def fonte(nomes: tuple[str, ...], tamanho: int):
    for nome in nomes:
        try:
            return ImageFont.truetype(nome, tamanho)
        except OSError:
            continue
    raise SystemExit(f"fonte nao encontrada: {nomes}")


MONO = fonte(("consola.ttf", "DejaVuSansMono.ttf"), 36)
LEGENDA = fonte(("segoeui.ttf", "DejaVuSans.ttf"), 38)
TITULO = fonte(("segoeuib.ttf", "DejaVuSans-Bold.ttf"), 76)


def executar(args: list[str]) -> dict:
    inicio = time.perf_counter()
    p = subprocess.run([sys.executable, *args], cwd=RAIZ, capture_output=True, text=True,
                       encoding="utf-8", env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    if p.returncode:
        raise SystemExit(f"{args} falhou:\n{p.stdout}{p.stderr}")
    return {"saida": p.stdout.rstrip(), "segundos": round(time.perf_counter() - inicio, 1)}


class Video:
    def __init__(self):
        self.quadros: list[tuple[str, float]] = []

    def quadro(self, img: Image.Image, segundos: float):
        nome = f"q{len(self.quadros):05d}.png"
        img.save(SAIDA / nome)
        self.quadros.append((nome, segundos))

    def cartao(self, titulo: str, linhas: list[str], segundos: float):
        img = Image.new("RGB", (L, A), FUNDO)
        d = ImageDraw.Draw(img)
        d.text((MARGEM, 330), titulo, font=TITULO, fill=TEXTO)
        for i, linha in enumerate(linhas):
            d.text((MARGEM, 470 + i * 62), linha, font=LEGENDA, fill=FRACO)
        self.quadro(img, segundos)

    def terminal(self, passo: str, comando: str, saida: str, legenda: str, segundos: float):
        img = Image.new("RGB", (L, A), FUNDO)
        d = ImageDraw.Draw(img)
        d.text((MARGEM, 50), passo, font=MONO, fill=FRACO)
        d.text((MARGEM, 120), f"$ {comando}", font=MONO, fill=VERDE)
        y = 200
        for linha in saida.splitlines():
            for parte in textwrap.wrap(linha, COLUNAS, drop_whitespace=False) or [""]:
                d.text((MARGEM, y), parte, font=MONO, fill=TEXTO)
                y += 52
        if y > 890:
            raise SystemExit(f"saida nao cabe na tela: {comando}")
        d.rectangle((0, 900, L, A), fill=FAIXA)
        for i, parte in enumerate(textwrap.wrap(legenda, 100)):
            d.text((MARGEM, 928 + i * 54), parte, font=LEGENDA, fill=FUNDO)
        self.quadro(img, segundos)

    def montar(self, destino: Path):
        lista = "".join(f"file '{n}'\nduration {s}\n" for n, s in self.quadros)
        (SAIDA / "lista.txt").write_text(lista + f"file '{self.quadros[-1][0]}'\n", encoding="utf-8")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-i", "lista.txt",
                        "-vf", "fps=30,format=yuv420p", "-c:v", "libx264", "-crf", "20",
                        "-movflags", "+faststart", str(destino)], cwd=SAIDA, check=True)


def main():
    shutil.rmtree(SAIDA, ignore_errors=True)
    SAIDA.mkdir(parents=True, exist_ok=True)
    (RAIZ / BANCO).unlink(missing_ok=True)
    v, registro = Video(), []
    v.cartao("clinica-ai-agent", ["Agente de IA para clínica: responde com fonte e só agenda com aprovação humana.",
                                  "Execução real neste PC. Esperas encurtadas, tempo real na tela.",
                                  "Clínica e pacientes fictícios."], 7)
    for i, (legenda, comando, args, leitura) in enumerate(CENAS, 1):
        r = executar(args)
        registro.append({"comando": comando, **r})
        print(f"[{r['segundos']} s] {comando}\n{r['saida']}\n")
        passo = f"{i}/{len(CENAS)}"
        for n in range(0, len(comando), 3):
            v.terminal(passo, comando[:n] + "_", "", legenda, 0.07)
        v.terminal(passo, comando, "", legenda, min(max(r["segundos"], 0.4), 1.5))
        v.terminal(f"{passo}   tempo real: {r['segundos']} s", comando, r["saida"], legenda, leitura)
    v.cartao("Código e números", ["github.com/vicdeleao1997-arch/clinica-ai-agent",
                                  "Cada número do README tem data e o comando que o reproduz."], 6)
    v.montar(SAIDA / "demo.mp4")
    (SAIDA / "gravacao.json").write_text(json.dumps(registro, ensure_ascii=False, indent=2), encoding="utf-8")
    (RAIZ / BANCO).unlink(missing_ok=True)
    print(f"video: {sum(s for _, s in v.quadros):.0f} s")


if __name__ == "__main__":
    main()
