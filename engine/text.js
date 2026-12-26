// Renders Telugu text with correct letter joining to transparent PNGs. usage: node text.js jobs.json   job: {out, html, cls, w}
const { chromium } = require('playwright'); const fs = require('fs'), path = require('path');
const F = n => 'data:font/woff2;base64,' + fs.readFileSync(path.join(__dirname, 'fonts', n)).toString('base64');
const css = `@font-face{font-family:R;src:url(${F('ramabhadra.woff2')})}@font-face{font-family:N;font-weight:800;src:url(${F('noto-telugu.woff2')})}
@font-face{font-family:L;src:url(${F('ramabhadra-latin.woff2')})}
*{margin:0;box-sizing:border-box}body{background:transparent}#x{display:inline-block;font-family:R,L,N,sans-serif;text-align:center;padding:26px}
.word span{display:inline-block;font-family:N,L,sans-serif;font-weight:800;font-size:74px;line-height:1.35;color:#ffd91a;background:#100c0aee;border-radius:26px;padding:4px 34px 12px}
.title{color:#fff3cf}.title b{display:block;font-weight:400;font-size:168px;line-height:1.25;color:#ffcf2e;-webkit-text-stroke:22px #5a1410;paint-order:stroke fill;filter:drop-shadow(0 9px 0 #2b0806)}
.title i{display:inline-block;font-style:normal;font-size:70px;line-height:1.3;background:#c4231c;color:#fff3cf;border:7px solid #fff3cf;border-radius:60px;padding:2px 52px 6px;box-shadow:0 8px 0 #2b0806}
.stop{font-size:76px;color:#fff3cf;-webkit-text-stroke:14px #1d1530;paint-order:stroke fill;line-height:1.4}
.big{font-size:118px;color:#ffcf2e;-webkit-text-stroke:18px #3b0d0a;paint-order:stroke fill;line-height:1.4}
.small{font-size:66px;color:#fff;-webkit-text-stroke:12px #1d1530;paint-order:stroke fill;line-height:1.45}
.bug{font-size:44px;line-height:1.3;color:#ffcf2e;-webkit-text-stroke:11px #3b0d0a;paint-order:stroke fill}`;
(async () => { const b = await chromium.launch(), p = await b.newPage({ viewport: { width: 1080, height: 900 } }); await p.setContent(`<style>${css}</style><div id=x></div>`);
  for (const j of JSON.parse(fs.readFileSync(process.argv[2]))) { await p.evaluate(async j => { const x = document.getElementById('x'); x.className = j.cls; x.innerHTML = j.html; await document.fonts.ready; await Promise.all([document.fonts.load('70px R', j.html), document.fonts.load('800 70px N', j.html), document.fonts.load('70px L', '1')]) }, j); await (await p.$('#x')).screenshot({ path: j.out, omitBackground: true }) }
  await b.close() })();
