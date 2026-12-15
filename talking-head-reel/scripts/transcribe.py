"""Word-level transcript plus speech runs for a raw talking-head video.

usage: python3 transcribe.py RAW_VIDEO [--model small.en]
writes: audio16k.wav, words.json [[start, end, word], ...], runs.json [[start, end], ...], db.npy
needs: pip install faster-whisper numpy ; ffmpeg on PATH
"""
import sys, json, subprocess, wave, argparse
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument('video'); ap.add_argument('--model', default='small.en')
ap.add_argument('--thr', type=float, default=-31, help='speech level in dBFS (10 ms windows)')
a = ap.parse_args()

subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a.video, '-ac', '1', '-ar', '16000', 'audio16k.wav'], check=True)

from faster_whisper import WhisperModel
m = WhisperModel(a.model, device='cpu', compute_type='int8')
segs, _ = m.transcribe('audio16k.wav', word_timestamps=True, language='en', condition_on_previous_text=False,
                       initial_prompt='Um, uh, repeated words, false starts.')
W = [[round(w.start, 3), round(w.end, 3), w.word] for s in segs for w in s.words]
json.dump(W, open('words.json', 'w'))

# speech runs from the audio level: 10 ms RMS, merge gaps < 80 ms, drop runs < 40 ms
w = wave.open('audio16k.wav'); x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
n = len(x) // 160; db = 20 * np.log10(np.sqrt((x[:n * 160].reshape(n, 160) ** 2).mean(1)) + 1e-6)
np.save('db.npy', db)
v = db > a.thr; runs = []; i = 0
while i < n:
    if v[i]:
        j = i
        while j < n and v[j]: j += 1
        runs.append([i, j]); i = j
    else: i += 1
merged = []
for r in runs:
    if merged and r[0] - merged[-1][1] < 8: merged[-1][1] = r[1]
    else: merged.append(r)
runs = [[s / 100, e / 100] for s, e in merged if e - s >= 4]
json.dump(runs, open('runs.json', 'w'))

# print runs with their words so you can spot false starts and repeats
for s, e in runs:
    ws = ''.join(x[2] for x in W if x[0] < e + 0.1 and x[1] > s - 0.1)
    print(f'{s:7.2f}-{e:7.2f} {ws}')
print(f'\n{len(W)} words, {len(runs)} speech runs')
