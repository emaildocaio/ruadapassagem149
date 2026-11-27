// Extrai de referencia/index.html (tour three.js v2) tudo o que o código constrói e grava em data/.
// Não redesenha nada: roda o próprio index.html num Chromium sem tela e registra cada peça que o
// "Builder" cria, com material, função de origem e linha do index.html.
//
//   node tools/extract_cena.mjs
//
// Saídas: data/cena.json (medidas, peças, materiais, luzes, roteiro, minimapa)
//         data/cena_malhas.bin (vértices e UVs, float32)
//         data/minimapa.svg, data/texturas_ref/*.png (texturas procedurais do original)
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const require = createRequire('/opt/node-tools/node_modules/');
const { chromium } = require('playwright');

const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SRC = path.join(ROOT, 'referencia/index.html');
const THREE_DIR = path.join(ROOT, 'tools/node_modules/three');
const CDN = 'https://cdn.jsdelivr.net/npm/three@0.170.0/';
const OUT = path.join(ROOT, 'data');

let html = fs.readFileSync(SRC, 'utf8');
const patch = (find, add, where = 'after') => {
  const i = html.indexOf(find); if (i < 0 || html.indexOf(find, i + 1) >= 0) throw new Error('âncora não encontrada ou repetida: ' + find);
  html = where === 'after' ? html.slice(0, i + find.length) + add + html.slice(i + find.length) : html.slice(0, i) + add + html.slice(i);
};
// Os remendos entram na mesma linha (sem quebra), para os números de linha continuarem iguais aos do original.
patch('const BC = new Builder();', ` const __REC = []; let __prim = null; Error.stackTraceLimit = 40;
  for (const name of ['box','cyl','sph','rod','rbox','rnd','rrbox','xf']) { const f = Builder.prototype[name];
    Builder.prototype[name] = function (mat, ...a) { const outer = __prim === null; if (outer) __prim = { type: name, args: a.filter(v => v == null || typeof v === 'number' || Array.isArray(v) || (typeof v === 'object' && v.constructor === Object)) };
      try { return f.call(this, mat, ...a); } finally { if (outer) __prim = null; } }; }
  { const add0 = Builder.prototype.add; Builder.prototype.add = function (mat, g, o) { const r = add0.call(this, mat, g, o); const geo = this.bins.get(mat).at(-1);
      __REC.push({ builder: this === BC ? 'BC' : 'B', mat, prim: __prim, stack: new Error().stack, pos: geo.attributes.position.array.slice(), uv: geo.attributes.uv ? geo.attributes.uv.array.slice() : null }); return r; }; }`.replace(/\n\s*/g, ' '));
patch('window.__tour = {', ' __REC, M, T, EXTRA, MM, CONE, INTRO, CLOSE, SMOOTH, PITCH0, ZONES, MAPWIN, MAPF, THREE, aerialPose, apt, hallGroup, ceilGroup, vista, backdrop, EYE, H,');

const mime = { '.js': 'text/javascript' };
const browser = await chromium.launch({ args: ['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist', '--enable-webgl'] });
const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
page.on('pageerror', e => { console.error('ERRO NA PÁGINA:', e.message); });
await page.route('**/*', route => {
  const u = route.request().url();
  if (u.startsWith('http://tour.local/index.html')) return route.fulfill({ contentType: 'text/html; charset=utf-8', body: html });
  if (u.startsWith(CDN)) { const f = path.join(THREE_DIR, u.slice(CDN.length)); return route.fulfill({ contentType: mime[path.extname(f)] || 'application/octet-stream', body: fs.readFileSync(f) }); }
  return route.abort();
});
await page.goto('http://tour.local/index.html?pr=1');
await page.waitForFunction(() => window.__tour && window.__tour.vista.children.length === 2, null, { timeout: 120000 });

