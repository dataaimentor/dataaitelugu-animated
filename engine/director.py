"""Directs, animates, mixes and encodes one reel.
usage: director.py stories/<story> <part> [--frames 0.5,3,7 --out DIR]   (--frames = still previews only)
Reads story.json (cast, lines), direction.json (shots), characters/, backgrounds/, voices/, music/."""
import sys, os, json, subprocess, re, tempfile, cv2, numpy as np, soundfile as sf
from multiprocessing import Pool
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from puppet import Puppet, expr, over, smooth
cv2.setNumThreads(1)
W, H, FPS, SR = 1080, 1920, 24, 48000
ENG = os.path.dirname(os.path.abspath(__file__))

# ---------- sound ----------
def load(path):
    x, r = sf.read(path, dtype="float32", always_2d=True); x = x.mean(1)
    if r != SR: from scipy.signal import resample_poly; x = resample_poly(x, SR // 1000, r // 1000)
    return x.astype(np.float32)
def voice(path, semis, speed=1.):
    f = 2 ** (semis / 12); o = tempfile.mktemp(suffix=".wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", path, "-af", f"aresample=48000,asetrate={int(48000 * f)},aresample=48000,atempo={speed / f:.5f},highpass=f=75,equalizer=f=3000:t=q:w=1:g=2.5,acompressor=threshold=-20dB:ratio=3:attack=6:release=90", o], check=True)
    x = load(o); os.remove(o); e = envelope(x, 100); k = np.where(e > .04 * e.max())[0]; a, b = max(0, k[0] - 4) * SR // 100, (k[-1] + 9) * SR // 100; x = x[a:b]
    act = np.abs(x) > .02 * np.abs(x).max(); return np.tanh(x / (np.sqrt((x[act] ** 2).mean()) + 1e-6) * .17 * 1.15) / 1.15
def envelope(x, fps):
    n = SR // fps; k = len(x) // n + 1; p = np.pad(x, (0, k * n - len(x))).reshape(k, n); return np.sqrt((p ** 2).mean(1))
def roundness(x):      # dull (o/u) vs bright (a/e) vowels, per video frame
    n = SR // FPS; k = len(x) // n + 1; p = np.pad(x, (0, k * n - len(x))).reshape(k, n) * np.hanning(n); m = np.abs(np.fft.rfft(p)); f = np.fft.rfftfreq(n, 1 / SR)
    r = m[:, (f > 900) & (f < 2600)].sum(1) / (m[:, (f > 200) & (f < 900)].sum(1) + 1e-6); return np.clip(1.2 - 1.6 * r, 0, 1)

# ---------- plan: turn direction.json into a timeline ----------
def plan(story, part):
    st = json.load(open(f"{story}/story.json")); D = json.load(open(f"{story}/direction.json")); beats, t = [], 0.
    for i, b in enumerate(D["parts"][part]):
        b = dict(b); b["t0"] = t; d = b.get("pre", .12)
        if "l" in b:
            who, txt = st["lines"][part][b["l"] - 1]; take = D.get("takes", {}).get(f"{part}_{b['l']}", 1); x = voice(f"{story}/voices/{part}_{b['l']}_t{take}.wav", st["cast"][who]["pitch"], st["cast"][who].get("speed", 1.) * b.get("speedup", 1.))
            b.update(who=who, text=txt, wav=x, v0=t + d); d += len(x) / SR + b.get("post", .22)
        b["dur"] = b.get("dur", d); t += b["dur"]; beats.append(b)
    return st, D, beats, t

