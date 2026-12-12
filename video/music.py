"""Synthesise the 25-second score for the film. Original, generated from scratch with numpy.

D minor at 80 bpm. Beats fall at 0.5 s + 0.75 s * n, the same grid the film's cues use
(web/template.html, record mode):
   0.5  root lights up          low boom
   2.0  growth by year begins   string ostinato and pad build
   8.75 path                    big hit, everything drops to a drone
  10.25 hop 1                   hit + brass swell
  12.5  hop 2                   bigger hit, ostinato returns and builds
  15.5  ten areas, one a beat   drums on every beat, full chords, rising line
  23.0  end card                final hit, chord rings out
Output: out/score.wav (48 kHz stereo, 16 bit).
"""
import numpy as np
from pathlib import Path
import wave

SR = 48000; DUR = 25.0; N = int(SR * DUR); BEAT = 0.75; T0 = 0.5
rng = np.random.default_rng(7)
mix = np.zeros((N, 2))
hz = lambda m: 440 * 2 ** ((m - 69) / 12)

# numpy only (no scipy): Butterworth-shaped filters applied in the frequency domain
def _filt(x, f, order, high):
    X = np.fft.rfft(x); w = np.fft.rfftfreq(len(x), 1 / SR) / f
    with np.errstate(divide='ignore'):
        H = 1 / np.sqrt(1 + (1 / np.maximum(w, 1e-9) if high else w) ** (2 * order))
    return np.fft.irfft(X * H, len(x))
def lp(x, f, order=4): return _filt(x, f, order, False)
def hp(x, f, order=2): return _filt(x, f, order, True)
def fftconvolve(a, b):
    n = len(a) + len(b) - 1; m = 1 << (n - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(a, m) * np.fft.rfft(b, m), m)[:n]
def saw(f, n, det=0.0):
    ph = np.cumsum(np.full(n, f * (1 + det)) / SR) + rng.random()
    return 2 * (ph % 1) - 1
def env(n, a, d, hold=0.0, curve=4.0):
    """attack a s, hold, then exponential decay with time constant d/curve"""
    t = np.arange(n) / SR
    e = np.minimum(1, t / max(a, 1e-4))
    e *= np.where(t > a + hold, np.exp(-(t - a - hold) * curve / d), 1)
    return e
def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); sig = sig[:max(0, N - i)]
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[i:i + len(sig), 0] += sig * gain * l; mix[i:i + len(sig), 1] += sig * gain * r

def strings(notes, dur, a=0.4, d=1.5, cut=2200):
    n = int(dur * SR); x = np.zeros(n)
    for m in notes:
        for det in (-0.004, 0.0, 0.005): x += saw(hz(m), n, det)
    return lp(x / (3 * len(notes)), cut) * env(n, a, d, hold=max(0, dur - a - d))
def stab(m, dur=0.22, cut=3000):
    n = int(dur * SR)
    x = sum(saw(hz(m), n, det) for det in (-0.006, 0.006)) / 2
    return lp(x, cut) * env(n, 0.006, dur)
def taiko(f0=95, dur=0.9, body=1.0):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 42 + (f0 - 42) * np.exp(-t * 18)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5.5) * body
    x += lp(rng.standard_normal(n), 900) * np.exp(-t * 28) * 0.9   # skin slap
    return np.tanh(1.6 * x)
def braam(root, dur=2.6, cut0=250, cut1=1400):
    n = int(dur * SR); x = np.zeros(n)
    for m in (root, root + 7, root + 12, root + 19):
        for det in (-0.007, 0.0, 0.008): x += saw(hz(m), n, det)
    x = np.tanh(x / 4)
    # opening filter: mix a dark and a bright copy
    k = np.minimum(1, np.arange(n) / SR / 0.5)
    x = lp(x, cut0) * (1 - k) + lp(x, cut1) * k
    return x * env(n, 0.08, dur * 0.8, hold=0.25, curve=3)
