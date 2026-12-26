#!/usr/bin/env python3
"""Upload a character or environment image to the Data AI Telugu asset repository.

Requires Python 3.9+ and a GitHub token with Contents: Read and write.
The token is read from GITHUB_TOKEN or GH_TOKEN; it is never written to disk.
"""
from __future__ import annotations
import argparse
import base64
import hashlib
import json
import mimetypes
import os
from pathlib import Path, PurePosixPath
import sys
import time
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

DEFAULT_REPO = "dataaimentor/dataaitelugu-animated"
IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BYTES = 25 * 1024 * 1024  # conservative GitHub Contents API limit for this utility


def api(token: str, method: str, url: str, payload=None):
    body = None if payload is None else json.dumps(payload).encode("utf-8")
    req = Request(url, data=body, method=method, headers={
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": "dataaitelugu-asset-uploader/1.0",
        "Content-Type": "application/json",
    })
    try:
        with urlopen(req, timeout=60) as response:
            raw = response.read()
            return json.loads(raw.decode("utf-8")) if raw else {}
    except HTTPError as exc:
        detail = exc.read().decode("utf-8", "replace")
        raise RuntimeError(f"GitHub API returned HTTP {exc.code}: {detail}") from exc
    except URLError as exc:
        raise RuntimeError(f"Could not reach GitHub: {exc}") from exc


def validate_target(target: str, kind: str, asset_id: str):
    p = PurePosixPath(target)
    if p.is_absolute() or ".." in p.parts or not p.parts:
        raise ValueError("Target must be a safe repository-relative path.")
    if p.suffix.lower() not in IMAGE_EXTS:
        raise ValueError(f"Image must use one of: {', '.join(sorted(IMAGE_EXTS))}")
    if kind == "character":
        if len(p.parts) < 5 or p.parts[:2] != ("characters", "village"):
            raise ValueError("Character assets must be under characters/village/<ID-name>/...")
        folder = p.parts[2]
    else:
        if len(p.parts) < 5 or p.parts[:2] != ("environments", "village"):
            raise ValueError("Scene assets must be under environments/village/<ID-name>/...")
        folder = p.parts[2]
    if not folder.startswith(asset_id.lower() + "-"):
        raise ValueError(f"Folder '{folder}' must begin with '{asset_id.lower()}-'.")
    if asset_id.lower() not in p.name.lower():
        raise ValueError(f"Filename must include permanent ID '{asset_id}'.")
    return p


def put_file(token: str, repo: str, branch: str, path: str, data: bytes, message: str):
    url = f"https://api.github.com/repos/{repo}/contents/{quote(path, safe='/')}"
    existing = None
    try:
        existing = api(token, "GET", url + f"?ref={quote(branch)}")
    except RuntimeError as exc:
        if "HTTP 404" not in str(exc):
            raise
    payload = {
        "message": message,
        "content": base64.b64encode(data).decode("ascii"),
        "branch": branch,
    }
    if existing and existing.get("sha"):
        payload["sha"] = existing["sha"]
    result = api(token, "PUT", url, payload)
    return result.get("commit", {}).get("sha", "")


def main():
    parser = argparse.ArgumentParser(description="Upload a named image asset and SHA-256 manifest to GitHub.")
    parser.add_argument("--file", required=True, help="Local image file to upload")
    parser.add_argument("--target", required=True, help="Repository path, including permanent ID in folder and filename")
    parser.add_argument("--kind", required=True, choices=("character", "scene"))
    parser.add_argument("--id", required=True, help="Permanent ID, e.g. VIL-002 or ENV-VIL-002")
    parser.add_argument("--repo", default=DEFAULT_REPO)
    parser.add_argument("--branch", default="main")
    parser.add_argument("--asset-type", default="model-sheet", help="e.g. model-sheet, face, expression, pose, outfit, background")
    parser.add_argument("--approval-status", default="pending_review", choices=("pending_review", "approved", "rejected"))
    args = parser.parse_args()

    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    if not token:
        parser.error("Set GITHUB_TOKEN or GH_TOKEN to a GitHub token with repository Contents read/write permission.")

    source = Path(args.file).expanduser().resolve()
    if not source.is_file():
        parser.error(f"Image file not found: {source}")
    if source.suffix.lower() not in IMAGE_EXTS:
        parser.error(f"Unsupported image type: {source.suffix}")
    size = source.stat().st_size
    if size <= 0 or size > MAX_BYTES:
        parser.error(f"Image must be between 1 byte and {MAX_BYTES // (1024*1024)} MB; got {size} bytes.")

    try:
        target = validate_target(args.target, args.kind, args.id)
        data = source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        mime = mimetypes.guess_type(source.name)[0] or "application/octet-stream"
        manifest = {
            "asset_id": f"{args.id}:{target.stem}",
            "asset_kind": args.kind,
            "permanent_id": args.id,
            "asset_type": args.asset_type,
            "repository_path": str(target),
            "source_filename": source.name,
            "mime_type": mime,
            "file_size_bytes": size,
            "sha256": digest,
            "version": "v001",
            "approval_status": args.approval_status,
            "uploaded_at_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        }
        commit = put_file(token, args.repo, args.branch, str(target), data,
                          f"Upload {args.id} {args.asset_type} asset")
        manifest_path = str(target) + ".manifest.json"
        manifest_commit = put_file(token, args.repo, args.branch, manifest_path,
                                   json.dumps(manifest, indent=2).encode("utf-8"),
                                   f"Add manifest for {args.id} asset")
        print(json.dumps({
            "status": "success",
            "repository": args.repo,
            "branch": args.branch,
            "image_path": str(target),
            "manifest_path": manifest_path,
            "sha256": digest,
            "image_commit": commit,
            "manifest_commit": manifest_commit,
            "approval_status": args.approval_status,
        }, indent=2))
    except Exception as exc:
        print(f"Upload failed: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
