"""Record every line of a story with native-anchored Telugu voices.
usage: make_voices.py stories/<story> FLEURS_DIR [takes]
Writes stories/<story>/audio/<part>_<n>_t<take>.wav"""
import sys, json, csv, os, torch, soundfile as sf
from omnivoice import OmniVoice
story, fl = sys.argv[1], sys.argv[2]; takes = int(sys.argv[3]) if len(sys.argv) > 3 else 2
S = json.load(open(f"{story}/story.json")); V = json.load(open(os.path.join(os.path.dirname(__file__), "voices.json")))
text = {r[1]: r[2] for r in csv.reader(open(f"{fl}/test.tsv"), delimiter="\t", quoting=3)}
torch.set_num_threads(os.cpu_count())
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
P = {}
for c, d in S["cast"].items():
    w = V[d["voice"]]; P[c] = m.create_voice_clone_prompt(ref_audio=f"{fl}/test/{w}", ref_text=text[w])
os.makedirs(f"{story}/audio", exist_ok=True)
for t in range(1, takes + 1):
    for part, L in S["lines"].items():
        for i, (c, l) in enumerate(L, 1):
            f = f"{story}/audio/{part}_{i}_t{t}.wav"
            if os.path.exists(f): continue
            torch.manual_seed(100 * t + i)
            sf.write(f, m.generate(text=l, language="te", voice_clone_prompt=P[c], num_step=16)[0], 24000); print(f, flush=True)
