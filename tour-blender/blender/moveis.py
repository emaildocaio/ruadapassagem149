"""Móveis refeitos por código a partir das fotos (o index.html os desenhava simplificados demais).
Chamado por build_scene.py depois de montar a cena. Eixos do Blender: X = leste, Y = norte, Z = cima.
"""
import math

import bmesh
import bpy
from mathutils import Vector


def _mat(nome, cor=None, rug=0.5):
    m = bpy.data.materials.get(nome)
    if m is None:
        m = bpy.data.materials.new(nome)
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        c = [((int(cor[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5)]
        b.inputs["Base Color"].default_value = (*c, 1)
        b.inputs["Roughness"].default_value = rug
    return m


def _obj(nome, bm, mat, col, suave=True):
    me = bpy.data.meshes.new(nome)
    bm.to_mesh(me)
    bm.free()
    for p in me.polygons:
        p.use_smooth = suave
    ob = bpy.data.objects.new(nome, me)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    return ob


def _tubo(nome, pontos, raio, mat, col, fechado=False):
    cu = bpy.data.curves.new(nome, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = raio
    cu.bevel_resolution = 3
    sp = cu.splines.new("POLY")
    sp.points.add(len(pontos) - 1)
    for p, q in zip(sp.points, pontos):
        p.co = (*q, 1)
    sp.use_cyclic_u = fechado
    ob = bpy.data.objects.new(nome, cu)
    ob.data.materials.append(mat)
    col.objects.link(ob)
    return ob


def _revolucao(nome, perfil, mat, col, seg=48):
    """perfil = [(raio, z), ...] de baixo para cima."""
    bm = bmesh.new()
    aneis = []
    for r, z in perfil:
        aneis.append([bm.verts.new((r * math.cos(2 * math.pi * i / seg), r * math.sin(2 * math.pi * i / seg), z)) for i in range(seg)])
    for a, b in zip(aneis, aneis[1:]):
        for i in range(seg):
            bm.faces.new((a[i], a[(i + 1) % seg], b[(i + 1) % seg], b[i]))
    bm.faces.new(list(reversed(aneis[0])))
    bm.faces.new(aneis[-1])
    return _obj(nome, bm, mat, col)


def cadeira_jantar(nome, x, y, rumo, col):
    """Cadeira das fotos 6/60: assento redondo de couro caramelo, estrutura de vergalhão preto em 'trenó',
    encosto curvo de madeira preso por duas hastes. rumo = ângulo (rad) para onde a cadeira olha."""
    preto = _mat("black")
    couro = _mat("caramel", "#b9824f", 0.55)
    madeira = _mat("cadeiraEncosto", "#8a5a30", 0.45)
    raiz = bpy.data.objects.new(nome, None)
    col.objects.link(raiz)
    pecas = []
    # assento: almofada redonda com borda arredondada
    pecas.append(_revolucao(nome + ".assento", [(0.17, 0.425), (0.195, 0.432), (0.205, 0.45), (0.2, 0.468), (0.17, 0.478), (0.0, 0.48)][:5] + [(0.001, 0.48)], couro, col))
    pecas.append(_revolucao(nome + ".base", [(0.15, 0.41), (0.17, 0.425)], preto, col))
    r = 0.0065
    for s in (-1, 1):          # um "trenó" de cada lado: pé da frente, barra no piso, pé de trás que sobe até o encosto
        pecas.append(_tubo(nome + ".tubo", [(s * 0.13, 0.12, 0.42), (s * 0.19, 0.19, 0.03), (s * 0.195, 0.17, r), (s * 0.195, -0.17, r),
                                            (s * 0.19, -0.2, 0.03), (s * 0.14, -0.14, 0.42), (s * 0.17, -0.2, 0.6), (s * 0.19, -0.235, 0.75)], r, preto, col))
    # encosto: arco de madeira (seção 5 × 2 cm)
    bm = bmesh.new()
    n, R, a0, a1 = 24, 0.26, math.radians(205), math.radians(335)
    secs = []
    for i in range(n + 1):
        a = a0 + (a1 - a0) * i / n
        t = abs(i / n - 0.5) * 2                       # afina nas pontas
        h = 0.022 - 0.007 * t
        secs.append([bm.verts.new(((R + dr) * math.cos(a), (R + dr) * math.sin(a) + 0.02, 0.765 + dz))
                     for dr, dz in ((-0.011, -h), (0.011, -h), (0.011, h), (-0.011, h))])
    for a, b in zip(secs, secs[1:]):
        for k in range(4):
            bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k]))
    bm.faces.new(secs[0]); bm.faces.new(list(reversed(secs[-1])))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    enc = _obj(nome + ".encosto", bm, madeira, col)
    mod = enc.modifiers.new("b", "BEVEL"); mod.width = 0.006; mod.segments = 3
    pecas.append(enc)
    for o in pecas:
        o.parent = raiz
    raiz.location = (x, y, 0)
    raiz.rotation_euler = (0, 0, rumo - math.pi / 2)      # o modelo olha para +Y
    return raiz


def mesa_jantar(col, cx, cy):
    """Mesa das fotos 6/60: base cônica de concreto claro (larga no piso), tampo redondo fino cinza-azulado de 1,20 m."""
    base = _revolucao("Jantar.mesaBase", [(0.30, 0.0), (0.30, 0.012), (0.165, 0.70), (0.165, 0.735)], _mat("mesaBase", "#b7b9b6", 0.75), col, 64)
    base.location = (cx, cy, 0)
    return base


def vaso_argola(col, x, y, z, nome="Jantar.vasoArgola"):
    """Vaso branco em forma de argola (foto 57, sobre o aparador)."""
    branco = _mat("ceramicaBranca", "#efece6", 0.5)
    bm = bmesh.new()
    seg, tub, R, r = 40, 14, 0.075, 0.034
    vs = [[bm.verts.new((0, (R + r * math.cos(2 * math.pi * j / tub)) * math.cos(2 * math.pi * i / seg),
                         R + r + (R + r * math.cos(2 * math.pi * j / tub)) * math.sin(2 * math.pi * i / seg))) for j in range(tub)] for i in range(seg)]
    for i in range(seg):
        for j in range(tub):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % tub], vs[i][(j + 1) % tub]))
    for v in bm.verts:
        v.co.x += r * math.sin(0) + (0)
    # a seção do toro precisa de espessura em X
    bm.free()
    bm = bmesh.new()
    vs = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        anel = []
        for j in range(tub):
            b = 2 * math.pi * j / tub
            rad = R + r * math.cos(b)
            anel.append(bm.verts.new((r * 0.8 * math.sin(b), rad * math.cos(a), R + r + rad * math.sin(a))))
        vs.append(anel)
    for i in range(seg):
        for j in range(tub):
            bm.faces.new((vs[i][j], vs[(i + 1) % seg][j], vs[(i + 1) % seg][(j + 1) % tub], vs[i][(j + 1) % tub]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj(nome, bm, branco, col)
    ob.location = (x, y, z)
    ob.rotation_euler = (0, 0, math.radians(25))
    gar = _revolucao(nome + ".gargalo", [(0.02, 0.0), (0.016, 0.035), (0.02, 0.04)], branco, col, 20)
    gar.location = (x, y, z + 2 * (R + r) - 0.012)
    tig = _revolucao("Jantar.tigela", [(0.03, 0.0), (0.065, 0.02), (0.07, 0.05), (0.045, 0.075), (0.02, 0.07)], branco, col, 28)
    tig.location = (x - 0.02, y - 0.3, z)
    return ob


def aplicar(cfg):
    col = bpy.data.collections.get("Moveis") or bpy.data.collections.new("Moveis")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    j = cfg.get("jantar")
    if j:
        cx, cy = j["mesa"][0], -j["mesa"][1]
        centros = {}
        for o in list(bpy.data.objects):
            if o.name.startswith("Jantar.diningChair"):
                k = o.name.split(".")[1]
                P = [o.matrix_world @ v.co for v in o.data.vertices]
                c = sum(P, Vector()) / len(P)
                centros.setdefault(k, []).append(c)
                bpy.data.objects.remove(o, do_unlink=True)
        for k, cs in sorted(centros.items()):
            c = sum(cs, Vector()) / len(cs)
            ang = math.atan2(c.y - cy, c.x - cx) + math.radians(j.get("giro_graus", 0))
            d = j.get("raio_cadeira", 0.66)
            cadeira_jantar("Jantar.cadeira" + k[-1], cx + d * math.cos(ang), cy + d * math.sin(ang), ang + math.pi, col)
        mesa_jantar(col, cx, cy)
        if "vaso_capim" in j:          # vaso branco de gargalo que cobre o vaso de barro do modelo de capim (foto 57)
            x, z, h = j["vaso_capim"]
            v = _revolucao("Jantar.vasoCapim", [(0.07, 0.0), (0.105, 0.1), (0.105, 0.26), (0.075, 0.37), (0.07, 0.42), (0.078, 0.435)], _mat("ceramicaBranca", "#efece6", 0.5), col, 32)
            v.location = (x, -z, h)
        if "vaso_argola" in j:
            x, z, h = j["vaso_argola"]
            vaso_argola(col, x, -z, h)
