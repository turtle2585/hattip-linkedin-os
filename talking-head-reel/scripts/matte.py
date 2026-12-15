"""Remove the background with Robust Video Matting and composite the presenter onto white.
Works on the RAW video, sped up to the edit speed, so the recut can be taken from it frame-exactly.

usage: python3 matte.py RAW_VIDEO --speed 1.07 --chunk K [--n 1400]
       (run K = 0, 1, 2 ... until it prints 'done'; each chunk writes seg_KK.mp4)
       then: python3 matte.py --join   -> presenter_white.mp4
model: curl -L -o rvm.onnx https://github.com/PeterL1n/RobustVideoMatting/releases/download/v1.0.0/rvm_mobilenetv3_fp32.onnx
needs: pip install onnxruntime numpy ; ffmpeg
"""
import sys, os, subprocess, argparse, glob
ap = argparse.ArgumentParser()
ap.add_argument('video', nargs='?'); ap.add_argument('--speed', type=float, default=1.0)
ap.add_argument('--chunk', type=int); ap.add_argument('--n', type=int, default=1400)
ap.add_argument('--fps', type=int, default=60); ap.add_argument('--join', action='store_true')
a = ap.parse_args()
if a.join:
    fs = sorted(glob.glob('seg_*.mp4')); open('segs.txt', 'w').write(''.join(f"file '{f}'\n" for f in fs))
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', 'segs.txt', '-c', 'copy', 'presenter_white.mp4'], check=True)
    print('joined', len(fs)); sys.exit()
import numpy as np, onnxruntime as ort
so = ort.SessionOptions(); so.intra_op_num_threads = os.cpu_count()
s = ort.InferenceSession('rvm.onnx', so)
W, H = 1080, 1920; WARM = 30
dur = float(subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', a.video], capture_output=True, text=True).stdout)
total = int(dur / a.speed * a.fps)
f0 = a.chunk * a.n; n_out = min(a.n, total - f0)
if n_out <= 0: print('done'); sys.exit()
w = min(WARM, f0); start = (f0 - w) / a.fps * a.speed
dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{start:.6f}', '-i', a.video, '-vf',
    f'scale={W}:{H},setpts=PTS/{a.speed},fps={a.fps}', '-frames:v', str(n_out + w), '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
enc = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(a.fps), '-i', '-',
    '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '12', '-pix_fmt', 'yuv420p', f'seg_{a.chunk:02d}.mp4'], stdin=subprocess.PIPE)
rec = [np.zeros([1, 1, 1, 1], np.float32)] * 4; dr = np.array([0.25], np.float32); i = 0
while True:
    b = dec.stdout.read(W * H * 3)
    if len(b) < W * H * 3: break
    x = np.frombuffer(b, np.uint8).reshape(H, W, 3).transpose(2, 0, 1)[None].astype(np.float32) / 255
    fgr, pha, *rec = s.run(None, {'src': x, 'r1i': rec[0], 'r2i': rec[1], 'r3i': rec[2], 'r4i': rec[3], 'downsample_ratio': dr})
    if i >= w:
        out = fgr[0] * pha[0] + (1 - pha[0])
        enc.stdin.write((np.clip(out, 0, 1) * 255 + .5).astype(np.uint8).transpose(1, 2, 0).tobytes())
    i += 1
enc.stdin.close(); enc.wait()
print(f'chunk {a.chunk}: {i - w} frames' + (' (last)' if f0 + n_out >= total else ''))
