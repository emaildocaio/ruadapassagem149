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

## Etapa 2 · Quadros de comparação: EM ANDAMENTO (não está no ponto de aprovação)

Feito até agora:

- **Rede:** ambiente `ruadapassagem149-tour` criado (aprovado pelo Caio) com Poly Haven e ambientCG liberados.
- **Texturas CC0 do Poly Haven** em `assets/texturas/` (fora do git; ver `CREDITS.md`): `oak_veneer_01` (marcenaria), `concrete_wall_008` (teto de cimento queimado), `rough_linen` (sofá e roupa de cama). Baixadas e **descartadas** por não parecerem com as fotos: `large_grey_tiles` (escura, parece pedra), `wool_boucle` (saiu xadrez), `smooth_concrete_floor` (não usada).
- **Piso:** porcelanato feito por nós do Blender (peças de 0,90 m, cor lisa, rejunte de 2,5 mm). O tamanho da peça é estimativa pela foto 51.
- **Ajustes de aparência** em `blender/materiais.json` (cores tiradas das fotos) e `blender/luz.json`.
- **Sol:** elevação 38°, azimute 330° (noroeste, tarde de inverno), estimado pela sombra dos caixilhos nas fotos 121 e 51. Supõe que o "norte" da planta é o norte verdadeiro, como o original supunha.
- **Ferramentas:** `tools/alinhar_camera.py` (acha a câmera de uma foto comparando arestas da cena com bordas da foto) e `blender/render_comparacao.py` (monta a folha foto | render).
- **Living (foto 51):** primeira folha em `comparacao/living.jpg`. Câmera estimada: x 2,69, z 5,85, altura 1,08 m, rumo norte, lente 16 mm.

O que ainda difere no living (foto 51 × render):

- Enquadramento: o render mostra mais piso e a ilha mais comprida; a câmera precisa de mais uma rodada de ajuste.
- Cortina: na foto o voil está fechado em todo o pano de vidro; na cena só há voil à direita e o vidro mostra o céu.
- Luz: a foto é mais contrastada, com mancha de sol no piso diante do rack; no render a luz está mais chapada e sem a mancha.
- Móveis: mesas laterais com as cores trocadas; TV maior que a real; falta a manta no sofá; a cadeira de jantar aparece no canto (na foto não aparece).
- Sem vista além do vidro (só céu).
- Imagem mole: render de teste em 600×400 com poucas amostras.

Problemas encontrados que mudam o plano (precisam de decisão do Caio):

1. **Sem EXIF:** lente e hora de cada foto são estimadas, não lidas.
2. **Móveis reais CC0:** o Poly Haven tem ~520 modelos, mas nenhum parecido com os móveis do apartamento (mesa redonda de base cônica, cadeiras de arame com assento de couro, sofá claro de braço fino, poltronas de escritório). Os móveis do original, feitos por código, são mais parecidos com as fotos do que os modelos CC0 disponíveis. Opções: manter e refinar os móveis atuais; ou autorizar modelos de outros acervos (licenças além de CC0, algumas pagas).
3. **Câmera da foto 51 fica dentro da mesa de jantar** (o fotógrafo se debruçou ou afastou a mesa). No vídeo a câmera precisa de 30 cm de folga, então o quadro de comparação do living terá de ser um pouco à frente da posição da foto, ou usar outra foto (150, frontal da TV).
4. **Alinhamento automático de câmera é frágil:** funcionou no living; em cozinha, jantar, office, master, banho master e suíte 01 a primeira tentativa deu resultado ruim ou nenhum (jantar saiu com altura 1,83 m e deslocamento absurdo; office e banho master não acharam pontos). Precisa de depuração ou de alinhamento manual foto a foto.
5. **Só processador:** 600×400 com 48 amostras leva 20 s por quadro aqui. Dá para as folhas de comparação; não dá para a prévia do vídeo inteiro em tempo razoável sem placa de vídeo.

