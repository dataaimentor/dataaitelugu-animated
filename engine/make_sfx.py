"""Synthesises every sound effect from scratch (no samples, no licences). usage: make_sfx.py OUTDIR"""
import sys, numpy as np, soundfile as sf
from scipy.signal import butter, sosfilt
R = 48000; g = np.random.default_rng(7); out = sys.argv[1]
def t(s): return np.arange(int(s * R)) / R
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, hi], "band", fs=R, output="sos"), x)
def lp(x, f, o=2): return sosfilt(butter(o, f, "low", fs=R, output="sos"), x)
def noise(s): return g.standard_normal(int(s * R))
def ph(f): return 2 * np.pi * np.cumsum(f) / R
def env(x, a=.005, r=.05): n = len(x); e = np.minimum(1, np.arange(n) / max(1, a * R)) * np.minimum(1, (n - np.arange(n)) / max(1, r * R)); return x * e
def save(n, x, pk=.8): x = x / (np.abs(x).max() + 1e-9) * pk; sf.write(f"{out}/{n}.wav", x.astype(np.float32), R)
def svf(x, fc, q=.25):       # swept band-pass
    y = np.empty_like(x); lo = ba = 0.; f = 2 * np.sin(np.pi * np.minimum(fc, 9000) / R)
    for i in range(len(x)): lo += f[i] * ba; hi = x[i] - lo - q * ba; ba += f[i] * hi; y[i] = ba
    return y
s = 12; T = t(s); w = 1 + .02 * np.sin(2 * np.pi * .23 * T); fr = 31 * w          # diesel engine + rattling body
eng = sum(np.sin(k * ph(fr) + k) / k ** .8 for k in (1, 2, 3, 4, 6)) * (1 + .3 * np.sin(ph(fr / 2))); rat = bp(noise(s), 1500, 4200) * (np.sin(ph(fr / 2)) > .93) * .5
x = lp(eng, 260) + .5 * lp(noise(s), 180) * 4 + rat * .25; f = R; m = np.linspace(0, 1, f); x[:f] = x[:f] * m + x[-f:] * (1 - m); save("engine", x[:-f], .6)
T = t(20); c = np.zeros_like(T)
for f0, rate, p in ((4300, 2.1, 0), (3900, 1.7, .4), (4700, 2.6, .8)): c += np.sin(2 * np.pi * f0 * T) * (np.sin(2 * np.pi * 28 * T) > 0) * (((T * rate + p) % 1) < .38) * .3
save("crickets", lp(c, 7000), .35)
def horn(d): q = t(d); f = 233 + 14 * np.exp(-q * 18); return env(np.tanh(2.2 * sum(np.sin(k * ph(f * m)) / k for k in (1, 2, 3, 4, 5, 7) for m in (1, 1.26))), .012, .05)
save("horn", np.concatenate([horn(.2), np.zeros(int(.07 * R)), horn(.55)]), .7)
q = t(1.5); f = 2500 - 900 * (q / 1.5) ** 2 + 40 * np.sin(2 * np.pi * 37 * q); save("brake", env((np.sin(ph(f)) + .6 * np.sin(1.503 * ph(f)) + 1.0 * bp(noise(1.5), 1800, 6000)) * (1 - q / 1.7), .03, .2) + .8 * env(bp(noise(1.5), 200, 900), .05, .5), .7)
for n, d, a, b in (("whoosh", .42, 350, 3800), ("whoosh_soft", .6, 250, 1500)): q = t(d); fc = a + (b - a) * np.sin(np.pi * q / d) ** 2; save(n, svf(noise(d), fc, .5) * np.sin(np.pi * q / d) ** 1.5, .6)
q = t(.75); f = 150 + 130 * np.abs(np.sin(2 * np.pi * 9 * q)) * np.exp(-q * 3) + 140 * q; save("boing", env((np.sin(ph(f)) + .5 * np.sin(2 * ph(f)) + .3 * np.sin(3 * ph(f))) * np.exp(-q * 3.6)), .75)
q = t(.09); save("pop", env(np.sin(ph(380 + 900 * q / .09)) * np.exp(-q * 30), .002, .02), .7)
def bell(d, f0, pr, dec): q = t(d); return sum(a * np.sin(2 * np.pi * f0 * r * q) * np.exp(-q * dec * (1 + .6 * i)) for i, (r, a) in enumerate(pr))
b = bell(.8, 2350, ((1, 1), (2.76, .6), (5.4, .3)), 7); x = np.zeros(int(1.0 * R)); x[:len(b)] += b; x[int(.16 * R):int(.16 * R) + len(b)] += b; save("ding", x, .55)
save("temple", env(bell(3.2, 520, ((1, 1), (2.0, .6), (2.4, .5), (3.0, .35), (4.2, .3), (5.4, .2)), 1.3), .002, .4), .65)
q = t(.5); save("thud", env(np.sin(ph(48 + 90 * np.exp(-q * 28))) * np.exp(-q * 9) + .5 * lp(noise(.5), 700) * np.exp(-q * 28) + .25 * bell(.5, 410, ((1, 1), (2.3, .7), (3.9, .5)), 14), .001, .1), .9)
q = t(1.3); save("scrape", env(bp(noise(1.3), 500, 2600) * (.6 + .4 * np.sign(np.sin(ph(34 - 14 * q)))) + .3 * np.sin(ph(640 + 60 * np.sin(2 * np.pi * 13 * q))), .05, .15), .55)
def crunch(): 
    x = np.zeros(int(.2 * R))
    for _ in range(26): i = int(g.random() ** 1.5 * .15 * R); L = int(.012 * R); x[i:i + L] += g.standard_normal(L) * np.exp(-np.arange(L) / 120) * g.random()
    return bp(x, 900, 7000)
