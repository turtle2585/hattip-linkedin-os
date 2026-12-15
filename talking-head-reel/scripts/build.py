"""Assemble the reel from the recut, the beats and the captions.

  python3 build.py cut RAW_VIDEO              -> presenter_cut.mp4 + voice.wav   (needs presenter_white.mp4, edl.json)
  python3 build.py timeline beats.json        -> visuals.txt                      (needs edl.json, words.json, runs.json)
  python3 build.py captions FONT.ttf [fixes.json] -> captions/*.png + captions.txt (needs newwords.json, edl.json)
  python3 build.py render OUT.mp4 [--music bed.wav] [--chunk 60]

beats.json: the same file the storyboard uses, in spoken order:
  [{"n": "016", "section": "Hook", "line": "Bret Taylor from Sierra.", "trigger": "Bret", "raw": 3.57,
    "visual": "frames/016.png", "kind": "Photo", "desc": "Bret headshot", "source": "https://...", "status": "ready"}, ...]
  ("frame"/"word" are accepted as aliases of "visual"/"trigger"; the first word of "trigger" is matched.)
  "raw" is the approximate raw-video time of the word (from transcribe.py) so the right occurrence is found.
  Optional "at": a fixed output time instead of a word (use for the opening logo run).
fixes.json: {"words": {"brett": "Bret", "coos": "COOs"}, "phrases": [["r slash customer success,", "r/CustomerSuccess,"]]}
Layout constants match references/layout.md (1080 x 1920).
"""
import sys, os, json, re, subprocess
PRES_W, PRES_H, PRES_X, PRES_Y = 670, 1190, 205, 840
CAP_Y, CAP_SIZE, CAP_MAXW = 1005, 46, 700

def sh(cmd): subprocess.run(cmd, check=True)
E = lambda: json.load(open('edl.json'))

