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
    for o in list(bpy.data.objects):          # camas de blocos do original saem; entram as feitas por cama()
        if o.type == "MESH" and ".bed." in o.name and not o.name.endswith(".blob"):
            bpy.data.objects.remove(o, do_unlink=True)
    trocar_vasos(col)
    miudezas(cfg, col)
    for j in cfg.get("janelas", []):
        janela(j, col)
    for c in cfg.get("cubas", []):
        cuba(c["nome"], c["caixa"], col)
    for c in cfg.get("camas", []):
        cama(c["nome"], c["x0"], c["x1"], c["z_cab"], c["z_pe"], c, col)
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



def _grade(nome, f, nu, nv, mat, col):
    """Superfície a partir de f(i, j) -> (x, y, z), com nu × nv pontos."""
    bm = bmesh.new()
    vs = [[bm.verts.new(f(i, j)) for j in range(nv)] for i in range(nu)]
    for i in range(nu - 1):
        for j in range(nv - 1):
            bm.faces.new((vs[i][j], vs[i + 1][j], vs[i + 1][j + 1], vs[i][j + 1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return _obj(nome, bm, mat, col)


def _pano(nome, x0, x1, ya, yb, ztop, barra, mat, col, cai_pe=True, raio=0.05, passo=0.02, semente=0.0, folga=0.0):
    """Pano estendido sobre o colchão que cai pelas duas laterais (e pelo pé, se cai_pe) até a altura 'barra',
    com canto arredondado, pregas verticais no caimento e leve amassado em cima."""
    from mathutils import noise
    D = raio * math.pi / 2 + (ztop - raio - barra)
    u0, u1 = x0 - D, x1 + D
    v0, v1 = ya, yb + (D if cai_pe else 0)
    nu, nv = int((u1 - u0) / passo) + 1, int((v1 - v0) / passo) + 1

    def dobra(e):
        if e <= 0:
            return 0.0, 0.0
        if e < raio * math.pi / 2:
            a = e / raio
            return raio * math.sin(a), raio * (1 - math.cos(a))
        return raio, raio + e - raio * math.pi / 2

    def f(i, j):
        u = u0 + (u1 - u0) * i / (nu - 1)
        v = v0 + (v1 - v0) * j / (nv - 1)
        ex = max(x0 - u, u - x1, 0.0)
        ey = max(v - yb, 0.0) if cai_pe else 0.0
        ox, dzx = dobra(ex)
        oy, dzy = dobra(ey)
        x = min(max(u, x0), x1) + (ox + folga) * (1 if u > x1 else -1 if u < x0 else 0)
        y = min(v, yb) + (oy + folga if ey > 0 else 0)
        dz = max(dzx, dzy)
        z = ztop - dz + folga
        cai = min(1.0, max(0.0, (dz - raio) / 0.18))                    # 0 em cima, 1 no caimento
        if dzx >= dzy and ex > 0:
            x += 0.012 * cai * (math.sin(v * 19 + semente) + 0.6 * math.sin(v * 43 + 1.3 + semente)) * (1 if u > x1 else -1)
        elif ey > 0:
            y += 0.012 * cai * (math.sin(u * 19 + semente) + 0.6 * math.sin(u * 43 + 2.1 + semente))
        if dz == 0:
            z += 0.006 * noise.noise(Vector((u * 3.1 + semente, v * 3.1, 0.0))) + 0.002 * noise.noise(Vector((u * 11, v * 11, semente)))
        else:
            z += 0.01 * cai * noise.noise(Vector((u * 5, v * 5, semente)))      # barra levemente irregular
        return (x, y, z)
    return _grade(nome, f, nu, nv, mat, col)


def _travesseiro(nome, cx, cy, zbase, larg, alt, esp, incl_graus, mat, col, giro=0.0, aba=1.1):
    """Travesseiro de pé, encostado na cabeceira (cabeceira no lado -Y): cheio no meio, fino nas bordas."""
    from mathutils import noise
    n = 30
    a = math.radians(180 - incl_graus)
    ca, sa = math.cos(a), math.sin(a)
    cg, sg = math.cos(giro), math.sin(giro)
    for lado in (1, -1):
        def f(i, j, lado=lado):
            u, v = -1 + 2 * i / (n - 1), -1 + 2 * j / (n - 1)
            ua, va = min(1.0, abs(u) * aba), min(1.0, abs(v) * aba)          # os 9% de fora são a aba plana da fronha
            cheio = max(0.03, ((1 - ua ** 4) * (1 - va ** 4)) ** 0.55)
            kx = 1 - 0.06 * (1 - abs(v)) * abs(u) ** 3        # bordas levemente côncavas: os cantos viram "bicos"
            ky = 1 - 0.06 * (1 - abs(u)) * abs(v) ** 3
            lx, ly = larg / 2 * u * kx, alt / 2 * v * ky + alt / 2
            lz = lado * (esp / 2) * cheio * (1 + 0.08 * noise.noise(Vector((u * 2.2, v * 2.2, cx + lado))))
            y2, z2 = ly * ca - lz * sa, ly * sa + lz * ca
            return (cx + lx * cg - y2 * sg, cy + lx * sg + y2 * cg, zbase + z2)
        _grade(nome + (".f" if lado > 0 else ".t"), f, n, n, mat, col)


def _caixa(nome, cx, cy, cz, lx, ly, lz, mat, col):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((cx + v.co.x * lx, cy + v.co.y * ly, cz + v.co.z * lz))
    return _obj(nome, bm, mat, col, suave=False)


def cama(nome, x0, x1, z_cab, z_pe, cores, col, ztop=0.58):
    """Cama das fotos 120 e 40: box de tecido, colcha de piquê caindo pelas laterais e pelo pé, peseira colorida
    e três fileiras de travesseiros. Cabeceira ao sul (z_cab > z_pe nos eixos da planta)."""
    yh, yf = -z_cab, -z_pe
    M = lambda k, cor: _mat(k, cor, 0.92)
    _caixa(nome + ".box", (x0 + x1) / 2, (yh + yf) / 2, 0.19, x1 - x0 - 0.06, yf - yh - 0.04, 0.26, M("grayBed", "#a9a7a1"), col)
    for k, (px, py) in enumerate(((x0 + 0.1, yh + 0.1), (x1 - 0.1, yh + 0.1), (x0 + 0.1, yf - 0.1), (x1 - 0.1, yf - 0.1))):
        pe = _revolucao(f"{nome}.pe{k}", [(0.025, 0.0), (0.025, 0.06)], _mat("black", "#111111"), col, 12)
        pe.location = (px, py, 0)
    _caixa(nome + ".colchao", (x0 + x1) / 2, (yh + yf) / 2, 0.44, x1 - x0 - 0.02, yf - yh - 0.02, 0.26, M("linen", "#f1f0ec"), col)
    barra = cores.get("barra", 0.16)
    _pano(nome + ".colcha", x0, x1, yh, yf, ztop, barra, M(cores["colcha"], "#f1f0ec"), col, semente=x0)
    c0 = yf - cores.get("peseira_de", 0.75)
    _pano(nome + ".peseira", x0, x1, c0, c0 + cores.get("peseira_larg", 0.62), ztop, barra + 0.1, M(cores["peseira"], "#27407a"), col,
          cai_pe=False, semente=x0, folga=0.008)       # mesma semente: acompanha as pregas da colcha sem atravessá-la
    w = x1 - x0
    for k, sx in enumerate((-1, 1)):
        cx = (x0 + x1) / 2 + sx * w * 0.24
        _travesseiro(f"{nome}.trav_a{k}", cx, yh + 0.05, ztop - 0.02, cores.get("trav_larg", 0.72), cores.get("trav_alt", 0.5), 0.2, 72, M("linen", "#f1f0ec"), col)
        _travesseiro(f"{nome}.trav_b{k}", cx - sx * 0.02, yh + cores.get("fronha_dist", 0.2), ztop - 0.02, cores.get("fronha_larg", 0.68), cores.get("fronha_alt", 0.48), 0.18, 66, M(cores["fronha"], "#f1f0ec"), col,
                     aba=cores.get("fronha_aba", 1.1))
        _travesseiro(f"{nome}.almofada{k}", (x0 + x1) / 2 + sx * w * 0.17, yh + 0.36, ztop - 0.02, 0.45, 0.45, 0.17, 62, M(cores["almofada"], "#2f58a0"), col,
                     giro=sx * 0.12)


def vaso_sanitario(nome, P, col):
    """Vaso com caixa acoplada (fotos 9, 81 e 84), no lugar do bloco do original. P = pontos (mundo) do bloco antigo:
    daí saem a posição e para que lado ele olha (a caixa, parte alta, fica nas costas)."""
    import numpy as np
    P = np.array(P)
    lo, hi = P.min(0), P.max(0)
    c = (lo + hi) / 2
    alto = P[P[:, 2] > lo[2] + 0.75 * (hi[2] - lo[2])].mean(0)
    eixo = 0 if (hi[0] - lo[0]) > (hi[1] - lo[1]) else 1                 # o comprimento (≈0,65 m) é o eixo costas→frente
    sinal = -1 if alto[eixo] > c[eixo] else 1                            # frente = lado oposto à caixa
    louca = _mat("china", "#fafaf8", 0.12)
    raiz = bpy.data.objects.new(nome, None)
    col.objects.link(raiz)
    pecas = []
    cx_ = _caixa(nome + ".caixa", 0, 0.095, 0.60, 0.36, 0.17, 0.38, louca, col)
    tp = _caixa(nome + ".tampaCaixa", 0, 0.095, 0.80, 0.38, 0.19, 0.03, louca, col)
    pd = _caixa(nome + ".pedestal", 0, 0.22, 0.2, 0.22, 0.34, 0.40, louca, col)
    for o in (cx_, tp, pd):
        b = o.modifiers.new("canto", "BEVEL"); b.width = 0.018; b.segments = 4
        for f in o.data.polygons:
            f.use_smooth = True
        pecas.append(o)
    bacia = _revolucao(nome + ".bacia", [(0.172, 0.0), (0.178, 0.015), (0.182, 0.3), (0.19, 0.37), (0.196, 0.39), (0.19, 0.40)], louca, col, 40)
    assento = _revolucao(nome + ".assento", [(0.16, 0.407), (0.205, 0.407), (0.208, 0.428), (0.195, 0.44), (0.05, 0.444)], louca, col, 40)
    for o in (bacia, assento):
        o.scale = (0.93, 1.22, 1.0)
        o.location = (0, 0.41, 0)
        pecas.append(o)
    botao = _revolucao(nome + ".botao", [(0.022, 0.0), (0.022, 0.006)], _mat("chrome", "#cfd2d4", 0.15), col, 20)
    botao.location = (0, 0.095, 0.815)
    pecas.append(botao)
    for o in pecas:
        o.parent = raiz
    costas = [c[0], c[1]]
    costas[eixo] = hi[eixo] if sinal < 0 else lo[eixo]
    raiz.location = (costas[0], costas[1], 0)
    ang = {(1, 1): 0.0, (1, -1): math.pi, (0, 1): -math.pi / 2, (0, -1): math.pi / 2}[(eixo, sinal)]   # o modelo olha para +Y
    raiz.rotation_euler = (0, 0, ang)
    return raiz


def trocar_vasos(col):
    grupos = {}
    for o in list(bpy.data.objects):
        if o.type == "MESH" and ".toilet" in o.name and not o.name.endswith(".blob"):
            grupos.setdefault(o.name.split(".")[0], []).extend([tuple(o.matrix_world @ v.co) for v in o.data.vertices])
            bpy.data.objects.remove(o, do_unlink=True)
    for k, P in grupos.items():
        vaso_sanitario(k + ".vaso", P, col)


def cuba(nome, cx, col):
    """Cuba retangular de louça com cavidade (fotos 84, 9 e 81). cx = [x0, y0, z0, x1, y1, z1] nos eixos da planta (y = altura)."""
    x0, h0, z0, x1, h1, z1 = cx
    h1 = max(h1, h0 + 0.16)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector(((x0 + x1) / 2 + v.co.x * (x1 - x0), -(z0 + z1) / 2 + v.co.y * (z1 - z0), (h0 + h1) / 2 + v.co.z * (h1 - h0)))
    topo = max(bm.faces, key=lambda f: f.calc_center_median().z)
    r = bmesh.ops.inset_region(bm, faces=[topo], thickness=0.022)
    r2 = bmesh.ops.extrude_face_region(bm, geom=[topo])
    vs = [e for e in r2["geom"] if isinstance(e, bmesh.types.BMVert)]
    bmesh.ops.translate(bm, verts=vs, vec=(0, 0, -(h1 - h0) + 0.03))
    c = sum((v.co for v in vs), Vector()) / len(vs)
    for v in vs:                                   # fundo um pouco menor que a boca
        v.co.x = c.x + (v.co.x - c.x) * 0.85
        v.co.y = c.y + (v.co.y - c.y) * 0.85
    bmesh.ops.delete(bm, geom=[topo], context="FACES_ONLY") if topo.is_valid and False else None
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    ob = _obj(nome, bm, _mat("china", "#fafaf8", 0.12), col, suave=True)
    b = ob.modifiers.new("canto", "BEVEL"); b.width = 0.012; b.segments = 4; b.limit_method = "ANGLE"
    return ob


def janela(j, col):
    """Janela de caixilho preto com vidro fosco claro, aplicada na face interna de uma parede leste (x = pos).
    Não recorta a parede (o recorte booleano desmontava a malha das paredes): o vidro é um painel que emite a luz do dia,
    como a janela estourada de branco da foto 9. de/ate = extensão ao longo da parede (z da planta), h0/h1 = alturas."""
    z0, z1, h0, h1 = j["de"], j["ate"], j["h0"], j["h1"]
    xv = j["pos"] - 0.02
    vid = bpy.data.materials.new(j["nome"] + ".luz")
    vid.use_nodes = True
    nt = vid.node_tree
    nt.nodes.clear()
    sai = nt.nodes.new("ShaderNodeOutputMaterial")
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (0.9, 0.95, 1.0, 1)
    em.inputs["Strength"].default_value = j.get("forca", 12.0)
    nt.links.new(em.outputs[0], sai.inputs["Surface"])
    _caixa(j["nome"] + ".vidro", xv, -(z0 + z1) / 2, (h0 + h1) / 2, 0.008, z1 - z0, h1 - h0, vid, col)
    pr = _mat("black", "#111111")
    e = j.get("perfil", 0.04)
    for k, (cz, ch, lz, lh) in enumerate(((z0 + e / 2, (h0 + h1) / 2, e, h1 - h0), (z1 - e / 2, (h0 + h1) / 2, e, h1 - h0),
                                         ((z0 + z1) / 2, h0 + e / 2, z1 - z0, e), ((z0 + z1) / 2, h1 - e / 2, z1 - z0, e),
                                         ((z0 + z1) / 2, h0 + (h1 - h0) * j.get("travessa", 0.5), z1 - z0, e))):
        _caixa(f"{j['nome']}.perfil{k}", xv - 0.012, -cz, ch, 0.03, lz, lh, pr, col)


def miudezas(cfg, col):
    """Peças pequenas descritas em data/moveis.json, nos eixos da planta [x, altura, z]:
    tubos (linhas com espessura: torneiras, barras) e cilindros (puxadores, frascos)."""
    for t in cfg.get("tubos", []):
        _tubo(t["nome"], [(x, -z, h) for x, h, z in t["pontos"]], t["raio"], _mat(t["mat"], t.get("cor", "#cfd2d4"), t.get("rug", 0.15)), col)
    for t in cfg.get("torneados", []):          # peças de revolução com perfil próprio (castiçais, vasos): perfil = [[raio, altura], ...]
        x, h, z = t["pos"]
        o = _revolucao(t["nome"], [tuple(q) for q in t["perfil"]], _mat(t["mat"], t.get("cor", "#f4f2ec"), t.get("rug", 0.4)), col, 32)
        o.location = (x, -z, h)
    for n in cfg.get("nos", []):                # escultura em nó (trevo), como a do criado-mudo da foto 38
        x, h, z = n["pos"]
        e = n.get("escala", 0.02)
        pts = []
        for k in range(96):
            a_ = 2 * math.pi * k / 96
            pts.append((x + e * (math.sin(a_) + 2 * math.sin(2 * a_)), -z + e * 0.8 * (-math.sin(3 * a_)), h + e * 3 + e * (math.cos(a_) - 2 * math.cos(2 * a_))))
        _tubo(n["nome"], pts, n.get("raio", 0.011), _mat(n.get("mat", "china"), "#f4f2ec", 0.4), col, fechado=True)
    import random
    for r in cfg.get("ramos", []):              # ramos secos de eucalipto: haste curva com folhas redondas aos pares
        rnd = random.Random(r.get("semente", 1))
        x0, h0, z0 = r["base"]
        folha = _mat(r.get("mat", "eucalipto"), "#8d9684", 0.9)
        bm = bmesh.new()
        for k in range(r.get("n", 5)):
            ang = rnd.uniform(0, 2 * math.pi)
            abre = rnd.uniform(0.15, 0.45) * r.get("abertura", 1.0)
            alt = r["altura"] * rnd.uniform(0.7, 1.0)
            pts = []
            for i in range(9):
                t = i / 8
                d = abre * alt * t * t
                pts.append((x0 + d * math.cos(ang), -z0 + d * math.sin(ang), h0 + alt * t * (1 - 0.15 * t * abre)))
            _tubo(f"{r['nome']}.haste{k}", pts, 0.0025, _mat("eucaliptoHaste", "#6f6a58", 0.9), col)
            for i in range(2, 9):
                for lado in (-1, 1):
                    cx, cy, cz = pts[i]
                    raio = rnd.uniform(0.016, 0.026) * (1.15 - 0.4 * i / 8)
                    n = Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(0.2, 1))).normalized()
                    u = n.orthogonal().normalized()
                    v = n.cross(u)
                    c = Vector((cx, cy, cz)) + u * lado * raio * 0.9
                    vs = [bm.verts.new(c + (u * math.cos(2 * math.pi * q / 10) + v * math.sin(2 * math.pi * q / 10)) * raio) for q in range(10)]
                    bm.faces.new(vs)
        _obj(r["nome"] + ".folhas", bm, folha, col, suave=False)
    for t in cfg.get("travesseiros", []):       # almofadas soltas: pos = [x, altura da base, z], giro em graus (0 = encosto ao sul)
        x, h, z = t["pos"]
        _travesseiro(t["nome"], x, -z, h, t["larg"], t["alt"], t.get("esp", 0.16), t.get("incl", 65), _mat(t["mat"], t.get("cor", "#f1f0ec"), 0.9), col,
                     giro=math.radians(t.get("giro", 0)), aba=t.get("aba", 1.05))
    for t in cfg.get("panos", []):              # mantas: caem pelos dois lados de [x0, x1], entre z0 e z1, até a altura 'barra'
        _pano(t["nome"], t["x0"], t["x1"], -t["z1"], -t["z0"], t["topo"], t["barra"], _mat(t["mat"], t.get("cor", "#8d8f92"), 0.95), col,
              cai_pe=False, raio=t.get("raio", 0.04), semente=t.get("semente", 2.0), folga=t.get("folga", 0.0))
    for t in cfg.get("tampos", []):             # tampo em triângulo arredondado (mesas laterais do living, fotos 43 e 51)
        x, h, z = t["centro"]
        n, R, g = 72, t["raio"], math.radians(t.get("giro", 0))
        bm = bmesh.new()
        aneis = []
        for dz, k in ((0.0, 0.94), (0.006, 1.0), (t["esp"] - 0.006, 1.0), (t["esp"], 0.94)):
            aneis.append([bm.verts.new(((R * k * (1 - 0.16 * math.cos(3 * (2 * math.pi * i / n)))) * math.cos(2 * math.pi * i / n + g),
                                        (R * k * (1 - 0.16 * math.cos(3 * (2 * math.pi * i / n)))) * math.sin(2 * math.pi * i / n + g), dz)) for i in range(n)])
        for a_, b_ in zip(aneis, aneis[1:]):
            for i in range(n):
                bm.faces.new((a_[i], a_[(i + 1) % n], b_[(i + 1) % n], b_[i]))
        bm.faces.new(list(reversed(aneis[0]))); bm.faces.new(aneis[-1])
        o = _obj(t["nome"], bm, _mat(t["mat"], t.get("cor", "#222222"), 0.5), col)
        o.location = (x, -z, h)
    for f in cfg.get("samambaias", []):         # samambaia: frondes que saem do vaso, arqueiam e caem, com folíolos estreitos aos pares
        rnd = random.Random(f.get("semente", 3))
        x0, h0, z0 = f["base"]
        verde = _mat("samambaia", "#4c8a3a", 0.6)
        bm = bmesh.new()
        for k in range(f.get("n", 26)):
            ang = rnd.uniform(0, 2 * math.pi)
            L = f["comp"] * rnd.uniform(0.6, 1.0)
            queda = f.get("queda", 0.6) * rnd.uniform(0.6, 1.2)
            d = Vector((math.cos(ang), math.sin(ang), 0))
            lado = Vector((-d.y, d.x, 0))
            pts = []
            for i in range(15):
                t_ = i / 14
                pts.append(Vector((x0, -z0, h0)) + d * (L * t_) + Vector((0, 0, f.get("arco", 0.16) * math.sin(math.pi * min(t_ * 1.3, 1)) - queda * t_ * t_)))
            for i in range(1, 14):
                t_ = i / 14
                comp = (0.055 * (1 - t_) + 0.012) * f.get("folha", 1.0)
                tang = (pts[i + 1] - pts[i - 1]).normalized()
                for sg in (-1, 1):
                    b0 = pts[i] - tang * 0.012
                    b1 = pts[i] + tang * 0.012
                    ponta = pts[i] + lado * sg * comp + tang * comp * 0.25 + Vector((0, 0, -comp * 0.25))
                    bm.faces.new([bm.verts.new(b0), bm.verts.new(b1), bm.verts.new(ponta)])
            for i in range(14):                 # nervura: fita estreita
                a_, b_ = pts[i], pts[i + 1]
                bm.faces.new([bm.verts.new(a_ - lado * 0.002), bm.verts.new(a_ + lado * 0.002), bm.verts.new(b_ + lado * 0.002), bm.verts.new(b_ - lado * 0.002)])
        _obj(f["nome"], bm, verde, col, suave=False)
        vaso = _revolucao(f["nome"] + ".vaso", [(0.07, 0.0), (0.09, 0.02), (0.1, 0.1), (0.095, 0.12)], _mat("blackMat", "#1b1b1b", 0.6), col, 24)
        vaso.location = (x0, -z0, h0 - 0.1)
    for t in cfg.get("mantas_sobre", []):
        manta_sobre(t, col)
    for c in cfg.get("cilindros", []):
        x, h, z = c["centro"]
        o = _revolucao(c["nome"], [(c["raio"] * 0.85, -c["comp"] / 2), (c["raio"], -c["comp"] / 2 + 0.004), (c["raio"], c["comp"] / 2 - 0.004),
                                   (c["raio"] * 0.85, c["comp"] / 2)], _mat(c["mat"], c.get("cor", "#111111"), c.get("rug", 0.4)), col, 28)
        o.location = (x, -z, h)
        o.rotation_euler = {"y": (0, 0, 0), "x": (0, math.pi / 2, 0), "z": (math.pi / 2, 0, 0)}[c.get("eixo", "y")]


def manta_sobre(t, col):
    """Manta apoiada na forma real do móvel: mede com raios, de cima para baixo, a altura da superfície numa grade e
    estende o pano 6 mm acima dela (nunca abaixo de 'barra'). Suaviza a grade para as quedas virarem dobras."""
    import numpy as np
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    passo = t.get("passo", 0.02)
    xs = np.arange(t["x0"], t["x1"] + 1e-6, passo)
    ys = np.arange(-t["z1"], -t["z0"] + 1e-6, passo)
    H = np.zeros((len(xs), len(ys)))
    for i, x in enumerate(xs):
        for j, y in enumerate(ys):
            ok, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((x, y, 1.6)), Vector((0, 0, -1)))
            H[i, j] = max(loc.z if ok else 0.0, t["barra"])
    S = H.copy()
    for _ in range(t.get("suaviza", 3)):                 # suaviza
        P = np.pad(S, 1, mode="edge")
        S = (P[:-2, 1:-1] + P[2:, 1:-1] + P[1:-1, :-2] + P[1:-1, 2:] + 4 * P[1:-1, 1:-1]) / 8
    S = np.maximum(S, H) + t.get("folga", 0.006)                          # o pano nunca entra no móvel
    from mathutils import noise
    return _grade(t["nome"], lambda i, j: (xs[i], ys[j], S[i, j] + 0.004 * noise.noise(Vector((xs[i] * 6, ys[j] * 6, 0.3)))),
                  len(xs), len(ys), _mat(t["mat"], t.get("cor", "#e9e7e2"), 0.95), col)
