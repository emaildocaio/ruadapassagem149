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

## Etapa 2: NO PONTO DE APROVAÇÃO (27/11/2026)

Entregas: `comparacao/<ambiente>.jpg` (9 folhas) + `comparacao/resumo.jpg`, `data/cameras_foto.json`, `data/shots.json`, `data/camera_track.csv`.

Correções desta rodada:

- **Vidro preto:** em ângulo raso o vidro do box (e das janelas) refletia tudo e ficava preto, e barrava parte da luz. Corrigido no material (`build_scene.py`, tipo `vidro`). Com isso entrou mais luz do dia e a exposição dos ambientes com janela foi refeita (`blender/luz.json`).
- **Vista pela janela:** os dois planos distantes (25 m) com o recorte desfocado das fotos do Caio, que o index.html já usava, voltaram como fundo. Aparecem na câmera e nos reflexos, mas não tapam o sol nem o céu.
- **Lavabo:** azulejo escurecido para o verde-escuro da foto.

### O que ainda difere, por ambiente (uma linha cada)

- **Living (51):** voil fechado na foto e aberto na cena, por isso o sol entra direto e forte; sofá sem almofadas caramelo e manta; aparece uma cadeira de jantar; mesas laterais com cor trocada; TV e painel mais claros.
- **Cozinha (43):** faltam as divisões das portas dos armários, os objetos da bancada e a manta; a geladeira é mais baixa e lisa que a real; a samambaia é de folhas largas, não a pendente da foto.
- **Jantar (57):** mesa e cadeiras feitas por código (assento sem o couro, pés mais grossos); quadros são desenhos, não as fotos reais; buffet mais escuro e ripado mais marcado.
- **Home office (77):** sol direto no piso (a foto tem voil); base das poltronas preta em vez de cromada; vidro canelado escuro em vez de verde-claro; falta o ar-condicionado e os objetos das prateleiras.
- **Suíte master (120):** painel do espelho menor e mais afastado; cama lisa, sem a textura da colcha; faltam vasos e a bandeja; TV aparece mais de frente.
- **Banho master (84):** azulejo do box é mosaico liso azul, na foto é 3D azul-acinzentado com nicho iluminado; cuba e vaso são formas simples; falta a janela refletida no espelho.
- **Suíte 01 (40):** enquadramento diferente: a foto vê a cama de lado, com a cômoda e a porta de vidro à esquerda; faltam pendente e voil fechado.
- **Banho 01 (9):** cuba e vaso simples; revestimento do box mais escuro; falta a janela alta do box e a porta canelada em primeiro plano.
- **Lavabo (81):** espelho menor que o da foto; azulejo sem o relevo 3D; vaso sanitário fora do quadro; faltam pendentes brancos na posição certa e objetos.

Comum a todos: renders em 800×533 com 64 amostras (imagem mais mole que a final); móveis pequenos e objetos de decoração ausentes.

### Lista de planos (`data/shots.json`), conferida por `tools/conferir_trajeto.py`

```
OK    entrada         6.1 s | 0.85 m | vel máx 0.41 m/s | giro máx 14.5°/s | folga mín 0.44 m (Jantar.door) | altura 1.35 | lente 18 mm | foto None
OK    cozinha         6.4 s | 1.00 m | vel máx 0.44 m/s | giro máx  0.0°/s | folga mín 0.34 m (Jantar.pampas) | altura 1.3 | lente 27.5 mm | foto 43
OK    cozinha_b       4.5 s | 1.30 m | vel máx 0.44 m/s | giro máx  0.0°/s | folga mín 0.34 m (Cozinha.chrome) | altura 1.35 | lente 18 mm | foto 64
OK    living_a        6.0 s | 0.11 m | vel máx 0.05 m/s | giro máx 12.5°/s | folga mín 0.60 m (Jantar.diningChair2.caramel) | altura 1.3 | lente 16 mm | foto 51
OK    living_b        4.9 s | 1.43 m | vel máx 0.44 m/s | giro máx  6.1°/s | folga mín 0.65 m (Object_4) | altura 1.35 | lente 18 mm | foto 150
OK    jantar          6.0 s | 0.86 m | vel máx 0.43 m/s | giro máx 12.5°/s | folga mín 0.48 m (Cozinha.counter) | altura 1.3 | lente 19 mm | foto 57
OK    corredor        5.5 s | 1.60 m | vel máx 0.44 m/s | giro máx  0.0°/s | folga mín 0.42 m (Living.grayPanel) | altura 1.35 | lente 18 mm | foto None
OK    home_office     8.2 s | 0.87 m | vel máx 0.25 m/s | giro máx 14.5°/s | folga mín 0.43 m (ASSET_ASSET_MAT_MR_0.002) | altura 1.3 | lente 18 mm | foto 77
OK    suite_master    8.7 s | 0.98 m | vel máx 0.26 m/s | giro máx 14.6°/s | folga mín 0.32 m (SuiteMaster.oak) | altura 1.3 | lente 14 mm | foto 120
OK    suite_master_b   3.6 s | 0.20 m | vel máx 0.08 m/s | giro máx 14.6°/s | folga mín 0.38 m (SuiteMaster.gray) | altura 1.35 | lente 18 mm | foto 110
OK    banho_master    7.8 s | 0.35 m | vel máx 0.11 m/s | giro máx 14.6°/s | folga mín 0.39 m (Arquitetura.wall) | altura 1.4 | lente 13 mm | foto 84
OK    suite_01        6.1 s | 0.91 m | vel máx 0.44 m/s | giro máx  2.4°/s | folga mín 0.39 m (Suite01.door) | altura 1.3 | lente 14 mm | foto 40
OK    banho_01        6.1 s | 0.05 m | vel máx 0.02 m/s | giro máx 14.5°/s | folga mín 0.37 m (Arquitetura.wall) | altura 1.35 | lente 14 mm | foto 9
OK    lavabo          6.0 s | 0.21 m | vel máx 0.10 m/s | giro máx  7.5°/s | folga mín 0.32 m (Arquitetura.wall) | altura 1.35 | lente 14 mm | foto 81

Passeio: 2577 quadros = 85.9 s; com o fechamento: 92.2 s (meta: 90 a 120 s). Planos a ajustar: 0.
```

Escolhas registradas:

