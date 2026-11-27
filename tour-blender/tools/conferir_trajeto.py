"""Calcula a duração de cada plano de data/shots.json, amostra a câmera quadro a quadro e confere
velocidade, giro e folga até paredes e móveis. Grava data/camera_track.csv (frame, plano, x, z, altura, rumo, lente).

    python3 tools/conferir_trajeto.py
"""
import csv, json, math, os, sys
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
S = json.load(open(os.path.join(RAIZ, "data/shots.json"), encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))
vs, fs, donos = [], [], []
for ob in bpy.data.objects:
    if ob.type != "MESH" or ob.name.startswith(("Vista", "Tetos")) or ob.name.split(".")[-1] in ("sheer",):
        continue
    base = len(vs)
    vs += [ob.matrix_world @ v.co for v in ob.data.vertices]
    for p in ob.data.polygons:
        fs.append([base + i for i in p.vertices]); donos.append(ob.name)
arv = BVHTree.FromPolygons(vs, fs)
fps, ease = S["fps"], lambda u: u * u * (3 - 2 * u)
linhas, resumo, quadro, ruim = [], [], 0, 0
for p in S["planos"]:
    (x0, z0, r0), (x1, z1, r1) = p["de"], p["ate"]
    dr = (r1 - r0 + 180) % 360 - 180
    dist = math.hypot(x1 - x0, z1 - z0)
    T = max(1.5 * dist / (S["vel_max"] * 0.97), 1.5 * abs(dr) / (S["giro_max"] * 0.97), 3.0)
    parada = 0.0 if p.get("sem_parada") else S["parada_s"]
    n, npar = int(round(T * fps)), int(round(parada * fps))
    pos = []
    for i in range(n + npar):
        u = ease(min(i / n, 1.0))
        pos.append((x0 + (x1 - x0) * u, z0 + (z1 - z0) * u, r0 + dr * u))
    v = max(math.hypot(b[0] - a[0], b[1] - a[1]) * fps for a, b in zip(pos, pos[1:]))
    w = max(abs(b[2] - a[2]) * fps for a, b in zip(pos, pos[1:]))
    folga, quem = 9.9, ""
    for (x, z, r) in pos:
        loc, nor, idx, d = arv.find_nearest(Vector((x, -z, p["altura"])))
        if d is not None and d < folga:
            folga, quem = d, donos[idx]
        linhas.append([quadro, p["id"], round(x, 4), round(z, 4), p["altura"], round(r % 360, 3), p["lente"]]); quadro += 1
    ok = v <= S["vel_max"] + 1e-6 and w <= S["giro_max"] + 1e-6 and folga >= S["folga_min"] and 1.30 <= p["altura"] <= 1.50
    ruim += not ok
    resumo.append(f"{'OK   ' if ok else 'AJUSTAR'} {p['id']:<13} {T + parada:5.1f} s | {dist:4.2f} m | vel máx {v:4.2f} m/s | giro máx {w:4.1f}°/s | folga mín {folga:4.2f} m ({quem}) | altura {p['altura']} | lente {p['lente']} mm | foto {p['foto']}")
total = quadro / fps + S["fechamento"]["duracao_s"]
with open(os.path.join(RAIZ, "data/camera_track.csv"), "w", newline="") as f:
    w_ = csv.writer(f); w_.writerow(["frame", "plano", "x", "z", "altura", "rumo_graus", "lente_mm"]); w_.writerows(linhas)
print("\n".join(resumo))
print(f"\nPasseio: {quadro} quadros = {quadro / fps:.1f} s; com o fechamento: {total:.1f} s (meta: 90 a 120 s). Planos a ajustar: {ruim}.")
sys.exit(1 if ruim else 0)
