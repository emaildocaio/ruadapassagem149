// Converte overlay/minimapa_video.svg em PNG (fundo transparente fora do desenho). Uso: node overlay/rasterizar.mjs [largura_px]
import { createRequire } from 'module';
import fs from 'fs';
const require = createRequire('/opt/node-tools/node_modules/');
const { chromium } = require('playwright');
const L = parseInt(process.argv[2] || '1088', 10);
const svg = fs.readFileSync(new URL('./minimapa_video.svg', import.meta.url), 'utf8');
const m = svg.match(/viewBox="([-\d. ]+)"/)[1].split(' ').map(Number);
const A = Math.round(L * m[3] / m[2]);
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: L, height: A }, deviceScaleFactor: 1 });
await p.setContent(`<body style="margin:0;background:transparent">${svg.replace(/width="\d+" height="\d+"/, `width="${L}" height="${A}"`)}</body>`);
await p.screenshot({ path: new URL('./minimapa.png', import.meta.url).pathname, omitBackground: true });
await b.close();
console.log('minimapa.png', L, A);
