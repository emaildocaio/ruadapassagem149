"""Monta a cena do apartamento no Blender a partir de data/cena.json.

Uso (qualquer um dos dois):
    blender -b -P blender/build_scene.py -- [--out render/cena.blend] [--teste render/teste.png]
    python3 blender/build_scene.py [mesmas opções]        (com o módulo bpy instalado)

A cena .blend é um PRODUTO deste script. As medidas vêm de data/cena.json (extraído do
index.html original); os ajustes de aparência vêm de blender/materiais.json e blender/luz.json.

Eixos: no cena.json (three.js) x = leste, y = cima, z = sul. No Blender: X = x, Y = -z, Z = y.
"""
import argparse
import json
import math
import os
import sys

import bpy
import bmesh  # depois do bpy: no módulo bpy do pip, o bmesh só existe depois de importá-lo
import numpy as np
from mathutils import Vector

RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
NOMES = {
    "buildArchitecture": "Arquitetura", "buildKitchen": "Cozinha", "buildLiving": "Living", "buildDining": "Jantar",
    "buildCorridorAndOffice": "CorredorOffice", "buildMaster": "SuiteMaster", "buildMasterBath": "BanhoMaster",
    "buildSuite1": "Suite01", "buildBath1": "Banho01", "buildLavabo": "Lavabo", "buildBalcony": "Sacada", "buildHall": "Hall",
}


MOVEIS = ("officeChair", "diningChair", "bed", "toilet")


def ler_json(rel, padrao=None):
    caminho = os.path.join(RAIZ, rel)
    if not os.path.exists(caminho):
        return padrao
    with open(caminho, encoding="utf-8") as f:
        return json.load(f)


def para_blender(p):
    """(N,3) em coordenadas do three.js -> coordenadas do Blender."""
    return np.stack([p[:, 0], -p[:, 2], p[:, 1]], axis=1)


