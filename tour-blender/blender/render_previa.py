"""Renderiza os quadros da prévia do passeio a partir de data/camera_track.csv (gerado por tools/conferir_trajeto.py).

    python3 blender/render_previa.py [--passo 3] [--amostras 12] [--res 960x540] [--de 0] [--ate 99999] [--saida render/previa]

Cada plano usa a exposição e o balanço de branco do seu ambiente (blender/luz.json), como uma câmera que
ajusta a cada corte. A câmera é sempre nivelada (verticais retas). Quadros já renderizados são pulados:
o comando pode ser interrompido e retomado.
"""
import argparse
import csv
import json
import math
import os
import sys
import time

import bpy

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--passo", type=int, default=3, help="renderiza 1 a cada N quadros (a prévia repete os quadros entre eles)")
ap.add_argument("--amostras", type=int, default=12)
ap.add_argument("--res", default="960x540")
ap.add_argument("--de", type=int, default=0)
ap.add_argument("--ate", type=int, default=10 ** 9)
ap.add_argument("--saida", default="render/previa")
ap.add_argument("--limiar", type=float, default=0.1)
ap.add_argument("--gpu", action="store_true", help="usa a placa de vídeo (OptiX/CUDA)")
ap.add_argument("--qualidade", type=int, default=92, help="qualidade do JPEG")
a = ap.parse_args(argv)

# plano do vídeo -> ambiente de blender/luz.json (exposição e balanço de branco)
AMBIENTE = {"entrada": "jantar", "cozinha": "cozinha", "cozinha_b": "cozinha", "living_a": "living", "living_b": "living",
            "jantar": "jantar", "corredor": "jantar", "home_office": "home_office", "suite_02": "suite_02", "banho_02": "banho_02",
            "suite_master": "suite_master", "suite_master_b": "suite_master", "banho_master": "banho_master", "lavabo": "lavabo"}

luz = json.load(open(os.path.join(RAIZ, "blender/luz.json"), encoding="utf-8"))
trilha = list(csv.DictReader(open(os.path.join(RAIZ, "data/camera_track.csv"))))
bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))
sc = bpy.context.scene
W, H = map(int, a.res.split("x"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = a.qualidade
if a.gpu:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import placa
    print("[gpu] dispositivo:", placa.ativar(sc), flush=True)
sc.render.use_persistent_data = True                 # não remonta a cena a cada quadro
sc.cycles.samples = a.amostras
sc.cycles.adaptive_threshold = a.limiar
sc.cycles.use_denoising = True
dados = bpy.data.cameras.new("Passeio")
dados.sensor_fit, dados.sensor_width = "HORIZONTAL", 36.0
dados.clip_start, dados.clip_end = 0.05, 500
cam = bpy.data.objects.new("Passeio", dados)
sc.collection.objects.link(cam)
sc.camera = cam
os.makedirs(os.path.join(RAIZ, a.saida), exist_ok=True)

feitos, t0 = 0, time.time()
ultima = None                                        # pose do último quadro escolhido: paradas (pose repetida) são renderizadas uma vez só
finais = {}
for q in trilha:
    finais[q["plano"]] = (q["x"], q["z"], q["rumo_graus"])
for q in trilha:
    f = int(q["frame"])
    pose = (q["plano"], q["x"], q["z"], q["rumo_graus"])
    if pose == ultima:
        continue
    chegou = pose[1:] == finais[q["plano"]]            # primeiro quadro da parada: sempre entra, para o plano terminar no enquadramento certo
    if f % a.passo and not chegou and (ultima is None or ultima[0] == q["plano"]):
        continue
    ultima = pose
    if f < a.de or f > a.ate:
        continue
    arq = os.path.join(RAIZ, a.saida, f"q_{f:05d}.jpg")
    if os.path.exists(arq):
        continue
    amb = AMBIENTE.get(q["plano"], "living")
    sc.view_settings.exposure = luz.get("exposicao_por_ambiente", {}).get(amb, 0.0)
    wb = luz.get("balanco_branco_por_ambiente", {}).get(amb, luz.get("balanco_branco_k"))
    if wb:
        sc.view_settings.use_white_balance = True
        sc.view_settings.white_balance_temperature = wb
    dados.lens = float(q["lente_mm"])
    cam.location = (float(q["x"]), -float(q["z"]), float(q["altura"]))
    cam.rotation_euler = (math.radians(90), 0, -math.radians(float(q["rumo_graus"])))
    sc.render.filepath = arq
    bpy.ops.render.render(write_still=True)
    feitos += 1
    if feitos % 10 == 0 or feitos == 1:
        print(f"[previa] quadro {f} ({q['plano']}) | {feitos} feitos | {(time.time() - t0) / feitos:.1f} s por quadro", flush=True)
print(f"[previa] fim: {feitos} quadros em {time.time() - t0:.0f} s", flush=True)
