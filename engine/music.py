"""Original background score. usage: music.py stories/<story>   (reads "music" from story.json, writes music/<part>_{bed,lead}.wav)
bed = rhythm that sits under dialogue, lead = melody that comes forward when nobody speaks."""
import sys, json, subprocess, os, random
from mido import MidiFile, MidiTrack, Message, MetaMessage, bpm2tempo
SF = "/usr/share/sounds/sf2/FluidR3_GM.sf2"; T = 480
# scale degrees in semitones: folk-bright (Mohanam), teasing (Khamas-like), devotional (Mayamalavagowla)
SCALES = {"mohanam": [0, 2, 4, 7, 9], "khamas": [0, 2, 4, 5, 7, 9, 10], "bhakti": [0, 1, 4, 5, 7, 8, 11]}
# two-bar melodic phrases: (degree, length in 8ths); None = rest
PH = [[(4, 1), (5, 1), (6, 2), (5, 1), (4, 1), (3, 2), (2, 1), (3, 1), (4, 2), (2, 1), (1, 1), (0, 2)],
      [(2, 1), (2, 1), (3, 1), (4, 1), (5, 3), (4, 1), (3, 1), (4, 1), (3, 1), (2, 1), (1, 2), (None, 2)],
      [(7, 2), (6, 1), (5, 1), (6, 2), (4, 2), (5, 1), (4, 1), (3, 1), (2, 1), (3, 2), (None, 2)],
      [(0, 1), (1, 1), (2, 1), (4, 1), (3, 2), (2, 2), (4, 1), (3, 1), (2, 1), (1, 1), (0, 4)]]
def deg(sc, d): s = SCALES[sc]; return s[d % len(s)] + 12 * (d // len(s))

def compose(cfg, secs):
    bpm, key, sc, lead, style = cfg["bpm"], cfg.get("key", 62), cfg["scale"], cfg["lead"], cfg.get("style", "folk"); rnd = random.Random(cfg.get("seed", 1))
    bars = int(secs * bpm / 60 / 4) + 2; bed, ld = [], []       # events: (tick, channel, note, vel, length)
    e = T // 2
    for b in range(bars):
        t0 = b * 4 * T; root = key - 24 + [0, 0, 7, 0][b % 4] - (12 if key > 62 and b % 4 == 2 else 0)
        for i, d in enumerate([0, 7, 0, 7]):                                                    # comic oom-pah
            bed.append((t0 + i * T, 0, root + (d if i % 2 else 0), 84 - 14 * (i % 2), T * 2 // 5))
            if style != "bhakti": bed.append((t0 + i * T + e, 1, key + deg(sc, [2, 4, 2, 3][i]), 58, e // 2)); bed.append((t0 + i * T + e, 1, key + deg(sc, [4, 6, 4, 5][i]), 52, e // 2))
        if style == "bhakti":
            for i in range(8): bed.append((t0 + i * e, 1, key - 12 + [0, 7, 12, 7, 0, 7, 12, 16][i], 44, e * 2))
            bed.append((t0, 9, 81, 60, e)); bed.append((t0 + 2 * T, 9, 80, 45, e))
        # dappu / dholak groove
        pat = {"folk": [(0, 64, 96), (1.5, 63, 60), (2, 62, 84), (3, 64, 88), (3.5, 63, 58), (4, 64, 96), (5, 62, 74), (6, 62, 88), (6.5, 63, 56), (7, 63, 66)],
               "boat": [(0, 64, 88), (2, 63, 58), (3, 62, 74), (4, 64, 84), (6, 63, 58), (7, 62, 70)],
               "city": [(0, 36, 104), (2, 39, 78), (3, 64, 66), (4, 36, 104), (5, 36, 70), (6, 39, 84), (7, 63, 60)],
               "bull": [(0, 41, 110), (1, 64, 66), (1.5, 64, 60), (2, 62, 88), (3, 41, 96), (4, 41, 104), (5, 62, 72), (6, 62, 92), (6.5, 62, 66), (7, 62, 78)],
               "bhakti": [(0, 64, 76), (2, 63, 48), (3, 62, 60), (4, 64, 70), (6, 62, 60), (7, 63, 46)]}[style]
        for p, n, v in pat: bed.append((t0 + int(p * e), 9, n, v + rnd.randint(-6, 6), e // 2))
        for i in range(8): bed.append((t0 + i * e, 9, 54 if style in ("folk", "bull") else 70, 34 + 12 * (i % 2), e // 3))
        if b % 2 == 0:
            t = t0
            for d, l in PH[(b // 2) % 4]:
                if d is not None:
                    n = key + 12 + deg(sc, d)
                    if l >= 2 and d > 0: ld.append((t, 2, key + 12 + deg(sc, d - 1), 70, e // 6)); ld.append((t + e // 6, 2, n, 98, l * e - e // 5))   # gamaka-like slide note
                    else: ld.append((t, 2, n, 92, l * e - e // 6))
                    if cfg.get("double"): ld.append((t, 3, n - 12, 66, l * e - e // 6))
                t += l * e
    def save(ev, path):
        m = MidiFile(ticks_per_beat=T); tr = MidiTrack(); m.tracks.append(tr); tr.append(MetaMessage("set_tempo", tempo=bpm2tempo(bpm)))
        for ch, pr in ((0, cfg.get("bass", 58)), (1, cfg.get("chop", 45)), (2, lead), (3, cfg.get("double") or 104)): tr.append(Message("program_change", channel=ch, program=pr)); tr.append(Message("control_change", channel=ch, control=91, value=50))
        ms = [(t, 1, c, n, v) for t, c, n, v, l in ev] + [(t + l, 0, c, n, 0) for t, c, n, v, l in ev]; last = 0
        for t, on, c, n, v in sorted(ms): tr.append(Message("note_on" if on else "note_off", channel=c, note=max(0, min(127, n)), velocity=max(0, min(127, v)), time=t - last)); last = t
        m.save(path + ".mid"); subprocess.run(["fluidsynth", "-ni", "-g", ".6", "-r", "48000", "-F", path + ".wav", SF, path + ".mid"], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL); os.remove(path + ".mid")
    return lambda out: (save(bed, out + "_bed"), save(ld, out + "_lead"))

if __name__ == "__main__":
    st = json.load(open(sys.argv[1] + "/story.json")); os.makedirs(sys.argv[1] + "/music", exist_ok=True)
    for p, c in st["music"].items(): compose(c, 62)(f"{sys.argv[1]}/music/{p}"); print(p)