Erro conhecido no extrator: o campo `linha` de cada peça em `cena.json` saiu sempre 379 (pega a linha do remendo, não a do original). Não afeta a geometria; corrigir antes de usar a linha como referência.

### Atualização (27/11, mais tarde)

- **Autorização do Caio:** seguir com o ambientCG e usar modelos/texturas gratuitos com outras licenças (CC-BY etc.), nada pago.
- **ambientCG (CC0) aplicado:** `Concrete034` (teto de cimento queimado), `Fabric082A` (sofá, roupa de cama), `Fabric036` (cama e sofá cinza), `Fabric030` (sofá do office, pufe), `Leather038` (assentos caramelo), `Tiles135A` (box do banho 01), `Carpet016` (tapete). Rede: liberados também `acg-media` e `acg-download.struffelproductions.com`.
- **Sketchfab:** a busca pública achou candidatos gratuitos (sofá "Scandinavian Corner Sofa", CC0, uid e10681…; poltrona "Ergonomic mesh office chair", CC-BY, uid cd5ef0…; camas CC-BY). **O download exige token de API de uma conta gratuita, e esta sessão não consegue abrir o formulário seguro para recebê-lo.** O Caio precisa cadastrar o token nas configurações do ambiente `ruadapassagem149-tour` (Network secrets, host `api.sketchfab.com`, cabeçalho `Authorization`, prefixo `Token`); uma sessão nova passa a usá-lo. Não achei no Sketchfab mesa redonda de base cônica nem cadeira de arame com couro parecidas.
- **`alinhar_camera.py`:** agora recusa posição inicial dentro de móvel e limita o quanto pode se afastar do palpite. Mesmo assim só deu resultado aproveitável em living (51), cozinha (43) e home office (77), e os três ainda estão visivelmente fora (ver abaixo). Em jantar (57), suíte master (120), banho master (84) e suíte 01 (40) o palpite inicial estava errado e o resultado não serve.
- **Folhas existentes:** `comparacao/living.jpg`, `cozinha.jpg`, `home_office.jpg`.

O que difere hoje, por ambiente com folha:

- **Living (51):** carvalho e teto já próximos. Câmera baixa e larga demais (aparece a cadeira de jantar); voil fechado na foto e aberto na cena; sem mancha de sol; mesas laterais com cor trocada; sem vista.
- **Cozinha (43):** câmera perto e baixa demais (o sofá tapa a bancada; na foto a bancada e os armários inferiores aparecem); render ~0,6 ponto mais escuro; almofadas laranja lisas em vez da palha trançada e da manta; armários superiores sem as divisões de porta; faltam os objetos da bancada.
- **Home office (77):** câmera perto demais (as cadeiras tapam a mesa); render ~1,2 ponto mais escuro que a foto; cadeiras são blocos pretos, sem a forma das poltronas de tela; falta a cortina de voil à esquerda e o vidro canelado à direita aparece escuro.

### Atualização 3 (27/11): sete folhas com câmera alinhada à mão

Método que funcionou: estimar a câmera pela geometria da foto, renderizar pequeno, olhar a sobreposição (`comparacao/_mix_<foto>.jpg`) e corrigir. `render_comparacao.py` ganhou `--x --z --h --rumo --lente --sy --salvar --esconder`. As câmeras estão em `data/cameras_foto.json`; a exposição fixa por ambiente em `blender/luz.json`.

