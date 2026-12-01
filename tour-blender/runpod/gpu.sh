#!/bin/bash
# Render na máquina com placa de vídeo. Rodar dentro dela:
#   cd /workspace && rm -rf rp && git clone --depth 1 -b claude/tour-blender-botafogo-sqi23u https://github.com/emaildocaio/ruadapassagem149 rp && bash rp/tour-blender/runpod/gpu.sh medir
#   bash /workspace/rp/tour-blender/runpod/gpu.sh final B        (A, B ou C: nível escolhido na medição)
#   bash /workspace/rp/tour-blender/runpod/gpu.sh montar         (junta os quadros nos dois MP4)
set -e
cd "$(dirname "$0")/.."
MODO=${1:-medir}
NIVEL=${2:-B}
W=${WORKDIR:-/workspace}
echo "== preparando (bibliotecas, Blender 5.2.5 LTS, cena)"
(apt-get update -qq && apt-get install -y -qq xz-utils ffmpeg fonts-inter python3-pip libxi6 libxxf86vm1 libxfixes3 libxrender1 libgl1 libxkbcommon0 libsm6 libice6 libegl1 >/dev/null 2>&1) || echo "aviso: apt falhou, sigo assim mesmo"
if [ ! -x $W/blender-5.2.5-linux-x64/blender ]; then
  ( cd $W && { curl -fL --retry 3 -o blender.tar.xz https://download.blender.org/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz \
    || curl -fL --retry 3 -o blender.tar.xz https://mirror.clarkson.edu/blender/release/Blender5.2/blender-5.2.5-linux-x64.tar.xz; } && tar -xf blender.tar.xz && rm blender.tar.xz )
fi
B=$W/blender-5.2.5-linux-x64/blender
$B --version | head -1
nvidia-smi --query-gpu=name,memory.total --format=csv,noheader || echo "aviso: nvidia-smi não respondeu"
mkdir -p render
if [ ! -f render/cena.blend ]; then
  cat runpod/cena/cena.blend.parte* > render/cena.blend
  echo "$(cat runpod/cena/sha256.txt)  render/cena.blend" | sha256sum -c - || { echo "ERRO: a cena chegou corrompida"; exit 1; }
fi
case $MODO in
medir)
  $B -b render/cena.blend -P runpod/medir.py -- $W/medir 2>&1 | grep -E "^\[medir\]|^nível|^dispositivo|^quadros|Error|Traceback" || true
  echo; echo "PRONTO. Imagens e resumo em $W/medir :"; ls $W/medir; cat $W/medir/resumo.txt 2>/dev/null
  echo "Baixe a pasta pelo Jupyter e mande o resumo.txt e as imagens no chat. A máquina continua ligada e cobrando." ;;
final)
  case $NIVEL in A) AM=96; LI=0.05;; B) AM=192; LI=0.03;; C) AM=384; LI=0.02;; *) echo "nível deve ser A, B ou C"; exit 1;; esac
  mkdir -p $W/final/quadros
  cat > $W/final/rodar.sh <<FIM
cd $PWD
$B -b -P blender/render_previa.py -- --gpu --passo 1 --amostras $AM --limiar $LI --res 1920x1080 --qualidade 97 --saida $W/final/quadros
$B -b -P blender/render_fechamento.py -- --gpu --passo 1 --amostras $AM --limiar $LI --res 1920x1080 --qualidade 97 --exposicao -1.5 --saida $W/final/quadros
bash runpod/gpu.sh montar
FIM
  nohup bash $W/final/rodar.sh > $W/final/render.log 2>&1 &
  echo "Render final iniciado em segundo plano (nível $NIVEL). Pode fechar esta aba: ele continua."
  echo "Para acompanhar:  grep -E '\\[previa\\]|\\[fechamento\\]|\\[overlay\\]|Error' $W/final/render.log | tail -5"
  echo "Se a máquina reiniciar, rode o mesmo comando de novo: ele retoma de onde parou." ;;
montar)
  python3 -m pip install -q pillow numpy 2>/dev/null || pip install -q --break-system-packages pillow numpy
  python3 overlay/make_overlay.py --quadros $W/final/quadros --saida $W/final --res 1920x1080 --prefixo tour
  for f in $W/final/tour-*.mp4; do ffprobe -v error -select_streams v:0 -show_entries stream=codec_name,pix_fmt,width,height,r_frame_rate,nb_frames:format=duration -of default=nw=1 $f | tr '\n' ' '; echo; done
  echo "Quadros: $(ls $W/final/quadros/q_*.jpg | wc -l). Vídeos em $W/final. Baixe-os antes de encerrar a máquina." ;;
esac
