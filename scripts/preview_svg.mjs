// SVG 몇 개를 한 장의 미리보기 PNG로 그린다 (에셋은 건드리지 않음).
//   node scripts/preview_svg.mjs out.png a.svg b.svg ...
// 물건은 실제 게임처럼 작게(72px)도 함께 보여 준다.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const [out, ...files] = process.argv.slice(2);
const cells = files.map(f => {
  const uri = 'data:image/svg+xml;base64,' + fs.readFileSync(f).toString('base64');
  return `<div style="display:inline-block;margin:8px;text-align:center;font:12px sans-serif;vertical-align:top">
    <img src="${uri}" style="width:220px;height:220px;background:#f6ece2;border-radius:10px"><br>
    <img src="${uri}" style="width:72px;height:72px;background:#e9d6c4;border-radius:6px"><br>${path.basename(f)}</div>`;
}).join('');
const browser = await chromium.launch();
const page = await browser.newPage({ viewport: { width: 4 * 240 + 20, height: 300 } });
await page.setContent(`<html><body style="margin:10px;background:#fff">${cells}</body></html>`);
await page.waitForFunction(() => [...document.images].every(i => i.complete));
await page.screenshot({ path: out, fullPage: true });
await browser.close();
console.log(out);