def cut(raw):
    e = E(); segs = e['segments']; SP, F = e['speed'], e['fps']
    vf, af = [], []
    for i, s in enumerate(segs):
        if s['slow'] == 1:
            vf.append(f"[0:v]trim=start_frame={s['f0']}:end_frame={s['f1']},setpts=PTS-STARTPTS[v{i}]")
            a0, b0 = s['f0'] / F * SP, s['f1'] / F * SP; d = b0 - a0
            af.append(f"[1:a]atrim=start={a0:.6f}:end={b0:.6f},asetpts=PTS-STARTPTS,aresample=48000,pan=mono|c0=c0,"
                      f"afade=t=in:d=0.004,afade=t=out:st={d-0.006:.6f}:d=0.006[a{i}]")
        else:
            vf.append(f"[0:v]trim=start_frame={s['f0']}:end_frame={s['f1']},setpts={s['slow']}*(PTS-STARTPTS)[v{i}]")
            af.append(f"anullsrc=r=48000:cl=mono,atrim=duration={s['dur']*SP:.6f}[a{i}]")
    n = len(segs)
    open('fv.txt', 'w').write(';'.join(vf) + ';' + ''.join(f'[v{i}]' for i in range(n)) + f'concat=n={n}:v=1:a=0,fps={F}[vout]')
    # atempo once on the joined track: per-segment atempo drifts out of sync
    open('fa.txt', 'w').write(';'.join(af) + ';' + ''.join(f'[a{i}]' for i in range(n)) + f'concat=n={n}:v=0:a=1,atempo={SP}[aout]')
    sh(['ffmpeg', '-v', 'error', '-y', '-i', 'presenter_white.mp4', '-filter_complex_script', 'fv.txt', '-map', '[vout]',
        '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '14', '-pix_fmt', 'yuv420p', 'presenter_cut.mp4'])
    sh(['ffmpeg', '-v', 'error', '-y', '-f', 'lavfi', '-i', 'nullsrc=s=16x16:d=1', '-i', raw, '-filter_complex_script', 'fa.txt',
        '-map', '[aout]', '-c:a', 'pcm_s16le', 'voice.wav'])
    print('cut done, total', round(e['total'], 2))

def timeline(beats_json):
    e = E(); W = json.load(open('words.json')); runs = json.load(open('runs.json')); SP, F = e['speed'], e['fps']
    norm = lambda w: re.sub(r"[^a-z0-9%']", '', w.lower())
    def raw2new(x):
        for s in e['segments']:
            a0, b0 = s['f0'] / F * SP, s['f1'] / F * SP
            if s['slow'] == 1 and a0 <= x < b0: return s['out0'] + (x - a0) / SP
        for s in e['segments']:
            if s['slow'] == 1 and s['f0'] / F * SP > x: return s['out0']
        return e['total']
    def refine(x):
        for s, en in runs:
            if s - 0.06 <= x < en: return x
            if s > x: return s
        return x
    cuts = []
    for b in json.load(open(beats_json)):
        b.setdefault('frame', b.get('visual')); b.setdefault('word', b.get('trigger', ''))
        if not b['frame']: print('no visual yet, skipped', b.get('n')); continue
        if 'at' in b: cuts.append((b['at'], b['frame'])); continue
        b['word'] = b['word'].split()[0]
        c = [w for w in W if norm(w[2]).startswith(norm(b['word']))]
        best = min(c, key=lambda w: abs(w[0] - b['raw'])) if c else None
        t = best[0] if best and abs(best[0] - b['raw']) < 1.5 else b['raw']
        if not best or abs(best[0] - b['raw']) >= 1.5: print('check word', b)
        cuts.append((max(0, raw2new(refine(t)) - 0.03), b['frame']))
    cuts.sort()
    with open('visuals.txt', 'w') as f:
        for i, (t, fr) in enumerate(cuts):
            t2 = cuts[i + 1][0] if i + 1 < len(cuts) else e['total']
            f.write(f"file '{os.path.abspath(fr)}'\nduration {max(t2 - t, 0.05):.4f}\n")
        f.write(f"file '{os.path.abspath(cuts[-1][1])}'\n")
    json.dump(cuts, open('cuts.json', 'w'))
    for t, fr in cuts: print(f'{t:7.2f} {fr}')

def captions(font, fixes=None):
    from PIL import Image, ImageDraw, ImageFont
    e = E(); T = e['total']; NW = json.load(open('newwords.json'))
    fx = json.load(open(fixes)) if fixes else {}
    toks = []
    for t, w, *_ in NW:
        if w.startswith('-') and toks: toks[-1][1] += w; continue
        toks.append([t, w])
    for k, (t, w) in enumerate(toks):
        core = w.strip(',.?!'); tail = w[len(core):]
        if core.lower() in fx.get('words', {}): toks[k][1] = fx['words'][core.lower()] + tail
    for a, b in fx.get('phrases', []):
        aw, bw = a.split(), b.split()
        for k in range(len(toks) - len(aw) + 1):
            if [w.lower() for _, w in toks[k:k + len(aw)]] == [x.lower() for x in aw]:
                seg = toks[k:k + len(aw)]
                toks[k:k + len(aw)] = [[seg[min(x, len(seg) - 1)][0], bw[x]] for x in range(len(bw))]; break
    F = ImageFont.truetype(font, CAP_SIZE); d = ImageDraw.Draw(Image.new('RGB', (10, 10)))
    chunks, cur = [], []
    for k, (t, w) in enumerate(toks):
        gap = t - toks[k - 1][0] if k else 0
        if cur and (d.textlength(' '.join(x for _, x in cur + [[t, w]]), font=F) > CAP_MAXW or gap > 0.8):
            chunks.append(cur); cur = []
        cur.append([t, w])
        if w.endswith(('.', '?', '!')) or (w.endswith(',') and d.textlength(' '.join(x for _, x in cur), font=F) > 300):
            chunks.append(cur); cur = []
    if cur: chunks.append(cur)
    os.makedirs('captions', exist_ok=True)
    Image.new('RGBA', (1080, 1920), (0, 0, 0, 0)).save('captions/blank.png')
    L, t, cues = [], 0.0, []
    for i, c in enumerate(chunks):
        s = max(0, c[0][0] - 0.02); en = chunks[i + 1][0][0] - 0.02 if i + 1 < len(chunks) else T
        en = min(en, c[-1][0] + 1.0); text = ' '.join(w for _, w in c); cues.append([s, en, text])
        im = Image.new('RGBA', (1080, 1920), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((540, CAP_Y), text, font=F, fill=(17, 17, 17, 255), anchor='mm'); im.save(f'captions/{i:04d}.png')
        if s > t + 1e-3: L.append(f"file '{os.path.abspath('captions/blank.png')}'\nduration {s - t:.4f}")
        L.append(f"file '{os.path.abspath(f'captions/{i:04d}.png')}'\nduration {en - s:.4f}"); t = en
    L.append(f"file '{os.path.abspath('captions/blank.png')}'\nduration {max(.05, T - t):.4f}\nfile '{os.path.abspath('captions/blank.png')}'")
    open('captions.txt', 'w').write('\n'.join(L) + '\n'); json.dump(cues, open('cues.json', 'w'))
    for s, en, x in cues: print(f'{s:7.2f} {x}')

def render(out, music=None, chunk=60):
    e = E(); T = e['total']; F = e['fps']; parts = []; s = 0.0
    while s < T - 0.01:
        d = min(chunk, T - s); p = f'part_{len(parts):02d}.mp4'
        sh(['ffmpeg', '-v', 'error', '-y', '-ss', f'{s}', '-t', f'{d}', '-f', 'concat', '-safe', '0', '-i', 'visuals.txt',
            '-ss', f'{s}', '-t', f'{d}', '-i', 'presenter_cut.mp4', '-ss', f'{s}', '-t', f'{d}', '-f', 'concat', '-safe', '0', '-i', 'captions.txt',
            '-filter_complex', f'[0:v]scale=1080:1920:flags=area,fps={F},format=yuv420p[bg];[1:v]scale={PRES_W}:{PRES_H}:flags=lanczos[p];'
            f'[bg][p]overlay={PRES_X}:{PRES_Y}[b];[2:v]fps={F},format=rgba[c];[b][c]overlay=0:0:format=auto,format=yuv420p[v]',
            '-map', '[v]', '-an', '-r', str(F), '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '17', '-pix_fmt', 'yuv420p',
            '-color_primaries', 'bt709', '-color_trc', 'bt709', '-colorspace', 'bt709', '-t', f'{d}', p])
        parts.append(p); s += d; print('rendered', p)
    open('parts.txt', 'w').write(''.join(f"file '{p}'\n" for p in parts))
    audio = 'voice.wav'
    if music:  # music bed under the voice, faded out at the end
        sh(['ffmpeg', '-v', 'error', '-y', '-i', 'voice.wav', '-stream_loop', '-1', '-i', music, '-filter_complex',
            f'[1:a]volume=0.35,atrim=duration={T},afade=t=out:st={max(0, T-1.5)}:d=1.5[m];[m][0:a]sidechaincompress=threshold=0.05:ratio=3:attack=15:release=350[md];'
            f'[0:a][md]amix=inputs=2:normalize=0,alimiter=limit=0.97[a]', '-map', '[a]', '-ac', '2', 'mix.wav'])
        audio = 'mix.wav'
    sh(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'parts.txt', '-i', audio, '-map', '0:v', '-map', '1:a',
        '-c:v', 'copy', '-c:a', 'aac', '-b:a', '256k', '-shortest', '-movflags', '+faststart', out])
    print('wrote', out)

if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'cut': cut(sys.argv[2])
    elif cmd == 'timeline': timeline(sys.argv[2])
    elif cmd == 'captions': captions(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    elif cmd == 'render':
        args = sys.argv[2:]; out = args[0]
        music = args[args.index('--music') + 1] if '--music' in args else None
        ch = float(args[args.index('--chunk') + 1]) if '--chunk' in args else 60
        render(out, music, ch)