def srgb_para_linear(hexa):
    c = np.array([int(hexa[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    lin = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return (*lin, 1.0)


def colecao(nome, pai=None):
    col = bpy.data.collections.get(nome)
    if col is None:
        col = bpy.data.collections.new(nome)
        (pai or bpy.context.scene.collection).children.link(col)
    return col


# ----------------------------------------------------------------------------- materiais
def imagem(arquivo, colorspace="sRGB"):
    caminho = os.path.join(RAIZ, arquivo)
    img = bpy.data.images.load(caminho, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def criar_material(nome, d, cena, ajustes):
    """Material Principled a partir da descrição do original, com sobreposição de blender/materiais.json."""
    a = ajustes.get(nome, {})
    mat = bpy.data.materials.new(nome)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    saida = nt.nodes.new("ShaderNodeOutputMaterial")
    saida.location = (400, 0)

    if d["type"] == "MeshBasicMaterial" and not d.get("map"):          # LEDs: superfície que emite luz
        em = nt.nodes.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = srgb_para_linear(a.get("cor", d["color"]))
        em.inputs["Strength"].default_value = a.get("emissao", 8.0)
        nt.links.new(em.outputs[0], saida.inputs["Surface"])
        return mat

    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(bsdf.outputs[0], saida.inputs["Surface"])
    cor = srgb_para_linear(a.get("cor", d["color"] or "#ffffff"))
    bsdf.inputs["Base Color"].default_value = cor
    bsdf.inputs["Roughness"].default_value = a.get("rugosidade", d["roughness"] if d["roughness"] is not None else 0.5)
    bsdf.inputs["Metallic"].default_value = a.get("metal", d["metalness"] or 0.0)

    tipo = a.get("tipo")
    if tipo is None:
        tipo = {"glass": "vidro", "frosted": "vidro_fosco", "fluted": "vidro_fosco", "sheer": "voil", "mirror": "espelho"}.get(nome)
    if tipo == "vidro":            # vidro de janela/box: fino, sem refração (não escurece o ambiente)
        bsdf.inputs["Base Color"].default_value = (1, 1, 1, 1)
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.0
        bsdf.inputs["IOR"].default_value = 1.0 if a.get("fino", True) else 1.45
        bsdf.inputs["Specular IOR Level"].default_value = 0.5
        misto = nt.nodes.new("ShaderNodeMixShader")           # 8% de reflexo de vidro + 92% transparente
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        brilho = nt.nodes.new("ShaderNodeBsdfGlossy")
        brilho.inputs["Roughness"].default_value = 0.02
        fres = nt.nodes.new("ShaderNodeFresnel")
        fres.inputs["IOR"].default_value = 1.5
        # Na face de saída do vidro o nó Fresnel dá reflexão total em ângulo raso (o vidro ficava preto):
        # o reflexo só vale na face de entrada; na de saída o vidro é totalmente transparente.
        geo = nt.nodes.new("ShaderNodeNewGeometry")
        frente = nt.nodes.new("ShaderNodeMath")
        frente.operation = "SUBTRACT"
        frente.inputs[0].default_value = 1.0
        nt.links.new(geo.outputs["Backfacing"], frente.inputs[1])
        fator = nt.nodes.new("ShaderNodeMath")
        fator.operation = "MULTIPLY"
        nt.links.new(fres.outputs[0], fator.inputs[0])
        nt.links.new(frente.outputs[0], fator.inputs[1])
        nt.links.new(fator.outputs[0], misto.inputs[0])
        nt.links.new(transp.outputs[0], misto.inputs[1])
        nt.links.new(brilho.outputs[0], misto.inputs[2])
        nt.links.new(misto.outputs[0], saida.inputs["Surface"])
        return mat
    if tipo == "vidro_fosco":
        bsdf.inputs["Transmission Weight"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = a.get("rugosidade", 0.35)
        bsdf.inputs["IOR"].default_value = 1.2
        return mat
    if tipo == "voil":             # cortina de voil: deixa passar e espalha a luz
        bsdf.inputs["Roughness"].default_value = 1.0
        misto = nt.nodes.new("ShaderNodeMixShader")
        transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        transp = nt.nodes.new("ShaderNodeBsdfTransparent")
        transl.inputs["Color"].default_value = cor
        misto.inputs[0].default_value = a.get("transparencia", 0.35)
        nt.links.new(transl.outputs[0], misto.inputs[1])
        nt.links.new(transp.outputs[0], misto.inputs[2])
        nt.links.new(misto.outputs[0], saida.inputs["Surface"])
        return mat
    if tipo == "espelho":
        bsdf.inputs["Base Color"].default_value = (0.9, 0.92, 0.92, 1)
        bsdf.inputs["Metallic"].default_value = 1.0
        bsdf.inputs["Roughness"].default_value = 0.0
        return mat

    if tipo == "canelado":         # vidro canelado: deixa passar luz, mas não mostra o que está atrás; frisos verticais em relevo
        bsdf.inputs["Transmission Weight"].default_value = 0.0
        bsdf.inputs["Roughness"].default_value = a.get("rugosidade", 0.3)
        bsdf.inputs["Subsurface Weight"].default_value = 0.0
        co = nt.nodes.new("ShaderNodeTexCoord")
        onda = nt.nodes.new("ShaderNodeTexWave")
        onda.wave_type, onda.bands_direction = "BANDS", "X"
        onda.inputs["Scale"].default_value = 30.0          # um friso a cada ~2 cm
        nt.links.new(co.outputs["Object"], onda.inputs["Vector"])
        rel = nt.nodes.new("ShaderNodeBump")
        rel.inputs["Strength"].default_value = 0.6
        rel.inputs["Distance"].default_value = 0.004
        nt.links.new(onda.outputs["Fac"], rel.inputs["Height"])
        nt.links.new(rel.outputs[0], bsdf.inputs["Normal"])
        transl = nt.nodes.new("ShaderNodeBsdfTranslucent")
        transl.inputs["Color"].default_value = cor
        misto = nt.nodes.new("ShaderNodeMixShader")
        misto.inputs[0].default_value = 0.45
        nt.links.new(bsdf.outputs[0], misto.inputs[1])
        nt.links.new(transl.outputs[0], misto.inputs[2])
        nt.links.new(misto.outputs[0], saida.inputs["Surface"])
        return mat

    if tipo == "porcelanato":      # peças grandes de cor lisa com rejunte fino (tamanho em metros)
        co = nt.nodes.new("ShaderNodeTexCoord")
        tij = nt.nodes.new("ShaderNodeTexBrick")
        tij.offset = 0.0
        lado = a.get("peca_m", 0.9)
        tij.inputs["Scale"].default_value = 1.0
        tij.inputs["Brick Width"].default_value = lado
        tij.inputs["Row Height"].default_value = lado
        tij.inputs["Mortar Size"].default_value = a.get("rejunte_m", 0.0025)
        tij.inputs["Mortar Smooth"].default_value = 0.0
        tij.inputs["Color1"].default_value = cor
        tij.inputs["Color2"].default_value = cor
        tij.inputs["Mortar"].default_value = srgb_para_linear(a.get("cor_rejunte", "#8f8c86"))
        ru = nt.nodes.new("ShaderNodeTexNoise")          # variação leve de brilho, como no porcelanato acetinado
        ru.inputs["Scale"].default_value = 3.0
        rr = nt.nodes.new("ShaderNodeMapRange")
        rr.inputs["To Min"].default_value = a.get("rugosidade", 0.3) - 0.05
        rr.inputs["To Max"].default_value = a.get("rugosidade", 0.3) + 0.08
        nt.links.new(co.outputs["Object"], tij.inputs["Vector"])
        nt.links.new(co.outputs["Object"], ru.inputs["Vector"])
        nt.links.new(ru.outputs[0], rr.inputs["Value"])
        nt.links.new(tij.outputs["Color"], bsdf.inputs["Base Color"])
        nt.links.new(rr.outputs[0], bsdf.inputs["Roughness"])
        return mat

    if a.get("chevron_m"):         # manta em espinha de peixe preto e branco (sofá, fotos 41 e 43)
        per, larg = a["chevron_m"], a.get("chevron_faixa_m", a["chevron_m"] * 0.5)
        co = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(co.outputs["Object"], sep.inputs[0])

        def mat_(op, e0, e1=None, v1=None):
            n = nt.nodes.new("ShaderNodeMath"); n.operation = op
            nt.links.new(e0, n.inputs[0])
            if e1 is not None:
                nt.links.new(e1, n.inputs[1])
            if v1 is not None:
                n.inputs[1].default_value = v1
            return n.outputs[0]
        v = mat_("ADD", sep.outputs["X"], sep.outputs["Z"])            # desce o caimento e atravessa o assento sem quebrar o desenho
        u = mat_("DIVIDE", sep.outputs["Y"], v1=per)
        zig = mat_("MULTIPLY", mat_("ABSOLUTE", mat_("SUBTRACT", mat_("FRACT", u), v1=0.5)), v1=per * 2)
        t = mat_("MULTIPLY", mat_("ADD", v, zig), v1=2 * math.pi / larg)
        faixa = mat_("GREATER_THAN", mat_("SINE", t), v1=0.0)
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = cor
        mx.inputs[7].default_value = srgb_para_linear(a.get("chevron_cor", "#2b2b2d"))
        nt.links.new(faixa, mx.inputs[0])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        bsdf.inputs["Roughness"].default_value = 0.95
        am = nt.nodes.new("ShaderNodeTexNoise"); am.inputs["Scale"].default_value = 6.0
        nt.links.new(co.outputs["Object"], am.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.03
        nt.links.new(am.outputs["Fac"], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], bsdf.inputs["Normal"])
        return mat

    if a.get("listras_m"):         # cerâmica branca com anéis finos tracejados (vasos da suíte master, foto 120)
        co = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(co.outputs["Object"], sep.inputs[0])
        an = nt.nodes.new("ShaderNodeMath"); an.operation = "MULTIPLY"; an.inputs[1].default_value = 2 * math.pi / a["listras_m"]
        nt.links.new(sep.outputs["Z"], an.inputs[0])
        sn = nt.nodes.new("ShaderNodeMath"); sn.operation = "SINE"
        nt.links.new(an.outputs[0], sn.inputs[0])
        g1 = nt.nodes.new("ShaderNodeMath"); g1.operation = "GREATER_THAN"; g1.inputs[1].default_value = 0.9
        nt.links.new(sn.outputs[0], g1.inputs[0])
        at = nt.nodes.new("ShaderNodeMath"); at.operation = "ARCTAN2"          # tracejado ao longo da volta
        nt.links.new(sep.outputs["Y"], at.inputs[0]); nt.links.new(sep.outputs["X"], at.inputs[1])
        am = nt.nodes.new("ShaderNodeMath"); am.operation = "MULTIPLY"; am.inputs[1].default_value = 28.0
        nt.links.new(at.outputs[0], am.inputs[0])
        s2 = nt.nodes.new("ShaderNodeMath"); s2.operation = "SINE"
        nt.links.new(am.outputs[0], s2.inputs[0])
        g2 = nt.nodes.new("ShaderNodeMath"); g2.operation = "GREATER_THAN"; g2.inputs[1].default_value = -0.2
        nt.links.new(s2.outputs[0], g2.inputs[0])
        e_ = nt.nodes.new("ShaderNodeMath"); e_.operation = "MULTIPLY"
        nt.links.new(g1.outputs[0], e_.inputs[0]); nt.links.new(g2.outputs[0], e_.inputs[1])
        mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
        mx.inputs[6].default_value = cor
        mx.inputs[7].default_value = srgb_para_linear(a.get("listras_cor", "#3a3a3c"))
        nt.links.new(e_.outputs[0], mx.inputs[0])
        nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        return mat

    if a.get("piramide"):          # azulejo com relevo de pirâmides (banho master, fotos 84 a 86): grade regular, sem imagem
        cel = a["piramide"]
        co = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(co.outputs["Object"], sep.inputs[0])
        soma = nt.nodes.new("ShaderNodeMath"); soma.operation = "ADD"          # parede em x ou em y: a horizontal é x + y
        nt.links.new(sep.outputs["X"], soma.inputs[0]); nt.links.new(sep.outputs["Y"], soma.inputs[1])
        cmb = nt.nodes.new("ShaderNodeCombineXYZ")
        nt.links.new(soma.outputs[0], cmb.inputs["X"]); nt.links.new(sep.outputs["Z"], cmb.inputs["Y"])
        vo = nt.nodes.new("ShaderNodeTexVoronoi")
        vo.voronoi_dimensions = "2D"
        vo.distance = "CHEBYCHEV"
        vo.inputs["Scale"].default_value = 1 / cel
        vo.inputs["Randomness"].default_value = 0.0
        nt.links.new(cmb.outputs[0], vo.inputs["Vector"])
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 0.5
        nt.links.new(vo.outputs["Distance"], inv.inputs[1])
        bp = nt.nodes.new("ShaderNodeBump")
        bp.inputs["Strength"].default_value = a.get("relevo", 1.0)
        bp.inputs["Distance"].default_value = cel * 0.25
        nt.links.new(inv.outputs[0], bp.inputs["Height"])
        nt.links.new(bp.outputs[0], bsdf.inputs["Normal"])
        if a.get("rejunte_m"):         # linhas de rejunte entre as peças (peça = rejunte_m de lado)
            vr = nt.nodes.new("ShaderNodeTexVoronoi")
            vr.voronoi_dimensions = "2D"
            vr.distance = "CHEBYCHEV"
            vr.inputs["Scale"].default_value = 1 / a["rejunte_m"]
            vr.inputs["Randomness"].default_value = 0.0
            nt.links.new(cmb.outputs[0], vr.inputs["Vector"])
            lim = nt.nodes.new("ShaderNodeMath"); lim.operation = "GREATER_THAN"; lim.inputs[1].default_value = 0.485
            nt.links.new(vr.outputs["Distance"], lim.inputs[0])
            mx = nt.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"
            mx.inputs[6].default_value = cor
            mx.inputs[7].default_value = srgb_para_linear(a.get("rejunte_cor", "#c9d0d2"))
            nt.links.new(lim.outputs[0], mx.inputs[0])
            nt.links.new(mx.outputs[2], bsdf.inputs["Base Color"])
        return mat

    if a.get("tecido"):            # roupa de cama: trama em relevo (piquê = quadriculado; sarja = fios) + amassado suave, sem imagem
        t = a["tecido"]
        co = nt.nodes.new("ShaderNodeTexCoord")
        bsdf.inputs["Roughness"].default_value = a.get("rugosidade", 0.92)
        for chave, v in (("Sheen Weight", 0.35), ("Sheen Roughness", 0.5)):
            if chave in bsdf.inputs:
                bsdf.inputs[chave].default_value = v
        cel = t.get("celula_m", 0.012)
        vo = nt.nodes.new("ShaderNodeTexVoronoi")          # grade regular de "almofadinhas" (distância de Chebyshev, sem acaso)
        vo.distance = "CHEBYCHEV"
        vo.inputs["Scale"].default_value = 1 / cel
        vo.inputs["Randomness"].default_value = t.get("acaso", 0.0)
        nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
        inv = nt.nodes.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 0.5
        nt.links.new(vo.outputs["Distance"], inv.inputs[1])
        b1 = nt.nodes.new("ShaderNodeBump")
        b1.inputs["Strength"].default_value = t.get("relevo", 0.6)
        b1.inputs["Distance"].default_value = cel * 0.35
        nt.links.new(inv.outputs[0], b1.inputs["Height"])
        fio = nt.nodes.new("ShaderNodeTexNoise")           # fios: ruído fino esticado
        fio.inputs["Scale"].default_value = 900.0
        fio.inputs["Detail"].default_value = 2.0
        nt.links.new(co.outputs["Object"], fio.inputs["Vector"])
        b2 = nt.nodes.new("ShaderNodeBump")
        b2.inputs["Strength"].default_value = 0.25
        b2.inputs["Distance"].default_value = 0.0006
        nt.links.new(fio.outputs["Fac"], b2.inputs["Height"])
        nt.links.new(b1.outputs[0], b2.inputs["Normal"])
        am = nt.nodes.new("ShaderNodeTexNoise")            # amassado: ondas largas e suaves
        am.inputs["Scale"].default_value = t.get("amassado_escala", 5.0)
        am.inputs["Detail"].default_value = 3.0
        am.inputs["Roughness"].default_value = 0.45
        nt.links.new(co.outputs["Object"], am.inputs["Vector"])
        b3 = nt.nodes.new("ShaderNodeBump")
        b3.inputs["Strength"].default_value = t.get("amassado", 0.5)
        b3.inputs["Distance"].default_value = 0.03
        nt.links.new(am.outputs["Fac"], b3.inputs["Height"])
        nt.links.new(b2.outputs[0], b3.inputs["Normal"])
        nt.links.new(b3.outputs[0], bsdf.inputs["Normal"])
        mix = nt.nodes.new("ShaderNodeMix")                # o fundo de cada célula fica um pouco mais escuro (sombra da trama)
        mix.data_type = "RGBA"
        mix.inputs[6].default_value = cor
        mix.inputs[7].default_value = tuple(c * t.get("sombra", 0.82) for c in cor[:3]) + (1,)
        nt.links.new(vo.outputs["Distance"], mix.inputs[0])
        nt.links.new(mix.outputs[2], bsdf.inputs["Base Color"])
        return mat

    if a.get("pbr"):               # textura física (cor, rugosidade, relevo) em escala real, projetada em caixa: emenda sem esticar
        pasta = os.path.join("assets/texturas", a["pbr"])
        arqs = {f.split(".")[0]: f for f in os.listdir(os.path.join(RAIZ, pasta))}
        co = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        t = a.get("tamanho_m", 1.0)
        mp.inputs["Scale"].default_value = (1 / t, 1 / t, 1 / t)
        mp.inputs["Rotation"].default_value = tuple(math.radians(v) for v in a.get("giro_graus", (0, 0, 0)))
        nt.links.new(co.outputs["Object"], mp.inputs["Vector"])

        def tex(chave, espaco):
            n = nt.nodes.new("ShaderNodeTexImage")
            n.image = imagem(os.path.join(pasta, arqs[chave]), espaco)
            n.projection = "BOX"
            n.projection_blend = 0.15
            nt.links.new(mp.outputs[0], n.inputs["Vector"])
            return n
        dif = tex("diff", "sRGB")
        hsv = nt.nodes.new("ShaderNodeHueSaturation")
        hsv.inputs["Saturation"].default_value = a.get("saturacao", 1.0)
        hsv.inputs["Value"].default_value = a.get("brilho", 1.0)
        nt.links.new(dif.outputs["Color"], hsv.inputs["Color"])
        mult = nt.nodes.new("ShaderNodeMix")
        mult.data_type, mult.blend_type = "RGBA", "MULTIPLY"
        mult.inputs[0].default_value = 1.0
        nt.links.new(hsv.outputs["Color"], mult.inputs[6])
        mult.inputs[7].default_value = srgb_para_linear(a.get("tinta", "#ffffff"))
        nt.links.new(mult.outputs[2], bsdf.inputs["Base Color"])
        if "rough" in arqs and "rugosidade" not in a:
            nt.links.new(tex("rough", "Non-Color").outputs["Color"], bsdf.inputs["Roughness"])
        if "nor" in arqs:
            nm = nt.nodes.new("ShaderNodeNormalMap")
            nm.inputs["Strength"].default_value = a.get("relevo", 1.0)
            nt.links.new(tex("nor", "Non-Color").outputs["Color"], nm.inputs["Color"])
            nt.links.new(nm.outputs[0], bsdf.inputs["Normal"])
        return mat

    m = d.get("map")
    if m and m["tex"] in cena["texturas"]:
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = imagem("data/" + cena["texturas"][m["tex"]]["arquivo"])
        tex.location = (-500, 0)
        uv = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Scale"].default_value = (m["repeat"][0], m["repeat"][1], 1)
        nt.links.new(uv.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs[0], tex.inputs["Vector"])
        mult = nt.nodes.new("ShaderNodeMix")
        mult.data_type = "RGBA"
        mult.blend_type = "MULTIPLY"
        mult.inputs[0].default_value = 1.0
        nt.links.new(tex.outputs["Color"], mult.inputs[6])
        mult.inputs[7].default_value = cor
        nt.links.new(mult.outputs[2], bsdf.inputs["Base Color"])
        if d.get("alphaTest"):
            nt.links.new(tex.outputs["Alpha"], bsdf.inputs["Alpha"])
        b = d.get("bumpMap")
        if b and b["tex"] in cena["texturas"]:
            tb = nt.nodes.new("ShaderNodeTexImage")
            tb.image = imagem("data/" + cena["texturas"][b["tex"]]["arquivo"], "Non-Color")
            mb = nt.nodes.new("ShaderNodeMapping")
            mb.inputs["Scale"].default_value = (b["repeat"][0], b["repeat"][1], 1)
            nt.links.new(uv.outputs["UV"], mb.inputs["Vector"])
            nt.links.new(mb.outputs[0], tb.inputs["Vector"])
            bump = nt.nodes.new("ShaderNodeBump")
            bump.inputs["Strength"].default_value = a.get("relevo", 0.25)
            bump.inputs["Distance"].default_value = 0.002 * (d.get("bumpScale") or 1)
            nt.links.new(tb.outputs["Color"], bump.inputs["Height"])
            nt.links.new(bump.outputs[0], bsdf.inputs["Normal"])
    if d.get("transparent") and d.get("opacity", 1) < 1:
        bsdf.inputs["Alpha"].default_value = d["opacity"]
    return mat


# ----------------------------------------------------------------------------- malhas
def criar_malha(nome, pos, uv, material, col, angulo_suave=40.0):
    """pos: (N,3) triângulos não indexados, já em coordenadas do Blender. uv: (N,2) ou None."""
    n = len(pos)
    me = bpy.data.meshes.new(nome)
    me.vertices.add(n)
    me.vertices.foreach_set("co", pos.astype(np.float32).ravel())
    me.loops.add(n)
    me.loops.foreach_set("vertex_index", np.arange(n, dtype=np.int32))
    me.polygons.add(n // 3)
    me.polygons.foreach_set("loop_start", np.arange(0, n, 3, dtype=np.int32))
    me.polygons.foreach_set("loop_total", np.full(n // 3, 3, dtype=np.int32))
    if uv is not None:
        camada = me.uv_layers.new(name="UVMap")
        camada.data.foreach_set("uv", uv.astype(np.float32).ravel())
    me.update(calc_edges=True)
    me.validate()
    # solda os vértices repetidos e marca como "vivas" só as arestas com dobra forte (caixas ficam facetadas, cilindros lisos)
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    lim = math.radians(angulo_suave)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        e.smooth = len(e.link_faces) == 2 and e.calc_face_angle(math.pi) < lim
    bm.to_mesh(me)
    bm.free()
    if material is not None:
        me.materials.append(material)
    ob = bpy.data.objects.new(nome, me)
    col.objects.link(ob)
    return ob


def montar(cena, ajustes, incluir_hall=True):
    g = np.fromfile(os.path.join(RAIZ, "data/cena_malhas.bin"), dtype="<f4")
    fatia = lambda r, k: g[r[0]:r[0] + r[1]].reshape(-1, k)
    mats = {k: criar_material(k, d, cena, ajustes) for k, d in cena["materiais"].items()}

    aj = ler_json("data/ajustes.json", {})
    for nome, d in aj.get("materiais", {}).items():
        base = {"type": "MeshStandardMaterial", "color": d.get("color", "#ffffff"), "roughness": d.get("roughness", 0.5), "metalness": d.get("metalness", 0.0),
                "map": None, "bumpMap": None, "opacity": 1, "transparent": False}
        aj_mat = dict(ajustes)
        if d.get("tipo"):
            aj_mat[nome] = {**aj_mat.get(nome, {}), "tipo": d["tipo"], "cor": d.get("color", "#ffffff"), "rugosidade": d.get("roughness", 0.5)}
        mats[nome] = criar_material(nome, base, cena, aj_mat)

    def casa(p, P, f):
        if "ids" in f and p["i"] not in f["ids"]:
            return False
        if "fn" in f and p["fn"] != f["fn"]:
            return False
        if "via" in f and f["via"] not in p["via"]:
            return False
        if "mat" in f and "para" in f and p["mat"] != f["mat"]:
            return False
        if "ymin_lt" in f and not P[:, 1].min() < f["ymin_lt"]:
            return False
        if "ymax_gt" in f and not P[:, 1].max() > f["ymax_gt"]:
            return False
        if "perto" in f:                     # [x, z, raio]: só peças cujo centro em planta está nesse círculo
            cx, cz = (P[:, 0].min() + P[:, 0].max()) / 2, (P[:, 2].min() + P[:, 2].max()) / 2
            if (cx - f["perto"][0]) ** 2 + (cz - f["perto"][1]) ** 2 > f["perto"][2] ** 2:
                return False
        if "so_mat" in f and p["mat"] != f["so_mat"]:
            return False
        return any(k in f for k in ("ids", "fn", "via", "perto"))

    aprox = {}                                   # peça -> deslocamento (móveis aproximados de um ponto, unidade por unidade)
    for f in aj.get("aproximar", []):
        unidades = []
        for p in cena["pecas"]:
            P = fatia(p["pos"], 3)
            if not casa(p, P, f):
                continue
            c = P.mean(0)
            u = next((u for u in unidades if abs(u["c"][0] - c[0]) + abs(u["c"][1] - c[2]) < 0.75), None)
            if u is None:
                u = {"c": (c[0], c[2]), "ids": []}
                unidades.append(u)
            u["ids"].append(p["i"])
        for u in unidades:
            v = np.array([f["centro"][0] - u["c"][0], 0.0, f["centro"][1] - u["c"][1]])
            v = v / max(np.linalg.norm(v), 1e-6) * f["dist"]
            for i in u["ids"]:
                aprox[i] = v

    copias = []                                  # peças repetidas com deslocamento (ex.: fechar o voil em todo o vão)
    for f in aj.get("copiar", []):
        for p in cena["pecas"]:
            if p["i"] in f["ids"]:
                for d in f["ds"]:
                    copias.append({**p, "i": 100000 + len(copias), "_d": d})
    grupos, instancias, geo = {}, {}, {}
    for p in cena["pecas"] + copias:
        if p["mat"] == "blob":          # "sombra de contato" pintada do original: o Cycles calcula a sombra de verdade
            continue
        P = fatia(p["pos"], 3) + np.array(p.get("_d", [0, 0, 0]), dtype=np.float32)
        if any(casa(p, P, f) for f in aj.get("remover", [])):
            continue
        for f in aj.get("mover", []):
            if casa(p, P, f):
                P = P + np.array(f["d"], dtype=np.float32)
        if p["i"] in aprox:
            P = P + aprox[p["i"]].astype(np.float32)
        for f in aj.get("material", []):
            if casa(p, P, f):
                p = {**p, "mat": f.get("para") or f["mat"]}
        geo[p["i"]] = P
        if p["fn"] == "buildHall" and not incluir_hall:
            continue
        grupo = "Tetos" if p["builder"] == "BC" else NOMES.get(p["fn"], p["fn"] or "Outros")
        movel = next((v for v in p["via"] if v in MOVEIS), None)          # móveis feitos por uma função própria ficam em objetos separados
        if movel in ("officeChair", "diningChair"):                      # várias unidades por cômodo: separa pela posição em planta
            c = geo[p["i"]].mean(0)
            lista = instancias.setdefault((grupo, movel), [])
            k = next((i for i, q in enumerate(lista) if abs(q[0] - c[0]) + abs(q[1] - c[2]) < 0.75), None)
            if k is None:
                lista.append((c[0], c[2]))
                k = len(lista) - 1
            movel = f"{movel}{k}"
        chave = (grupo + ("." + movel if movel else ""), p["mat"])
        grupos.setdefault(chave, []).append(p)
    raiz = colecao("Apartamento")
    objs = []
    for (grupo, mat), pecas in sorted(grupos.items()):
        pos = np.concatenate([geo[p["i"]] for p in pecas])
        tem_uv = all(p["uv"] for p in pecas)
        uv = np.concatenate([fatia(p["uv"], 2) for p in pecas]) if tem_uv else None
        ob = criar_malha(f"{grupo}.{mat}", para_blender(pos), uv, mats[mat], colecao(grupo.split(".")[0], raiz))
        ob["origem"] = sorted({p["linha"] for p in pecas if p["linha"]})[:64]
        objs.append(ob)

    for cx in aj.get("caixas", []):              # peças novas: [x0, x1, y0, y1, z0, z1] nos eixos do original
        x0, x1, y0, y1, z0, z1 = cx["caixa"]
        V = np.array([[x, y, z] for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)], dtype=np.float32)
        Q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
        tri = np.concatenate([V[[q[0], q[1], q[2], q[0], q[2], q[3]]] for q in Q])
        objs.append(criar_malha(cx["nome"], para_blender(tri), None, mats[cx["mat"]], colecao(cx["nome"].split(".")[0], raiz)))
    tex_troca = aj.get("texturas", {})
    extra_d = {e["i"]: np.array(e["d"], dtype=np.float32) for e in aj.get("extras_mover", [])}

    # peças fora do construtor: quadros (com a arte do original) e espelhos
    col_extra = colecao("Quadros_Espelhos", raiz)
    for e in cena["extras"]:
        if e["grupo"] == "vista":       # vista pela janela: plano distante (25 m) com o recorte desfocado das fotos do Caio
            mat = bpy.data.materials.new(f"Vista.{e['i']}")
            mat.use_nodes = True
            nt = mat.node_tree
            nt.nodes.clear()
            sai = nt.nodes.new("ShaderNodeOutputMaterial")
            em = nt.nodes.new("ShaderNodeEmission")
            tx = nt.nodes.new("ShaderNodeTexImage")
            chave_tx = e["material"]["map"]["tex"]
            tx.image = imagem(aj["texturas"][chave_tx] if chave_tx in aj.get("texturas", {}) else "data/" + cena["texturas"][chave_tx]["arquivo"])
            tx.extension = "EXTEND"
            em.inputs["Strength"].default_value = ler_json("blender/luz.json").get("vista_forca", 3.0)
            nt.links.new(tx.outputs["Color"], em.inputs["Color"])
            nt.links.new(em.outputs[0], sai.inputs["Surface"])
            ob = criar_malha(f"Vista.{e['i']}", para_blender(fatia(e["pos"], 3)), fatia(e["uv"], 2), mat, colecao("Vista", raiz))
            ob.visible_diffuse = ob.visible_shadow = ob.visible_volume_scatter = False     # aparece na câmera e nos reflexos, mas não tapa o sol nem o céu
            objs.append(ob)
            continue
        if e["grupo"] != "EXTRA":
            continue                    # o céu pintado do original é substituído pelo céu físico (luz.json)
        bruto = fatia(e["pos"], 3) + extra_d.get(e["i"], 0)
        fator = {x["i"]: x["fator"] for x in aj.get("extras_escala", [])}.get(e["i"])
        if fator:                       # aumenta/diminui um quadro ou espelho em torno do próprio centro
            c0 = (bruto.min(0) + bruto.max(0)) / 2
            bruto = (c0 + (bruto - c0) * np.array(fator, dtype=np.float32)).astype(np.float32)     # número ou [x, altura, z]
        pos = para_blender(bruto)
        uv = fatia(e["uv"], 2) if e["uv"] else None
        if e["classe"] == "Reflector":
            m = mats["mirror"]
            nome = f"Espelho.{e['i']}"
        else:
            d = e["material"]
            nome = f"Quadro.{(d.get('map') or {}).get('tex', e['i'])}.{e['i']}"
            tx = (d.get("map") or {}).get("tex")
            por_extra = aj.get("texturas_extra", {}).get(str(e["i"]))
            if por_extra:                        # arte trocada só neste quadro (a mesma textura original serve a mais de um)
                cena_q = {**cena, "texturas": {**cena["texturas"], tx: {"arquivo": "../" + por_extra}}}
                m = criar_material(nome, d, cena_q, ajustes)
            elif tx in tex_troca:                # arte do quadro trocada por recorte retificado de uma foto do Caio
                cena_q = {**cena, "texturas": {**cena["texturas"], tx: {"arquivo": "../" + tex_troca[tx]}}}
                m = criar_material(nome, d, cena_q, ajustes)
            else:
                m = criar_material(nome, d, cena, ajustes)
        objs.append(criar_malha(nome, pos, uv, m, col_extra))
    return objs


# ----------------------------------------------------------------------------- modelos 3D reais
def caixa_mundo(objs):
    pts = np.array([o.matrix_world @ Vector(c) for o in objs if o.type == "MESH" for c in o.bound_box])
    return pts.min(0), pts.max(0)


def aplicar_modelos(lista):
    """Troca móveis feitos por código por modelos glTF (blender/modelos.json). O modelo é girado, posto em escala
    e encaixado na caixa ocupada pelas peças que ele substitui (ou em 'caixa' explícita: [x0, x1, z0, z1] da planta)."""
    col = colecao("Modelos")
    for m in lista or []:
        if m.get("desligado"):
            continue
        alvos = [o for o in bpy.data.objects if any(o.name.startswith(pre) for pre in m["substitui"])]
        if not alvos and "caixa" not in m:
            print("[modelos] nada para substituir:", m["substitui"])
            continue
        if "caixa" in m:
            x0, x1, z0, z1 = m["caixa"]
            lo, hi = np.array([x0, -z1, 0.0]), np.array([x1, -z0, m.get("altura", 1.0)])
        else:
            lo, hi = caixa_mundo(alvos)
        for o in [o for o in bpy.data.objects if any(o.name.startswith(pre) for pre in m["substitui"] + m.get("remove", []))]:
            bpy.data.objects.remove(o, do_unlink=True)
        antes = set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=os.path.join(RAIZ, "assets/modelos", m["modelo"], "scene.gltf"))
        novos = [o for o in bpy.data.objects if o not in antes]
        raiz = bpy.data.objects.new("Modelo." + m["nome"], None)
        col.objects.link(raiz)
        for o in novos:
            for c in list(o.users_collection):
                c.objects.unlink(o)
            col.objects.link(o)
            if o.parent is None:
                o.parent = raiz
        malhas = [o for o in novos if o.type == "MESH"]
        giro = m.get("giro_z", 0)
        if "costas" in m:          # escolhe sozinho o giro (0/90/180/270) que põe o encosto (parte mais alta) do lado pedido
            alvo = {"oeste": (-1, 0), "leste": (1, 0), "norte": (0, 1), "sul": (0, -1)}[m["costas"]]
            melhor = None
            for g_ in (0, 90, 180, 270):
                raiz.rotation_euler = (0, 0, math.radians(g_))
                bpy.context.view_layer.update()
                P = np.array([o.matrix_world @ v.co for o in malhas for v in o.data.vertices])
                alto = P[P[:, 2] > P[:, 2].min() + 0.8 * (P[:, 2].max() - P[:, 2].min())]
                c = (P.min(0) + P.max(0)) / 2
                nota = float((alto[:, 0].mean() - c[0]) * alvo[0] + (alto[:, 1].mean() - c[1]) * alvo[1])
                if melhor is None or nota > melhor[0]:
                    melhor = (nota, g_)
            giro = melhor[1]
        raiz.rotation_euler = (0, 0, math.radians(giro))
        bpy.context.view_layer.update()
        a0, a1 = caixa_mundo(malhas)
        if m.get("ajuste", "comprimento") == "altura":
            k = (m.get("altura") or (hi[2] - lo[2])) / (a1[2] - a0[2])
        else:
            k = max(hi[0] - lo[0], hi[1] - lo[1]) / max(a1[0] - a0[0], a1[1] - a0[1])
        k *= m.get("escala", 1.0)
        raiz.scale = (k, k, k)
        bpy.context.view_layer.update()
        a0, a1 = caixa_mundo(malhas)
        piso = m.get("piso", 0.0)
        if m.get("assentar"):      # procura, de cima para baixo, a superfície (prateleira, aparador, piso) sob o centro da caixa
            for o in novos:
                o.hide_set(True) if False else None
            cxy = ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)
            dg = bpy.context.evaluated_depsgraph_get()
            origem = Vector((cxy[0], cxy[1], piso + m.get("assentar_de", 0.35)))
            for _ in range(6):
                ok, loc, nor, idx, ob, mat_ = bpy.context.scene.ray_cast(dg, origem, Vector((0, 0, -1)))
                if not ok:
                    break
                dono = ob
                while dono.parent is not None:
                    dono = dono.parent
                if dono == raiz or ob in novos:      # acertou o próprio modelo: continua descendo
                    origem = loc + Vector((0, 0, -0.002))
                    continue
                piso = loc.z
                break
        d = m.get("desloca", [0, 0, 0])
        raiz.location = ((lo[0] + hi[0]) / 2 - (a0[0] + a1[0]) / 2 + d[0], (lo[1] + hi[1]) / 2 - (a0[1] + a1[1]) / 2 - d[1], piso - a0[2] + d[2])
        nomes = sorted({s.material.name for o in malhas for s in o.material_slots if s.material})
        for o in malhas:
            for s in o.material_slots:
                mt = s.material
                cor = next((v for kk, v in m.get("tingir", {}).items() if kk == "*" or kk.lower() in mt.name.lower()), None) if mt else None
                if cor and mt.use_nodes:
                    bs = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bs:
                        for lk in list(bs.inputs["Base Color"].links):
                            mt.node_tree.links.remove(lk)
                        bs.inputs["Base Color"].default_value = srgb_para_linear(cor)
        for o in malhas:           # "saturar": {trecho do nome do material: [saturação, brilho]} mantém a textura e muda só a cor
            for sl in o.material_slots:
                mt = sl.material
                par = next((v for kk, v in m.get("saturar", {}).items() if mt and (kk == "*" or kk.lower() in mt.name.lower())), None)
                if par and mt.use_nodes and not mt.get("_saturado"):
                    bs = next((n for n in mt.node_tree.nodes if n.type == "BSDF_PRINCIPLED"), None)
                    if bs and bs.inputs["Base Color"].links:
                        origem = bs.inputs["Base Color"].links[0].from_socket
                        hs = mt.node_tree.nodes.new("ShaderNodeHueSaturation")
                        hs.inputs["Saturation"].default_value, hs.inputs["Value"].default_value = par
                        mt.node_tree.links.new(origem, hs.inputs["Color"])
                        mt.node_tree.links.new(hs.outputs["Color"], bs.inputs["Base Color"])
                        mt["_saturado"] = True
        print(f"[modelos] {m['nome']}: giro {giro}, escala {k:.3f}, {len(malhas)} malhas, materiais {nomes}")


# ----------------------------------------------------------------------------- luz, câmera, render
def montar_luz(cena, luz):
    sc = bpy.context.scene
    mundo = bpy.data.worlds.new("Ceu")
    sc.world = mundo
    mundo.use_nodes = True
    nt = mundo.node_tree
    nt.nodes.clear()
    saida = nt.nodes.new("ShaderNodeOutputWorld")
    fundo = nt.nodes.new("ShaderNodeBackground")
    ceu = nt.nodes.new("ShaderNodeTexSky")
    tipos = [i.identifier for i in ceu.bl_rna.properties["sky_type"].enum_items]
    ceu.sky_type = next(t for t in ("MULTIPLE_SCATTERING", "NISHITA", "SINGLE_SCATTERING", "HOSEK_WILKIE") if t in tipos)
    s = luz["sol"]
    # azimute da planta: 0 = norte (+Y no Blender), 90 = leste (+X). No nó de céu, a rotação 0 aponta o sol para +Y.
    ceu.sun_elevation = math.radians(s["elevacao_graus"])
    ceu.sun_rotation = math.radians(s["azimute_graus"])
    if hasattr(ceu, "sun_intensity"):
        ceu.sun_intensity = s.get("intensidade", 1.0)
    for k in ("air_density", "aerosol_density", "dust_density", "ozone_density", "altitude"):
        if k in luz.get("ceu", {}) and hasattr(ceu, k):
            setattr(ceu, k, luz["ceu"][k])
    fundo.inputs["Strength"].default_value = luz.get("ceu", {}).get("forca", 1.0)
    nt.links.new(ceu.outputs[0], fundo.inputs["Color"])
    nt.links.new(fundo.outputs[0], saida.inputs["Surface"])

    col = colecao("Luzes")
    if not luz.get("luzes_da_casa", True):
        return
    k_spot, k_pt = luz.get("watts_por_unidade_spot", 6.0), luz.get("watts_por_unidade_ponto", 4.0)
    for i, L in enumerate(cena["luzes"]):
        x, y, z = L["pos"]
        if L["type"] == "SpotLight":
            d = bpy.data.lights.new(f"Spot{i}", "SPOT")
            d.energy = L["intensity"] * k_spot
            d.spot_size = min(math.radians(170), 2 * L["angle"])
            d.spot_blend = L["penumbra"]
            d.shadow_soft_size = 0.03
            d.color = srgb_para_linear(luz.get("cor_led", "#ffd9ae"))[:3]
            ob = bpy.data.objects.new(d.name, d)
            ob.location = (x, -z, y - 0.02)          # aponta para baixo (padrão da luz no Blender: -Z)
        elif L["type"] == "PointLight" and L["color"] == "#ffd9ae":      # pendentes e fita de LED
            d = bpy.data.lights.new(f"Ponto{i}", "POINT")
            d.energy = L["intensity"] * k_pt
            d.shadow_soft_size = 0.05
            d.color = srgb_para_linear(luz.get("cor_led", "#ffd9ae"))[:3]
            ob = bpy.data.objects.new(d.name, d)
            ob.location = (x, -z, y)
        else:
            continue        # sol, hemisfério e "luz de janela" do original: no Cycles vêm do céu físico
        col.objects.link(ob)


def camera_em(x, z, rumo_graus, altura=1.40, lente=18.0, shift_y=0.0, nome="Camera"):
    """Câmera nivelada (verticais retas). rumo: 0 = norte da planta, 90 = leste."""
    cam = bpy.data.cameras.new(nome)
    cam.sensor_width = 36.0
    cam.lens = lente
    cam.shift_y = shift_y
    cam.clip_start, cam.clip_end = 0.05, 500
    ob = bpy.data.objects.new(nome, cam)
    ob.location = (x, -z, altura)
    ob.rotation_euler = (math.radians(90), 0, -math.radians(rumo_graus))
    bpy.context.scene.collection.objects.link(ob)
    return ob


def configurar_render(w=1920, h=1080, amostras=64, limiar=0.05, exposicao=0.0, denoise=True):
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = w, h, 100
    sc.render.fps = 30
    cy = sc.cycles
    cy.samples = amostras
    cy.use_adaptive_sampling = True
    cy.adaptive_threshold = limiar
    cy.use_denoising = denoise
    cy.max_bounces, cy.diffuse_bounces, cy.glossy_bounces, cy.transmission_bounces, cy.transparent_max_bounces = 8, 4, 4, 8, 8
    cy.sample_clamp_indirect = 10.0
    cy.caustics_reflective = cy.caustics_refractive = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = exposicao
    wb = (ler_json("blender/luz.json") or {}).get("balanco_branco_k")
    if wb and hasattr(sc.view_settings, "use_white_balance"):     # neutraliza o tom quente (as fotos têm branco neutro)
        sc.view_settings.use_white_balance = True
        sc.view_settings.white_balance_temperature = wb
    sc.render.image_settings.file_format = "PNG"
    sc.render.film_transparent = False
    return sc


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else (sys.argv[1:] if os.path.basename(sys.argv[0]) == os.path.basename(__file__) else [])
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="render/cena.blend")
    ap.add_argument("--teste", default=None, help="caminho de um PNG de teste (render de um ponto do living)")
    ap.add_argument("--teste-res", default="960x540")
    ap.add_argument("--teste-amostras", type=int, default=48)
    args = ap.parse_args(argv)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    cena = ler_json("data/cena.json")
    ajustes = ler_json("blender/materiais.json", {})
    luz = ler_json("blender/luz.json")
    objs = montar(cena, ajustes)
    aplicar_modelos(ler_json("blender/modelos.json", []))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import moveis
    moveis.aplicar(ler_json("data/moveis.json", {}))
    objs = [o for o in objs if o.name in bpy.data.objects.keys()] if False else [o for o in bpy.data.objects if o.type == "MESH"]
    montar_luz(cena, luz)
    sc = configurar_render(exposicao=luz.get("exposicao", 0.0))
    cam = camera_em(3.60, 4.60, 345, lente=18)          # teste: do jantar olhando o living e o pano de vidro norte
    sc.camera = cam
    tris = sum(len(o.data.polygons) for o in objs)
    print(f"[build_scene] Blender {bpy.app.version_string}: {len(objs)} objetos, {tris} triângulos")

    saida = os.path.join(RAIZ, args.out)
    os.makedirs(os.path.dirname(saida), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=saida)
    print("[build_scene] salvo:", saida)
    if args.teste:
        w, h = map(int, args.teste_res.split("x"))
        configurar_render(w, h, args.teste_amostras, 0.08, luz.get("exposicao", 0.0))
        sc.render.filepath = os.path.join(RAIZ, args.teste)
        import time
        t0 = time.time()
        bpy.ops.render.render(write_still=True)
        print(f"[build_scene] teste renderizado em {time.time() - t0:.1f} s:", sc.render.filepath)


if __name__ == "__main__":
    main()