def when(b, s): return b["t0"] + (s if s >= 0 else b["dur"] + s)
def mix(story, part, D, beats, total):
    n = int((total + .05) * SR); L = np.zeros((n, 2), np.float32); vo = np.zeros(n, np.float32)
    def add(buf, x, t, g=1., pan=0.):
        i = int(t * SR); x = x[:max(0, n - i)]; buf[i:i + len(x)] += np.outer(x, [g * min(1, 1 - pan), g * min(1, 1 + pan)]) if buf.ndim == 2 else x * g
    V = np.zeros_like(L)
    for b in beats:
        if "l" in b: pan = -.12 if b["who"] != "appalanna" else .12; add(V, b["wav"], b["v0"], b.get("vol", 1.), pan); add(vo, b["wav"], b["v0"])
    e = np.convolve(vo, np.ones(2) / 2, "same"); talk = (envelope(vo, 100) > .012).astype(float); talk = np.convolve(np.pad(talk, 60, mode="edge"), np.hanning(61) / np.hanning(61).sum(), "same")[60:-60]
    talk = np.interp(np.arange(n), np.arange(len(talk)) * SR / 100, np.clip(talk * 1.6, 0, 1))
    room = np.zeros_like(V)                                                    # small tin-bus room tone on voices
    for dl, g in ((.011, .16), (.019, .13), (.031, .10), (.047, .06)): k = int(dl * SR); room[k:] += V[:-k, ::-1] * g
    L += V + room
    gate = np.ones(n)                                                          # beats can silence the music for comic timing
    for b in beats:
        if b.get("music") == "off": a, z = int(b["t0"] * SR), int((b["t0"] + b["dur"]) * SR); gate[a:z] = 0
    r = int(.09 * SR); gate = np.convolve(np.pad(gate, r, mode="edge"), np.ones(2 * r + 1) / (2 * r + 1), "valid") if n > 2 * r else gate
    bed, lead = load(f"{story}/music/{part}_bed.wav"), load(f"{story}/music/{part}_lead.wav"); m = lambda x: np.pad(x, (0, max(0, n - len(x))))[:n]
    fade = np.clip((n - np.arange(n)) / (1.2 * SR), 0, 1); rm = lambda x: x / (np.sqrt((x[:20 * SR] ** 2).mean()) + 1e-6) * .1
    mu = (m(rm(bed)) * (.62 - .34 * talk) + m(rm(lead)) * (.95 - .86 * talk)) * gate * fade; w = int(.012 * SR); L += np.stack([mu, np.roll(mu, w) * .6 + mu * .4], 1)
    for b in beats:
        amb = b.get("amb", "engine")
        if amb: x = load(f"{ENG}/sfx/{amb}.wav"); k = int(b["dur"] * SR); o = int(b["t0"] * SR) % len(x); x = np.resize(np.roll(x, -o), k); add(L, x, b["t0"], {"engine": .11, "crickets": .10}.get(amb, .1))
        for s in b.get("sfx", []): add(L, load(f"{ENG}/sfx/{s[0]}.wav"), when(b, s[1]), .42 * (s[2] if len(s) > 2 else 1.), 0)
    return np.tanh(L * 1.05)

