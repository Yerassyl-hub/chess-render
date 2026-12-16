import puppeteer from 'puppeteer';
import http from 'http'; import fs from 'fs'; import path from 'path';
const root = process.env.ROOT || path.dirname(new URL(import.meta.url).pathname);
const types = {'.html':'text/html','.js':'text/javascript','.json':'application/json','.woff2':'font/woff2'};
const PORT = +(process.env.PORT || 8765);
const srv = http.createServer((q,r)=>{ const p = path.join(root, decodeURIComponent(q.url.split('?')[0])); fs.readFile(p,(e,d)=>{ if(e){r.writeHead(404);r.end();return;} r.writeHead(200,{'Content-Type':types[path.extname(p)]||'application/octet-stream'}); r.end(d); }); }).listen(PORT);
// usage: node render_battle.mjs <spec file under daily/> <outDir> [from] [to] | stills t1,t2
const [,, spec, outDir, a, b] = process.argv;
for (const l of ['en','ru']) fs.mkdirSync(path.join(outDir,l),{recursive:true});
const br = await puppeteer.launch({ headless:'shell', args:['--use-angle=swiftshader','--enable-unsafe-swiftshader','--ignore-gpu-blocklist','--no-sandbox'] });
const pg = await br.newPage(); await pg.setViewport({width:720,height:1280});
pg.on('pageerror', e=>console.log('ERR', e.message));
await pg.goto(`http://localhost:${PORT}/battle.html?spec=${spec}`); await pg.waitForFunction('window.ready===true',{timeout:180000});
const total = await pg.evaluate('window.TOTAL');
let times;
if (a === 'stills') times = b.split(',').map(Number);
else { const f0 = a ? +a : 0, f1 = b ? +b : Math.ceil(total*30); times = []; for (let f=f0; f<f1; f++) times.push(f/30); }
const t0 = Date.now(); let i = 0;
for (const t of times) {
  const urls = await pg.evaluate(t=>window.renderFrame(t), t);
  const name = a === 'stills' ? `s_${t.toFixed(2)}.jpg` : `f_${String(Math.round(t*30)).padStart(5,'0')}.jpg`;
  ['en','ru'].forEach((l,k)=>fs.writeFileSync(path.join(outDir,l,name), Buffer.from(urls[k].split(',')[1],'base64')));
  if (++i % 60 === 0) console.log(i, '/', times.length, ((Date.now()-t0)/i).toFixed(0), 'ms/frame');
}
console.log('done', i, 'total', total);
await br.close(); srv.close();
