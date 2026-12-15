// art/.render/icon.svg(art/src/icon.py가 만든다) → 앱 아이콘 1024 PNG (투명 없음)
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';
const { chromium } = createRequire(import.meta.url)('playwright');
const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), '..');
const svg = fs.readFileSync(path.join(root, 'art/.render/icon.svg'));
const b = await chromium.launch();
const p = await b.newPage({ viewport: { width: 1024, height: 1024 } });
await p.setContent(`<body style="margin:0;background:#ffd9cc"><img src="data:image/svg+xml;base64,${svg.toString('base64')}" style="width:1024px;height:1024px;display:block"></body>`);
await p.waitForFunction(() => document.images[0].complete);
const out = path.join(root, 'SsakJungri/Assets.xcassets/AppIcon.appiconset/AppIcon.png');
await p.screenshot({ path: out, omitBackground: false });
await b.close();
console.log(out);
