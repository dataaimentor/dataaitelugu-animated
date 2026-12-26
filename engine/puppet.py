"""2D puppet: turns one flat character painting into an actor.
A rig (characters/rig.json) marks eyes, brows, mouth and neck in image pixels."""
import cv2, numpy as np

# expression = brow_in/brow_out (px at rig scale, + is down), wide (eye size), lid (0-1), smile (px), jaw (idle mouth opening 0-1), tilt (deg)
EXPR = {
    "neutral":    dict(),
    "angry":      dict(brow_in=9, brow_out=-5, wide=.05, lid=.08, smile=-4, tilt=-2),
    "shock":      dict(brow_in=-13, brow_out=-14, wide=.22, jaw=.55, smile=-7),
    "worried":    dict(brow_in=-12, brow_out=4, wide=.05, smile=-9, tilt=3),
    "suspicious": dict(brow_in=7, brow_out=2, lid=.36, smile=-2, tilt=-4),
    "smug":       dict(brow_in=2, brow_out=-9, lid=.3, smile=8, tilt=5),
    "happy":      dict(brow_in=-6, brow_out=-7, lid=.12, smile=9, tilt=3),
    "laugh":      dict(brow_in=-8, brow_out=-6, lid=1., smile=12, jaw=.45, tilt=-5),
    "sad":        dict(brow_in=-13, brow_out=6, lid=.3, smile=-9, tilt=6),
    "cry":        dict(brow_in=-14, brow_out=6, lid=1., smile=-9, jaw=.3, tilt=5),
    "strain":     dict(brow_in=10, brow_out=6, lid=.7, smile=-6, jaw=.2, tilt=-3),
}
KEYS = ("brow_in", "brow_out", "wide", "lid", "smile", "jaw", "tilt")
def expr(name): return np.array([EXPR[name].get(k, 0.) for k in KEYS], np.float32)
def smooth(e0, e1, x):
    t = np.clip((x - e0) / (e1 - e0), 0, 1); return t * t * (3 - 2 * t)