# ---------- acting: spring-driven tracks for the whole reel ----------
CH = 7 + 2 + 5                       # expression, gaze xy, [x, y, head, nod, lean]
def act(beats, total, names):
    N = int(round(total * FPS)); out = {}
    for ai, nm in enumerate(names):
        rnd = np.random.default_rng(11 + ai * 7); tgt = np.zeros((N, CH), np.float32); talk = np.zeros(N, np.float32); rd = np.zeros(N, np.float32); cur = np.zeros(CH, np.float32); cut = np.zeros(N, bool); seen = None; blinkat = []
        for b in beats:
            a, z = int(round(b["t0"] * FPS)), min(N, int(round((b["t0"] + b["dur"]) * FPS))); k = np.arange(a, z); q = (k - a) / FPS
            if nm not in b.get("who_in", []): seen = None; continue
            sp = b.get("who") == nm; A = b.get("a", {}).get(nm, {}); cur = np.zeros(CH, np.float32); cur[:7] = expr(A.get("e", "neutral")); left = b["who_in"][0] == nm and len(b["who_in"]) > 1
            g = A.get("g"); cur[7:9] = g if g is not None else ((.75, 0) if left else (-.75, 0)) if len(b["who_in"]) > 1 else (0, 0)
            tgt[k] = cur
            if "e2" in A: j = k[q >= (A.get("t2", .5) if A.get("t2", .5) >= 0 else b["dur"] + A["t2"])]; tgt[j, :7] = expr(A["e2"]); 
            if "g2" in A: j = k[q >= (A.get("t2", .5) if A.get("t2", .5) >= 0 else b["dur"] + A["t2"])]; tgt[j, 7:9] = A["g2"]
            if seen != b.get("shot"): cut[a] = True
            seen = b.get("shot"); d = 1 if left else -1; q1 = 1. if len(b["who_in"]) > 1 else .3
            tgt[k, 11] += 1.6 * np.sin(q * 1.9 + ai * 2) + .8 * np.sin(q * 3.1 + ai); tgt[k, 10] += 5 * np.sin(q * 2.1 + ai)             # never perfectly still
            if sp:
                e = envelope(b["wav"], FPS); e = np.clip(e / (np.percentile(e, 92) + 1e-6), 0, 1.15) ** .75; s0 = int(round((b["v0"]) * FPS)); m = min(len(e), N - s0); talk[s0:s0 + m] = np.where(e[:m] < .16, 0, e[:m]); r = roundness(b["wav"]); rd[s0:s0 + m] = r[:m]
                sl = np.convolve(e, np.hanning(9) / np.hanning(9).sum(), "same"); tgt[s0:s0 + m, 12] += 26 * (sl[:m] - .4); tgt[s0:s0 + m, 11] += d * (2.5 + 5 * np.sin(np.arange(m) / FPS * 5.3) * sl[:m]); tgt[k, 13] += d * 16 * (len(b["who_in"]) > 1); tgt[s0:s0 + m, 0:2] -= 5 * sl[:m, None]
            for mv in A.get("m", []):
                w, t = (mv if isinstance(mv, list) else [mv, 0]); t = t if t >= 0 else b["dur"] + t; u = q - t; on = u >= 0
                if w == "hop": tgt[k, 10] += np.where(on & (u < .22), -120, 0)
                elif w == "duck": tgt[k, 10] += np.where(on, 60, 0)
                elif w == "shake": tgt[k, 11] += np.where(on & (u < .9), 11 * np.sin(u * 24), 0)
                elif w == "nod": tgt[k, 12] += np.where(on & (u < 1.), 22 * np.sin(u * 13), 0)
                elif w == "tremble": tgt[k, 9] += np.where(on, 7 * np.sin(u * 61), 0); tgt[k, 11] += np.where(on, 1.6 * np.sin(u * 53), 0)
                elif w == "in": tgt[k, 13] += np.where(on, d * 55 * q1, 0); tgt[k, 9] += np.where(on, d * 45 * q1, 0)
                elif w == "back": tgt[k, 13] -= np.where(on, d * 60 * q1, 0); tgt[k, 9] -= np.where(on, d * 40 * q1, 0)
                elif w == "enter": tgt[k, 9] += np.where(on, 0, -d * 900); tgt[k, 10] += np.where(on & (u < .8), -28 * np.abs(np.sin(u * 13)), 0)
                elif w == "exit": tgt[k, 9] += np.where(on, -d * 1000, 0)
                elif w == "lurch": tgt[k, 13] += np.where(on & (u < .7), 95 * np.exp(-u * 2), 0); tgt[k, 11] += np.where(on & (u < .7), 20 * np.exp(-u * 3), 0)
            blinkat.append(a + 1 if rnd.random() < .4 and a > 0 else a + 999999)
        X = np.zeros((N, CH), np.float32); V = np.zeros(CH, np.float32); x = tgt[0].copy(); wn = np.array([17] * 7 + [30] * 2 + [13, 19, 15, 24, 11], np.float32); zt = np.array([.62] * 7 + [.9] * 2 + [.78, .42, .55, .8, .55], np.float32)
        for i in range(N):
            if cut[i]: x = tgt[i].copy(); V[:] = 0
            for _ in range(6): h = 1 / FPS / 6; V += h * (wn ** 2 * (tgt[i] - x) - 2 * zt * wn * V); x = x + h * V
            X[i] = x
        bl = np.zeros(N, np.float32); i = int(rnd.integers(20, 60))
        while i < N: blinkat.append(i); i += int(rnd.integers(36, 95))
        for i in blinkat:
            for j, v in enumerate((.6, 1., 1., .45)):
                if 0 <= i + j < N: bl[i + j] = max(bl[i + j], v)
        tk = talk.copy(); tk[1:-1] = .2 * talk[:-2] + .65 * talk[1:-1] + .15 * talk[2:]
        out[nm] = dict(x=X, talk=tk, rnd=rd, blink=bl)
    return out

