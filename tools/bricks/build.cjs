// node build.cjs [work folder] [name ...]: render every film of the profile page and encode it into assets/readme/bricks.
// Needs Chrome, three and playwright-core (npm install three playwright-core, or NODE_PATH), and an ffmpeg with libsvtav1
// (FFMPEG_SVT). About 10 minutes with a gaming GPU. A finished film in the work folder is not rendered again.
const {spawn} = require('child_process'), fs = require('fs'), path = require('path');
const work = path.resolve(process.argv[2] || 'work'), only = process.argv.slice(3), out = path.join(__dirname, '../../assets/readme/bricks');
fs.mkdirSync(work, {recursive: true}); fs.mkdirSync(out, {recursive: true});
const jobs = [];
for (const theme of ['dark', 'light']) for (const form of ['wide', 'narrow']) jobs.push({name: `hero-${form}-${theme}`, args: ['hero', `theme=${theme}`, `form=${form}`], themes: [theme], crf: 45, still: 1.3});
jobs.push({name: 'contact', args: ['contact'], themes: ['dark', 'light'], crf: 41, still: 4.0});
const node = (...a) => new Promise((ok, no) => { const p = spawn(process.execPath, a.map(String), {stdio: 'inherit'}); p.on('close', c => c ? no(new Error(a.join(' '))) : ok()); });
const ff = (...a) => new Promise((ok, no) => spawn('ffmpeg', ['-y', '-loglevel', 'error', ...a.map(String)], {stdio: 'inherit'}).on('close', c => c ? no(new Error('ffmpeg ' + a.join(' '))) : ok()));
async function run(j) {
  const film = path.join(work, j.name + '.mkv');
  if (!fs.existsSync(film)) { await node(path.join(__dirname, 'render.cjs'), ...j.args, `--out=${film}.part.mkv`); fs.renameSync(film + '.part.mkv', film); }
  for (const t of j.themes) await node(path.join(__dirname, 'encode.cjs'), film, path.join(out, j.themes.length > 1 ? `${j.name}-${t}.avif` : `${j.name}.avif`), t, j.crf);
  // the still for people who prefer no motion, and for browsers without AVIF
  await ff('-ss', j.still, '-i', film, '-frames:v', 1, '-c:v', 'libwebp', '-quality', 82, '-pix_fmt', 'yuva420p', path.join(out, j.name + '.webp'));
}
(async () => { const queue = jobs.filter(j => !only.length || only.some(o => j.name.startsWith(o))); await Promise.all(Array.from({length: +(process.env.JOBS || 3)}, async () => { for (let j; (j = queue.shift());) await run(j); })); console.log('done'); })();
