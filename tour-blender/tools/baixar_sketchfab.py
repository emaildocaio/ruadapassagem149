"""Baixa um modelo do Sketchfab (glTF) para assets/modelos/<nome>/ e anota autor e licença.

    python3 -I tools/baixar_sketchfab.py <uid> <nome>

O token da conta NÃO passa por este script: o proxy do ambiente de nuvem o acrescenta às chamadas a api.sketchfab.com.
"""
import io, json, os, ssl, sys, urllib.request, zipfile
RAIZ = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
ca = "/root/.ccr/ca-bundle.crt"
ctx = ssl.create_default_context(cafile=ca if os.path.exists(ca) else None)
def get(u):
    return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "blender-archviz-script"}), timeout=300, context=ctx).read()
uid, nome = sys.argv[1], sys.argv[2]
info = json.loads(get(f"https://api.sketchfab.com/v3/models/{uid}"))
lic = (info.get("license") or {}).get("label", "?")
if "NonCommercial" in lic or "NoDerivatives" in lic:
    sys.exit(f"Licença não serve para o anúncio ({lic}); não baixei.")
d = json.loads(get(f"https://api.sketchfab.com/v3/models/{uid}/download"))
alvo = os.path.join(RAIZ, "assets/modelos", nome)
os.makedirs(alvo, exist_ok=True)
zipfile.ZipFile(io.BytesIO(get(d["gltf"]["url"]))).extractall(alvo)
cred = {"uid": uid, "nome": info["name"], "autor": info["user"]["displayName"], "usuario": info["user"]["username"], "licenca": lic,
        "url": info.get("viewerUrl"), "faces": info.get("faceCount")}
json.dump(cred, open(os.path.join(alvo, "_credito.json"), "w"), ensure_ascii=False, indent=1)
print(nome, "->", cred["nome"], "|", cred["autor"], "|", lic, "|", sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(alvo) for f in fs) // 1024, "kB")