class Puppet:
    def __init__(s, path, rig):
        im = cv2.imread(path, -1).astype(np.float32); a = im[..., 3:] / 255.
        s.im = np.dstack([im[..., :3] * a, im[..., 3]]); s.r = rig; s.h, s.w = im.shape[:2]
        x0, y0, x1, y1 = rig["face"]; s.box = (max(x0, 0), max(y0, 0), min(x1, s.w), min(y1, s.h))
        x0, y0, x1, y1 = s.box; s.X, s.Y = np.meshgrid(np.arange(x0, x1, dtype=np.float32), np.arange(y0, y1, dtype=np.float32))
        s.eyes = [s._eye(e) for e in rig["eyes"]]

    def _eye(s, e):
        cx, cy, rx, ry, ang = e["c"][0], e["c"][1], e["r"][0], e["r"][1], np.deg2rad(e.get("a", 0))
        dx, dy = s.X - cx, s.Y - cy; u = (dx * np.cos(ang) + dy * np.sin(ang)) / rx; v = (-dx * np.sin(ang) + dy * np.cos(ang)) / ry
        d = np.sqrt(u * u + v * v); x0, y0 = s.box[:2]
        # lid colour: skin just above and below the eye
        sm = cv2.GaussianBlur(s.im[y0:s.box[3], x0:s.box[2], :3], (0, 0), 3)
        px = np.array([sm[int(cy - y0 + k * ry), int(cx - x0 + j * rx)] for k in (1.45, 1.6, 1.8, -1.5) for j in (-.5, 0, .5)]); px = px[np.argsort(px.sum(1))[-7:]]
        return dict(mask=np.clip((1 - d) * min(rx, ry) / 1.5, 0, 1), lidmask=np.clip((1.14 - d) * min(rx, ry) / 1.5, 0, 1), v=v, u=u, d=d, skin=np.median(px, 0), **e)

    def face(s, ex, gaze, blink, talk, rnd=0.):
        """ex: 7 expression values; gaze (-1..1, -1..1); blink 0-1; talk 0-1 mouth opening; rnd 0-1 = rounder 'o' mouth"""
        bi, bo, wide, lid, smile, jaw, _ = ex; x0, y0, x1, y1 = s.box; r = s.r; k = r["k"]
        P = s.im[y0:y1, x0:x1].copy()
        if bi > 0: bi = min(bi * r.get("browgain", 1), 14)                 # characters painted with sad brows need a stronger frown
        for e in s.eyes:
            m = e["mask"][..., None]; pc, pr = e["p"], e["pr"]
            gx, gy = gaze[0] * e["r"][0] * .42, gaze[1] * e["r"][1] * .4
            if abs(gx) + abs(gy) > .4:
                pm = np.clip(pr * e.get("erase", 1.25) - np.hypot(s.X - pc[0], s.Y - pc[1]) + .5, 0, 1)[..., None] * m
                sc = np.array([224, 238, 244, 255], np.float32); Q = P * (1 - pm) + sc * pm
                ox, oy = int(round(gx)), int(round(gy)); pk = np.clip(pr * 1.08 - np.hypot(s.X - pc[0], s.Y - pc[1]) + .5, 0, 1)[..., None] * m; sh = np.roll(np.roll(np.dstack([P, pk]), oy, 0), ox, 1); M = sh[..., 4:] * m
                P = Q * (1 - M) + sh[..., :4] * M
            L = max(lid, blink)
            if L > .02:
                cut = -1.2 + 1.72 * L; arch = .42 * (1 - e["u"] ** 2) * (2 * L - 1)
                edge = cut + arch; c = np.clip((edge - e["v"]) * e["r"][1] / 1.5, 0, 1) * e["lidmask"]; c = np.maximum(c, e["lidmask"] * smooth(.8, .95, L))
                shade = np.clip(.84 + .2 * np.exp(-((e["v"] - .1) / .45) ** 2) - .06 * np.abs(e["u"]), 0, 1)[..., None]; col = np.dstack([e["skin"][None, None] * shade, np.full(shade.shape[:2], 255., np.float32)])
                P = P * (1 - c[..., None]) + col * c[..., None]
                ln = np.exp(-((edge - e["v"]) * e["r"][1] / (1.9 * k)) ** 2) * e["lidmask"]; P[..., :3] *= (1 - .85 * ln[..., None])
        SX, SY = s.X.copy(), s.Y.copy()
        for i, b in enumerate(r["brows"]):
            for (px, py), d in ((b[0], bo), (b[1], bi)):    # outer end, inner end
                g = np.exp(-((s.X - px) / (26 * k)) ** 2 - ((s.Y - py) / (17 * k)) ** 2); SY -= d * k * g
        if wide > .01:
            for e in s.eyes:
                g = np.exp(-(e["d"] / 1.5) ** 4); f = 1 / (1 + wide * g); SX = e["c"][0] + (SX - e["c"][0]) * f; SY = e["c"][1] + (SY - e["c"][1]) * f
        M = r["mouth"]; (lx, ly), (cx, cy), (rx, ry) = M["l"], M["c"], M["r"]
        for px, py, sg in ((lx, ly, 1), (rx, ry, -1)):
            g = np.exp(-((s.X - px) / (24 * k)) ** 2 - ((s.Y - py) / (24 * k)) ** 2); SY += smile * k * .9 * g; SX += sg * max(smile, 0) * k * .5 * g
        op = max(jaw, talk); interior = None
        if op > .03:
            hw = (rx - lx) / 2; mx = (lx + rx) / 2; u = (s.X - mx) / hw
            q = np.polyfit([lx, cx, rx], [ly, cy, ry], 2); line = np.polyval(q, np.clip(s.X, lx, rx)) - smile * k * .9 * np.clip(np.abs(u), 0, 1) ** 2
            H = M["open"] * op * (1 + .25 * rnd); nw = 1 - .3 * rnd
            prof = np.sqrt(np.clip(1 - (u / (.92 * nw)) ** 2, 0, 1)); broad = np.exp(-(u / 1.25) ** 4)
            below = s.Y - line; fall = 1 - smooth(M["chin"], M["chin"] + 45 * k, below)
            gap = H * prof; drop = np.maximum(gap, H * .55 * broad * smooth(0, 1.7 * H + 1, below)) * fall
            SY = np.where(below > 0, np.maximum(SY - drop, np.where(gap > .5, line + .5, -1e9)), SY)
            a = np.clip(below + .5, 0, 1) * np.clip(gap - below + .5, 0, 1) * np.clip((gap - 1.5) / 2.5, 0, 1); t = np.clip(below / np.maximum(gap, 1), 0, 1)
            col = np.empty(a.shape + (4,), np.float32); col[:] = (34, 22, 74, 255); col[..., :3] *= (1.15 - .5 * np.exp(-((t - .35) / .3) ** 2))[..., None]
            th = np.clip(np.minimum(H * .30, 9 * k) - below, 0, 1) * np.clip((.80 - np.abs(u) / nw) * 12, 0, 1) * (H > 7 * k); col[..., :3] = col[..., :3] * (1 - th[..., None]) + np.array([214, 232, 240]) * th[..., None]
            tg = np.clip(1.15 - np.hypot(u / (.62 * nw), (below - H * 1.02) / (H * .42 + 1)), 0, .18) / .18 * .95; col[..., :3] = col[..., :3] * (1 - tg[..., None]) + np.array([92, 86, 196]) * tg[..., None]
            rim = np.exp(-(below / (1.6 * k)) ** 2) + np.exp(-((gap - below) / (1.6 * k)) ** 2); col[..., :3] *= (1 - .8 * np.clip(rim, 0, 1))[..., None]
            interior = (a[..., None], col)
        O = cv2.remap(P, (SX - x0).astype(np.float32), (SY - y0).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
        if interior: a, c = interior; a = a * (O[..., 3:] > 128); O = O * (1 - a) + c * a
        F = s.im.copy(); fe = r.get("feather", 10); w = np.minimum.reduce([s.X - x0, x1 - 1 - s.X, s.Y - y0, y1 - 1 - s.Y]); w = np.clip(w / fe, 0, 1)
        if y0 == 0: w = np.clip(np.minimum.reduce([s.X - x0, x1 - 1 - s.X, y1 - 1 - s.Y]) / fe, 0, 1)
        F[y0:y1, x0:x1] = F[y0:y1, x0:x1] * (1 - w[..., None]) + O * w[..., None]
        return F

    def place(s, F, size, x, y, scale, head=0., nod=0., lean=0., sq=1., rot=0., flip=False):
        """draw with the neck pivot at frame (x, y). sq<1 squashes, >1 stretches. Returns premultiplied BGRA frame layer + roi"""
        W, H = size; nx, ny = s.r["neck"]; ds = 3; ys, xs = np.mgrid[0:H + ds:ds, 0:W + ds:ds].astype(np.float32)
        sx, sy = scale / np.sqrt(sq), scale * sq; base = s.r.get("base", 700)       # squash is anchored at the hips
        dx, dy = xs - x, ys - (y + base * scale * (1 - sq)); c, n = np.cos(np.deg2rad(-rot)), np.sin(np.deg2rad(-rot))
        dx, dy = dx * c - dy * n, dx * n + dy * c
        if flip: dx = -dx
        u, v = dx / sx, dy / sy; u = u - lean * np.clip((base - v) / base, 0, 2)
        w = 1 - smooth(-45 * s.r["k"], 25 * s.r["k"], v)
        if "side" in s.r: hw, top = s.r["side"]; w = w * (1 - smooth(hw, hw + 30, np.abs(u)) * smooth(top - 40, top, v))      # things held beside the head stay straight
        th = np.deg2rad(-head) * w
        v2 = v - nod * w; X = u * np.cos(th) - v2 * np.sin(th) + nx; Y = u * np.sin(th) + v2 * np.cos(th) + ny
        X = cv2.resize(X, None, fx=ds, fy=ds, interpolation=cv2.INTER_LINEAR)[:H, :W]; Y = cv2.resize(Y, None, fx=ds, fy=ds, interpolation=cv2.INTER_LINEAR)[:H, :W]
        # cv2.resize samples at pixel centres: undo the half-cell shift
        o = (ds - 1) / 2 / scale; X = X + (o if not flip else -o); Y = Y + o
        return cv2.remap(F, X.astype(np.float32), Y.astype(np.float32), cv2.INTER_CUBIC if scale > 1.3 else cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)

def over(dst, layer):
    a = layer[..., 3:]; m = a[..., 0].max(1) > 0
    if not m.any(): return
    y0, y1 = np.argmax(m), len(m) - np.argmax(m[::-1]); a = np.clip(a[y0:y1], 0, 255) / 255.; dst[y0:y1] = dst[y0:y1] * (1 - a) + np.clip(layer[y0:y1, :, :3], 0, 255)