# ---------- pictures ----------
class Stage:
    """background plate with moving scenery behind the windows"""
    def __init__(s, story, D):
        s.D = D; s.pl = {}; 
        for n, f in D["plates"].items():
            p = f"{story}/backgrounds/{f}"
            if os.path.exists(p): im = cv2.imread(p); s.pl[n] = cv2.resize(im, (1296, int(im.shape[0] * 1296 / im.shape[1])), interpolation=cv2.INTER_AREA if im.shape[1] > 1296 else cv2.INTER_CUBIC).astype(np.float32)
        s.win = None
        if "windows" in D and D["windows"]["plate"] in s.pl:
            im = s.pl[D["windows"]["plate"]]; hsv = cv2.cvtColor(im.astype(np.uint8), cv2.COLOR_BGR2HSV); h, w = im.shape[:2]; poly = np.zeros((h, w), np.uint8)
            for q in D["windows"]["polys"]: cv2.fillPoly(poly, [np.int32(np.array(q) * [w, h])], 255)
            m = ((hsv[..., 0] > 95) & (hsv[..., 0] < 135) & (hsv[..., 1] > 90)).astype(np.uint8) * 255; m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)) & poly; s.win = cv2.GaussianBlur(m, (0, 0), 1.1).astype(np.float32)[..., None] / 255
            s.strip = s.scenery(3600, h)
    def scenery(s, w, h):
        r = np.random.default_rng(4); y = np.linspace(0, 1, h)[:, None, None]; im = np.repeat(np.array([96, 38, 14]) * (1 - y) + np.array([150, 82, 30]) * y, w, 1).astype(np.float32)
        for _ in range(260): c = (int(r.integers(0, w)), int(r.integers(0, int(h * .42)))); cv2.circle(im, c, int(r.integers(1, 3)), (225, 215, 200), -1, cv2.LINE_AA)
        hz = int(h * .47)
        for x in range(0, w, 90): cv2.ellipse(im, (x, hz + 30), (110, int(r.integers(30, 75))), 0, 0, 360, (62, 32, 14), -1, cv2.LINE_AA)
        im[hz + 25:] = (44, 24, 12); x = 60
        while x < w - 120:
            top = int(hz - r.integers(60, 230)); c = (30, 16, 8); b = r.integers(-25, 25); pts = np.array([[x + b * (1 - t) ** 2 * 1., top + (hz + 60 - top) * t] for t in np.linspace(0, 1, 12)], np.int32); cv2.polylines(im, [pts], False, c, 9, cv2.LINE_AA); tx, ty = pts[0]
            for a in np.linspace(-200, 20, 9) * np.pi / 180:
                L = r.integers(60, 95); P = [(tx + np.cos(a) * L * t, ty + np.sin(a) * L * t * .8 + 70 * t * t) for t in np.linspace(0, 1, 8)]; cv2.polylines(im, [np.int32(P)], False, c, 4, cv2.LINE_AA)
                for (u, v) in P[2:]: cv2.line(im, (int(u), int(v)), (int(u - 5 * np.sign(np.cos(a)) * -1), int(v + 17)), c, 3, cv2.LINE_AA)
            if r.random() < .3: cv2.circle(im, (int(x + 90), hz + 8), 5, (120, 215, 255), -1, cv2.LINE_AA)
            x += int(r.integers(130, 330))
        g = cv2.GaussianBlur(im, (0, 0), 1.2); g[:, -200:] = g[:, -200:] * np.linspace(1, 0, 200)[None, :, None] + g[:, :200] * np.linspace(0, 1, 200)[None, :, None]; return g
    def draw(s, plate, view, t, speed=1.):
        plate = plate if plate in s.pl else s.D["main"]; im = s.pl[plate]; h, w = im.shape[:2]
        if s.win is not None and plate == s.D["windows"]["plate"]:
            sw = s.strip.shape[1] - 200; o = int(t * 420 * speed) % sw; cols = np.arange(w); lf = np.where(cols < w // 2, (cols + o) % sw, (cols - o) % sw); sc = s.strip[:, lf]; im = im * (1 - s.win) + sc * s.win
        cx, cy, z, fl = view; vw = w / z; vh = vw * H / W
        if vh > h: vh = h; vw = vh * W / H
        cx, cy = np.clip(cx * w, vw / 2, w - vw / 2), np.clip(cy * h, vh / 2, h - vh / 2); k = W / vw
        M = np.float32([[k, 0, W / 2 - cx * k], [0, k, H / 2 - cy * k]]); o = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT); return o[:, ::-1].copy() if fl else o

