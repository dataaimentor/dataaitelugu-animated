# Character-to-Instagram production workflow

This repository is the source of truth for character identities and reusable visual assets. Rendering remains in `dataaimentor/dataaitelugu-video-engine`; the existing Data AI Telugu reel agents remain responsible for general reel strategy and reporting.

## Production lifecycle

1. **Select a character and script** — create a scene plan with character IDs (for example `VIL-002`) and explicit action, emotion, camera and duration per scene.
2. **Resolve references** — use the canonical character master first, then the approved expression/pose/outfit variant. Never generate a new identity from a text-only prompt if a master exists.
3. **Generate scenes** — use the video engine's Wan 2.2 image-to-video path with reference-conditioned keyframes. Prefer locked camera, 3–5 second shots and one main action per shot. Keep voiceover separate.
4. **Assemble** — voiceover, Telugu subtitles, ambience, SFX and music are separate stems; render a 9:16 MP4, H.264/AAC, 1080x1920, 30 fps.
5. **Automated QA** — validate duration, dimensions, audio presence, subtitle safe areas, black/frozen frames, loudness and character identity. Failed QA returns to revision; maximum three retries.
6. **Human approval** — upload a preview artifact and metadata. The owner must approve the exact MP4 and caption before any publish job can proceed.
7. **Publish** — upload the approved MP4 to a publicly fetchable HTTPS location, create an Instagram Reel container, poll until ready, then publish. Record the returned media ID, permalink, caption, character IDs and source commit.
8. **Measure** — capture reach, plays, watch time, shares, saves, comments and follows after publication; use results to inform future scripts, not to mutate approved assets.

## Approval and safety rules

- Default is `AUTO_PUBLISH=false`.
- Publishing requires an explicit approval signal for the exact render SHA and caption, plus the protected GitHub Environment `instagram-production` (configure required reviewers in repository settings).
- A rerender invalidates prior approval. The render checksum must match the approved checksum.
- No scheduled publishing assumption: Instagram's API publishes Reels immediately. Schedule the GitHub workflow to start only after the approved slot, or use a separate scheduler that triggers it at the desired time.
- Never commit API tokens, voice references, model weights or private source audio.
- Use only original or properly licensed music and sound effects. Instagram API publishing does not add trending audio; add it manually in Instagram if needed.
- Set Instagram's AI-generated label when the video contains AI-generated content.

## Character asset structure

Each character folder contains the canonical identity specification and a `variations/` guide. Store approved image assets in the corresponding `assets/` folder, versioned and with a manifest containing prompt, model, seed (if available), source reference, approval status and SHA-256.

Recommended asset naming: `VIL-002_expression_laugh_v001.png`, `VIL-002_pose_pouring-tea_v001.png`, `VIL-002_age-younger_v001.png`.

## Existing components to reuse

- Character library: this repository.
- Open-model render queue and Kaggle GPU execution: `dataaimentor/dataaitelugu-video-engine` (Wan 2.2 path).
- Existing content strategy, Telugu voice and caption agents: `dataaimentor/dataaitelugu-reels`.
- Instagram account: connected `dataaitelugu` professional account; the existing Meta publisher can be reused after the approval gate is wired in.

## Current implementation status

The variation specifications and this workflow design are committed. The individual image assets, cross-repository render orchestration, public media hosting, protected environment configuration and live Meta credentials still need to be configured/tested before claiming fully automatic production or publishing.
