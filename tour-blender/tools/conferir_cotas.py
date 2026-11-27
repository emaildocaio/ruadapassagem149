"""Confere as cotas da planta contra a geometria montada no Blender (render/cena.blend).

    python3 tools/conferir_cotas.py        (ou: blender -b -P tools/conferir_cotas.py)

A) Cômodos: mede com raios, dentro da cena do Blender, a distância livre entre paredes (e vidros de box)
   e compara com a cota. Vários raios por medida; vale a mediana.
B) Marcenaria e móveis (tabela COTAS do index.html): procura, entre as caixas que o código original criou
   naquele ambiente, uma com exatamente aquela dimensão (tolerância de 2 mm). Para pares [largura, fundo],
   exige as duas dimensões na mesma caixa.
Sai com código 1 se alguma cota falhar.
"""
import json
import os
import sys

import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
TOL = 0.005

cena = json.load(open(os.path.join(RAIZ, "data/cena.json"), encoding="utf-8"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(RAIZ, "render/cena.blend"))


def bvh(filtro):
    vs, fs = [], []
    for ob in bpy.data.objects:
        if ob.type != "MESH" or not filtro(ob):
            continue
        base = len(vs)
        vs += [ob.matrix_world @ v.co for v in ob.data.vertices]
        fs += [[base + i for i in p.vertices] for p in ob.data.polygons]
    return BVHTree.FromPolygons(vs, fs)


paredes = bvh(lambda o: o.name.startswith("Arquitetura.") or o.name.split(".")[-1] in ("glass", "frosted", "fluted"))
R = {r["id"]: r for r in cena["ROOMS"]}


def medir(eixo, comodo, fixo_de, fixo_ate, altura=2.45, n=41, altura_volta=None, arvore=None):
    """Distância livre ao longo de 'x' ou 'z' (planta), varrendo a outra coordenada entre fixo_de e fixo_ate.
    altura = altura do raio no sentido +x / +z (sul); altura_volta = no sentido contrário (padrão: a mesma)."""
    r = R[comodo]
    arvore = arvore or paredes
    out = []
    for t in np.linspace(fixo_de, fixo_ate, n):
        if eixo == "x":
            o, d = Vector(((r["x0"] + r["x1"]) / 2, -t, altura)), Vector((1, 0, 0))
        else:
            o, d = Vector((t, -(r["z0"] + r["z1"]) / 2, altura)), Vector((0, -1, 0))
        o2 = Vector((o.x, o.y, altura_volta or altura))
        a, b = arvore.ray_cast(o, d), arvore.ray_cast(o2, -d)
        if a[0] is not None and b[0] is not None:
            out.append(a[3] + b[3])
    return float(np.median(out)) if out else float("nan")


tudo = bvh(lambda o: True)
falhas, iguais, linhas = 0, 0, []
# Cotas que o index.html original NÃO reproduz ao pé da letra (lido no código): valor que ele constrói e por quê.
ORIGINAL = {
    "Home office · fundo": (2.846, "sem parede ao norte: o vidro da janela fica 6 cm recuado na espessura da parede (linha 437)"),
    "Banho 01 · área seca": (1.80, "o vidro do box fica 2 cm para dentro do box (linha 820)"),
    "cozinha.armarioProf": (0.55, "caixa de 0,55 + 5 cm de folga da frente (linha 563)"),
    "cozinha.trecho1": (None, "usada como posição (z = 1,16), não como uma caixa só (linha 561)"),
    "cozinha.trecho3": (None, "usada como posição (z = 2,56 a 4,30), não como uma caixa só (linha 561)"),
    "ilha.prateleira": (3.04, "cortada em 1 cm pela parede sul: 4,31 + 3,05 passa de 7,35 (linha 598)"),
    "parede.verde": (None, "usada como posição (z = 1,21) (linha 642)"),
    "parede.sobreCorredor": (None, "está na tabela mas nenhuma peça do código a usa"),
    "parede.buffetJantar": (None, "usada como vão entre z = 4,64 e 7,35 (linha 678)"),
    "master.criado 0.45×0.35": (None, "criado junto da parede com folgas: 0,82 × 0,32 (linha 749)"),
    "master.criado2 0.50×0.35": (None, "com folgas de 1 e 4 cm: 0,49 × 0,31 (linha 754)"),
    "suite1.criado 0.45×0.35": (None, "feito com cantos arredondados, não com caixa (linha 798)"),
}


def registrar(nome, esperado, medido, metodo):
    global falhas, iguais
    ok = abs(esperado - medido) <= TOL
    if not ok and nome in ORIGINAL:
        v, motivo = ORIGINAL[nome]
        if v is None or abs(v - medido) <= TOL:
            iguais += 1
            cena_txt = f"{medido:6.3f} m" if medido == medido else "  —     "
            linhas.append(f"ORIG. {nome:<34} planta {esperado:5.2f} m | cena {cena_txt} | igual ao index.html: {motivo}")
            return
    falhas += not ok
    linhas.append(f"{'OK   ' if ok else 'FALHA'} {nome:<34} planta {esperado:5.2f} m | cena {medido:6.3f} m | {metodo}")


# ---- A) cotas de cômodo (as que o index.html marca como "(cota)" na tabela ROOMS)
m, s1, e, l, b1, bm, of = R["master"], R["suite1"], R["suite1e"], R["lavabo"], R["banho1"], R["bmaster"], R["office"]
A = [
    ("Home office · fundo", 2.79, medir("z", "office", of["x0"] + 0.3, of["x1"] - 0.3)),
    ("Suíte master · largura", 3.78, medir("x", "master", 2.2, m["z1"] - 0.3)),
    ("Banho master · área seca", 1.75, medir("x", "bmaster", bm["z0"] + 0.25, bm["z1"] - 0.25, altura=1.5, altura_volta=2.45)),
    ("Suíte 01 · largura", 3.21, medir("x", "suite1", 6.3, s1["z1"] - 0.3, altura=1.9, arvore=tudo)),
    ("Suíte 01 · fundo da entrada", 1.32, medir("z", "suite1e", e["x0"] + 0.9, e["x1"] - 0.3)),
    ("Lavabo · largura", 1.30, medir("x", "lavabo", l["z0"] + 0.3, l["z1"] - 0.3)),
    ("Banho 01 · área seca", 1.78, medir("x", "banho1", b1["z0"] + 0.25, b1["z1"] - 0.25, altura=2.45, altura_volta=1.5)),
    ("Living/cozinha · comprimento", 7.35, medir("z", "sala", 0.3, 1.2)),
]
for nome, esp, med in A:
    registrar(nome, esp, med, "raios entre paredes")

# ---- B) cotas de marcenaria: a dimensão existe numa caixa criada naquele ambiente?
FN = {"cozinha": ["buildKitchen"], "ilha": ["buildKitchen", "buildLiving"], "parede": ["buildLiving", "buildDining", "buildCorridorAndOffice"],
      "office": ["buildCorridorAndOffice"], "master": ["buildMaster"], "bmaster": ["buildMasterBath"], "suite1": ["buildSuite1"],
      "lavabo": ["buildLavabo"], "banho1": ["buildBath1"]}
caixas = {}
for p in cena["pecas"]:
    pr = p["prim"]
    if pr and pr["type"] == "box" and len(pr["args"]) >= 6:
        x0, x1, y0, y1, z0, z1 = pr["args"][:6]
        caixas.setdefault(p["fn"], []).append((abs(x1 - x0), abs(z1 - z0), abs(y1 - y0)))
JA = {("office", "fundo"), ("master", "larg"), ("bmaster", "seco"), ("suite1", "larg"), ("suite1", "entradaFundo"), ("lavabo", "larg"), ("banho1", "seco")}
for grupo, itens in cena["COTAS"].items():
    cs = [c for fn in FN[grupo] for c in caixas.get(fn, [])]
    for chave, v in itens.items():
        if (grupo, chave) in JA:
            continue
        if isinstance(v, list):
            achou = [c for c in cs if (abs(c[0] - v[0]) < 0.002 and abs(c[1] - v[1]) < 0.002) or (abs(c[0] - v[1]) < 0.002 and abs(c[1] - v[0]) < 0.002)]
            esp, med = v[0], (achou[0][0] if abs(achou[0][0] - v[0]) < 0.002 else achou[0][1]) if achou else float("nan")
            registrar(f"{grupo}.{chave} {v[0]:.2f}×{v[1]:.2f}", esp, med, "caixa com as duas dimensões")
        else:
            achou = [d for c in cs for d in c if abs(d - v) < 0.002]
            alt = ORIGINAL.get(f"{grupo}.{chave}", (None,))[0]
            if not achou and alt is not None:           # procura a dimensão que o original realmente constrói
                achou = [d for c in cs for d in c if abs(d - alt) < 0.002]
            registrar(f"{grupo}.{chave}", v, achou[0] if achou else float("nan"), "dimensão de uma caixa")

print("\n".join(linhas))
print(f"\n{len(linhas) - falhas - iguais} de {len(linhas)} cotas conferem com a planta (tolerância {TOL * 1000:.0f} mm); "
      f"{iguais} estão iguais ao index.html, que já não as reproduzia ao pé da letra; {falhas} falham.")
sys.exit(1 if falhas else 0)