- **Entre planos: corte seco.** Os cômodos são pequenos e as portas têm 80 cm, então não dá para atravessá-las com 30 cm de folga de cada lado; caminho contínuo exigiria abrir mão da folga.
- **Quadro de comparação ≠ câmera da foto em quase todos os planos.** As fotos foram feitas com a câmera encostada em parede ou móvel (dentro da mesa de jantar no living, dentro do sofá no office, a 7 cm da parede no banho master) e a 1,08–1,25 m de altura. O vídeo exige 30 cm de folga e 1,30–1,50 m. Cada plano termina no ponto permitido mais próximo, com o mesmo rumo e lente parecida; não é o enquadramento exato da foto.
- **Entrada e corredor não têm foto:** planos sem âncora.
- **Banho 01 e lavabo:** as fotos são em pé; o quadro do vídeo (16:9) mostra só a faixa central.

### Decisões pendentes do Caio

1. Aprovar (ou não) as folhas e a lista de planos.
2. Voil das janelas: fechado como na maioria das fotos (luz suave, sem vista) ou aberto como está (sol direto e vista)?
3. Altura da câmera: 1,30–1,40 m como pedido, ou a das fotos (≈1,10–1,25 m)?
4. As 12 cotas que o index.html não segue ao pé da letra: corrigir para a planta ou manter?
5. Crédito CC-BY das poltronas (autor MUSKONGE) no vídeo: descrição ou cartela?
6. Etapa 3 (prévia do vídeo): aqui só há processador (cerca de 50 s por quadro em 800×533). 2.766 quadros em 960×540 levariam horas mesmo com poucas amostras. Recomendo ir direto ao benchmark na RunPod.

## Revisão do Caio sobre as folhas (27/11) e correções

Correções pedidas nas imagens 1 a 4, todas registradas com motivo em `data/ajustes.json` (novo: remove, move, troca material e cria peças sem tocar no `cena.json`):

- **Living:** o vão norte não é porta de varanda. Refeito como guarda-corpo de vidro (corrimão a 1,06–1,12 m) com cortina de vidro sem montantes em cima, trilho e bandô. Mesas laterais: a preta (alta) à esquerda/atrás sobrepondo a cinza (baixa) à direita. A cadeira de jantar some do quadro da foto 51 (`--esconder Jantar.diningChair`).
- **Sofá:** o modelo do Sketchfab foi desligado (o Caio achou disforme); voltou o sofá do original, com almofadas de palha (antes couro laranja) e a manta.
- **Jantar:** os dois quadros pequenos foram 62 cm para a direita, alinhados com a prateleira de carvalho sobre a ilha; o quadro dos Lençóis agora usa um recorte retificado da foto 7 (`data/texturas_foto/dunas.jpg`, com o pendente removido por retoque); barra preta ao longo da prateleira verde removida; folhas que atravessavam as prateleiras removidas; cadeiras 15 cm mais perto do centro da mesa.
- **Home office:** porta de correr sem o montante do meio (acabou o quadriculado) e com vidro canelado claro (novo material `canelado`); ficam as travessas de baixo, a 0,75–0,81 m e a 1,52–1,58 m.

### Descoberta: as duas suítes estão com a decoração trocada no index.html

Os desenhos de marcenaria (`src/assets/fotos/AC. MARCENARIA.SUÍTE MASTER.png` e `SUÍTE 02.png`) mostram:

- **Suíte de 3,21 m (sudeste, no tour "Suíte 01"; no desenho "Suíte Master"):** roupeiro de 0,65 × 1,37 encostado na parede da cabeceira, com as portas viradas para a cama; na frente dele (a 1,37 m da parede) o painel de carvalho do chão ao teto com prateleira de 0,39 e pufe; prateleira de 2,50 m sobre a TV; entrada com 1,32 m. É o quarto da **cama azul** (fotos 12–27 e 120): a foto 24 mostra exatamente isso.
- **Suíte de 3,78 m (nordeste, no tour "Suíte master"; no desenho "Suíte 02"):** armário de 0,64 × 2,35 na parede oeste com nicho cinza, espelho redondo e pufe; prateleiras de 2,20 e 1,70 m sobre a TV; pendentes dos dois lados da cama; banheiro de 1,75 m. É o quarto da **cama verde-menta** (fotos 28–40).
- O index.html pôs a cama azul, o espelho oval e o painel no quarto de 3,78 m (painel colado na parede da cabeceira, o que o Caio apontou como errado) e a cama menta no de 3,21 m. Os banheiros parecem trocados junto: o da foto 9–11 (porta canelada de moldura preta, gabinete de madeira) aparece pela porta do quarto menta (foto 39).
- **Aguardando o Caio** confirmar antes de trocar: é uma mudança grande (móveis das duas suítes, dois banheiros, quatro câmeras e quatro planos) e mexe também nos nomes das legendas.

### Troca das suítes aplicada (27/11, confirmada pelo Caio)

O Caio confirmou: **a suíte master é a da manta azul, com o móvel de prateleira e espelho avançado**, e os banheiros acompanham (armário-espelho até o teto = banho master; porta canelada com gabinete de madeira = banho da outra suíte).

- **Nomes daqui em diante:** Suíte master = quarto de 3,21 m (sudeste), com Banho master. Suíte 02 = quarto de 3,78 m (nordeste), com Banho 02. Os objetos no Blender mantêm os nomes do index.html (`Suite01.*` é a suíte master; `SuiteMaster.*` é a suíte 02): ver `_nomes` em `data/ajustes.json`.
- **Feito por `data/ajustes.json`:** espelho oval, vasos e pufe foram para a ponta do roupeiro do quarto de 3,21 m (plano a 1,37 m da parede da cabeceira); saiu a cômoda cinza dali; portas cinza no roupeiro; cores das camas, quadros e revestimentos/gabinetes dos banheiros trocados; painel do chão ao teto removido do quarto de 3,78 m.
- **Câmeras refeitas:** foto 120 → suíte master (7,90 · 5,25 · rumo 112° · 12 mm); foto 40 → suíte 02 (8,65 · 3,10 · 95° · 12 mm); foto 84 → banho master (6,90 · 6,30 · 195° · 12 mm); foto 9 → banho 02 (9,35 · 1,65 · 55° · 13 mm). Folhas: `suite_master.jpg`, `suite_02.jpg`, `banho_master.jpg`, `banho_02.jpg`.
- **Planos refeitos** em `data/shots.json`: 14 planos, 92,6 s, todos dentro de velocidade, giro e folga.

O que ainda difere nesses quatro:

- **Suíte master (120):** composição agora bate (painel e espelho em primeiro plano, cama atrás). O espelho ficou grande demais no quadro e o ramo de eucalipto é esquemático; faltam o segundo vaso e a textura da colcha; a prateleira saiu curta.
- **Suíte 02 (40):** a câmera fica quase em cima da cama; a foto vê a cama de mais longe, com o nicho cinza do armário e a porta de vidro do banho à esquerda, que não existem na cena (o armário do index.html tem só portas lisas). Faltam os pendentes e as prateleiras pequenas sobre a TV.
- **Banho master (84):** espelho só em parte da parede (na foto vai de ponta a ponta, com nicho de LED); azulejo do box liso em vez de 3D; cuba e vaso simples; a bancada precisa ir de parede a parede.
- **Banho 02 (9):** gabinete de madeira e azul-petróleo no box conferem; falta a janela alta do box, a porta canelada de moldura preta em primeiro plano e as louças.
- **Minimapa:** os rótulos "SUÍTE MASTER", "SUÍTE 01", "BANHO MASTER" e "BANHO 01" do SVG extraído estão com os nomes antigos; trocar ao gerar o overlay na etapa 3.

### Realismo: conversa de 27/11 e teste na RunPod autorizado

- O Caio mostrou os renders do projeto de interiores e perguntou se chegamos àquele nível. Resposta dada: luz, materiais, resolução e ruído sim (ajuste de cena + placa de vídeo); móveis e objetos só com modelos prontos. Ele não tem o arquivo 3D do projeto.
- **Autorizado:** seguir buscando modelos gratuitos no Sketchfab, e um teste de quadro em qualidade final na RunPod com **teto de US$ 5**.
- RunPod: `api.runpod.io` (GraphQL) responde daqui; `rest.runpod.io` dá 502 pelo proxy, então usar o GraphQL. Falta o Caio cadastrar a chave como Network secret para `api.runpod.io` (cabeçalho `Authorization`, prefixo `Bearer`). SSH não passa pelo proxy desta sessão: a troca de arquivos com o pod terá de ser por HTTPS (porta exposta `https://<pod>-<porta>.proxy.runpod.net`, que precisa ser liberada na rede depois de o pod existir).
- Sofá: trocado por "Modern Minimalist Fabric Sofa" (Sempay_3D, CC-BY), reto e de braço fino, recolorido de off-white; as almofadas de palha e a manta do original continuam por cima.

### Teste de qualidade final na RunPod (27/11): rodou

A API da RunPod não funcionou desta sessão (a API nova, `rest.runpod.io`, é inalcançável pelo proxy; a antiga, GraphQL, recusou as chaves do Caio com 401). Solução: o Caio criou o pod à mão e colou uma linha no terminal dele; os scripts estão em `runpod/` (`teste.sh`, `render_teste.py`) e o pacote de arquivos em `runpod/assets_teste.tar.gz` (55 MB, CC0 e CC-BY, envio ao repositório público autorizado pelo Caio).

Resultado medido (pod `4y74vikdl67c4o`):

- Dispositivo: **OPTIX: NVIDIA GeForce RTX 4090**. Blender 5.2.5 LTS. O download do Blender pelo endereço oficial funcionou.
- 1920×1080, até 768 amostras, limite de ruído 0,01, denoise OpenImageDenoise.
- Tempos: cozinha 62,9 s (inclui carregar a cena), living 45,8 s, jantar 47,0 s, home office 49,5 s, suíte master 49,1 s. **Média 50,9 s por quadro.**
- Conta para o vídeo inteiro nessa configuração: 2.777 quadros × 50,9 s = 39,3 h; com 20% de margem, 47 h. A US$ 0,34/h (comunitária) = US$ 16; a US$ 0,89/h (segura) = US$ 42. **Caro demais: essa configuração é para foto, não para vídeo.**
- Para o vídeo, o caminho é baixar para cerca de 128–192 amostras com limite de ruído 0,03–0,05 e medir de novo (itens 6 e 7 de `<render_na_runpod>`); a estimativa sem medir é de 8 a 12 s por quadro, 6 a 9 h.
- As imagens ficaram em `/workspace/teste` no pod; ainda não as vi. Custo do teste: a confirmar com o Caio (pod encerrado?).

### Rodada pós-teste da RunPod (27/11)

O Caio viu os 5 quadros em qualidade final e aprovou seguir nesta ordem: madeira, plantas e sofá, vista e rede, camas e jantar. O pod do teste ficou de ser encerrado por ele; custo ainda não informado.

Feito:

- **Madeira:** `oak_veneer_01` (veio grande e ondulado, cara de compensado) trocada por `Wood058` do ambientCG (veio fino e reto), em 2k, lado de 0,80 m.
- **Voil fechado** no living e no home office, como na maioria das fotos (`copiar` em `data/ajustes.json`, novo): a luz ficou suave e o sol direto saiu. Voil menos transparente (`sheer` 0,12). Exposições refeitas.
- **Vista norte:** o recorte da foto aparece uma vez só, sem espelhamento (`data/texturas_foto/vista_norte.jpg`). Com o voil fechado ela quase não aparece.
- **Rede:** material verde-escuro (`redeVerde`). Contra o voil claro ainda lê como verde médio.
- **Sofá (o Caio pediu atenção):** estava virado ao contrário (encosto para a TV) e com 0,59 m de altura. Agora `aplicar_modelos` aceita `"costas": "oeste"` e escolhe sozinho o giro que põe o encosto do lado certo. Modelo trocado por "Couch" (SpatialNeglect, CC-BY): 2,28 × 0,90 × 0,85 m, com almofada; tom rosado retirado com `"saturar"` (mantém a textura). Faltam a almofada de palha e a manta cinza.
- **Planta da cozinha:** modelo real de planta pendente ("Snail Vine", Laurie Annis, CC-BY) no lugar da samambaia facetada.
- Poltronas do office também passaram a usar `"costas"`.

Falta desta rodada: demais plantas e capim (modelo `plantas_vaso` baixado, 164 MB, pesado), camas, cadeiras e mesa do jantar, quadro dos Lençóis sem o borrão, enquadramento dos planos de office e cozinha. O pacote `runpod/assets_teste.tar.gz` está desatualizado (não tem Wood058 nem os modelos novos).

### Plantas e capim reais (27/11)

- Correções do Caio: a planta da cozinha fica **em cima** da grade aramada (y = 2,02 m) e os ramos caem por baixo; a "marca no chão" do living era o tapete do index.html, removido (não existe nas fotos).
- Todas as plantas facetadas (`via: plant`) e o capim (`via: pampas`) saíram. Entraram 13 vasos "Small potted plants" (JAN1 LAB, CC-BY) e 2 "Dried Pampas Grass" (propsworld.3d, CC-BY). `casa()` em `build_scene.py` ganhou o filtro `perto: [x, z, raio]`.
- Diferenças que restam: a planta da cozinha é uma trepadeira de folha larga, a real é uma samambaia de ramos finos e longos; os vasos das prateleiras são menores e de outra espécie; o vaso do capim é de madeira, o real é de cerâmica branca. A cena subiu para 779 mil triângulos.

