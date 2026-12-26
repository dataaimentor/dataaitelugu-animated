"""Measures how alive a voice sounds: usage tune.py file.wav ...   (pitch swing, melody jumps, loud/soft, uneven pace)"""
import sys, numpy as np, parselmouth
def f0(path_or_snd):
    s = parselmouth.Sound(path_or_snd) if isinstance(path_or_snd, str) else path_or_snd
    p = s.to_pitch_ac(time_step=.01, pitch_floor=75, pitch_ceiling=600, voicing_threshold=.6, octave_jump_cost=.9, octave_cost=.03, very_accurate=True); return s, p.selected_array["frequency"]
def stats(s, f):
    v = f > 0; st = np.full(len(f), np.nan); st[v] = 12 * np.log2(f[v] / 100); phr = []; i = 0; x = s.values[0]; h = int(s.sampling_frequency * .01)
    e = np.array([20 * np.log10(np.sqrt((x[k * h:(k + 1) * h] ** 2).mean()) + 1e-6) if (k + 1) * h <= len(x) else -99 for k in range(len(f))])
    while i < len(f):                                                   # phrase = speech with gaps under 0.25 s
        if not v[i]: i += 1; continue
        j = last = i
        while j < len(f) and j - last < 25: last = j if v[j] else last; j += 1
        if last - i > 50 and v[i:last].mean() > .45: phr.append((i, last))
        i = last + 26
    R = []
    for a, b in phr:
        q = st[a:b]; q = q[~np.isnan(q)]; d = np.abs(np.diff(np.convolve(q, np.ones(5) / 5, "valid"))); lo, hi = np.percentile(q, [5, 95]); R.append((hi - lo, q.std(), np.median(q), d.mean() * 100, np.ptp(np.percentile(e[a:b][v[a:b]], [10, 90]))))
    R = np.array(R).reshape(-1, 5); return dict(phrases=len(R), swing=np.median(R[:, 0]), sd=np.median(R[:, 1]), jump_between=R[:, 2].std(), move_per_s=np.median(R[:, 3]), loud_soft=np.median(R[:, 4]), widest=np.percentile(R[:, 0], 90))
if __name__ == "__main__":
    for p in sys.argv[1:]: s, f = f0(p); print(p[-22:].rjust(22), {k: round(float(v), 1) for k, v in stats(s, f).items()}, flush=True)
