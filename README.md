# Data AI Telugu — Animated Village Universe

A reusable character, scene, and animation asset library for Telugu village stories and short-form videos.

## Phase 1: Village
- Canonical character identities and visual references.
- Expression, pose, prop, costume, and turnaround sheets.
- Reusable village backgrounds and clean background plates.
- Short controlled animations from character references, action briefs, and Telugu voiceovers.

## Repository structure
- `characters/village/`: character identity sheets and per-character asset folders.
- `environments/village/`: reusable village locations and clean background plates.
- `scripts/`: Telugu scripts, shot lists, prompts, and dialogue.
- `audio/`: voiceover, ambience, and sound-effect metadata.
- `animation/`: model workflows, render settings, interpolation, compositing.
- `models/`: model evaluation and licensing notes.
- `outputs/`: approved final exports.

## Initial village cast
1. Elderly farmer (VIL-001)
2. Tea-stall owner (VIL-002)
3. Milkman (VIL-003)
4. Schoolteacher (VIL-004)
5. Auto-rickshaw driver (VIL-005)
6. Woman farmer (VIL-006)
7. Cricket-loving teenager (VIL-007)
8. Village sarpanch / elder (VIL-008)

## Asset rules
- Keep one canonical identity reference per character.
- Store expressions and body poses as separate, clearly named assets.
- Keep backgrounds as clean plates; do not bake character silhouettes into them.
- Record model, checkpoint, prompt, seed, dimensions, fps, and license/source.
- Do not commit model weights. Use Git LFS or external object storage for large binaries.
- Verify each model and asset license before commercial use.

See the README files in each folder for the detailed structure and asset requirements.
