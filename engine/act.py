"""Voice direction: reshapes the tune of a spoken line phrase by phrase, keeping the speaker's own voice colour.
A direction is one [shift, swing, end, speed, gain] per phrase:  shift = semitones up/down, swing = how much bigger the melody gets,
end = semitones the last syllables rise or fall, speed = 1.2 is faster, gain = dB."""
import re, numpy as np, pyworld as pw
def split(text): return [p for p in re.split(r"(?<=[,!?.])\s+", text) if p]
def weight(p): return len(re.findall(r"[అ-ఔ]|[క-హ](?!్)", p)) + .3
def cuts(x, sr, parts):
    n = int(sr * .01); e = np.array([np.sqrt((x[i:i + n] ** 2).mean()) for i in range(0, len(x) - n, n)]); e = np.convolve(e, np.ones(5) / 5, "same"); on = np.where(e > .06 * e.max())[0]; a, b = on[0], on[-1]; w = np.cumsum([weight(p) for p in parts]); out = []
    for q in w[:-1] / w[-1]:                              # quietest moment near where the phrase should end
        c = a + (b - a) * q; r = np.arange(max(a + 3, int(c - 28)), min(b - 3, int(c + 28))); out.append(int(r[np.argmin(e[r] / e.max() + .0045 * np.abs(r - c))]))
    return np.array([0] + out + [len(e)]) * .01
def act(x, sr, text, D, ceiling=620):
    x = np.ascontiguousarray(x, dtype=np.float64); parts = split(text); assert len(parts) == len(D), (len(parts), len(D), text); C = cuts(x, sr, parts); f, t = pw.harvest(x, sr, f0_floor=65, f0_ceil=520, frame_period=5); f = pw.stonemask(x, f, t, sr); sp = pw.cheaptrick(x, f, t, sr); ap = pw.d4c(x, f, t, sr)
    lg = np.where(f > 0, 12 * np.log2(np.maximum(f, 1) / 100), np.nan); med = np.nanmedian(lg); F, SP, AP, G = [], [], [], []
    for (sh, sw, end, spd, g), a, b in zip(D, C[:-1], C[1:]):
        i, j = int(a / .005), min(len(f), int(b / .005)); q = lg[i:j]; v = ~np.isnan(q)
        if v.sum() < 4: F.append(f[i:j]); SP.append(sp[i:j]); AP.append(ap[i:j]); G.append(np.zeros(j - i)); continue
        k = np.where(v)[0]; m = np.nanmedian(q); y = np.interp(np.arange(j - i), k, q[v]); s = np.convolve(np.pad(y, 9, mode="edge"), np.hanning(19) / np.hanning(19).sum(), "valid"); u = np.clip((np.arange(j - i) - k[0]) / max(1, k[-1] - k[0]), 0, 1)
        y = med + (m - med) * 1.0 + sh + (s - m) * sw + (y - s) * 1.1 + end * np.clip((u - .55) / .45, 0, 1) ** 1.6 + .8 * np.sin(np.pi * np.clip(u / .5, 0, 1)) * (sw > 1.3)
        n = int((j - i) / (spd * (1 - .16 * 0))); p = np.linspace(0, j - i - 1, n); p = p + 0 * p; w = np.interp(np.linspace(0, 1, n), [0, .75, 1], [0, .78, 1]) * (j - i - 1); ii = np.clip(np.round(w).astype(int), 0, j - i - 1)     # last syllables linger a little
        F.append(np.where(v[ii], np.minimum(100 * 2 ** (np.interp(w, np.arange(j - i), y) / 12), ceiling), 0)); SP.append(sp[i:j][ii]); AP.append(ap[i:j][ii]); G.append(np.full(n, float(g)))
    g = np.concatenate(G); g = np.convolve(np.pad(g, 8, mode="edge"), np.ones(17) / 17, "valid"); F = np.ascontiguousarray(np.concatenate(F)); o = pw.synthesize(F, np.ascontiguousarray(np.concatenate(SP)), np.ascontiguousarray(np.concatenate(AP)), sr, 5)
    return (o * 10 ** (np.interp(np.arange(len(o)) / sr, np.arange(len(g)) * .005, g) / 20)).astype(np.float32)