def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def back(x): x = np.clip(x, 0, 1) - 1; return 1 + 2.7 * x ** 3 + 1.7 * x * x
def sprite(dst, im, cx, cy, sc=1., rot=0., alpha=1.):
    h, w = im.shape[:2]; c, n = np.cos(np.deg2rad(rot)) * sc, np.sin(np.deg2rad(rot)) * sc; r = int(np.hypot(h, w) * sc / 2) + 3; x0, y0, x1, y1 = max(0, int(cx) - r), max(0, int(cy) - r), min(W, int(cx) + r), min(H, int(cy) + r)
    if x1 <= x0 or y1 <= y0 or sc <= .01: return
    M = np.float32([[c, -n, cx - x0 - c * w / 2 + n * h / 2], [n, c, cy - y0 - n * w / 2 - c * h / 2]]); L = cv2.warpAffine(im, M, (x1 - x0, y1 - y0), flags=cv2.INTER_AREA if sc < .6 else cv2.INTER_LINEAR)
    a = L[..., 3:] / 255. * alpha; dst[y0:y1, x0:x1] = dst[y0:y1, x0:x1] * (1 - a) + L[..., :3] * alpha
def rgba(path): im = cv2.imread(path, -1).astype(np.float32); im[..., :3] *= im[..., 3:] / 255.; return im

