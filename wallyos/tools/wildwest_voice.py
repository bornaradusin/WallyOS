#!/usr/bin/env python3
"""Owner's Wild West whistle -> Wally's voice: the melody (pitch + loudness) is tracked from the recording and
sung again by Wally's own synth (same oscillator as his hums in wally_sounds.py: bright harmonics, a little breath,
sample-and-hold grit); the low accents (knocks) become his own synthesised kick/clop.
Usage: wildwest_voice.py <source wav, mono 48 kHz> <out wav>"""
import sys, wave, math, numpy as np
SR = 48000
w = wave.open(sys.argv[1]); x = np.frombuffer(w.readframes(w.getnframes()), np.int16) / 32768.0; w.close()
N, HOP = 1024, 120
win = np.hanning(N); f = np.fft.rfftfreq(N, 1 / SR)
band = (f > 700) & (f < 2600); lowb = (f > 40) & (f < 320)
pit, lev, low = [], [], []
for i in range(0, len(x) - N, HOP):
    s = np.abs(np.fft.rfft(x[i:i + N] * win))
    sb = s * band; k = int(np.argmax(sb))
    if 0 < k < len(s) - 1:      # parabolic peak
        a, b, c = np.log(s[k - 1] + 1e-12), np.log(s[k] + 1e-12), np.log(s[k + 1] + 1e-12)
        d = 0.5 * (a - c) / (a - 2 * b + c + 1e-12)
    else: d = 0
    pit.append((k + d) * SR / N)
    lev.append(math.sqrt((sb ** 2).sum()) / N)
    low.append(math.sqrt(((s * lowb) ** 2).sum()) / N)
pit, lev, low = np.array(pit), np.array(lev), np.array(low)
# voicing: whistle band clearly present
ldb = 20 * np.log10(lev + 1e-12); on = ldb > ldb.max() - 30
# median-filter pitch (removes single-frame jumps), hold through unvoiced frames
from statistics import median
p2 = pit.copy()
for i in range(len(pit)):
    p2[i] = median(pit[max(0, i - 4):i + 5])
last = p2[np.argmax(on)]
for i in range(len(p2)):
    if on[i]: last = p2[i]
    else: p2[i] = last
amp = np.where(on, lev, 0.0)
# per-sample curves
t = np.arange(len(x)); ft = np.arange(len(p2)) * HOP + N // 2
fs = np.interp(t, ft, p2); am = np.interp(t, ft, amp)
def smooth(v, ms):           # one-pole, for glides without clicks
    a = 1 - math.exp(-1 / (SR * ms / 1000)); out = np.empty_like(v); y = v[0]
    for i in range(len(v)): y += a * (v[i] - y); out[i] = y
    return out
fs = smooth(fs, 6.0); am = smooth(smooth(am, 4.0), 4.0)
am /= am.max()
# Wally's oscillator (wally_sounds.voice / hum): harmonics 1, .32, .1, .04, light breath, crush 2
ph = np.cumsum(2 * np.pi * fs / SR)
tone = sum(h * np.sin(ph * (k + 1)) for k, h in enumerate((1, .32, .1, .04)))
rnd = np.random.default_rng(1); nz = rnd.uniform(-1, 1, len(x)); lp = np.empty_like(nz); y = 0.0
for i in range(len(nz)): y += 0.15 * (nz[i] - y); lp[i] = y
voice = am * (tone + 0.025 * 3 * lp)
voice = voice[np.arange(len(voice)) // 2 * 2]                 # sample-and-hold grit, like his voice
# low accents (the tune's steady knock, ~110 bpm) -> his kick (wally_sounds.kick), sized by the knock's loudness
X = np.fft.rfft(x); fq = np.fft.rfftfreq(len(x), 1 / SR); X[(fq > 320) | (fq < 40)] = 0; lo = np.fft.irfft(X, len(x))
env = np.sqrt(np.convolve(lo ** 2, np.ones(480) / 480, "same")); edb = 20 * np.log10(env + 1e-9); top = edb.max()
def kick():
    n = int(.13 * SR); u = np.arange(n) / n; fr = 230 * (1 - u) + 85 * u; p = np.cumsum(2 * np.pi * fr / SR)
    return (1 - u) ** 2 * (np.sin(p) + .3 * np.sin(2 * p))
K = kick(); out = voice.copy(); knocks = []
co = edb[::240]
for j in range(2, len(co) - 2):
    o = j * 240
    if co[j] > top - 13 and co[j] >= co[j - 2:j + 3].max() and (not knocks or o - knocks[-1] > 0.25 * SR):
        g = 0.3 * 10 ** ((co[j] - top) / 20); seg = out[o:o + len(K)]; seg += g * K[:len(seg)]; knocks.append(o)
nk = len(knocks)
# knock times (the beat the dance is timed to): " ".join("%.3f" % (k / SR) for k in knocks)
e = int(0.01 * SR); out[:e] *= np.linspace(0, 1, e); out[-e:] *= np.linspace(1, 0, e)
out = out / np.abs(out).max() * 0.7
ww = wave.open(sys.argv[2], "wb"); ww.setnchannels(1); ww.setsampwidth(2); ww.setframerate(SR)
ww.writeframes((out * 32767).astype("<i2").tobytes()); ww.close()
print("voiced %.0f%%, pitch %.0f-%.0f Hz, knocks %d, %.2f s" % (100 * on.mean(), p2[on].min(), p2[on].max(), nk, len(out) / SR))
