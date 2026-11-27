"""Renderiza a cena pela câmera de uma foto de referência e monta a folha foto | render.

    python3 blender/render_comparacao.py --foto 51 --ambiente living [--escala 0.6] [--amostras 96]

Lê render/cena.blend (gerado por build_scene.py) e data/cameras_foto.json (gerado por tools/alinhar_camera.py).
Grava render/cmp_<foto>.png e comparacao/<ambiente>.jpg (foto à esquerda, render à direita, mesmo tamanho).
"""
import argparse
import json
import math
import os
import sys
import time

import bpy
import cv2
import numpy as np

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--foto", required=True)
ap.add_argument("--ambiente", required=True)
ap.add_argument("--escala", type=float, default=0.6)
ap.add_argument("--amostras", type=int, default=96)
ap.add_argument("--exposicao", type=float, default=None)
ap.add_argument("--sufixo", default="")
for k in ("x", "z", "h", "rumo", "lente", "sy"):          # alinhamento manual: troca valores da câmera
    ap.add_argument("--" + k, type=float, default=None)
ap.add_argument("--salvar", action="store_true", help="grava a câmera ajustada em data/cameras_foto.json")
ap.add_argument("--esconder", default="", help="objetos a esconder (trechos do nome, separados por vírgula)")
a = ap.parse_args(argv)

nome = a.foto if not a.foto.isdigit() else f"apto-botafogo-{a.foto}"
ARQ = os.path.join(RAIZ, "data/cameras_foto.json")
banco = json.load(open(ARQ, encoding="utf-8"))
cam = banco.get(nome, {})
import cv2 as _cv
if "foto_px" not in cam:
    _im = _cv.imread(os.path.join(RAIZ, "assets/fotos", nome + ".jpg"))
    cam["foto_px"] = [_im.shape[1], _im.shape[0]]
for k, c in (("x", "x"), ("z", "z"), ("h", "altura"), ("rumo", "rumo_graus"), ("lente", "lente_mm"), ("sy", "shift_y")):
    if getattr(a, k) is not None:
        cam[c] = getattr(a, k)
cam.setdefault("shift_y", 0.0)
if a.salvar:
    cam["_situacao"] = "alinhada à mão, conferida na folha de comparação"
    cam.pop("custo_px", None); cam.pop("pontos", None)
    banco[nome] = cam
    json.dump(banco, open(ARQ, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
luz = json.load(open(os.path.join(RAIZ, "blender/luz.json"), encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))
sc = bpy.context.scene
W, H = cam["foto_px"]
sc.render.resolution_x, sc.render.resolution_y = int(W * a.escala), int(H * a.escala)
sc.render.resolution_percentage = 100
dados = bpy.data.cameras.new("Foto")
dados.sensor_fit = "AUTO"
dados.sensor_width = 36.0
dados.lens = cam["lente_mm"]
dados.shift_y = cam["shift_y"]
dados.clip_start, dados.clip_end = 0.05, 500
ob = bpy.data.objects.new("Foto", dados)
ob.location = (cam["x"], -cam["z"], cam["altura"])
ob.rotation_euler = (math.radians(90), 0, -math.radians(cam["rumo_graus"]))
sc.collection.objects.link(ob)
sc.camera = ob
for trecho in [t for t in a.esconder.split(",") if t]:
    for o in bpy.data.objects:
        if trecho in o.name:
            o.hide_render = True
sc.cycles.samples = a.amostras
sc.cycles.adaptive_threshold = 0.03
expo = a.exposicao if a.exposicao is not None else luz.get("exposicao_por_ambiente", {}).get(a.ambiente, luz.get("exposicao", 0.0))
sc.view_settings.exposure = expo
wb = luz.get("balanco_branco_por_ambiente", {}).get(a.ambiente, luz.get("balanco_branco_k"))
if wb:
    sc.view_settings.use_white_balance = True
    sc.view_settings.white_balance_temperature = wb
saida = os.path.join(RAIZ, f"render/cmp_{a.foto}{a.sufixo}.png")
sc.render.filepath = saida
t0 = time.time()
bpy.ops.render.render(write_still=True)
dt = time.time() - t0

foto = cv2.imread(os.path.join(RAIZ, "assets/fotos", nome + ".jpg"))
rend = cv2.resize(cv2.imread(saida), (W, H), interpolation=cv2.INTER_CUBIC)
mix = cv2.addWeighted(foto, 0.5, rend, 0.5, 0)
folha = np.full((H + 34, W * 2 + 12, 3), 255, np.uint8)
folha[34:, :W] = foto
folha[34:, W + 12:] = rend
cv2.imwrite(os.path.join(RAIZ, f"comparacao/_mix_{a.foto}.jpg"), np.hstack([mix, rend]), [cv2.IMWRITE_JPEG_QUALITY, 80])
cv2.putText(folha, f"FOTO {nome}", (8, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40, 40, 40), 1, cv2.LINE_AA)
cv2.putText(folha, f"RENDER (Blender {bpy.app.version_string}, {a.amostras} amostras, exposicao {expo:+.2f})", (W + 20, 23), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (40, 40, 40), 1, cv2.LINE_AA)
os.makedirs(os.path.join(RAIZ, "comparacao"), exist_ok=True)
dest = os.path.join(RAIZ, f"comparacao/{a.ambiente}{a.sufixo}.jpg")
cv2.imwrite(dest, folha, [cv2.IMWRITE_JPEG_QUALITY, 88])
mf, mr = foto.reshape(-1, 3).mean(0)[::-1], rend.reshape(-1, 3).mean(0)[::-1]
print(f"[comparacao] {dest} | render {dt:.0f} s | cor média foto RGB {mf.round(0)} | render RGB {mr.round(0)}")
