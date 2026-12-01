"""Fechamento do vídeo: vista aérea do apartamento sem os tetos, com a câmera recuando até a posição
'aerea' do index.html (data/cena.json → roteiro.aerea). Grava os quadros depois do último do passeio.

    python3 blender/render_fechamento.py [--passo 3] [--amostras 12] [--res 960x540] [--saida render/previa] [--exposicao -1.0]
"""
import argparse, csv, json, math, os, sys, time
import bpy
from mathutils import Vector

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:]
ap = argparse.ArgumentParser()
ap.add_argument("--passo", type=int, default=3)
ap.add_argument("--amostras", type=int, default=12)
ap.add_argument("--res", default="960x540")
ap.add_argument("--saida", default="render/previa")
ap.add_argument("--exposicao", type=float, default=-1.0)
ap.add_argument("--so", type=int, default=None, help="renderiza só este quadro do fechamento (teste)")
ap.add_argument("--limiar", type=float, default=0.1)
ap.add_argument("--gpu", action="store_true", help="usa a placa de vídeo (OptiX/CUDA)")
ap.add_argument("--qualidade", type=int, default=92, help="qualidade do JPEG")
a = ap.parse_args(argv)

cena = json.load(open(os.path.join(RAIZ, "data/cena.json"), encoding="utf-8"))
shots = json.load(open(os.path.join(RAIZ, "data/shots.json"), encoding="utf-8"))
N0 = sum(1 for _ in csv.DictReader(open(os.path.join(RAIZ, "data/camera_track.csv"))))
fps = shots["fps"]
total = int(round(shots["fechamento"]["duracao_s"] * fps))
mover = int(round(cena["roteiro"]["CLOSE"]["move"] * fps))
px, py, pz = cena["roteiro"]["aerea"]["pos"]          # eixos do original: x, altura, z
ax, ay, az = cena["roteiro"]["aerea"]["alvo"]
fim, alvo = Vector((px, -pz, py)), Vector((ax, -az, ay))
ini = alvo + (fim - alvo) * 0.6

bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))
sc = bpy.context.scene
for o in bpy.data.objects:                             # tira os tetos e o que pende deles do caminho da câmera
    if o.name.startswith("Tetos") or ".ceil" in o.name:
        o.hide_render = True
W, H = map(int, a.res.split("x"))
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = a.qualidade
if a.gpu:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import placa
    print("[gpu] dispositivo:", placa.ativar(sc), flush=True)
sc.render.use_persistent_data = True
sc.cycles.samples = a.amostras
sc.cycles.adaptive_threshold = a.limiar
sc.cycles.use_denoising = True
sc.view_settings.exposure = a.exposicao
sc.view_settings.use_white_balance = True
sc.view_settings.white_balance_temperature = 6500
dados = bpy.data.cameras.new("Aerea")
dados.sensor_fit, dados.sensor_width, dados.lens = "HORIZONTAL", 36.0, 24.0
dados.clip_start, dados.clip_end = 0.1, 500
cam = bpy.data.objects.new("Aerea", dados)
sc.collection.objects.link(cam)
sc.camera = cam
os.makedirs(os.path.join(RAIZ, a.saida), exist_ok=True)
t0, feitos = time.time(), 0
for i in range(total):
    if a.so is not None and i != a.so:
        continue
    if a.so is None and i % a.passo and i != mover:
        continue
    if i > mover and a.so is None:
        break                                          # depois que a câmera para, o quadro se repete
    arq = os.path.join(RAIZ, a.saida, f"q_{N0 + i:05d}.jpg")
    if os.path.exists(arq) and a.so is None:
        continue
    u = min(i / mover, 1.0)
    u = u * u * (3 - 2 * u)
    cam.location = ini + (fim - ini) * u
    cam.rotation_euler = (alvo - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.render.filepath = arq
    bpy.ops.render.render(write_still=True)
    feitos += 1
print(f"[fechamento] {feitos} quadros em {time.time() - t0:.0f} s (quadros {N0} a {N0 + total - 1})", flush=True)
