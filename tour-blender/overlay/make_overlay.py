"""Monta o vídeo a partir dos quadros renderizados: planta no canto com o marcador da câmera e legenda do ambiente.

    python3 overlay/make_overlay.py --quadros render/previa --saida render/previa [--res 960x540] [--prefixo previa]

Grava <prefixo>-com-planta.mp4 e <prefixo>-limpo.mp4 (H.264, yuv420p, 30 fps).
- A posição e o rumo do marcador vêm de data/camera_track.csv, o mesmo arquivo que move a câmera no Blender.
- Planta: overlay/minimapa.png (gerada por overlay/rasterizar.mjs a partir de overlay/minimapa_video.svg). Ocupa 26% da
  largura do vídeo, com margem de 28 px em 1920 (proporcional em outras resoluções), no canto inferior direito.
- Quadro que não foi renderizado (prévia com passo > 1, paradas) repete o último quadro renderizado do mesmo plano.
Também grava <saida>/conferencia_marcador.jpg: cinco quadros com a planta ampliada, para conferir o marcador a olho.
"""
import argparse
import bisect
import csv
import json
import math
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw, ImageFont

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ap = argparse.ArgumentParser()
ap.add_argument("--quadros", default="render/previa")
ap.add_argument("--saida", default="render/previa")
ap.add_argument("--res", default="960x540")
ap.add_argument("--prefixo", default="previa")
ap.add_argument("--crf", default="18")
ap.add_argument("--so-conferencia", action="store_true")
a = ap.parse_args()
W, H = map(int, a.res.split("x"))
k = W / 1920.0                                         # tudo é desenhado para 1920 e escalado

cena = json.load(open(os.path.join(RAIZ, "data/cena.json"), encoding="utf-8"))
shots = json.load(open(os.path.join(RAIZ, "data/shots.json"), encoding="utf-8"))
MM = cena["minimapa"]["MM"]
LEGENDA = {p["id"]: p["legenda"] for p in shots["planos"]}
trilha = list(csv.DictReader(open(os.path.join(RAIZ, "data/camera_track.csv"))))
FPS = shots["fps"]

mapa0 = Image.open(os.path.join(RAIZ, "overlay/minimapa.png")).convert("RGBA")
mw = int(round(W * 0.26))
mh = int(round(mw * mapa0.height / mapa0.width))
mapa = mapa0.resize((mw, mh), Image.LANCZOS)
margem = int(round(28 * k))
mx, my = W - mw - margem, H - mh - margem


