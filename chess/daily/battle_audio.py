"""Sound for a battle reel: synthesised effects, optionally with a music track.
usage: battle_audio.py <spec.json> <out.wav> [music file] [drop second]
The music's drop (loudest part) is lined up with spec['drop_t'] (when the fighting gets going)."""
import json, sys, subprocess, numpy as np
from scipy.signal import butter, sosfilt
import scipy.io.wavfile as wf
S = json.load(open(sys.argv[1])); OUT = sys.argv[2]
music = sys.argv[3] if len(sys.argv) > 3 else None; drop = float(sys.argv[4]) if len(sys.argv) > 4 else 0.0
SR = 44100; L = S['log']; T = S['times']; TEND = S['T_END']; TOT = S['TOTAL']
out = np.zeros(int(SR * TOT) + SR); rng = np.random.default_rng(5)
def add(sig, t, g=1.0):
    i = int(t * SR); j = min(len(out), i + len(sig))
    if i < len(out): out[i:j] += sig[:j - i] * g
def env(n, a, d): t = np.arange(n) / SR; return np.minimum(1, t / a) * np.exp(-t / d)
def tick(p):
    n = int(0.08 * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * p * t) * env(n, 0.001, 0.018) + rng.normal(0, 1, n) * env(n, 0.0005, 0.004) * 0.3
def pop(p):
    n = int(0.35 * SR); t = np.arange(n) / SR
    s = (np.sin(2 * np.pi * p * t) + 0.5 * np.sin(2 * np.pi * p * 2.76 * t) + 0.3 * np.sin(2 * np.pi * p * 5.4 * t)) * env(n, 0.001, 0.07)
    nz = np.convolve(rng.normal(0, 1, n), [1, -1], 'same') * env(n, 0.0005, 0.02) * 0.5
    return s + nz
def whoosh(dur):
    n = int(dur * SR); nz = rng.normal(0, 1, n); x = np.linspace(0, 1, n); sig = np.zeros(n)
    for i in range(0, n, 2048):
        f = 300 + 2500 * x[i]; sos = butter(2, [f * 0.7, f * 1.3], 'band', fs=SR, output='sos'); sig[i:i + 2048] = sosfilt(sos, nz[i:i + 2048])
    return sig * np.sin(np.pi * x) ** 2
def boom(dur=2.5, f0=55):
    n = int(dur * SR); t = np.arange(n) / SR; f = f0 * (1 + 1.5 * np.exp(-t * 12))
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env(n, 0.002, 0.6) + rng.normal(0, 1, n) * env(n, 0.001, 0.05) * 0.4
def shimmer(dur=4):
    n = int(dur * SR); t = np.arange(n) / SR; s = np.zeros(n)
    for f in [1318, 1568, 1976, 2637, 3136]: s += np.sin(2 * np.pi * f * t + rng.random() * 6) * (0.5 + 0.5 * np.sin(2 * np.pi * (3 + rng.random() * 3) * t))
    return s * env(n, 0.4, 1.6) * 0.15
MD = [0.3] * len(L); hist = {}
for k, e in enumerate(L): hist.setdefault(e['id'], []).append(k)
for h in hist.values():
    for i, k in enumerate(h):
        st = T[k][0]; nx = T[h[i + 1]][0] - st if i + 1 < len(h) else 0.7
        MD[k] = max(min(T[k][1], nx), min(nx * 0.85, 0.6))
last = -1
for k, e in enumerate(L):
    t = T[k][0]; dense = t - last < 0.08
    if 'cap' in e:
        ta = t + MD[k] * 0.85
        if e['s'] == 'A': add(pop(800 + rng.random() * 500), ta, 0.35 if dense else 0.5)
        else: add(pop(380 + rng.random() * 200), ta, 0.4 if dense else 0.55); add(boom(0.5, 90), ta, 0.2)
    elif not dense: add(tick(1500 if e['s'] == 'A' else 600), t, 0.22)
    last = t
add(whoosh(1.2), 0.0, 0.25); add(boom(2.0, 60), 0.35, 0.6)
add(whoosh(1.6), TEND - 1.2, 0.3); add(boom(3.0, 45), TEND + 0.6, 0.9); add(shimmer(5), TEND + 0.7, 1.0)
for a, b, _ in S.get('close', []): add(whoosh(0.9), a - 0.9, 0.18)
n = int(SR * TOT); sfx = out[:n]; sfx = sfx / max(1e-6, np.abs(sfx).max())
mix = np.stack([sfx, sfx], 1) * 0.5
if music:
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', music, '-ac', '2', '-ar', str(SR), '-f', 'f32le', '-'], capture_output=True, check=True).stdout
    m = np.frombuffer(raw, np.float32).reshape(-1, 2)
    off = int((drop - S['drop_t']) * SR)          # music sample that plays at t=0
    if off < 0: m = np.concatenate([np.zeros((-off, 2), np.float32), m]); off = 0
    m = m[off:]
    if len(m) < n:                                  # loop short tracks with a short crossfade
        xf = int(0.5 * SR); parts = [m]
        while sum(len(p) for p in parts) < n + xf: parts.append(m)
        y = parts[0]
        for p in parts[1:]:
            r = np.linspace(0, 1, xf)[:, None]; y = np.concatenate([y[:-xf], y[-xf:] * (1 - r) + p[:xf] * r, p[xf:]])
        m = y
    m = m[:n]; t = np.arange(n) / SR; D_ = S['drop_t']
    g = np.interp(t, [0, 0.3, D_ - 0.4, D_ + 0.2, TEND + 0.4, TEND + 1.2, TOT], [0, 0.6, 0.6, 1.0, 1.0, 0.8, 0.8]) * np.clip((TOT - t) / 2.0, 0, 1)
    mix = mix + m * g[:, None] * 0.55 / max(1e-6, np.abs(m).max())
mix = mix / max(1e-6, np.abs(mix).max()) * 0.95
wf.write(OUT, SR, (mix * 32767).astype(np.int16)); print('ok', OUT)
