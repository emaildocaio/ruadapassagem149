"""Encontra a câmera de uma foto de referência (posição, rumo, lente, deslocamento) alinhando as
arestas da cena 3D com as bordas da foto.

    python3 tools/alinhar_camera.py --foto 51 --x 2.6 --z 5.4 --h 1.15 --rumo 0 --lente 16 [--grupos Kitchen,Living]

Como funciona: projeta na foto pontos amostrados nas arestas das caixas grandes da cena (paredes,
bancadas, armários, TV), descartando os que ficam escondidos atrás de outra peça, e mede a distância
de cada ponto até a borda mais próxima da foto (mapa de distância sobre o detector de bordas Canny).
Um otimizador ajusta x, z, altura, rumo, lente e deslocamento vertical até a distância média cair.
A câmera é sempre nivelada (verticais retas), como nas fotos.

Saída: imprime os parâmetros, grava comparacao/_alinha_<foto>.jpg (foto com as arestas por cima) e
atualiza data/cameras_foto.json.
"""
import argparse
import json
import math
import os

import bpy  # noqa: F401  (carrega o mathutils do Blender)
import cv2
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from scipy.optimize import minimize

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
VAZADOS = {"sheer", "glass", "frosted", "fluted", "leaf", "leaf2", "leaf3", "pampas", "blob", "hammock"}

ap = argparse.ArgumentParser()
ap.add_argument("--foto", required=True)
for k in ("x", "z", "h", "rumo", "lente"):
    ap.add_argument("--" + k, type=float, required=True)
ap.add_argument("--sy", type=float, default=0.0, help="deslocamento vertical inicial, em fração da maior dimensão")
ap.add_argument("--grupos", default="", help="funções de origem a usar, ex.: Kitchen,Living (vazio = todas)")
ap.add_argument("--min-aresta", type=float, default=0.30)
ap.add_argument("--trunc", type=float, default=14.0, help="distância máxima contada por ponto, em pixels")
ap.add_argument("--fixar", default="", help="parâmetros que não mudam, ex.: h,lente")
ap.add_argument("--so-desenhar", action="store_true")
a = ap.parse_args()

nome = a.foto if not a.foto.isdigit() else f"apto-botafogo-{a.foto}"
img = cv2.imread(os.path.join(RAIZ, "assets/fotos", nome + ".jpg"))
Hp, Wp = img.shape[:2]
M = max(Wp, Hp)
cinza = cv2.GaussianBlur(cv2.cvtColor(img, cv2.COLOR_BGR2GRAY), (0, 0), 1.2)
bordas = cv2.Canny(cinza, 30, 90)
dist = cv2.distanceTransform(255 - bordas, cv2.DIST_L2, 3)

cena = json.load(open(os.path.join(RAIZ, "data/cena.json"), encoding="utf-8"))
g = np.fromfile(os.path.join(RAIZ, "data/cena_malhas.bin"), dtype="<f4")
tri = np.concatenate([g[p["pos"][0]:p["pos"][0] + p["pos"][1]].reshape(-1, 3) for p in cena["pecas"] if p["mat"] not in VAZADOS])
arvore = BVHTree.FromPolygons([Vector(v) for v in tri], [(i, i + 1, i + 2) for i in range(0, len(tri), 3)])

grupos = [s for s in a.grupos.split(",") if s]
pts = []
for p in cena["pecas"]:
    pr = p["prim"]
    if not pr or pr["type"] != "box" or p["mat"] in VAZADOS or len(pr["args"]) < 6:
        continue
    if grupos and not any(s.lower() in (p["fn"] or "").lower() for s in grupos):
        continue
    x0, x1, y0, y1, z0, z1 = pr["args"][:6]
    lo, hi = np.minimum([x0, y0, z0], [x1, y1, z1]), np.maximum([x0, y0, z0], [x1, y1, z1])
    if sorted(hi - lo)[1] < 0.10:          # barras e perfis finos: geram muitas linhas que a foto não resolve
        continue
    for eixo in range(3):
        comp = hi[eixo] - lo[eixo]
        if comp < a.min_aresta:
            continue
        o1, o2 = [e for e in range(3) if e != eixo]
        for u in (lo[o1], hi[o1]):
            for v in (lo[o2], hi[o2]):
                n = max(2, int(comp / 0.04))
                seg = np.zeros((n, 3))
                seg[:, eixo] = np.linspace(lo[eixo] + 0.01, hi[eixo] - 0.01, n)
                seg[:, o1], seg[:, o2] = u, v
                pts.append(seg)
pts = np.concatenate(pts)


