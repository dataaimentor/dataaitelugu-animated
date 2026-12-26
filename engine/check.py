"""Quality checks. usage: check.py voices stories/<story> [part_line ...] | check.py reel stories/<story> <part>
voices: transcribes every line and compares it with the script, plus pace, gaps, clipping.
reel:   blur, frozen/black frames, loudness, and lip-sync against the sound that is really in the finished file."""
import sys, os, json, re, difflib, subprocess, numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
aks = lambda t: len(re.findall(r"[అ-ఔ]|[క-హ](?!్)", t))
norm = lambda t: re.sub(r"[^అ-హా-్ంఃఁ]", "", t).replace("ఁ", "")
mode, story = sys.argv[1], sys.argv[2].rstrip("/")
if mode == "voices":
    from faster_whisper import WhisperModel; import director as d
    st = json.load(open(f"{story}/story.json")); T = json.load(open(f"{story}/direction.json")).get("takes", {}); want = sys.argv[3:]
    m = WhisperModel("Systran/faster-whisper-large-v3", device="cpu", compute_type="int8", cpu_threads=int(os.environ.get("THREADS", 4)))
    for p, L in st["lines"].items():
        for i, (who, txt) in enumerate(L, 1):
            k = f"{p}_{i}"
            if want and k not in want and p not in want: continue
            f = f"{story}/voices/{k}_t{T.get(k, 1)}.wav"
            if not os.path.exists(f): print(k, "MISSING", flush=True); continue
            x = d.voice(f, st["cast"][who]["pitch"], st["cast"][who].get("speed", 1.)); e = d.envelope(x, 100); q = e > .06 * e.max(); gaps = [len(g) for g in "".join("1" if v else "0" for v in q).strip("0").split("1") if g]; dur = len(x) / d.SR
            s, _ = m.transcribe(f, language="te", beam_size=1, condition_on_previous_text=False, max_new_tokens=400); h = " ".join(z.text for z in s).strip(); r = difflib.SequenceMatcher(None, norm(txt), norm(h)).ratio()
            print(f"{k} {who:10s} match {r:.2f} pace {aks(txt) / dur:.1f}/s len {dur:.1f}s longest pause {max(gaps, default=0) / 100:.2f}s\n   script: {txt}\n   heard:  {h}", flush=True)
else:
    import cv2, tempfile, soundfile as sf, director as d
    part = sys.argv[3]; v = f"{story}/reels/{part}.mp4"; c = cv2.VideoCapture(v); prev = None; still = run = 0; dark = []; blur = []; i = 0; w = h = 0
    f = d.Film(story, part); cuts = [b["t0"] for b in f.beats]
    while True:
        ok, im = c.read()
        if not ok: break
        h, w = im.shape[:2]; g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY); t = i / d.FPS
        if g.mean() < 12: dark.append(round(t, 2))
        if i % 6 == 0:
            b = [b for b in f.beats if b["t0"] <= t + 1e-3][-1]
            if b["kind"] != "end": blur.append((cv2.Laplacian(g[350:1500], cv2.CV_64F).var(), round(t, 1), b["shot"]))
        if prev is not None: run = run + 1 if np.abs(g.astype(int) - prev).mean() < .9 else 0; still = max(still, run)
        prev = g.astype(int); i += 1
    a = tempfile.mktemp(suffix=".wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", v, "-ac", "1", "-ar", str(d.SR), a], check=True); x = d.load(a)
    lag = []
    for b in f.beats:
        if "l" in b:           # where in the finished sound does this line really start?
            s = int((b["v0"] - .3) * d.SR); y = x[max(0, s):s + len(b["wav"]) + int(.6 * d.SR)]; n = len(y) + len(b["wav"]); cc = np.fft.irfft(np.fft.rfft(y, n) * np.conj(np.fft.rfft(b["wav"], n)), n)[:int(.6 * d.SR)]; lag.append(round((np.argmax(np.abs(cc)) + max(0, s)) / d.SR * 1000 - b["v0"] * 1000))
    ln = subprocess.run(["ffmpeg", "-hide_banner", "-i", v, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; I = re.findall(r"I:\s+(-?[\d.]+) LUFS", ln)[-1]; P = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", ln)[-1]
    blur.sort(); lines = [b for b in f.beats if "l" in b]; talk = sum(len(b["wav"]) for b in lines) / d.SR
    print(f"{part}: {w}x{h} {i / d.FPS:.1f}s sound {len(x) / d.SR:.1f}s | loudness {I} LUFS peak {P} dB | mouth-vs-voice offset per line (ms) {lag} | dark {dark[:3]} | longest still {still / d.FPS:.2f}s | softest frames {[(round(a), t, s) for a, t, s in blur[:3]]} median {round(np.median([b[0] for b in blur]))} | speech {talk / (i / d.FPS):.0%}")
