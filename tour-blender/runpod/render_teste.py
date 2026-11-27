"""Teste de qualidade final: renderiza o quadro de parada de alguns planos de data/shots.json em 1920x1080.
Rodar com:  blender -b render/cena.blend -P runpod/render_teste.py -- <pasta de saída>
Usa a placa NVIDIA via OptiX quando existe; avisa se cair no processador."""
import json, math, os, sys, time
import bpy
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
saida = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else os.path.join(RAIZ, "render/teste")
os.makedirs(saida, exist_ok=True)
rapido = os.environ.get("TESTE_RAPIDO") == "1"
sc = bpy.context.scene
prefs = bpy.context.preferences.addons["cycles"].preferences
usado = "CPU"
for tipo in ("OPTIX", "CUDA"):
    try:
        prefs.compute_device_type = tipo
        (getattr(prefs, "refresh_devices", None) or prefs.get_devices)()
        gpus = [d for d in prefs.devices if d.type == tipo]
        if gpus:
            for d in prefs.devices:
                d.use = d.type == tipo
            sc.cycles.device = "GPU"
            usado = f"{tipo}: " + ", ".join(d.name for d in gpus)
            break
    except Exception as e:
        print("[teste] sem", tipo, e)
print("[teste] dispositivo:", usado)
sc.render.engine = "CYCLES"
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = (1920, 1080, 100) if not rapido else (160, 90, 100)
sc.cycles.samples = 768 if not rapido else 4
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.01
sc.cycles.use_denoising = True
try:
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
except Exception:
    pass
sc.render.use_persistent_data = True
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_depth = "16"
S = json.load(open(os.path.join(RAIZ, "data/shots.json"), encoding="utf-8"))
luz = json.load(open(os.path.join(RAIZ, "blender/luz.json"), encoding="utf-8"))
amb = {"living_a": "living", "living_b": "living", "cozinha": "cozinha", "jantar": "jantar", "home_office": "home_office", "suite_master": "suite_master", "banho_master": "banho_master"}
quais = ["living_a", "jantar", "home_office", "suite_master", "cozinha"] if not rapido else ["living_a"]
linhas = [f"dispositivo: {usado}", f"Blender {bpy.app.version_string}", f"{sc.render.resolution_x}x{sc.render.resolution_y}, até {sc.cycles.samples} amostras, limite de ruído {sc.cycles.adaptive_threshold}"]
for p in [p for p in S["planos"] if p["id"] in quais]:
    x, z, rumo = p["ate"]
    dados = bpy.data.cameras.new(p["id"])
    dados.sensor_width, dados.lens = 36.0, p["lente"]
    dados.clip_start, dados.clip_end = 0.05, 500
    ob = bpy.data.objects.new(p["id"], dados)
    ob.location = (x, -z, p["altura"])
    ob.rotation_euler = (math.radians(90), 0, -math.radians(rumo))
    sc.collection.objects.link(ob)
    sc.camera = ob
    sc.view_settings.exposure = luz.get("exposicao_por_ambiente", {}).get(amb.get(p["id"], ""), 0.0)
    sc.render.filepath = os.path.join(saida, p["id"] + ".png")
    t0 = time.time()
    bpy.ops.render.render(write_still=True)
    dt = time.time() - t0
    linhas.append(f"{p['id']}: {dt:.1f} s")
    print("[teste]", linhas[-1], flush=True)
tempos = [float(l.split(": ")[1].split(" ")[0]) for l in linhas[3:]]
linhas.append(f"média: {sum(tempos) / len(tempos):.1f} s por quadro (o primeiro inclui carregar a cena)")
open(os.path.join(saida, "resumo.txt"), "w").write("\n".join(linhas) + "\n")
print("\n".join(linhas))
