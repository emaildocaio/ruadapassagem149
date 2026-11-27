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
        nt.links.new(fres.outputs[0], misto.inputs[0])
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

    grupos = {}
    for p in cena["pecas"]:
        if p["mat"] == "blob":          # "sombra de contato" pintada do original: o Cycles calcula a sombra de verdade
            continue
        if p["fn"] == "buildHall" and not incluir_hall:
            continue
        chave = ("Tetos" if p["builder"] == "BC" else NOMES.get(p["fn"], p["fn"] or "Outros"), p["mat"])
        grupos.setdefault(chave, []).append(p)
    raiz = colecao("Apartamento")
    objs = []
    for (grupo, mat), pecas in sorted(grupos.items()):
        pos = np.concatenate([fatia(p["pos"], 3) for p in pecas])
        tem_uv = all(p["uv"] for p in pecas)
        uv = np.concatenate([fatia(p["uv"], 2) for p in pecas]) if tem_uv else None
        ob = criar_malha(f"{grupo}.{mat}", para_blender(pos), uv, mats[mat], colecao(grupo, raiz))
        ob["origem"] = sorted({p["linha"] for p in pecas if p["linha"]})[:64]
        objs.append(ob)

    # peças fora do construtor: quadros (com a arte do original) e espelhos
    col_extra = colecao("Quadros_Espelhos", raiz)
    for e in cena["extras"]:
        if e["grupo"] != "EXTRA":
            continue                    # a vista distante e o céu pintado são refeitos no Blender (luz.json)
        pos = para_blender(fatia(e["pos"], 3))
        uv = fatia(e["uv"], 2) if e["uv"] else None
        if e["classe"] == "Reflector":
            m = mats["mirror"]
            nome = f"Espelho.{e['i']}"
        else:
            d = e["material"]
            nome = f"Quadro.{(d.get('map') or {}).get('tex', e['i'])}.{e['i']}"
            m = criar_material(nome, d, cena, ajustes)
        objs.append(criar_malha(nome, pos, uv, m, col_extra))
    return objs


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
