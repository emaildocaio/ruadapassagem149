# Tour em Blender · Rua da Passagem 149 · andamento

Ao retomar: leia este arquivo e o `git log` antes de tudo.

## Onde isto roda

- **Sessão na nuvem (Claude Code web), não no Mac.** Contêiner Linux, 4 processadores, 15 GB de memória, **sem placa de vídeo**. O Cycles roda só no processador aqui.
- **Blender 5.2.5 LTS** (a LTS atual, lançada em 14/07/2026 e mantida até 07/2028), instalado como módulo Python (`pip install bpy==5.2.5`), porque blender.org está bloqueado na rede deste ambiente. Os scripts funcionam igual com `blender -b -P`. Na RunPod, usar a mesma 5.2.5.
- O projeto fica em `tour-blender/`, dentro do repositório do site, no branch `claude/tour-blender-botafogo-sqi23u`.
- Rede bloqueada aqui (precisa de liberação do Caio quando chegar a hora): `download.blender.org`, `polyhaven.com`, `ambientcg.com`, `api.runpod.io`, `emaildocaio.github.io`.

## Etapa 1 · Preparação: PRONTA (27/11/2026)

| Item | Onde | Situação |
|---|---|---|
| Original intacto | `referencia/index.html` (279.949 bytes, sha256 `03e2550c…7c2fac`) | copiado do Drive, pasta `Passeio 3D` |
| Extração | `tools/extract_cena.mjs` → `data/cena.json` + `data/cena_malhas.bin` | 1.441 peças, 17 extras, 20 luzes, 24 texturas |
| Cena no Blender | `blender/build_scene.py` → `render/cena.blend` | 188 objetos, 62.042 triângulos |
| Cotas | `tools/conferir_cotas.py` | 30 batem com a planta, 12 iguais ao original, 0 falham |
| Render de teste | `render/teste_etapa1.png`, `render/teste_planta_topo.png` | 960×540, 32 amostras: 30 s |
| Fotos | `data/fotos_inventario.json`, `data/fotos_drive.json` | ver abaixo |

### Como a extração funciona (decisão)

O `index.html` não tem uma tabela de móveis: ele **constrói** cada peça por código (caixas, cilindros, folhas de planta). Em vez de copiar ~500 linhas à mão, o extrator roda o próprio `index.html` num navegador sem tela e grava cada peça criada, com o material, a função de origem (`buildKitchen`, `buildLiving`…) e o número da linha no original. Assim nada foi redesenhado. Para refazer: `node tools/extract_cena.mjs`.

`data/cena.json` guarda: `ROOMS`, `COTAS`, `BOUNDS`, `CONFIG` (textos), materiais (cor, rugosidade, metal, textura), luzes, `COLLIDERS`, o roteiro (`ROUTE`, `INTRO`, `CLOSE`, tempos calculados e a pose da câmera a 30 fps) e o minimapa (`MAPW`, `MAPWIN`, `MAPF`, moldura, cone do marcador). O SVG do minimapa está em `data/minimapa.svg`.

Eixos: no `cena.json`, x = leste, y = cima, z = sul (como no original). No Blender, X = x, Y = −z, Z = y. 1 unidade = 1 metro.

### Números do roteiro atual (medidos na extração)

- Passeio: 68,2 s; com o fechamento: 74,5 s; percurso de 33,45 m.
- Velocidade máxima 0,79 m/s; giro máximo 29,3°/s; altura dos olhos 1,60 m; câmera inclinada entre 0° e −11,9°; campo de visão vertical 48° (equivale a uma lente de ~23 mm no quadro 16:9 com sensor de 36 mm de largura).
- Tudo isso muda no vídeo novo (ver `<direcao_de_camera>` do pedido): 1,30–1,50 m, sem inclinação, 0,25–0,45 m/s, até 15°/s.

### Cotas

O `index.html` cita um "teste automático" de cotas, mas o teste não está dentro do arquivo, então **não sei quais eram as 11 cotas da versão atual**. Conferi todas as 42 que o arquivo declara (8 de cômodo, medidas com raios dentro da cena do Blender; 34 de marcenaria, procurando a caixa com aquela dimensão):