save("crunch", np.concatenate([crunch(), np.zeros(int(.12 * R)), crunch(), np.zeros(int(.12 * R)), crunch()]), .6)
q = t(.9); save("creak", env(np.sign(np.sin(ph(38 + 50 * q))) * 1. , .02, .1) * 0 + env(bp(np.sign(np.sin(ph(42 + 46 * np.sin(np.pi * q / .9)))), 500, 1900), .05, .15), .5)
q = t(.35); save("scratch", env(svf(noise(.35), 700 + 2600 * np.abs(np.sin(2 * np.pi * 4.3 * q)), .3), .004, .04), .65)
save("beep", np.concatenate([env(np.sin(2 * np.pi * f * t(.09)), .004, .02) for f in (1320, 1760)]), .45)
q = t(1.6); st = np.zeros_like(q)
for i, f in enumerate((294, 277, 262, 247)): k = int(i * .22 * R); n = t(.9 if i == 3 else .24); v = 1 + .012 * np.sin(2 * np.pi * 6 * n); st[k:k + len(n)] += env(np.tanh(2 * sum(np.sin(h * ph(f * v)) / h for h in (1, 2, 3, 4))), .02, .06)[:len(st) - k]
save("wahwah", lp(st, 1500), .5)
q = t(1.4); save("sting", env(sum(np.sin(2 * np.pi * f * q + 3 * np.sin(2 * np.pi * 11 * q) * .1) * (.6 + .4 * np.sin(2 * np.pi * 13 * q)) for f in (73.4, 77.8, 146.8, 220, 311)) * np.exp(-q * 1.4) + 1.6 * np.sin(ph(55 + 60 * np.exp(-q * 20))) * np.exp(-q * 4), .01, .4), .75)
q = t(1.7); x = np.zeros(int(2.4 * R))
for i, n in enumerate((0, 4, 7, 9, 12, 16, 19, 24)): b = bell(1.4, 587 * 2 ** (n / 12), ((1, 1), (2, .3), (3, .15)), 4); k = int(i * .07 * R); x[k:k + len(b)] += b
save("shimmer", x, .5)
q = t(1.2); save("sun", env(sum(np.sin(2 * np.pi * f * q) for f in (147, 220, 294, 370, 440)) * np.minimum(1, q * 2), .2, .5), .4)
