// node encode.cjs in.mkv out.avif <light|dark> [crf] [width]: a looping AVIF.
// The film is laid over GitHub's page colour, because a moving alpha channel would double the file. Alpha is one still
// picture that only softens the border, so pages in another theme show no hard rectangle. Colour and alpha need the same
// bit depth, or Firefox refuses the file. zscale rounds where scale cuts off, which would leave the page colour one step dark. FFMPEG_SVT may name an ffmpeg that has libsvtav1.
const {spawnSync} = require('child_process'), fs = require('fs'), os = require('os'), path = require('path');
const [src, out, theme, crf = '45', width] = process.argv.slice(2);
const run = (exe, args) => { const r = spawnSync(exe, ['-y', '-loglevel', 'error', ...args], {stdio: ['ignore', 'ignore', 'pipe']}); if (r.status !== 0) { console.error(r.stderr.toString().split('\n').filter(l => !l.startsWith('Svt')).join('\n').slice(-1500), 'exit', r.status); process.exit(1); } };
const page = {dark: '0x0d1117', light: '0xffffff'}[theme];
const [w0, h0, fps] = spawnSync('ffprobe', ['-v', 'error', '-select_streams', 'v:0', '-show_entries', 'stream=width,height,r_frame_rate', '-of', 'csv=p=0', src]).stdout.toString().trim().split(',');
const frames = spawnSync('ffprobe', ['-v', 'error', '-count_packets', '-select_streams', 'v:0', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', src]).stdout.toString().trim().replace(',', '');
const w = width ? +width : +w0, h = Math.round(h0 * w / w0 / 2) * 2, edge = Math.round(w * .02), tmp = path.join(os.tmpdir(), `bricks-${process.pid}`);
const g = Buffer.alloc(w * h); for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) g[y * w + x] = Math.round(255 * Math.min(1, Math.min(x, w - 1 - x, y, h - 1 - y) / edge));
fs.writeFileSync(tmp + '.pgm', Buffer.concat([Buffer.from(`P5 ${w} ${h} 255\n`), g]));
const srgb = ['-color_primaries', 'bt709', '-color_trc', 'iec61966-2-1', '-colorspace', 'bt709', '-color_range', 'pc'];
run(process.env.FFMPEG_SVT || 'ffmpeg', ['-i', src, '-filter_complex', `color=c=${page}:s=${w0}x${h0}:r=${fps},format=gbrp[p];[0:v]settb=1/(${fps}),setpts=N,tpad=stop=2:stop_mode=clone[v];[p]settb=1/(${fps}),setpts=N[q];[q][v]overlay=format=gbrp:shortest=1[f];[f]zscale=w=${w}:h=${h}:f=lanczos:min=gbr:rin=full:pin=709:tin=iec61966-2-1:m=709:r=full:p=709:t=iec61966-2-1,format=yuv420p10le[c]`, '-map', '[c]', '-frames:v', frames,
  '-c:v', 'libsvtav1', '-preset', process.env.PRESET || '3', '-crf', crf, '-g', '900', '-svtav1-params', 'tune=0:scd=0:enable-qm=1:qm-min=0', ...srgb, tmp + '-c.mkv']);
const n = spawnSync('ffprobe', ['-v', 'error', '-count_packets', '-show_entries', 'stream=nb_read_packets', '-of', 'csv=p=0', tmp + '-c.mkv']).stdout.toString().trim().replace(',', '');
run('ffmpeg', ['-loop', '1', '-framerate', fps, '-i', tmp + '.pgm', '-frames:v', frames, '-pix_fmt', 'gray10le', '-c:v', 'libaom-av1', '-crf', '24', '-cpu-used', '8', '-g', '900', '-color_range', 'pc', tmp + '-a.mkv']);
run('ffmpeg', ['-i', tmp + '-c.mkv', '-i', tmp + '-a.mkv', '-map', '0:v', '-map', '1:v', '-c', 'copy', '-loop', '0', '-f', 'avif', out]);
for (const e of ['.pgm', '-c.mkv', '-a.mkv']) fs.unlinkSync(tmp + e);
console.log(out, w + 'x' + h, n + ' frames', Math.round(fs.statSync(out).size / 1024) + ' KiB');