const dump = await page.evaluate(() => {
  const t = window.__tour, { THREE, M, T } = t;
  const b64 = f32 => { const u8 = new Uint8Array(f32.buffer, f32.byteOffset, f32.byteLength); let s = ''; for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000)); return btoa(s); };
  const hex = c => '#' + c.getHexString();
  const matName = new Map(Object.entries(M).map(([k, m]) => [m, k])), texName = new Map(Object.entries(T).map(([k, x]) => [x, k]));
  const texOut = {}; let anon = 0;
  const texRef = x => { if (!x) return null; let k = texName.get(x); if (!k) { for (const [tx, n] of texName) if (tx.image === x.image) { k = n; break; } }
    if (!k) { k = 'extra' + (anon++); texName.set(x, k); }
    if (!texOut[k] && x.image && x.image.toDataURL) texOut[k] = { png: x.image.toDataURL('image/png'), w: x.image.width, h: x.image.height };
    return { tex: k, repeat: [x.repeat.x, x.repeat.y], offset: [x.offset.x, x.offset.y], rotation: x.rotation, wrap: [x.wrapS === THREE.RepeatWrapping, x.wrapT === THREE.RepeatWrapping], colorSpace: x.colorSpace }; };
  const matDump = m => ({ type: m.type, color: m.color ? hex(m.color) : null, roughness: m.roughness ?? null, metalness: m.metalness ?? null, opacity: m.opacity, transparent: m.transparent,
    side: ['front', 'back', 'double'][m.side], emissive: m.emissive ? hex(m.emissive) : null, envMapIntensity: m.envMapIntensity ?? null, map: texRef(m.map), bumpMap: texRef(m.bumpMap), bumpScale: m.bumpScale ?? null,
    alphaTest: m.alphaTest || 0, toneMapped: m.toneMapped, noCast: !!m.userData.noCast });
  const materials = {}; for (const [k, m] of Object.entries(M)) materials[k] = matDump(m);

  // peças do Builder
  const SKIP = new Set(['add', 'box', 'cyl', 'sph', 'rod', 'rbox', 'rnd', 'rrbox', 'xf', 'Builder']);
  const pieces = t.__REC.map(r => {
    const frames = []; for (const ln of r.stack.split('\n').slice(1)) { const m = ln.match(/at (?:new )?([\w$.<>]+) \(.*?:(\d+):\d+\)/) || ln.match(/at ()\S*?:(\d+):\d+/); if (!m) continue;
      const fn = (m[1] || '').replace(/^.*\./, ''); if (SKIP.has(fn) || fn === 'add0') continue; frames.push([fn || '(topo)', +m[2]]); }
    const iB = frames.findIndex(f => /^build[A-Z]/.test(f[0]));
    return { builder: r.builder, mat: matName.get(r.mat) || '?', prim: r.prim, fn: iB >= 0 ? frames[iB][0] : null, via: frames.slice(0, Math.max(iB, 0)).map(f => f[0]).reverse(), line: frames[0] ? frames[0][1] : null,
      pos: b64(r.pos), uv: r.uv ? b64(r.uv) : null, nv: r.pos.length / 3 };
  });

  // malhas fora do Builder (quadros, espelhos, cortinas, sombras de contato, vista)
  const built = new Set(); for (const g of [t.apt, t.hallGroup, t.ceilGroup]) for (const c of g.children) if (c.isMesh && matName.has(c.material) && c !== t.EXTRA) built.add(c);
  const extras = []; t.scene.updateMatrixWorld(true);
  t.scene.traverse(o => { if (!o.isMesh || built.has(o) || o.type === 'GridHelper') return;
    let g = o.geometry.clone(); if (g.index) g = g.toNonIndexed(); g.applyMatrix4(o.matrixWorld);
    let grp = 'cena'; for (let p = o.parent; p; p = p.parent) { if (p === t.EXTRA) grp = 'EXTRA'; else if (p === t.vista) grp = 'vista'; else if (p === t.apt && grp === 'cena') grp = 'apt'; }
    if (o === t.backdrop) grp = 'backdrop';
    const k = matName.get(o.material);
    extras.push({ grupo: grp, classe: o.constructor.name, mat: k || null, material: k ? null : matDump(o.material), visible: o.visible, pos: b64(g.attributes.position.array), uv: g.attributes.uv ? b64(g.attributes.uv.array) : null, nv: g.attributes.position.count }); });

  const lights = []; t.scene.traverse(o => { if (!o.isLight) return; const w = new THREE.Vector3(); o.getWorldPosition(w);
    const L = { type: o.type, color: hex(o.color), intensity: o.intensity, pos: w.toArray(), castShadow: !!o.castShadow };
    if (o.groundColor) L.groundColor = hex(o.groundColor);
    if (o.target) L.target = o.target.position.toArray();
    for (const k of ['distance', 'decay', 'angle', 'penumbra']) if (o[k] !== undefined) L[k] = o[k];
    lights.push(L); });

  // roteiro: quadros-chave calculados e a pose amostrada a 30 fps
  const TOUR = t.TOUR, fps = 30, nF = Math.ceil(TOUR.T * fps) + 1, track = [];
  for (let i = 0; i < nF; i++) { const a = t.tourPoseAt(i / fps); track.push([+a.x.toFixed(4), +a.z.toFixed(4), +a.heading.toFixed(3), +a.pitch.toFixed(3)]); }
  const A = t.aerialPose();
  const cfg = { ...t.CONFIG }; const imgs = {}; for (const k of ['fachada', 'vistaLeste', 'vistaNorte']) { imgs[k] = cfg[k]; delete cfg[k]; }
  return {
    cena: { CONFIG: cfg, ROOMS: t.ROOMS, COTAS: t.COTAS, BOUNDS: t.BOUNDS, H: t.H, EYE: t.EYE, ZONES: t.ZONES, COLLIDERS: t.COLLIDERS,
      camera: { fov: t.camera.fov, aspect: t.camera.aspect, near: t.camera.near, far: t.camera.far },
      render: { toneMapping: 'ACESFilmic', exposure: t.renderer.toneMappingExposure, fundo: '#86b9e4', ambienteIntensidade: t.scene.environmentIntensity },
      roteiro: { ROUTE: t.ROUTE, INTRO: t.INTRO, CLOSE: t.CLOSE, SMOOTH: t.SMOOTH, PITCH0: t.PITCH0, velocidadeMax: cfg.velocidadeMax, giroMax: cfg.giroMax,
        calculado: { T: TOUR.T, total: TOUR.total, comprimento: TOUR.len, kt: TOUR.kt, ks: TOUR.ks, kh: TOUR.kh, chegada: TOUR.arrive, legendas: TOUR.caps, fps, pose30fps: track },
        aerea: { pos: A.pos.toArray(), alvo: A.tgt.toArray() } },
      minimapa: { MM: t.MM, CONE: t.CONE, MAPW: t.MAPW, MAPWIN: t.MAPWIN, MAPF: t.MAPF,
        marcador: 'translate(pose.x, pose.z) rotate(pose.heading) em unidades da planta; heading em graus, 0 = norte (−z), 90 = leste (+x); no vídeo: largura = 26% do quadro, canto superior esquerdo, margem 28 px em 1920' },
      materiais: materials, luzes: lights },
    pieces, extras, texOut, imgs, svg: t.minimapSVG(false), svgMk: t.minimapSVG(true),
  };
});
await browser.close();

