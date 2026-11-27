#!/bin/bash
# Teste de qualidade final na RunPod. Rodar dentro do pod:
#   cd /workspace && rm -rf rp && git clone --depth 1 -b claude/tour-blender-botafogo-sqi23u https://github.com/emaildocaio/ruadapassagem149 rp && bash rp/tour-blender/runpod/teste.sh
set -e
cd "$(dirname "$0")/.."
SAIDA=/workspace/teste
mkdir -p "$SAIDA"
echo "== 1/4 bibliotecas do sistema"
(apt-get update -qq && apt-get install -y -qq xz-utils libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 >/dev/null) || echo "aviso: apt falhou, sigo assim mesmo"
echo "== 2/4 Blender 5.2.5 LTS"
if [ ! -x /workspace/blender-5.2.5-linux-x64/blender ]; then
  cd /workspace
  curl -fL --retry 3 -o blender.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz \
    || curl -fL --retry 3 -o blender.tar.xz https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz
  tar -xf blender.tar.xz && rm blender.tar.xz
  cd - >/dev/null
fi
B=/workspace/blender-5.2.5-linux-x64/blender
$B --version | head -1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || echo "aviso: nvidia-smi não respondeu"
echo "== 3/4 montando a cena"
tar -xzf runpod/assets_teste.tar.gz
$B -b -P blender/build_scene.py 2>&1 | grep -E "build_scene|modelos|Error|Traceback" || true
test -f render/cena.blend || { echo "ERRO: a cena não foi gerada"; exit 1; }
echo "== 4/4 renderizando 5 quadros em 1920x1080 (alguns minutos)"
$B -b render/cena.blend -P runpod/render_teste.py -- "$SAIDA" 2>&1 | grep -E "^\[teste\]|dispositivo|média|Error|Traceback" || true
echo
echo "PRONTO. Imagens e resumo em $SAIDA :"
ls -la "$SAIDA"
cat "$SAIDA/resumo.txt" 2>/dev/null || true
echo "Baixe os PNG pelo Jupyter (pasta /workspace/teste) e depois ENCERRE o pod no site da RunPod."