- 30 batem com a planta (tolerância de 5 mm).
- 12 estão **iguais ao index.html**, que já não as reproduzia ao pé da letra. As que mudam medida de verdade:
  - Home office, fundo: planta 2,79 m; na cena 2,85 m até o vidro (não há parede ao norte; o vidro fica 6 cm recuado).
  - Banho 01, área seca: planta 1,78 m; na cena 1,80 m (o vidro do box fica 2 cm para dentro do box).
  - Prateleira da ilha: planta 3,05 m; na cena 3,04 m (cortada pela parede sul).
  - Armário da cozinha: planta 0,60 m; caixa de 0,55 m + 5 cm de folga.
  - `parede.sobreCorredor` (0,89 m) está na tabela, mas nenhuma peça a usa.
  - As demais (trechos da cozinha, parede verde, buffet, criados) são usadas como posição ou têm folgas de 1 a 4 cm.
- Não corrigi nenhuma: a regra é a planta mandar em medidas, mas estas diferenças vêm do original e quero a confirmação do Caio antes de mexer.

### Fotos e EXIF

- Copiei as 119 fotos da pasta `Fotos Airbnb` do Drive para `assets/fotos/` (fora do git; 54 MB; tamanhos conferidos um a um). O Drive foi só lido.
- **Nenhuma foto tem EXIF de câmera**: sem hora, sem lente, sem distância focal. São exportações de cerca de 1000 px (667×1000 ou 1000×667), feitas entre 21 e 27/07/2023, só com o crédito de autoria. A data de exportação não é a hora do clique.
- Consequência para a etapa 2: a lente de cada foto será estimada alinhando a perspectiva (pontos de fuga) com a cena, e a posição do sol pelas sombras dos caixilhos no piso do living (fotos 112 e 121). Se os arquivos originais do fotógrafo aparecerem, troco as estimativas pelos dados reais.
- A planta com medidas é `assets/fotos/18743.jpeg` (549×768) e `assets/fotos/file.pdf`.

Classificação por ambiente (`data/fotos_inventario.json`): cozinha 11 fotos, living 12, jantar 13, home office 13, suíte master 17, banho master 5, suíte 01 13, banho 01 3, lavabo 4, vista 3, condomínio 23 (fora do tour). **Não há foto da entrada nem do corredor**: nesses dois planos o quadro de comparação terá de usar a foto mais próxima (living visto do jantar) ou ficar sem âncora.

### Mudanças em relação ao index.html

| Mudança | Motivo |
|---|---|
| "Sombras de contato" pintadas no piso (material `blob`, 24 peças) não entram na cena | o Cycles calcula a sombra de verdade |
| Sol direcional, luz de hemisfério e 4 "luzes de janela" azuladas não entram | no Cycles a luz do dia vem do céu físico (Sky Texture) entrando pelas janelas |
| Céu pintado (cilindro) e os dois planos com recorte de foto da vista não entram ainda | serão refeitos na etapa 2 (céu físico + vista com profundidade) |
| Espelhos (`Reflector`) viram material espelho comum | reflexo verdadeiro no Cycles |
| Spots e pendentes: mesma posição, potência provisória (6 W por unidade de intensidade do original) | calibrar pelas fotos na etapa 2 |
| Sol provisório: elevação 41°, azimute 318° (o mesmo vetor do original) | vira a hora real das fotos na etapa 2 |

## Próximo passo: etapa 2 (quadros de comparação)

1. Para cada ambiente, escolher a foto de referência e recriar a câmera (posição, lente, deslocamento vertical) alinhando com a foto de fundo.
2. Materiais PBR e móveis reais (sofá, mesa e cadeiras, camas, pendentes, banquetas): precisa de Poly Haven / ambientCG liberados na rede.
3. Luz: sol e céu na hora das fotos; luzes da casa na temperatura de cor das fotos.
4. Folhas `comparacao/<ambiente>.jpg` e `data/shots.json`. Depois, **ponto de aprovação**.

## Tempos e custos

- Render de teste no processador daqui (4 núcleos): 960×540, 32 amostras, 30 s por quadro.
- RunPod: nada criado, custo US$ 0.