## Próximo passo

Depois da aprovação: etapa 3 (prévia com minimapa e legendas, `overlay/make_overlay.py`) e medição de tempo.

## Tempos e custos

- Render no processador daqui (4 núcleos): 960×540 com 32 amostras, 30 s; 800×533 com 64 amostras, ~50 s.
- RunPod: nada criado, custo US$ 0.

## 27/11 — vasos assentados e cor neutra (pedido do Caio)
- Vasos das prateleiras atravessavam a tábua: `aplicar_modelos` ganhou `assentar` (procura de cima para baixo a superfície sob o vaso) e os vasos antigos de cerâmica sob cada planta são removidos (`_auto_vaso` em ajustes.json).
- Render mais quente que a foto: balanço de branco 5200 K, LED `#ffe9d2` e mais fraco, exposições refeitas (luz.json). Carvalho e couro menos alaranjados (materiais.json).
- Conferido na folha do jantar: paredes brancas neutras, vasos apoiados. Ainda difere: cadeiras (modelo), quadros pequenos, plantas menores que as reais.

## 27/11 — jantar refeito conforme as fotos (pedido do Caio: "corrija o que ainda difere")
- Novo `blender/moveis.py` + `data/moveis.json`: móveis refeitos por código. Cadeiras (assento redondo de couro, estrutura de vergalhão em trenó, encosto curvo de madeira — fotos 6/60) e base cônica da mesa (peça 610 removida).
- Quadros pequenos: arte real recortada da foto 62 (`data/texturas_foto/deserto1/2.jpg`), molduras claras. Moldura do pôster de Bangkok clara.
- Plantas das prateleiras: arbustos maiores (modelo `planta_pendente`), como na foto 57.
- Aparador: vaso branco de gargalo cobrindo o vaso de barro do capim, vaso de argola e tigela brancos (peça 791 removida).
- Ainda difere: itens miúdos (cafeteira, câmera, livros, vasos pretos no alto), reflexo no vidro do quadro de baixo, textura do couro.

## 27/11 — suítes, office e rodada completa das nove folhas
- Cor por ambiente: `balanco_branco_por_ambiente` em luz.json (quartos recebem luz azul do céu; ficavam azulados com o ajuste único de 5200 K). Cada plano do vídeo usará o do seu ambiente.
- Camas: colcha caindo pelas laterais e pelo pé (caixas `*.Colcha` em ajustes.json), como nas fotos 120 e 40. Ramos do vaso da suíte master em verde-acinzentado (eucalipto seco).
- Suíte 02: câmera da foto 40 reposicionada na porta (8.05, 3.5), a anterior ficava colada na cama.
- Office: voil mais fechado (transparência 0.04) e exposição menor; ainda sobra mancha de sol na parede e no piso.
- Pendências vistas na rodada: suíte 02 (armário onde a foto mostra bancada cinza e porta do banho; voil fechado; pendentes), banho master (espelho/bancada, vaso sanitário, azulejo 3D), banho 02 (janela, porta canelada, cuba), lavabo (espelho maior, vaso sanitário), office (cadeiras cinza em vez de pretas, madeira clara demais), living (manta/almofada do sofá).

## 27/11 — roupa de cama (pedido do Caio: aprimorar lençóis, colchas e travesseiros)
- Material novo `tecido` (build_scene.py): trama de piquê em relevo, fios finos e amassado suave, tudo procedural (sem imagem). Usado em linen, grayBed, navy, blue e mint (materiais.json).
- Camas refeitas por código (`cama()` em blender/moveis.py, dados em data/moveis.json → `camas`): box de tecido com pés, colcha com canto arredondado caindo pelas laterais e pelo pé com pregas, peseira colorida acompanhando as pregas, três fileiras de travesseiros com forma de travesseiro. As camas de blocos do index.html saem.
- Ainda difere: peseira azul mais clara que a da foto; travesseiros sem aba; colcha da foto cai mais solta no canto do pé.

## 27/11 — camas (acabamento) e banheiros
- Camas: peseira azul mais escura, fronhas com aba plana, almofadas menta com trama.
- Vasos sanitários refeitos por código (`vaso_sanitario()` em moveis.py: caixa acoplada, bacia oval, assento), no lugar dos blocos; posição e lado para onde olham saem do bloco antigo.
- Cubas retangulares de louça com cavidade (`cuba()`; peças 1111, 1252 e 1283 removidas).
- Azulejo com relevo de pirâmides procedural (`piramide` em materiais.json) no box do banho master (azul3d) e no lavabo (tile3d, verde-escuro).
- Lavabo: câmera da foto 81 reposicionada na porta (5.95, 4.95, rumo 211); antes ficava em cima do vaso.
- Ainda difere nos banheiros: espelho de parede a parede e nicho com LED (banho master), janela e porta canelada (banho 02), espelho maior e rejunte claro (lavabo), metais (torneiras, chuveiro, papeleira), bancadas com saia frontal.

## 27/11 — janela do banho 02 (correção do Caio)
- Caio: a imagem do banho 02 parecia o banho master porque faltava a janela; só o banho 02 tem janela (alta, dentro do box, foto 9).
- `janela()` em moveis.py + `janelas` em data/moveis.json: caixilho preto com vidro fosco luminoso na parede leste do box. Não recorta a parede: o recorte booleano tentado antes desmontou a malha das paredes (sol invadiu o banheiro).
- Exposição do banho 02 baixada para 1,35 (a janela trouxe mais luz); ainda não renderizado com esse valor.

