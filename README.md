# DataAI Telugu Animated

Original animated Telugu comedy reels (1080x1920) with regional slangs. Every story has its own folder; the engine is shared.

```
stories/
  01-tirupati-bus/        one story = one folder, nothing shared with other stories
    README.md             what the story is, posting order, captions
    script.md             full script, cast and slang table
    story.json            cast (voice + pitch), every spoken line, music style per part
    direction.json        the director's sheet: every shot, expression, move, sound cue
    characters/           character art (transparent PNG), props, rig.json (where eyes, brows and mouth are)
    backgrounds/          scene art
    voices/               recorded dialogue: <part>_<line>_t<take>.wav
    music/                original score per part (rebuilt by music.py, not stored in git)
    reels/                finished videos p1.mp4 ... p6.mp4 and the cover image
  _template/              copy this to start a new story
engine/                   shared by all stories
  puppet.py               makes one flat painting act: lip-sync, blinks, gaze, brows, smiles, head turns
  director.py             shots, camera, springy acting, captions, sound mix, final video
  music.py                composes the background score
  make_sfx.py, sfx/       sound effects, all synthesised here
  make_voices.py          records Telugu dialogue; voices.json lists the voices
  text.js, fonts/         Telugu lettering (Ramabhadra, Noto Sans Telugu; SIL Open Font License)
brand/                    your logo and account name for the end card (empty for now)
```

## Make a reel
```
pip install -r engine/requirements.txt          # plus ffmpeg, fluidsynth + FluidR3 soundfont, node + playwright
python engine/music.py    stories/01-tirupati-bus
python engine/director.py stories/01-tirupati-bus p1                                    # -> reels/p1.mp4
python engine/director.py stories/01-tirupati-bus p1 --frames 1,3,5 --out preview.png   # quick stills
```

## Start a new story
1. Copy `stories/_template` to `stories/02-your-story`.
2. Write `script.md`, then put the cast and lines in `story.json`.
3. Add character PNGs (waist or full body, plain background removed) and mark the face in `characters/rig.json`.
4. Record voices with `engine/make_voices.py`, or drop in your own recordings with the same file names.
5. Write the shots in `direction.json` and run `director.py`.

## Brand mark
Put `logo.png` (transparent) in `brand/`. Every end card then shows it at the bottom; until then the videos stay plain.

## Credits and licences: read before earning money from the videos
- Dialogue was generated with OmniVoice, whose model weights are **CC BY-NC 4.0 (non-commercial)**. For monetised or sponsored posts, re-record with a human or a commercially licensed Telugu voice.
- Voice timbre references: Google FLEURS Telugu recordings, CC BY 4.0.
- Music is composed here and played with the FluidR3 GM soundfont (MIT). Sound effects are synthesised here.
- Fonts: SIL Open Font License.