| Ambiente | Foto | Câmera (x, z, altura, rumo, lente) | O que ainda difere |
|---|---|---|---|
| Living | 51 | 2,69 · 5,85 · 1,08 m · 0° · 16 mm | câmera dentro da mesa de jantar (a cadeira aparece); voil fechado na foto; sem mancha de sol; mesas laterais com cor trocada; sem vista |
| Cozinha | 43 | 4,40 · 3,70 · 1,08 m · 270° · 27,5 mm | enquadramento próximo; geladeira mais baixa que a real; faltam divisões das portas, objetos da bancada e a manta; almofada laranja lisa |
| Jantar | 57 | 1,75 · 4,40 · 1,30 m · 140° · 19 mm | enquadramento próximo; cadeiras e mesa com forma simplificada; quadros desenhados, não as fotos reais; buffet mais escuro |
| Home office | 77 | 5,10 · 2,20 · 1,15 m · 93° · 20 mm | câmera fica dentro do sofá (sofá escondido no render); poltronas são blocos; lado esquerdo escuro em vez da cortina branca; vidro canelado escuro |
| Suíte master | 120 | 8,70 · 2,05 · 1,25 m · 130° · 12 mm | painel do espelho menor e mais longe que na foto; cama lisa, sem textura de colcha; sem vista na janela |
| Banho master | 84 | 9,95 · 1,72 · 1,40 m · 8° · 12 mm | mancha preta curva no box (defeito de material ou reflexo a investigar); azulejo do box errado (deve ser 3D azul-acinzentado); falta LED do nicho e louças detalhadas |
| Suíte 01 | 40 | 8,00 · 5,50 · 1,20 m · 85° · 13 mm | enquadramento ainda diferente (foto vê a cama mais de lado, com cômoda e porta à esquerda); falta pendente; cortina fechada na foto |

Faltam: banho 01 (fotos 9/10, em pé) e lavabo (78/81, em pé). Entrada e corredor não têm foto.

### Atualização 4 (27/11): Sketchfab liberado e primeiros modelos reais

- O Caio cadastrou o token do Sketchfab no ambiente (Network secret para `api.sketchfab.com`, cabeçalho `Authorization`, prefixo `Token`). O download funciona nesta sessão. O token nunca passa pelos scripts: o proxy o acrescenta.
- `tools/baixar_sketchfab.py <uid> <nome>` baixa o glTF para `assets/modelos/<nome>/` e recusa licenças NC/ND.
- `blender/modelos.json` + `aplicar_modelos()` em `build_scene.py`: troca as peças feitas por código pelo modelo, encaixando na mesma caixa (giro, escala, posição). Os móveis com função própria no original (`officeChair`, `diningChair`, `bed`, `toilet`) agora viram objetos separados, um por unidade.
- **Em uso:** sofá do living ("Scandinavian Corner Sofa", CC0) e as duas poltronas do home office ("MUSKONGE", CC-BY, recoloridas de preto). As almofadas e a manta do sofá antigo foram removidas junto.
- **Baixados e ainda não usados:** cama de casal (CC-BY) e uma segunda cadeira de escritório (CC-BY).
- **Não encontrado no Sketchfab (gratuito, licença utilizável):** mesa redonda de base cônica e cadeiras de arame com assento de couro parecidas com as do jantar; seguem as feitas por código.
- CC-BY exige crédito: ver `CREDITS.md`. O vídeo publicado precisa citar os autores.
- Pendência no home office: uma faixa escura no canto esquerdo do quadro da foto 77 (algum objeto junto da câmera, que fica dentro do sofá escondido); a janela em si está clara.

## Próximo passo

1. Alinhar as câmeras à mão, com render de conferência a cada tentativa (43, 77, 57, 120, 84, 40, 9, 81), e fixar a exposição por ambiente em `blender/luz.json`.
1b. Com o token do Sketchfab: trocar sofá, poltronas do office e camas por modelos reais.
2. Voil fechado ou aberto por ambiente, vista com profundidade atrás do vidro, mancha de sol.
3. Luzes da casa na temperatura de cor das fotos; exposição fixa por ambiente.
4. Folhas dos demais ambientes e `data/shots.json`. Só então o ponto de aprovação.

## Tempos e custos

- Render de teste no processador daqui (4 núcleos): 960×540 com 32 amostras, 30 s; 600×400 com 48 amostras, 20 s.
- RunPod: nada criado, custo US$ 0.