## 27/11 — banho 02 pelas fotos 9, 10 e 11 (links enviados pelo Caio)
- Janela refeita conforme a foto 10: estreita e alta (0,42 a 2,38 m), travessa horizontal a ~40%, caixilho escuro, à direita na parede do fundo do box.
- Azulejo azul com relevo (`petrol` agora é `piramide` 7,5 cm, #4d7088), só na parede do fundo.
- Segunda folha do banheiro: `comparacao/banho_02_b.jpg` (foto 10, câmera 9.3, 1.3, rumo 90).
- Ainda falta (fotos 10 e 11): porta e painel de vidro do box com puxadores pretos redondos, nicho e barras na parede direita, chuveiro, torneira cromada, porta de vidro canelado com caixilho preto na entrada, armário alto de madeira clara.

## 27/11 — banho 02: miudezas (fotos 9 a 11)
- `miudezas()` em moveis.py lê `tubos` e `cilindros` de data/moveis.json: torneira de bica alta cromada, barra de toalha, frascos pretos, puxadores pretos redondos do box. Registros, bandeja, nicho e caixilho do painel canelado entram como `caixas` em ajustes.json.
- Peça 48 (trecho da parede ao lado da bancada) vira vidro canelado com caixilho preto (fotos 9 e 11). Peças 1115/1116 (torneira em bastão) removidas.
- Azulejos com rejunte (`rejunte_m` no material `piramide`): banho 02 (15 cm) e lavabo (20 cm). Bacia do vaso menos afunilada.
- Ainda difere: nicho da parede direita pouco visível, chuveiro com forma errada, painel canelado fora do quadro da foto 9 (conferir no vídeo), armário alto de madeira clara, porta de correr canelada.

## 27/11 — banho 02 (chuveiro, barras, vaso) e suíte 02 (voil, pendentes)
- Banho 02: chuveiro novo (braço curvo + crivo; peças 1128–1130 removidas), barra alta de toalha, fundo do nicho mais escuro, assento do vaso com aba.
- Suíte 02: voil fechado (cópias das peças 1102/1103), dois pendentes pretos ao lado da cabeceira (foto 40). Com o voil fechado o quarto passa a ser iluminado por LED: exposição 1,2 e balanço de branco 5800 K.
- Ainda difere na suíte 02: à esquerda a cena tem armário onde a foto mostra bancada cinza e a divisória de vidro do banho; TV larga demais; ar-condicionado e prateleiras; criado-mudo em primeiro plano.

## 27/11 — suíte 02: armário conforme o desenho de marcenaria
- `AC. MARCENARIA.SUÍTE 02.png`: armário de 0,64 × 2,35 na parede oeste, duas portas de madeira de 0,78 m e nicho cinza de 0,79 m na ponta sul (espelho redondo com alça, gaveta suspensa a 0,50 m, pufe). A "bancada cinza" da foto 40 é a gaveta do nicho. Peças 998–1002 removidas; armário novo em `caixas` (Suite02.armario.*), espelho/pufe/castiçais em data/moveis.json.
- Entrada do banho 02 com caixilho preto e folha de correr de vidro canelado aberta (caixas Banho02.porta.*).
- Câmera da foto 40: (8.30, 3.65), rumo 68°, 1,15 m — enquadra lateral do armário, entrada do banho, TV, cortina e cama, como a foto.
- Ainda difere: o nicho fica escondido atrás da lateral do armário nesse ângulo (na foto a gaveta aparece em primeiro plano); TV larga demais; ar-condicionado; criado-mudo com porta-retrato; quadro da parede da cabeceira.

## 28/11 — suíte 02 pelas fotos 28 a 39 e pelo desenho de marcenaria
- **Cama movida**: estava em x 9,12–11,08 (lado da janela); o desenho dá 0,50 | cama 1,80 | 1,47 a partir da parede do armário e as fotos 28/29 mostram o espaço livre do lado da janela. Agora x 8,44–10,24.
- Cabeceira: criados-mudos suspensos abertos de madeira dos dois lados (peça 1044 removida), pendentes finos sobre eles, panorama P&B centralizado sobre a cama (extra 10 e moldura 1180 deslocados −0,78 em x).
- Parede da TV: TV 0,35 m para o lado do armário; ar-condicionado saiu de cima da cama e foi para essa parede; prateleira de 2,20 m trocada por duas curtas (branca e de madeira) junto da cortina, como nas fotos 39/40.
- Luz: exposição 1,75 e balanço 7000 K (cortina fechada, luz difusa azulada da janela).
- **Plano `suite_02` refeito** em data/shots.json: (10,9; 2,5; 240°) → (10,9; 3,4; 265°), do lado da janela. Folga conferida à mão; `tools/conferir_trajeto.py` ainda mede pelo cena.json e precisa passar a medir na cena do Blender (pendência da etapa 3).
- Comparação da suíte 02 passa a ser a **foto 38** (`comparacao/suite_02.jpg`, câmera 10,9 · 2,6 · 235° · 18 mm). A foto 40 não pôde ser reproduzida: de nenhuma posição junto da porta a cena dá aquele enquadramento, o que indica que alguma medida real desse canto (profundidade do armário ou folga até a cama) difere da cena.
- Ainda difere: arte do panorama é desenho, não a foto real; criado-mudo em primeiro plano com retrato grande demais; fronhas cinza menores que as da foto; rascunho mais escuro que a foto.

## 28/11 — acabamentos: panorama real, espelhos, office
- Panorama da suíte 02: arte real recortada da foto 34 (`data/texturas_foto/panoRio.jpg`, sem a moldura preta; tem reflexos do vidro). A mesma textura serve ao quadro pequeno da suíte master.
- `extras_escala` (ajustes.json + build_scene.py): aumenta/diminui quadro ou espelho. Espelho do lavabo ×1,36 (≈0,85 × 1,05 m, desenho dos banheiros e foto 81). Rejunte do lavabo menos contrastado.
- Banho master: armários de espelho de parede a parede na área seca (trecho novo sobre o vaso), conforme desenho AC. MARCENARIA.BANHEIROS e foto 84.
- Office: voil com 1% de passagem direta, carvalho mais escuro (#dcc4a4, vale para toda a marcenaria), cadeiras tingidas de preto mais fechado, estrutura de barras pretas das prateleiras.
- Suíte 02: exposição 2,1; porta-retratos menores.
- Ainda difere: office com faixas de sol passando pelas frestas do voil e cadeiras cinza-escuro em vez de pretas; bancada/cuba do banho master com forma de cunha; lavabo sem a cuba semi-encaixada e com sifão grosseiro.

## 28/11 — banho master (metais, nicho), cortineiro do office e rodada completa
- Banho master: torneira de bica alta, registros, copos cinza em bandeja, nicho com fita de LED no box (peças 1256–1258 removidas); câmera da foto 84 em (6,50; 6,25; 197°); exposição 2,15.
- Office: cortineiro fechando o vão de 4 cm acima do voil e cópias do voil sobrepostas → sem faixas de sol.
- Rodada completa renderizada com o carvalho mais escuro: living, cozinha, jantar, office, suíte master, suíte 02, banho master, banho 02 (duas folhas), lavabo.
- Diferenças que restam, por ambiente: living (manta e almofada de palha do sofá; vaso do capim da TV ainda de barro; rascunho mais claro que a foto), cozinha (micro-ondas/forno simplificados, objetos da bancada), jantar (miudezas da prateleira, couro liso), office (cadeiras cinza-escuro, madeira mais clara que a foto), suíte master (vasos listrados, ar-condicionado, pendente, cama menor que na foto), suíte 02 (foto 40 não reproduzida, fronhas), banho master (bancada/cuba em cunha pelo ângulo, porta do box), banho 02 (porta do box, nicho), lavabo (cuba semi-encaixada, sifão).

## 28/11 — banho master: só uma parede azul (correção do Caio)
- Caio: a parede azul é só a do fundo do box (à direita na foto 84), e o nicho iluminado fica nela; as laterais do box são de cerâmica branca como o resto. Peças 1240 e 1241 passam a `counter`; nicho e fita de LED movidos para a parede oeste (x = 4,80). Azul mais fechado (#55697a).
- Caio (28/11): chuveiro e misturadores do banho master ficam na parede branca lateral do box (sul), não na azul. Peças 1244/1245 removidas; braço, crivo e dois misturadores novos na parede sul (data/moveis.json e caixas BanhoMaster.m.mist.*).

## 28/11 — banho master pelas fotos 85 e 86
- As fotos 84/85 foram tiradas da porta do banheiro (vão na parede norte, x 6,75–7,50) e a 86 do fundo olhando o box. Câmeras novas: foto 85 → (6,95; 6,22; 228°; 12 mm) em `banho_master.jpg`; foto 86 → (7,35; 6,72; 268°; 20 mm) em `banho_master_b.jpg`. A foto 84 deixa de ser a comparação.
- O "chuveiro redondo" era um puxador cromado da porta de vidro: quatro puxadores cromados e junta no vidro do box; soleira do box.
- Barra de toalha na parede norte, papeleira com rolo junto do vaso, prateleira de canto no box, base de madeira com vão aberto no gabinete.
- Vaso sanitário: bacia cilíndrica (antes afunilada em forma de ovo). Balanço de branco do banho master 6000 K (foto amarelada).
- Ainda difere: cuba semi-encaixada com frente mais alta na foto; copos e torneira pouco visíveis nesse ângulo; azulejo da foto tem peças de 20 cm com rejunte.

## 28/11 — suíte 02: nicho aberto (correção do Caio) e foto 40 reproduzida
- Caio marcou na folha: a tábua vertical de madeira na ponta sul do armário não existe. Removidas `Suite02.armario.lateral`, `nichoLadoS`, `teto` e `base`: o nicho é só o painel cinza de fundo, a gaveta suspensa, o espelho redondo e o pufe, aberto para o lado da cama.
- Com isso a foto 40 passou a ser reproduzível: câmera (8,15; 3,90), rumo 55°, 11 mm, 1,20 m → `comparacao/suite_02_b.jpg` (gaveta com castiçais em primeiro plano, porta do banho, TV, ar-condicionado, prateleiras, cortina). A nota de "não alinhada" em cameras_foto.json deixa de valer.
- RunPod: Caio confirmou em 28/11 que o pod do teste foi desligado.

## 28/11 — suíte 02: ERRO MEU CORRIGIDO na posição da cama
- Na rodada anterior li a elevação da cabeceira espelhada e levei a cama para o lado do armário (x 8,44–10,24). O desenho é visto do norte (a esquerda é a janela): **0,50 da parede da janela | cama 1,80 | 1,47 até a parede do armário**. A planta do mesmo desenho confirma (cama a ~1,13 m da parede oeste). Cama de volta a **x 9,40–11,20**.
- Sinal que deveria ter me alertado: a foto 40 só fechou depois disso (chão livre entre a gaveta do nicho e a cama; criado-mudo oeste em primeiro plano à direita). O Caio apontou que a gaveta atravessava a quina da cama.
- Refeitos: criados-mudos suspensos (oeste x 8,94–9,39; leste x 11,21–11,69) com porta-retratos de moldura de madeira; pendentes mais grossos e mais baixos sobre eles; panorama centrado em x ≈ 10,4; TV de volta à posição do desenho; fronhas cinza maiores (0,80 × 0,58); vaso de planta sobre a prateleira branca.
- Plano `suite_02` do vídeo refeito outra vez: (8,45; 3,90; 50°) → (8,70; 3,35; 85°), da porta. Folgas à mão ≥ 0,42 m.
- Câmeras: foto 40 → (8,10; 3,75; 62°; 12 mm) em `suite_02_b.jpg`; foto 38 → (10,10; 2,20; 185°; 20 mm) em `suite_02.jpg`.

## 28/11 — suíte 02: ângulo da foto 38 e acabamentos
- Caio: a folha da foto 38 misturava ângulos — a foto é diagonal, tirada de perto do criado-mudo oeste; o render estava de frente, do pé da cama. Câmera corrigida: (9,25; 2,35), rumo 160°, 24 mm, 1,10 m.
- Cabeceira e criados em madeira mais escura (material novo `oakEscuro`); castiçais torneados (`torneados` em data/moveis.json); escultura em nó no criado leste (`nos`); travesseiros brancos maiores atrás das fronhas.
- Ainda difere: criado-mudo da foto é uma caixa mais alta e fechada embaixo; banco preto sob a gaveta do nicho; rascunho mais escuro que a foto 38 e mais claro que a 40.

## 28/11 — suíte 02: mais acabamentos
- Criados-mudos mais altos (0,34–0,60 m) com painéis grossos e vão aberto; juntas verticais na cabeceira; `oakEscuro` menos avermelhado.
- Fronhas com aba larga (`fronha_aba` 1,2) afastadas dos travesseiros brancos; almofadas em `mintGrosso` (trama quadriculada de 2,4 cm).
- Castiçais do nicho com base de garrafa, haste fina e copo pequeno (foto 40).
- Ainda difere: laterais pretas aparecendo nos criados; fronhas ainda mais lisas que as da foto; banco preto sob a gaveta; brilho (38 mais escura, 40 mais clara que as fotos).

## 28/11 — suíte master pelas fotos 12–27/120 e pelo desenho de marcenaria
- Desenho AC. MARCENARIA.SUÍTE MASTER lido com a orientação conferida: planta com norte para cima; elevação da cabeceira vista do norte (esquerda = janela): 0,55 | 1,95 | 0,70 e depois o roupeiro de 0,65. A cama da cena (x 9,14–11,10) já estava no lugar.
- Quadros sobre a cama com as fotos reais (recortes da foto 20: mão do deserto e montanha com nuvens) e molduras claras. Novo `texturas_extra` em ajustes.json troca a arte de um quadro só (a textura original `panoRio` servia a dois quadros).
- Ar-condicionado movido da parede da TV para a parede da cabeceira (fotos 16, 21, 24); segundo pendente preto do lado da janela (cópia das peças 1166–1168).
- Vasos listrados torneados no aparador do espelho (material novo `ceramicaListrada`, anéis tracejados procedurais); peças 1008–1010 removidas.
- Armário da entrada com duas portas cinza e moldura de madeira (foto 24); folha da porta de entrada (1135) removida porque ficava aberta em cima dele.
- Azul da peseira e das almofadas mais fechado. Câmeras: foto 120 → (7,62; 5,08; 113°; 12 mm); foto 24 → (11,30; 5,15; 238°; 14 mm) em `suite_master_b.jpg`.
- Ainda difere: espelho da foto é um oval grande e alto (o da cena é quase redondo); folhas de eucalipto ainda em forma de pirulito; fronhas de piquê e criados com gaveta; armário com moldura de madeira mais grossa; cortinas e TV inclinada.

## 28/11 — suíte master: espelho, eucalipto e roupa de cama
- Espelho oval grande: `extras_escala` aceita fator por eixo; extra 6 ×[1,27; 1,38] e deslocado (≈0,80 × 1,35 m, passando da borda do painel, fotos 12–15/120). Aro preto antigo (1006) removido — o espelho ficou sem moldura.
- Eucalipto: ramos procedurais com folhas redondas aos pares (`ramos` em data/moveis.json); peças 1012–1041 removidas.
- Cama: fronhas de piquê com aba, travesseiros brancos maiores, peseira com trama mais marcada.
- Ainda difere: espelho sem o filete preto da borda; criados-mudos sem gaveta; moldura de madeira dos armários mais fina que a real; ar-condicionado mais para a direita que na foto 24.
- Caio (28/11): o espelho da suíte master tinha ficado maior que o da foto 120. Erro meu ao aumentar: as fotos 12–14 mostram ~0,65 × 1,00 m. Voltou ao tamanho original (0,63 × 0,98), com o aro preto, 5 cm deslocado para a borda do painel.

## 28/11 — lavabo: espelho, pendentes e cuba (pedido do Caio)
- Espelho medido na elevação do desenho AC. MARCENARIA.BANHEIROS (escala pela cota de 1,30 m): ~1,08 × 1,09 m, centrado na parede, de 1,22 a 2,32 m. `extras_escala` do extra 12 = [1,74; 1,40] + deslocamento [0,07; 0,19]. O aumento anterior (×1,36) ainda deixava o espelho pequeno.
- Pendentes brancos estavam do lado da porta; a foto 81 e a elevação os mostram junto do canto oeste (1,17 m da parede leste). Peças 1289–1292 deslocadas −0,85 m.
- Cuba e torneira 0,14 m para leste (centro a ~0,48 m da parede leste, como na elevação).
- Ainda difere: cuba semi-encaixada com sifão cromado aparente; objetos da bancada; peça preta vertical à esquerda (toalheiro do index.html) que a foto não mostra.

## Aprovações da etapa 2 (por ambiente)
- **Lavabo: aprovado pelo Caio em 28/11** ("podemos considerar o lavabo ok"). Não mexer mais, salvo pedido dele. Diferenças conhecidas e aceitas: cuba apoiada em vez de semi-encaixada, sifão, objetos da bancada, peça preta vertical à esquerda.
- Demais ambientes: ainda sem aprovação formal.

## 28/11 — cozinha (fotos 1–3, 8, 41–45, 63, 64 e desenho AC. MARCENARIA.COZINHA)
- Eletrodomésticos: painel preto na porta da geladeira; micro-ondas com vidro à esquerda, visor e botão à direita (vidro 121 deslocado); forno com faixa de comando e três botões.
- Bancada: torneira de bica alta (peças 113/114 removidas), chaleira verde torneada com alça de madeira e bico sobre o cooktop (115/116 removidas), pratos em pé, porta-utensílios de madeira.
- Ripado de madeira no armário alto junto da janela (25 ripas; fotos 63/64 e desenho).
- Totem alto da ilha em verde-menta.
- Sofá em primeiro plano: almofada branca, almofada de palha trançada (`palhaTrama`), manta cinza de trama grossa sobre o encosto (`mantaCinza`). Novas listas `travesseiros` e `panos` em data/moveis.json.
- Carvalho geral mais quente (#d6b98f, saturação 0,85).
- Ainda difere: geladeira da foto é mais alta e tem gaveta inferior maior; armários cinza sobre geladeira e torre; escorredor com copos; manta da foto é chevron preto e branco e cobre o assento; almofada de palha mais escura; samambaia de ramos finos.

## 28/11 — cozinha, segunda rodada
- Manta do sofá em espinha de peixe preto e branco (material `chevron_m` procedural), sobre o encosto e o assento, encostada nas almofadas (z 1,95–2,98).
- Geladeira 12 cm mais alta; juntas das portas dos armários cinza sobre a torre e a geladeira; linha da gaveta sob o forno.
- Copos de vidro junto da pia; pratos maiores; almofada de palha mais escura; carvalho #cdae82.
- Ainda difere: samambaia (folhas largas em vez de ramos finos); mesas laterais (a preta é triangular); proporção geladeira/torre; puxadores e detalhes do forno.

## 28/11 — cozinha: manta apoiada e marcenaria alta (correções do Caio)
- Caio: a manta parecia voar no lado direito do sofá. Os dois panos soltos saíram; entra `manta_sobre()` (moveis.py, lista `mantas_sobre`): mede com raios a altura real do sofá numa grade de 1,2 cm, suaviza e estende o pano 2,5 cm acima — encosto, assento e queda na frente numa peça só.
- Caio: marcenaria cinza em volta da geladeira e da torre. O index.html terminava a linha alta em 2,18 m; o desenho AC. MARCENARIA.COZINHA dá 2,30 m (armários de 0,88 m; 0,47 m sobre a geladeira). Acrescentados 12 cm no topo de toda a linha (carvalho, torre, geladeira, lateral, ripado e juntas), sombra do nicho da geladeira e junta das duas portas sobre ela.
- Desfeito o aumento de 12 cm da geladeira da rodada anterior (era a correção errada: a geladeira parecia baixa porque os armários é que estavam baixos).
- Ainda difere: os armários altos do desenho também descem 6 cm mais (base a 1,42 m; cena 1,48 m); armário sobre a geladeira é uma porta só na foto; samambaia; mesas laterais.

## 28/11 — cozinha, terceira rodada
- Samambaia por código (`samambaias` em data/moveis.json: frondes arqueadas com folíolos aos pares e vaso preto sobre a grade); modelo de hera `planta_cozinha` desligado em modelos.json.
- Mesas laterais com tampo em triângulo arredondado (`tampos`; peças 434 e 437 removidas).
- Base dos armários altos de madeira a 1,42 m (desenho); fita de LED e coifa desceram 6 cm junto.
- **Cozinha: aprovada pelo Caio em 28/11.** Na mesma mensagem ele mandou seguir para a preparação da animação (etapa 3). Os demais ambientes ficam com as diferenças registradas acima como conhecidas.

# Etapa 3 — prévia com minimapa (iniciada em 28/11)
- Planos conferidos de novo contra a cena atual (`tools/conferir_trajeto.py`, que já mede na cena do Blender — a anotação anterior de que usava o cena.json estava errada): só o plano `cozinha` ficava a 0,28 m do capim; deslocado para x = 3,75. 14 planos OK, 2.588 quadros = 86,3 s; com o fechamento, 92,6 s.
- `blender/render_previa.py`: renderiza a prévia a partir de data/camera_track.csv, com exposição e balanço de branco do ambiente de cada plano; pula paradas repetidas; retomável. 960×540, 12 amostras: ~10 s por quadro no processador daqui → passo 3 (10 quadros por segundo de vídeo).
- `overlay/minimapa_video.svg` (rótulos corrigidos: Suíte master, Suíte 02, Banho master, Banho 02), `overlay/rasterizar.mjs` (→ minimapa.png) e `overlay/make_overlay.py` (planta a 26% da largura, margem de 28 px em 1920, marcador com cone e ponto, legenda do ambiente; grava os dois MP4 e `conferencia_marcador.jpg`).
- `blender/render_fechamento.py`: vista aérea sem os tetos, recuando até a posição `aerea` do index.html.
- Marcador conferido em 5 quadros do plano de entrada: posição e direção do cone batem com o CSV.
- Pendência visível na planta: os contornos dos móveis são os do index.html (cama da suíte 02 e armários não refletem as correções); o rótulo "SUÍTE 02" fica sobre a parede do banho.

### Etapa 3 — prévia montada (28/11)
- Render da prévia: 552 quadros do passeio (1 a cada 3, 960×540, 12 amostras) em 5.707 s = 10,3 s por quadro, em 4 CPUs sem placa de vídeo. Fechamento aéreo: 45 quadros em 238 s (exposição −1,5).
- `overlay/make_overlay.py` passou a tratar o fechamento: sem planta nem legenda, com a assinatura "Rua da Passagem 149 · Botafogo · Rio de Janeiro · 94 m²" entrando quando a câmera para. A versão limpa não leva nenhum letreiro.
- Planta do canto: camas redesenhadas nas posições corrigidas (suíte 02 em x 9,40–11,20; master em x 9,14–11,10) e rótulos "SUÍTE 02" e "SUÍTE MASTER" movidos para dentro dos quartos (o primeiro ficava sobre a parede do banho).
- ffprobe dos dois arquivos: H.264, yuv420p, 960×540, 30 fps, 2.777 quadros, 92,6 s (`previa-com-planta.mp4` 9,8 MB; `previa-limpo.mp4` 10,3 MB).
- Estimativa para o final nesta máquina: 2.633 quadros distintos em 1920×1080 com amostras de produção seria da ordem de dias — o final vai para a RunPod (etapa 4), com permissão prévia.
- Observado na folha de contato: no Banho 02 a bancada ocupa o primeiro plano (câmera muito junto dela). A ajustar se o Caio pedir.
- Aguardando aprovação do Caio para a etapa 4.

### Etapa 4 — medição na placa de vídeo (01/12)
- Caio abriu uma máquina na RunPod por conta própria (NVIDIA L40, 48 GB; já tinha ComfyUI rodando nela) e passou o acesso. Nada foi criado por mim.
- Programas novos: `runpod/gpu.sh medir | final <A|B|C> | montar`, `runpod/medir.py`, `blender/placa.py` (liga OptiX/CUDA); `render_previa.py` e `render_fechamento.py` ganharam `--gpu` e `--qualidade`; `make_overlay.py` ganhou `--crf` (padrão 18).
- A cena aprovada na prévia foi empacotada com as 37 texturas embutidas (185 MB) e enviada **direto para a máquina** pelo Jupyter dela (sha256 conferido na chegada). Não foi publicada no GitHub: esse envio passava dos 55 MB autorizados e foi barrado. Para isso o Caio aprovou liberar na rede desta sessão o endereço do Jupyter da máquina.
- Medição em 1920×1080, OptiX, Blender 5.2.5, 4 quadros por nível (living, cozinha, suíte 02, banho master), 1.741 quadros distintos no vídeo:
  - A (96 amostras, ruído 0,05): 3,0 s por quadro → 1,5 h (1,8 h com margem de 20%)
  - B (192 amostras, ruído 0,03): 6,0 s por quadro → 2,9 h (3,5 h com margem)
  - C (384 amostras, ruído 0,02): 12,0 s por quadro → 5,8 h (7,0 h com margem)
- A olho, em recortes a 100%: o nível A deixa manchas no vidro do forno e na cerâmica do banho; B e C são quase iguais. Recomendação: B.
- Ponto de aprovação: aguardando o Caio escolher o nível e autorizar o render final.

### Etapa 5 — render final concluído (01/12)
- Nível B aprovado pelo Caio (192 amostras, limite de ruído 0,03, OptiX, NVIDIA L40, Blender 5.2.5 LTS, 1920×1080, JPEG 97).
- Início 18:04 UTC, fim 22:04 UTC: 1.608 quadros do passeio em 13.922 s (8,7 s por quadro em média; a medição dava 6,0 — o ComfyUI do Caio gerou imagens na mesma placa entre 18:05 e 20:15) e 133 quadros do fechamento em 387 s. Total de 1.741 quadros distintos.
- Montagem na própria máquina: `tour-com-planta.mp4` (44,7 MB) e `tour-limpo.mp4` (47,3 MB).
- ffprobe dos dois: H.264, yuv420p, 1920×1080, 30 fps, 2.777 quadros, 92,57 s.
- Cópias baixadas para esta sessão com sha256 idêntico ao da máquina; folha de contato de 16 quadros e um quadro inteiro abertos e conferidos (planta, marcador, legenda e assinatura presentes).
- Na máquina: `/workspace/final/quadros_1080p.zip` com os 1.741 quadros (zip testado).
- Máquina: criada e paga pelo Caio; não encerrei nem alterei nada dela fora de `/workspace/final`, `/workspace/medir`, `/workspace/tour_cena`, `/workspace/rp` e o Blender. Cabe ao Caio baixar e encerrar.