// ---- grava ----
fs.mkdirSync(path.join(OUT, 'texturas_ref'), { recursive: true });
const chunks = []; let off = 0;
const put = b => { if (!b) return null; const buf = Buffer.from(b, 'base64'); const r = [off / 4, buf.length / 4]; chunks.push(buf); off += buf.length; return r; };
const pecas = dump.pieces.map((p, i) => ({ i, builder: p.builder, mat: p.mat, fn: p.fn, via: p.via, linha: p.line, prim: p.prim, nv: p.nv, pos: put(p.pos), uv: put(p.uv) }));
const extras = dump.extras.map((p, i) => ({ i, ...p, pos: put(p.pos), uv: put(p.uv) }));
fs.writeFileSync(path.join(OUT, 'cena_malhas.bin'), Buffer.concat(chunks));
for (const [k, v] of Object.entries(dump.texOut)) fs.writeFileSync(path.join(OUT, 'texturas_ref', k + '.png'), Buffer.from(v.png.split(',')[1], 'base64'));
for (const [k, v] of Object.entries(dump.imgs)) fs.writeFileSync(path.join(OUT, 'texturas_ref', k + '.jpg'), Buffer.from(v.split(',')[1], 'base64'));
fs.writeFileSync(path.join(OUT, 'minimapa.svg'), dump.svg);
fs.writeFileSync(path.join(OUT, 'minimapa_com_marcador.svg'), dump.svgMk);
const cena = {
  _sobre: 'Extraído automaticamente de referencia/index.html por tools/extract_cena.mjs. Não editar à mão: mudanças vão em data/ajustes.json e em progress.md.',
  _eixos: 'Coordenadas do original (three.js): x cresce para leste, y para cima, z para sul; origem no canto interno noroeste do living; metros. No Blender: X = x, Y = −z, Z = y.',
  _malhas: 'pos/uv = [início, quantidade] em floats de 32 bits dentro de data/cena_malhas.bin; triângulos não indexados (3 vértices seguidos = 1 face).',
  ...dump.cena,
  texturas: Object.fromEntries(Object.entries(dump.texOut).map(([k, v]) => [k, { arquivo: `texturas_ref/${k}.png`, w: v.w, h: v.h }])),
  pecas, extras,
};
fs.writeFileSync(path.join(OUT, 'cena.json'), JSON.stringify(cena));
const by = {}; for (const p of pecas) by[p.fn] = (by[p.fn] || 0) + 1;
console.log('peças:', pecas.length, '| extras:', extras.length, '| floats:', off / 4, '| luzes:', cena.luzes.length, '| texturas:', Object.keys(dump.texOut).length);
console.log(by);
console.log('roteiro: T =', cena.roteiro.calculado.T.toFixed(2), 's, total =', cena.roteiro.calculado.total.toFixed(2), 's, percurso =', cena.roteiro.calculado.comprimento.toFixed(2), 'm');