def riser(dur):
    n = int(dur * SR); t = np.arange(n) / SR; k = t / dur
    nz = hp(lp(rng.standard_normal(n), 6000), 500) * k ** 2.5
    sw = np.sin(2 * np.pi * np.cumsum(200 * 2 ** (k * 2.5)) / SR) * k ** 3 * 0.25
    return nz * 0.5 + sw
def sub(dur, f=36.7):
    n = int(dur * SR); t = np.arange(n) / SR
    return np.sin(2 * np.pi * f * t) * env(n, 0.02, dur, curve=3)

beat = lambda b: T0 + BEAT * b
D2, F2, G2, A2, Bb2, C3, D3, F3, A3, C4, D4, E4, F4, G4, A4, Bb4, C5, D5, E5, F5, A5 = 38, 41, 43, 45, 46, 48, 50, 53, 57, 60, 62, 64, 65, 67, 69, 70, 72, 74, 76, 77, 81

# --- drone under everything
n = N; t = np.arange(n) / SR
drone = lp(saw(hz(26), n) + saw(hz(38), n, 0.003) * 0.6, 220) * (0.25 + 0.75 * np.minimum(1, t / 6))
add(drone, 0, 0.16)

# --- 0.5 s: the root
add(sub(3.0), beat(0), 0.5); add(taiko(70, 1.2, 0.8), beat(0), 0.35)
add(strings([D4, A4], 3.5, a=1.2, d=2.0, cut=1200), beat(0), 0.10)

