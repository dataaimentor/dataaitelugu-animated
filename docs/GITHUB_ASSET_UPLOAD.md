# GitHub image asset uploader

This utility transfers the actual image bytes from a local generation/export folder into this repository. It does not generate images. It uploads one image at a time, then writes a JSON sidecar manifest containing its SHA-256 hash and metadata.

## 1. Requirements

- Python 3.9+
- A GitHub fine-grained personal access token with **Contents: Read and write** access to `dataaimentor/dataaitelugu-animated`.
- Keep the token private. Do not paste it into scripts, command history, issues, or chat.

## 2. Set the token

PowerShell (current terminal only):

```powershell
$env:GITHUB_TOKEN = "github_pat_REPLACE_WITH_YOUR_TOKEN"
```

macOS/Linux:

```bash
export GITHUB_TOKEN="github_pat_REPLACE_WITH_YOUR_TOKEN"
```

## 3. Upload a character image

Example for Bujji's model sheet:

```powershell
python scripts/upload_asset.py `
  --file "C:\\DataAITelugu\\Bujji\\bujji-model-sheet.png" `
  --target "characters/village/VIL-002-bujji/posters/VIL-002_bujji_model-sheet_v001.png" `
  --kind character --id VIL-002 --asset-type model-sheet
```

Example for a separate Rangaiah expression:

```powershell
python scripts/upload_asset.py `
  --file "C:\\DataAITelugu\\Rangaiah\\laughing.png" `
  --target "characters/village/VIL-001-rangaiah/expressions/VIL-001_rangaiah_face_laughing_v001.png" `
  --kind character --id VIL-001 --asset-type expression
```

## 4. Upload a scene background

```powershell
python scripts/upload_asset.py `
  --file "C:\\DataAITelugu\\BujjiTeaStall\\wide-day.png" `
  --target "environments/village/ENV-VIL-002-bujji-tea-stall-exterior/master/ENV-VIL-002_bujji-tea-stall_exterior-wide-day_v001.png" `
  --kind scene --id ENV-VIL-002 --asset-type background
```

## 5. What it does

1. Checks the local file, image extension, target folder and permanent ID.
2. Calculates SHA-256 and MIME type.
3. Uploads the image using GitHub's Contents API (creates or updates the path).
4. Uploads a `.manifest.json` sidecar with file size, hash, ID, asset type, version and review status.
5. Prints the resulting commit IDs and exact repository paths.

Supported formats: PNG, JPG/JPEG and WebP. Utility limit: 25 MB per image. Use Git LFS/object storage for larger assets.

## 6. Important workflow rules

- The ID in the filename and folder must match the `--id` argument.
- Character assets go under `characters/village/<canonical-character-folder>/`.
- Scene assets go under `environments/village/<canonical-scene-folder>/`.
- The default status is `pending_review`. Only mark an asset `approved` after visual review.
- Upload separate expression/pose/outfit files separately. A contact sheet is a reference overview, not a replacement for individual production assets.

## Troubleshooting

- **401/403:** token is invalid, expired, or lacks Contents write permission.
- **404 on repository:** check the repository name and that the token has access.
- **409 conflict:** another commit may have changed the branch; rerun after syncing.
- **422:** check path, filename, branch and whether the file already exists with a different path.
