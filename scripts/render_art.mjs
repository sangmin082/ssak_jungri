// [옛 2D 그림] art/ 아래의 SVG 그림을 PNG로 뽑아 SsakJungri/Assets.xcassets 에 넣는다 (Chromium으로 렌더링).
// 지금 앱 그림은 3D(art3d/)다. 이 스크립트를 실행하면 3D 그림을 덮어쓰므로 --legacy 없이는 멈춘다.
//   node scripts/render_art.mjs --legacy   모두
//   node scripts/render_art.mjs items      art/items 만
//   node scripts/render_art.mjs --sheet    + art/.render/sheet-*.png 미리보기
// 물건: art/items/<이름>.svg  (viewBox 0 0 256 256) → item_<이름> 512px
// 방:   art/room/<이름>.svg   (viewBox 0 0 1000 1350) → room_<이름> 1500x2025
// UI:   art/ui/<이름>.svg     → ui_<이름> (SVG width/height × 3)
import { createRequire } from 'node:module';
const { chromium } = createRequire(import.meta.url)('playwright');
import fs from 'node:fs';
import path from 'node:path';

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const assets = path.join(root, 'SsakJungri/Assets.xcassets');
const args = process.argv.slice(2);
const sheet = args.includes('--sheet');
if (!args.includes('--legacy')) {
  console.error('지금 그림은 art3d/ (3D)입니다. 옛 2D 그림으로 덮어쓰려면 --legacy를 붙이세요.');
  process.exit(1);
}
const only = args.filter(a => !a.startsWith('--'));
const groups = [
  { dir: 'items', prefix: 'item_', size: () => [512, 512] },
  { dir: 'room', prefix: 'room_', size: () => [1500, 2025] },
  { dir: 'ui', prefix: 'ui_', size: (svg) => {
      const w = +(svg.match(/width="(\d+(?:\.\d+)?)"/) || [])[1] || 100;
      const h = +(svg.match(/height="(\d+(?:\.\d+)?)"/) || [])[1] || 100;
      return [Math.round(w * 3), Math.round(h * 3)];
    } },
];

const browser = await chromium.launch();
const page = await browser.newPage();
fs.mkdirSync(path.join(root, 'art/.render'), { recursive: true });

for (const g of groups) {
  if (only.length && !only.includes(g.dir)) continue;
  const dir = path.join(root, 'art', g.dir);
  if (!fs.existsSync(dir)) continue;
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.svg')).sort();
  const rendered = [];
  for (const f of files) {
    const svg = fs.readFileSync(path.join(dir, f), 'utf8');
    const [w, h] = g.size(svg);
    const name = g.prefix + f.replace(/\.svg$/, '');
    await page.setViewportSize({ width: w, height: h });
    const uri = 'data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64');
    await page.setContent(`<html><body style="margin:0;background:transparent"><img src="${uri}" style="width:${w}px;height:${h}px;display:block"></body></html>`);
    await page.waitForFunction(() => document.images[0].complete);
    const set = path.join(assets, name + '.imageset');
    fs.mkdirSync(set, { recursive: true });
    await page.screenshot({ path: path.join(set, name + '.png'), omitBackground: true });
    fs.writeFileSync(path.join(set, 'Contents.json'), JSON.stringify({
      images: [{ filename: name + '.png', idiom: 'universal' }],
      info: { author: 'xcode', version: 1 },
    }, null, 2) + '\n');
    rendered.push({ name, uri, w, h });
  }
  // 지운 SVG의 이미지는 치운다
  for (const set of fs.readdirSync(assets)) {
    if (set.startsWith(g.prefix) && set.endsWith('.imageset') && !rendered.find(r => r.name + '.imageset' === set)) {
      fs.rmSync(path.join(assets, set), { recursive: true });
    }
  }
  console.log(`${g.dir}: ${rendered.length}`);
  if (sheet && rendered.length) {
    const cell = g.dir === 'room' ? 500 : 160;
    const cols = g.dir === 'room' ? 3 : 8;
    const cells = rendered.map(r => {
      const ch = Math.round(cell * r.h / r.w);
      return `<div style="display:inline-block;margin:6px;text-align:center;font:11px sans-serif;vertical-align:top"><img src="${r.uri}" style="width:${cell}px;height:${ch}px;background:#f6ece2;border-radius:8px"><br>${r.name}</div>`;
    }).join('');
    await page.setViewportSize({ width: cols * (cell + 12) + 20, height: 400 });
    await page.setContent(`<html><body style="margin:10px;background:#fff">${cells}</body></html>`);
    await page.waitForFunction(() => [...document.images].every(i => i.complete));
    await page.screenshot({ path: path.join(root, `art/.render/sheet-${g.dir}.png`), fullPage: true });
  }
}
await browser.close();