def fonte(tam, peso="SemiBold"):
    for c in (f"/usr/share/fonts/opentype/inter/Inter-{peso}.otf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(c):
            return ImageFont.truetype(c, tam)
    return ImageFont.load_default()


def marcador(img, x, z, rumo, escala=1.0, ox=0, oy=0, larg=None):
    """Cone amarelo (campo de visão) e ponto na posição da câmera. rumo: 0 = norte (para cima na planta), 90 = leste."""
    larg = larg or mw
    px = lambda X: ox + (X - MM["x"]) / MM["w"] * larg
    py = lambda Z: oy + (Z - MM["z"]) / MM["h"] * (larg * MM["h"] / MM["w"])
    m = larg / MM["w"]                                 # pixels por metro
    cam = (px(x), py(z))
    S = 4                                              # desenha em 4x e reduz: bordas suaves
    camada = Image.new("RGBA", (int(4.6 * m) * S, int(4.6 * m) * S), (0, 0, 0, 0))
    c0 = camada.width / 2
    d = ImageDraw.Draw(camada)
    R, meia = 2.2 * m * S, math.degrees(math.atan2(1.36, 1.74))
    for i in range(24, 0, -1):                         # degradê radial: forte junto da câmera, some na ponta
        r = R * i / 24
        alfa = int(205 * (1 - i / 24) ** 1.2) + 14
        d.pieslice([c0 - r, c0 - r, c0 + r, c0 + r], rumo - 90 - meia, rumo - 90 + meia, fill=(255, 214, 64, alfa))
    rp = 0.17 * m * S
    d.ellipse([c0 - rp * 1.5, c0 - rp * 1.5, c0 + rp * 1.5, c0 + rp * 1.5], fill=(27, 42, 74, 255))
    d.ellipse([c0 - rp, c0 - rp, c0 + rp, c0 + rp], fill=(255, 214, 64, 255))
    camada = camada.resize((camada.width // S, camada.height // S), Image.LANCZOS)
    img.alpha_composite(camada, (int(round(cam[0] - camada.width / 2)), int(round(cam[1] - camada.height / 2))))


def legenda(img, texto, alfa=1.0):
    if not texto or alfa <= 0:
        return
    f = fonte(int(round(40 * k)))
    d = ImageDraw.Draw(img)
    x0, y1 = margem, H - margem
    cx0, cy0, cx1, cy1 = d.textbbox((0, 0), texto, font=f)
    pad = int(round(18 * k))
    caixa = Image.new("RGBA", (cx1 - cx0 + 2 * pad, cy1 - cy0 + 2 * pad), (0, 0, 0, 0))
    dc = ImageDraw.Draw(caixa)
    dc.rounded_rectangle([0, 0, caixa.width - 1, caixa.height - 1], radius=int(10 * k), fill=(20, 30, 52, int(190 * alfa)))
    dc.text((pad - cx0, pad - cy0), texto, font=f, fill=(255, 255, 255, int(255 * alfa)))
    img.alpha_composite(caixa, (x0, y1 - caixa.height))


feitos = sorted(int(n[2:7]) for n in os.listdir(os.path.join(RAIZ, a.quadros)) if n.startswith("q_") and n.endswith(".jpg"))
if not feitos:
    raise SystemExit("Nenhum quadro em " + a.quadros)
cache = {}


def quadro_base(f):
    i = bisect.bisect_right(feitos, f) - 1
    g = feitos[max(i, 0)]
    if g not in cache:
        cache.clear()
        cache[g] = Image.open(os.path.join(RAIZ, a.quadros, f"q_{g:05d}.jpg")).convert("RGBA").resize((W, H), Image.LANCZOS)
    return cache[g]


def cartela(img, alfa):
    """Assinatura do fechamento: endereço centrado na parte de baixo, entrando aos poucos."""
    f1, f2 = fonte(int(round(58 * k))), fonte(int(round(30 * k)), "Medium")
    camada = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(camada)
    for texto, f, y in (("Rua da Passagem 149", f1, H - int(170 * k)), ("Botafogo · Rio de Janeiro · 94 m²", f2, H - int(96 * k))):
        l = d.textlength(texto, font=f)
        d.text(((W - l) / 2 + 2 * k, y + 2 * k), texto, font=f, fill=(0, 0, 0, int(150 * alfa)))
        d.text(((W - l) / 2, y), texto, font=f, fill=(255, 255, 255, int(255 * alfa)))
    img.alpha_composite(camada)


def compor(f, com_planta=True):
    img = quadro_base(f).copy()
    if f >= NT:                                        # fechamento: vista aérea, sem planta nem legenda de ambiente
        cartela(img, max(0.0, min(1.0, (f - NT - MOVER) / (0.8 * FPS))))
        return img.convert("RGB")
    q = trilha[f]
    ini = next(i for i, t in enumerate(trilha) if t["plano"] == q["plano"])
    legenda(img, LEGENDA.get(q["plano"], ""), min(1.0, (f - ini) / (0.5 * FPS)))
    if com_planta:
        fundo = Image.new("RGBA", (mw + 2, mh + 2), (255, 255, 255, 60))
        img.alpha_composite(fundo, (mx - 1, my - 1))
        img.alpha_composite(mapa, (mx, my))
        marcador(img, float(q["x"]), float(q["z"]), float(q["rumo_graus"]), ox=mx, oy=my)
    return img.convert("RGB")


os.makedirs(os.path.join(RAIZ, a.saida), exist_ok=True)
NT = len(trilha)                                       # quadros do passeio; o fechamento vem depois
MOVER = int(round(cena["roteiro"]["CLOSE"]["move"] * FPS))
if feitos[-1] >= NT:
    N = NT + int(round(shots["fechamento"]["duracao_s"] * FPS))
else:
    N = min(NT, feitos[-1] + int(shots["parada_s"] * FPS) + 1)

# conferência do marcador: 5 quadros espalhados, com a planta ampliada ao lado e os números do CSV
amostras = [int(min(N, NT) * t) for t in (0.04, 0.27, 0.5, 0.73, 0.95)]
tiras = []
for f in amostras:
    q = trilha[f]
    quadro = compor(f).resize((640, 360), Image.LANCZOS)
    zoom = Image.new("RGBA", (640, int(640 * MM["h"] / MM["w"])), (0, 0, 0, 255))
    zoom.alpha_composite(mapa0.resize(zoom.size, Image.LANCZOS))
    marcador(zoom, float(q["x"]), float(q["z"]), float(q["rumo_graus"]), larg=640)
    tira = Image.new("RGB", (1280, max(360, zoom.height) + 34), (255, 255, 255))
    tira.paste(quadro, (0, 34)); tira.paste(zoom.convert("RGB"), (640, 34))
    ImageDraw.Draw(tira).text((8, 6), f"quadro {f} · {q['plano']} · x {float(q['x']):.2f} m · z {float(q['z']):.2f} m · rumo {float(q['rumo_graus']):.0f}° (0 = norte/cima, 90 = leste/direita)",
                              font=fonte(18, "Medium"), fill=(30, 30, 30))
    tiras.append(tira)
folha = Image.new("RGB", (1280, sum(t.height for t in tiras)), (255, 255, 255))
y = 0
for t in tiras:
    folha.paste(t, (0, y)); y += t.height
folha.save(os.path.join(RAIZ, a.saida, "conferencia_marcador.jpg"), quality=88)
print("[overlay] conferência do marcador:", os.path.join(a.saida, "conferencia_marcador.jpg"))
if a.so_conferencia:
    raise SystemExit(0)

for nome, com in ((f"{a.prefixo}-com-planta.mp4", True), (f"{a.prefixo}-limpo.mp4", False)):
    dest = os.path.join(RAIZ, a.saida, nome)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", a.crf, "-preset", "medium", "-movflags", "+faststart", dest], stdin=subprocess.PIPE)
    for f in range(N):
        im = compor(f, com) if com else quadro_base(f).convert("RGB")
        p.stdin.write(np.asarray(im, dtype=np.uint8).tobytes())
    p.stdin.close(); p.wait()
    print(f"[overlay] {dest}: {N} quadros = {N / FPS:.1f} s")
