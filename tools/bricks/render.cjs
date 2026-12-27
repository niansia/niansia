// node render.cjs <scene> [key=value ...] [--stills=0,1.5,3 | --out=file.mkv] renders tools/bricks/<scene>.js in Chrome.
// Stills become PNG files next to --out; a film is written losslessly with its alpha channel, for encode.cjs.
const http = require('http'), fs = require('fs'), path = require('path'), {spawn, spawnSync} = require('child_process');
const {chromium} = require('playwright-core'), THREE = path.join(path.dirname(require.resolve('three')), '..');   // npm install here, or set NODE_PATH
const [scene, ...rest] = process.argv.slice(2), opt = Object.fromEntries(rest.map(a => { const [k, ...v] = a.replace(/^--/, '').split('='); return [k, v.join('=')]; }));
const {stills, out = scene, from, to, ...query} = opt;
const TYPES = {html: 'text/html', js: 'text/javascript', json: 'application/json', webp: 'image/webp', png: 'image/png', jpg: 'image/jpeg', woff2: 'font/woff2'};
let sink = null, take = null;
const server = http.createServer((q, r) => {
  const url = decodeURIComponent(q.url.split('?')[0]);
  if (q.method === 'POST') { const b = []; q.on('data', d => b.push(d)); q.on('end', async () => { await take(Buffer.concat(b)); r.end(); }); return; }
  const f = url.startsWith('/three/') ? path.join(THREE, url.slice(7)) : url.startsWith('/profile/') ? path.join(__dirname, '../profile', url.slice(9)) : path.join(__dirname, url);
  if (!fs.existsSync(f)) { r.writeHead(404); return r.end(); }
  r.writeHead(200, {'content-type': TYPES[f.split('.').pop()] || 'application/octet-stream'}); fs.createReadStream(f).pipe(r);
});
(async () => {
  await new Promise(ok => server.listen(0, '127.0.0.1', ok)); const base = `http://127.0.0.1:${server.address().port}`;
  const browser = await chromium.launch({channel: 'chrome', args: ['--use-angle=d3d11', '--ignore-gpu-blocklist', '--enable-gpu', '--force_high_performance_gpu']});
  const page = await browser.newPage(); page.on('console', m => console.log('  page:', m.text().slice(0, 600))); page.on('pageerror', e => console.log('  error:', String(e).slice(0, 800)));
  await page.goto(`${base}/page.html?${new URLSearchParams({scene, ...query})}`);
  const s = await page.evaluate(() => window.ready), raw = ['-f', 'rawvideo', '-pix_fmt', 'rgba', '-s', `${s.w}x${s.h}`, '-r', String(s.fps), '-i', '-'], t0 = Date.now();
  if (stills !== undefined) {
    for (const t of stills.split(',')) {
      take = px => { spawnSync('ffmpeg', ['-y', '-loglevel', 'error', ...raw, '-frames:v', '1', `${out}-${t}.png`], {input: px}); };
      await page.evaluate(([i, u]) => window.send(i, u), [Math.round(t * s.fps), base]);
    }
    console.log(scene, s, 'ms per frame', Math.round((Date.now() - t0) / stills.split(',').length));
  } else {
    const ff = spawn('ffmpeg', ['-y', '-loglevel', 'error', ...raw, '-c:v', 'ffv1', '-level', '3', '-pix_fmt', 'bgra', out], {stdio: ['pipe', 'inherit', 'inherit']});
    take = px => new Promise(ok => ff.stdin.write(px) ? ok() : ff.stdin.once('drain', ok));
    const a = Math.round((from || 0) * s.fps), n = Math.round((to || s.length) * s.fps);
    for (let i = a; i < n; i++) await page.evaluate(([i, u]) => window.send(i, u), [i, base]);
    ff.stdin.end(); await new Promise(ok => ff.on('close', ok)); console.log(scene, n - a, 'frames', Math.round((Date.now() - t0) / 1000) + 's', out);
  }
  await browser.close(); server.close();
})();