def projetar(q, P=None):
    x, z, h, rumo, lente, sy = q
    P = pts if P is None else P
    r = math.radians(rumo)
    d = np.array([math.sin(r), 0, -math.cos(r)])
    rt = np.array([math.cos(r), 0, math.sin(r)])
    rel = P - np.array([x, h, z])
    prof = rel @ d
    fx = lente / 36.0 * M
    with np.errstate(divide="ignore", invalid="ignore"):
        u = Wp / 2 + fx * (rel @ rt) / prof
        v = Hp / 2 - fx * rel[:, 1] / prof + sy * M
    ok = (prof > 0.15) & (u >= 0) & (u < Wp - 1) & (v >= 0) & (v < Hp - 1)
    return u, v, ok, rel


def mascara_visivel(q):
    u, v, ok, rel = projetar(q)
    o = Vector((q[0], q[2], q[1]))          # câmera em coordenadas do original: (x, altura, z)
    idx = np.nonzero(ok)[0]
    vis = np.zeros(len(pts), bool)
    for i in idx:
        dvec = Vector(rel[i])
        L = dvec.length
        hit = arvore.ray_cast(o, dvec / L, L - 0.03)
        if hit[0] is None:
            vis[i] = True
    return vis


def custo(q, vis):
    u, v, ok, _ = projetar(q)
    m = ok & vis
    lim = np.array([0.9, 0.9, 0.35, 20.0, 8.0, 0.12])       # o quanto cada parâmetro pode se afastar do palpite inicial
    fora = np.abs(np.asarray(q) - Q0) / lim
    if fora.max() > 1 or q[4] < 9 or m.sum() < max(50, 0.5 * vis.sum()):
        return a.trunc * 2 + float(fora.max())
    dd = dist[v[m].astype(int), u[m].astype(int)]
    return float(np.minimum(dd, a.trunc).mean()) + a.trunc * (1 - m.sum() / max(vis.sum(), 1)) * 0.5


q = np.array([a.x, a.z, a.h, a.rumo, a.lente, a.sy], float)
Q0 = q.copy()
if mascara_visivel(q).sum() < 150:
    raise SystemExit(f"Só {int(mascara_visivel(q).sum())} pontos visíveis na posição inicial: a câmera deve estar dentro de um móvel ou parede. Ajuste x/z.")
nomes = ["x", "z", "h", "rumo", "lente", "sy"]
fixos = {s for s in a.fixar.split(",") if s}
livres = [i for i, n in enumerate(nomes) if n not in fixos]
escala = np.array([0.15, 0.15, 0.08, 3.0, 1.5, 0.03])
if not a.so_desenhar:
    trunc_final = a.trunc
    for rodada, tr in enumerate([trunc_final * 4, trunc_final * 2.5, trunc_final * 1.5, trunc_final, trunc_final]):   # do grosso para o fino
        a.trunc = tr
        vis = mascara_visivel(q)            # a visibilidade muda com a câmera: recalcula a cada rodada

        def f(w, q0=q.copy()):
            qq = q0.copy()
            qq[livres] = q0[livres] + w * escala[livres]
            return custo(qq, vis)
        melhor = minimize(f, np.zeros(len(livres)), method="Powell", options={"xtol": 1e-3, "ftol": 1e-4, "maxfev": 1500})
        q[livres] = q[livres] + melhor.x * escala[livres]
        print(f"rodada {rodada}: custo {melhor.fun:.3f} px | " + " ".join(f"{n}={v:.3f}" for n, v in zip(nomes, q)), flush=True)
vis = mascara_visivel(q)
u, v, ok, _ = projetar(q)
m = ok & vis
a.trunc = a.trunc if a.so_desenhar else trunc_final
final = custo(q, vis)
tela = cv2.addWeighted(img, 0.75, np.full_like(img, 255), 0.25, 0)
for uu, vv in zip(u[m].astype(int), v[m].astype(int)):
    cv2.circle(tela, (uu, vv), 1, (0, 0, 255), -1)
os.makedirs(os.path.join(RAIZ, "comparacao"), exist_ok=True)
cv2.imwrite(os.path.join(RAIZ, f"comparacao/_alinha_{a.foto}.jpg"), tela, [cv2.IMWRITE_JPEG_QUALITY, 85])

arq = os.path.join(RAIZ, "data/cameras_foto.json")
banco = json.load(open(arq, encoding="utf-8")) if os.path.exists(arq) else {}
q = [float(t) for t in q]
banco[nome] = {"x": round(q[0], 3), "z": round(q[1], 3), "altura": round(q[2], 3), "rumo_graus": round(q[3] % 360, 2), "lente_mm": round(q[4], 2),
               "shift_y": round(q[5], 4), "foto_px": [Wp, Hp], "custo_px": round(float(final), 3), "pontos": int(m.sum()),
               "_nota": "lente em mm para sensor de 36 mm na maior dimensão da foto; shift_y = deslocamento de lente do Blender (fração da maior dimensão)"}
json.dump(banco, open(arq, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print("final:", banco[nome])
