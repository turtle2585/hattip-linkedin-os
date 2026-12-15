"""Build the recut: drop false starts, trim every pause, optional speed-up, optional held opening.

usage: python3 edl.py --delete 20.69 21.09 39.08 [--speed 1.07] [--hold-before 3.57 --idle 0.02 0.40]
  --delete       start times (s) of speech runs to remove (false starts, repeated takes), from transcribe.py output
  --speed        playback speed applied later (video setpts, audio atempo once on the joined track)
  --hold-before  raw time of a speech run before which to insert a slowed idle clip (e.g. the subject's name after a logo)
  --idle A B     raw time range of the presenter idle and silent, used for that hold (played at half speed)
reads runs.json, words.json ; writes edl.json and newwords.json
"""
import json, argparse
ap = argparse.ArgumentParser()
ap.add_argument('--delete', type=float, nargs='*', default=[])
ap.add_argument('--speed', type=float, default=1.0)
ap.add_argument('--fps', type=int, default=60)
ap.add_argument('--pre', type=float, default=0.04); ap.add_argument('--post', type=float, default=0.07)
ap.add_argument('--hold-before', type=float); ap.add_argument('--idle', type=float, nargs=2)
a = ap.parse_args()
runs = json.load(open('runs.json')); W = json.load(open('words.json'))
keep = [r for r in runs if not any(abs(r[0] - d) < 0.03 for d in a.delete)]
dropped = [r for r in runs if r not in keep]
segs = []
for s, e in keep:
    lo, hi = max(0, s - a.pre), e + a.post
    if segs and lo <= segs[-1]['b']: segs[-1]['b'] = max(segs[-1]['b'], hi)
    else: segs.append({'a': lo, 'b': hi, 'slow': 1})
if a.hold_before is not None and a.idle:
    k = next(i for i, s in enumerate(segs) if s['a'] <= a.hold_before - a.pre + 0.02 and s['b'] > a.hold_before)
    segs.insert(k, {'a': a.idle[0], 'b': a.idle[1], 'slow': 2})
# snap to frames of the sped-up timeline
F, SP = a.fps, a.speed
for s in segs:
    s['f0'] = round(s['a'] / SP * F); s['f1'] = round(s['b'] / SP * F)
segs = [s for s in segs if s['f1'] > s['f0']]
t = 0.0
for s in segs:
    s['out0'] = t; s['dur'] = (s['f1'] - s['f0']) / F * s['slow']; t += s['dur']
json.dump({'speed': SP, 'fps': F, 'segments': segs, 'total': t}, open('edl.json', 'w'), indent=1)

def raw2new(x):
    for s in segs:
        a0, b0 = s['f0'] / F * SP, s['f1'] / F * SP
        if a0 <= x < b0 and s['slow'] == 1: return s['out0'] + (x - a0) / SP
    for s in segs:
        if s['f0'] / F * SP > x and s['slow'] == 1: return s['out0']
    return t
def refine(x):  # whisper starts can sit in a gap; move them to the next speech run
    for s, e in keep:
        if s - 0.06 <= x < e: return x
        if s > x: return s
    return x
NW = []
for s, e, w in W:
    if any(d0 - 0.05 <= s < d1 for d0, d1 in dropped): continue  # word belongs to a cut take
    r = refine(s)
    if any(sg['slow'] == 1 and sg['f0'] / F * SP - 0.02 <= r < sg['f1'] / F * SP for sg in segs):
        NW.append([round(raw2new(r), 3), w.strip(), round(s, 2)])
json.dump(NW, open('newwords.json', 'w'))
print(f'{len(segs)} segments, new length {t:.2f}s, {len(NW)}/{len(W)} words kept')