# --- 2.0 - 8.75 s: growth. Ostinato in eighths, chords every two beats, crescendo
prog = [(D3, [D3, F3, A3]), (Bb2, [Bb2, D3, F3]), (F2, [F3, A3, C4]), (C3, [C3, E4 - 12, G4 - 12]), (D3, [D3, F3, A3])]
b0 = 2  # beat index of 2.0 s
for i in range(9):                       # beats 2..10 (2.0 s .. 8.0 s)
    root, ch = prog[min(i // 2, 4)]
    g = 0.10 + 0.22 * i / 8
    if i % 2 == 0: add(strings(ch + [ch[0] + 12], BEAT * 2 + 0.6, a=0.5, d=1.2, cut=1500 + 220 * i), beat(b0 + i), 0.20 + 0.03 * i)
    for j, m in enumerate((root + 12, root + 19, root + 24, root + 19)):   # sixteenth-note figure
        add(stab(m, cut=1800 + 300 * i), beat(b0 + i) + j * BEAT / 4, g, pan=0.35 * (-1) ** j)
    if i >= 4: add(taiko(80, 0.6, 0.7), beat(b0 + i), 0.16 + 0.03 * (i - 4))
add(riser(3.0), beat(11) - 3.0, 0.32)

# --- 8.75 s: the path. Hit, then space
add(taiko(110, 1.6, 1.2), beat(11), 0.9); add(sub(2.5), beat(11), 0.7); add(braam(26, 2.4), beat(11), 0.30)
# --- 10.25 s: hop 1
add(taiko(100, 1.4, 1.0), beat(13), 0.7); add(braam(26, 2.6), beat(13), 0.42); add(strings([D4, A4, D5], 2.4, a=0.3, d=1.6, cut=2000), beat(13), 0.16)
add(riser(1.4), beat(16) - 1.4, 0.22)
# --- 12.5 s: hop 2. Bigger, and the ostinato comes back
add(taiko(115, 1.6, 1.2), beat(16), 0.95); add(sub(2.5), beat(16), 0.7); add(braam(26, 3.2, cut1=2200), beat(16), 0.5)
add(strings([D3, A3, D4, F4, A4], 3.4, a=0.15, d=2.2, cut=2600), beat(16), 0.30)
for i in range(4):                       # beats 16..19 (12.5 .. 14.75 s)
    for j, m in enumerate((D4, A4, D5, A4)):
        add(stab(m, cut=2400 + 400 * i), beat(16 + i) + j * BEAT / 4, 0.16 + 0.05 * i, pan=0.35 * (-1) ** j)
    if i: add(taiko(85, 0.6, 0.8), beat(16 + i), 0.30 + 0.06 * i)
add(taiko(90, 0.4, 0.8), beat(19) + BEAT / 2, 0.4); add(taiko(95, 0.4, 0.9), beat(19) + BEAT * 0.75, 0.5)
add(riser(2.2), beat(20) - 2.2, 0.36)

# --- 15.5 - 23 s: ten areas, one per beat. Full band
prog2 = [(D3, [D3, F3, A3, D4]), (Bb2, [Bb2, D3, F3, Bb4 - 12]), (F2, [F3, A3, C4, F4]), (C3, [C3, G4 - 12, C4, E4]), (D3, [D3, A3, D4, F4])]
line = [D5, F5, E5, C5, D5, F5, A5, G4 + 12, A5, A5]
for i in range(10):
    root, ch = prog2[i // 2]
    if i % 2 == 0:
        add(strings(ch + [ch[0] - 12], BEAT * 2 + 0.7, a=0.08, d=1.4, cut=3000), beat(20 + i), 0.36)
        add(braam(root - 12, 1.6, cut1=1600), beat(20 + i), 0.22)
    add(taiko(112 if i % 2 == 0 else 92, 1.0, 1.1), beat(20 + i), 0.85 if i % 2 == 0 else 0.6)
    add(taiko(80, 0.35, 0.7), beat(20 + i) + BEAT / 2, 0.30); add(taiko(84, 0.3, 0.7), beat(20 + i) + BEAT * 0.75, 0.24)
    for j, m in enumerate((root + 12, root + 19, root + 24, root + 19)):
        add(stab(m, cut=3600), beat(20 + i) + j * BEAT / 4, 0.24, pan=0.4 * (-1) ** j)
    add(strings([line[i], line[i] - 12], BEAT + 0.35, a=0.05, d=0.7, cut=4200), beat(20 + i), 0.24)   # the tune
add(riser(1.5), beat(30) - 1.5, 0.34)

# --- 23 s: end card
add(taiko(118, 2.0, 1.3), beat(30), 1.0); add(sub(2.0), beat(30), 0.8); add(braam(26, 2.0, cut1=2400), beat(30), 0.5)
add(strings([D3, A3, D4, F4, A4, D5], 2.0, a=0.03, d=1.6, cut=3200), beat(30), 0.42)

# --- hall reverb, soft limiter, fades
def ir(seed, dur=2.6):
    r = np.random.default_rng(seed); n = int(dur * SR); t = np.arange(n) / SR
    return lp(r.standard_normal(n), 5000) * np.exp(-t * 2.6) * np.minimum(1, t / 0.012)
wet = np.stack([fftconvolve(mix[:, c], ir(11 + c))[:N] for c in (0, 1)], axis=1)
out = mix + 0.028 * wet
out[:, 0] = hp(out[:, 0], 24); out[:, 1] = hp(out[:, 1], 24)
out = np.tanh(out * 1.15 / np.percentile(np.abs(out), 99.9))
fade = np.ones(N); k = int(0.35 * SR); fade[-k:] = np.linspace(1, 0, k) ** 2; fade[:int(0.05 * SR)] = np.linspace(0, 1, int(0.05 * SR))
out = out * fade[:, None] * 0.89            # peak about -1 dBFS
dst = Path(__file__).resolve().parent / 'out'; dst.mkdir(exist_ok=True)
with wave.open(str(dst / 'score.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype('<i2').tobytes())

# loudness per second, to check the shape of the build without listening
rms = [np.sqrt(np.mean(out[i * SR:(i + 1) * SR] ** 2)) for i in range(int(DUR))]
print('peak %.3f' % np.abs(out).max())
print('RMS dBFS per second:', ' '.join('%.0f' % (20 * np.log10(max(r, 1e-6))) for r in rms))
