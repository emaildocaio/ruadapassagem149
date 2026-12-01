"""Medição na placa de vídeo: 4 quadros do passeio em 1920x1080, em 3 níveis de qualidade.
    blender -b render/cena.blend -P runpod/medir.py -- <pasta de saída>
Grava as imagens (para escolher o nível a olho) e resumo.txt com o tempo por quadro e a conta do vídeo inteiro."""
import csv, json, math, os, sys, time
import bpy
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
sys.path.insert(0, os.path.join(RAIZ, "blender"))
import placa
saida = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(RAIZ, "render/medir")
os.makedirs(saida, exist_ok=True)
rapido = os.environ.get("TESTE_RAPIDO") == "1"
if not bpy.data.filepath:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))
sc = bpy.context.scene
usado = placa.ativar(sc)
print("[medir] dispositivo:", usado, flush=True)
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = (1920, 1080, 100) if not rapido else (160, 90, 100)
sc.cycles.use_adaptive_sampling = True
sc.cycles.use_denoising = True
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "JPEG"
sc.render.image_settings.quality = 97
luz = json.load(open(os.path.join(RAIZ, "blender/luz.json"), encoding="utf-8"))
trilha = list(csv.DictReader(open(os.path.join(RAIZ, "data/camera_track.csv"))))
AMB = {"living_b": "living", "cozinha": "cozinha", "suite_02": "suite_02", "banho_master": "banho_master"}
NIVEIS = [("A", 96, 0.05), ("B", 192, 0.03), ("C", 384, 0.02)] if not rapido else [("A", 2, 0.5)]
dados = bpy.data.cameras.new("Medir")
dados.sensor_fit, dados.sensor_width = "HORIZONTAL", 36.0
dados.clip_start, dados.clip_end = 0.05, 500
cam = bpy.data.objects.new("Medir", dados)
sc.collection.objects.link(cam)
sc.camera = cam
distintos, ult = 0, None
for q in trilha:
    pose = (q["plano"], q["x"], q["z"], q["rumo_graus"])
    distintos += pose != ult
    ult = pose
fech = int(round(json.load(open(os.path.join(RAIZ, "data/cena.json"), encoding="utf-8"))["roteiro"]["CLOSE"]["move"] * 30)) + 1
total = distintos + fech
linhas = [f"dispositivo: {usado}", f"Blender {bpy.app.version_string}", f"{sc.render.resolution_x}x{sc.render.resolution_y}", f"quadros distintos do vídeo: {total}", ""]
aquecido = False
for nivel, amostras, limiar in NIVEIS:
    sc.cycles.samples, sc.cycles.adaptive_threshold = amostras, limiar
    tempos = []
    for plano, amb in AMB.items():
        qs = [q for q in trilha if q["plano"] == plano]
        q = qs[len(qs) // 3]
        sc.view_settings.exposure = luz.get("exposicao_por_ambiente", {}).get(amb, 0.0)
        wb = luz.get("balanco_branco_por_ambiente", {}).get(amb, luz.get("balanco_branco_k"))
        if wb:
            sc.view_settings.use_white_balance = True
            sc.view_settings.white_balance_temperature = wb
        dados.lens = float(q["lente_mm"])
        cam.location = (float(q["x"]), -float(q["z"]), float(q["altura"]))
        cam.rotation_euler = (math.radians(90), 0, -math.radians(float(q["rumo_graus"])))
        sc.render.filepath = os.path.join(saida, f"{nivel}_{plano}.jpg")
        if not aquecido:                               # o primeiro render carrega a cena na placa: não entra na conta
            bpy.ops.render.render(write_still=True)
            aquecido = True
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        tempos.append(time.time() - t0)
        print(f"[medir] nível {nivel} {plano}: {tempos[-1]:.1f} s", flush=True)
    m = sum(tempos) / len(tempos)
    h = m * total / 3600
    linhas.append(f"nível {nivel} ({amostras} amostras, limite de ruído {limiar}): {m:.1f} s por quadro -> vídeo inteiro {h:.1f} h (com 20% de margem: {h * 1.2:.1f} h)")
open(os.path.join(saida, "resumo.txt"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
print("\n".join(linhas))
