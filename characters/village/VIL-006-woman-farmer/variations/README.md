# Woman farmer — Variation Library

This folder defines controlled variations of the canonical character. The canonical identity in the parent folder remains the source of truth.

## Identity lock

Keep red-and-green sari, jasmine flowers, bangles and vegetable basket. Expressions: gentle smile, hearty laugh, concerned, stern, surprised, thoughtful, determined, affectionate. Poses: carrying basket, sorting vegetables, planting, watering crops, standing with hands on hips, greeting someone, sitting and resting. Age variants: younger adult with same facial structure and sari identity; current adult; older version with silver strands and fine lines, same jasmine and sari palette.

## Variation families

- `expressions/`: one expression per image; preserve head shape, eyes, nose, hair and signature features.
- `poses/`: full-body pose studies; preserve costume and body proportions.
- `age-variants/`: younger/current/older interpretations; preserve recognizable facial identity.
- `outfits/`: optional seasonal, festival and workwear looks; do not overwrite the default outfit.
- `turnaround/`: front, three-quarter, side and back views.

## File naming

Use `VIL-XXX_family_variant_v001.png`, for example `VIL-001_expression_laugh_v001.png`.

## Generation and QA

1. Use the canonical reference image as the image reference for every generation.
2. Generate one character per image, not a multi-character collage, for production assets.
3. Keep a neutral front-facing master portrait and a full-body neutral master pose.
4. Reject outputs that change age, skin tone, facial structure, signature hair/moustache, body proportions or core costume without an explicit variant brief.
5. Store prompt, model, seed (when available), date and approval status in a sidecar `.json` or asset log.
6. Do not use age variants to imply a different character; label them clearly as alternate timeline/flashback designs.

## Initial variation set

- 8 expressions
- 6 action poses
- 3 age stages (where appropriate)
- 3 optional outfits
- 4-view turnaround

Status: variation specifications published; rendered individual image assets are pending separate generation and upload.