class Film:
    def __init__(s, story, part):
        s.story, s.part = story, part; s.st, s.D, s.beats, s.total = plan(story, part); D = s.D; s.cast = D["cast"]
        for b in s.beats:
            w = b["shot"].split(":"); b["kind"] = w[0]; b["who_in"] = w[1].split(",") if len(w) > 1 and w[0] in ("two", "cu", "ecu", "mid") else []
        s.names = sorted({n for b in s.beats for n in b["who_in"]}); s.N = int(round(s.total * FPS)); s.tr = act(s.beats, s.total, s.names); s.text()
    def text(s):
        d = s.tx = tempfile.mkdtemp(); jobs = []; no = s.part[1:]
        def j(n, cls, html): jobs.append(dict(out=f"{d}/{n}.png", cls=cls, html=html))
        j("title", "title", f"<b>{s.st['title']}</b><i>భాగం {no}</i>"); j("bug", "bug", f"{s.st['title']} · {no}"); s.words = []
        for i, b in enumerate(s.beats):
            for k in ("stop", "big", "small"):
                if k in b: j(f"{k}{i}", k, b[k])
            if "l" in b:
                ws = b["text"].split(); L = np.array([len(re.findall(r"[అ-హ](?!్)|[ా-ౌ]|ం", w)) + 1.2 + 1.2 * (w[-1] in ",!?.") for w in ws]); e = envelope(b["wav"], 100); c = np.cumsum(np.maximum(e, .1 * e.max()) > .12 * e.max()); c = c / c[-1]; cu = np.concatenate([[0], np.cumsum(L) / L.sum()])
                for q, w in enumerate(ws): s.words.append((b["v0"] + np.searchsorted(c, cu[q]) / 100, b["v0"] + (np.searchsorted(c, cu[q + 1]) / 100 if q < len(ws) - 1 else len(b["wav"]) / SR + .1), f"w{i}_{q}")); j(f"w{i}_{q}", "word", f"<span>{w}</span>")
        json.dump(jobs, open(f"{d}/jobs.json", "w")); subprocess.run(["node", f"{ENG}/text.js", f"{d}/jobs.json"], check=True)
    def open(s):
        s.stage = Stage(s.story, s.D); R = json.load(open(f"{s.story}/characters/rig.json")); s.pp = {n: Puppet(f"{s.story}/characters/{R[n].get('file', n)}.png", R[n]) for n in s.names}; s.im = {f[:-4]: rgba(f"{s.tx}/{f}") for f in os.listdir(s.tx) if f.endswith(".png")}
        for n, f in s.D.get("props", {}).items():
            if os.path.exists(f"{s.story}/characters/{f}"): s.im["prop_" + n] = rgba(f"{s.story}/characters/{f}")
        lg = f"{ENG}/../brand/logo.png"
        if os.path.exists(lg): im = rgba(lg); k = 300 / max(im.shape[:2]); s.im["logo"] = cv2.resize(im, None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
        y, x = np.mgrid[0:H, 0:W].astype(np.float32); s.vig = (1 - .42 * smooth(.62, 1.25, np.hypot((x - W / 2) / W * 1.5, (y - H / 2) / H * 1.35)))[..., None]; g = np.random.default_rng(3); s.grain = [cv2.GaussianBlur(g.standard_normal((H, W)).astype(np.float32), (0, 0), .8)[..., None] * 5 for _ in range(4)]; s.xx = x
    def frame(s, i):
        t = i / FPS; b = next((b for b in reversed(s.beats) if b["t0"] <= t + 1e-4)); bi = s.beats.index(b); u = t - b["t0"]; p = u / b["dur"]; D = s.D; kind = b["kind"]; arg = b["shot"].split(":")[1] if ":" in b["shot"] else ""
        moving = b.get("speed", 1.); jig = np.array([3.2 * np.sin(t * 9.1) + 2 * np.sin(t * 23), 5 * np.sin(t * 13.7) + 3 * np.sin(t * 29 + 1)]) * moving * (.5 if kind in ("cu", "ecu") else .7)
        for h in b.get("shake", []):
            v = u - (h[0] if h[0] >= 0 else b["dur"] + h[0])
            if v >= 0: jig += h[1] * np.exp(-v * 6) * np.array([np.sin(v * 71), np.cos(v * 83)])
        push = b.get("push", .05); z = 1 + push * (ease(p) if push > 0 else p)
        if "punch" in b: v = u - (b["punch"] if b["punch"] >= 0 else b["dur"] + b["punch"]); z *= 1 + .16 * back(v / .16) if v >= 0 else 1
        if kind in ("two", "cu", "ecu", "mid"):
            v = b.get("view") or D["views"][b.get("v", kind)]; F = s.stage.draw(b.get("plate", D["main"]), (v[0] - jig[0] / 2600, v[1] - jig[1] / 5200, v[2] * (1 + (z - 1) * .5), v[3]), t, moving)
            bl = {"two": 1.6, "mid": 3, "cu": 5, "ecu": 6}[kind]; F = cv2.resize(cv2.GaussianBlur(cv2.resize(F, (W // 2, H // 2), interpolation=cv2.INTER_AREA), (0, 0), bl), (W, H), interpolation=cv2.INTER_LINEAR); F *= b.get("dim", .80)
            order = sorted(b["who_in"], key=lambda n: n == b.get("who")); hot = b.get("front"); order = sorted(order, key=lambda n: n == hot) if hot else order
            for n in order:
                c = s.cast[n]; T = s.tr[n]; x = T["x"][i]; k0 = b.get("k") or {"two": c.get("two", 1.05), "mid": c.get("mid", 1.35), "cu": c.get("cu", 1.9), "ecu": c.get("ecu", 2.4)}[kind]; px, py = D["marks"][kind] if kind != "two" else D["marks"]["two"][b["who_in"].index(n)]; px, py = b.get("mark") or (px, py); py += c.get("dy", 0) * k0; px += c.get("dx", 0) * k0
                k = k0 * z; pop = 1 + (.045 if kind == "two" and n == b.get("who") else 0); X = W / 2 + (px - W / 2) * z + jig[0] * 1.6 + x[9] * k0; Y = H * .42 + (py - H * .42) * z + jig[1] * 1.6 + x[10] * k0; vy = (T["x"][i][10] - T["x"][max(0, i - 1)][10])
                sq = float(np.clip(1 + .012 * np.sin(t * 2.3 + len(n)) - vy * .0035, .86, 1.16)); f = s.pp[n].face(x[:7], np.clip(x[7:9], -1, 1), T["blink"][i], T["talk"][i], T["rnd"][i]); L = s.pp[n].place(f, (W, H), X, Y, k * pop, head=x[6] + x[11], nod=x[12], lean=x[13], sq=sq, flip=c.get("flip", False))
                sh = cv2.GaussianBlur(cv2.resize(L[..., 3], (W // 8, H // 8), interpolation=cv2.INTER_AREA), (0, 0), 5); sh = cv2.resize(cv2.copyMakeBorder(sh, 4, 0, 5, 0, cv2.BORDER_CONSTANT)[:-4, :-5], (W, H)); F *= (1 - .5 * np.clip(sh, 0, 255) / 255)[..., None]; over(F, L)
            s.props(F, b, u, t, z)
        elif kind in ("still", "end"):
            v = b.get("view", [.5, .5, 1.02, 0]); v2 = b.get("view2", [v[0], v[1], v[2] * 1.12, v[3]]); q = p if kind == "end" else ease(p); F = s.stage.draw(arg, [v[a] + (v2[a] - v[a]) * q + (-jig[a] / 3000 if a < 2 else 0) for a in range(3)] + [v[3]], t); F = F * b.get("dim", 1.)
            if kind == "end": F = cv2.resize(cv2.GaussianBlur(cv2.resize(F, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 4), (W, H)) * .55; s.route(F, b, bi, u)
            else: s.props(F, b, u, t, z)
        if b.get("sweep", 1) and kind != "end":        # street lights passing the bus
            q = (t * .33 * moving) % 1; xc = -500 + 2100 * q * 1.6; F += np.exp(-((s.xx[0] - xc) / 230) ** 2)[None, :, None] * np.array([26, 44, 58], np.float32) * .55 * moving
        if "flash" in b: v = u - b["flash"]; F += 255 * max(0, 1 - v * 7) * (v >= 0)
        F *= s.vig; s.overlay(F, b, bi, u, t)
        if bi and u < .09 and b.get("cutfx"): F = cv2.addWeighted(F, 1, np.full_like(F, 255), .5 * (1 - u / .09), 0)
        return np.clip(F + s.grain[i % 4], 0, 255).astype(np.uint8)
    def props(s, F, b, u, t, z):
        for P in b.get("props", []):
            im = s.im.get("prop_" + P["n"]); ks = P["k"]                        # keyframes: [time, x, y, scale, rot]
            if im is None or u < ks[0][0]: continue
            a = [k for k in ks if k[0] <= u][-1]; j = ks.index(a); n = ks[min(j + 1, len(ks) - 1)]; q = 0 if n is a else (u - a[0]) / (n[0] - a[0]); q = {"in": q * q, "out": 1 - (1 - q) ** 2, "lin": q}.get(P.get("ease"), ease(q)); v = [a[m] + (n[m] - a[m]) * q for m in range(1, 5)]
            if j == len(ks) - 1 and P.get("gone"): continue
            sprite(F, im, *v)
        if b.get("live"):
            r = np.random.default_rng(5)                                     # floating hearts of a live stream
            for q in range(26):
                st = q * .17; a = (t - st) % 3.2 / 3.2; x = 930 + 70 * np.sin(a * 7 + q) + r.integers(-30, 30); y = 1330 - a * 900; h = 20 + (q % 3) * 9; c = [(60, 60, 240), (90, 170, 255), (190, 90, 235)][q % 3]; al = min(1, (1 - a) * 2)
                T = np.linspace(0, 2 * np.pi, 24); pt = np.int32(np.stack([x + h / 16 * 16 * np.sin(T) ** 3, y - h / 16 * (13 * np.cos(T) - 5 * np.cos(2 * T) - 2 * np.cos(3 * T) - np.cos(4 * T))], 1)); o = F.copy() if False else None; x0, y0, x1, y1 = max(0, pt[:, 0].min() - 2), max(0, pt[:, 1].min() - 2), min(W, pt[:, 0].max() + 3), min(H, pt[:, 1].max() + 3)
                if x1 > x0 and y1 > y0: R = F[y0:y1, x0:x1].copy(); R = np.ascontiguousarray(R); cv2.fillPoly(R, [pt - [x0, y0]], c, cv2.LINE_AA); F[y0:y1, x0:x1] = F[y0:y1, x0:x1] * (1 - al) + R * al
            cv2.rectangle(F, (22, 22), (W - 22, H - 22), (60, 60, 235), 8, cv2.LINE_AA)
    def route(s, F, b, bi, u):
        n = int(s.part[1:]); xs = np.linspace(130, 950, 6).astype(int); y = 1120; cv2.line(F, (130, y), (950, y), (190, 200, 210), 12, cv2.LINE_AA); end = min(n, 5); a = xs[max(0, n - 1)]; x = a + (xs[end] - a) * ease((u - .5) / 1.1); cv2.line(F, (130, y), (int(x), y), (46, 207, 255), 14, cv2.LINE_AA)
        for i, q in enumerate(xs): cv2.circle(F, (int(q), y), 24, (20, 16, 90), -1, cv2.LINE_AA); cv2.circle(F, (int(q), y), 16, (46, 207, 255) if q <= x + 4 else (190, 200, 210), -1, cv2.LINE_AA)
        r = 34 + 5 * np.sin(u * 8); cv2.circle(F, (int(x), y), int(r), (36, 35, 196), -1, cv2.LINE_AA); cv2.circle(F, (int(x), y), int(r), (207, 243, 255), 6, cv2.LINE_AA)
    def overlay(s, F, b, bi, u, t):
        def put(n, cx, cy, a, sc=1., rot=0.):
            im = s.im[n]; sc = min(sc, sc * 1010 / im.shape[1]) if im.shape[1] > 1010 else sc; sprite(F, im, cx, cy, sc * max(a, 0), rot, min(1, max(a, 0) * 1.5))
        if b.get("title"): v = u - .25; put("title", W / 2, 470, back(v / .3) if v > 0 else 0, 1.12 + .012 * np.sin(t * 5), -2 + .7 * np.sin(t * 3))
        elif b["kind"] != "end": put("bug", 1060 - s.im["bug"].shape[1] * .5, 235, 1, .92)
        for k, y in (("stop", 760), ("big", 560), ("small", 760)):
            if k in b: v = u - b.get(k + "_t", .5 if k != "small" else .9); y = b.get(k + "_y", y); put(f"{k}{bi}", W / 2, y, back(v / .25) if v > 0 else 0, 1.)
        if bi == len(s.beats) - 1 and "logo" in s.im: v = u - 1.0; sprite(F, s.im["logo"], W / 2, 1580, back(v / .3) if v > 0 else 0)
        for a, z, n in s.words:
            if a <= t < z: put(n, W / 2, b.get("cap_y", 800 if b["kind"] == "ecu" else s.D.get("caption_y", 1450)), .72 + .28 * back((t - a) / .13), 1.05); break

FILM = None
def _init(f): global FILM; FILM = f; f.open()
def _run(a):
    lo, hi, out = a; p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p", "-threads", "1", out], stdin=subprocess.PIPE)
    for i in range(lo, hi): p.stdin.write(FILM.frame(i).tobytes())
    p.stdin.close(); p.wait(); return out

if __name__ == "__main__":
    story, part = sys.argv[1].rstrip("/"), sys.argv[2]; f = Film(story, part); print(f"{part}: {f.total:.1f}s", [(round(b['t0'], 1), b['shot']) for b in f.beats], flush=True)
    if "--frames" in sys.argv:
        ts = [float(x) for x in sys.argv[sys.argv.index("--frames") + 1].split(",")]; f.open(); im = [cv2.resize(f.frame(min(f.N - 1, int(x * FPS))), (405, 720), interpolation=cv2.INTER_AREA) for x in ts]; n = 6; im += [im[0] * 0] * (-len(im) % n); cv2.imwrite(sys.argv[sys.argv.index("--out") + 1], np.vstack([np.hstack(im[i:i + n]) for i in range(0, len(im), n)])); sys.exit()
    tmp = tempfile.mkdtemp(); sf.write(tmp + "/a.wav", mix(story, part, f.D, f.beats, f.total), SR); n = 16; e = np.linspace(0, f.N, n + 1).astype(int)
    with Pool(int(os.environ.get("JOBS", 4)), _init, (f,)) as P: parts = P.map(_run, [(e[i], e[i + 1], f"{tmp}/{i:02d}.mp4") for i in range(n)], chunksize=1)
    open(tmp + "/l.txt", "w").write("".join(f"file '{p}'\n" for p in parts)); os.makedirs(f"{story}/reels", exist_ok=True); o = f"{story}/reels/{part}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", tmp + "/l.txt", "-i", tmp + "/a.wav", "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", o], check=True); print(o)
