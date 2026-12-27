#!/usr/bin/env python3
"""Generate or scan AI video shots (MiniMax H3 flagship) for Remotion NLE assembly.

Features:
  - Draft -> Final two-tier workflow:
      --mode draft : Defaults to 768P / fast tier (e.g. MiniMax-H3-Highspeed) for cheap pacing edits.
      --mode final : Upgrades approved shots to 2K / MiniMax-H3 in-place (`public/clips/<id>.mp4`).
  - Supports both MiniMax V2 multimodal `content` payload (`/v2/video_generation`) and
    MiniMax V1 flat payload (`/v1/video_generation`) via `--api-version v2|v1`.
  - SHA-256 incremental hash cache + `--shots shot_02,shot_04` surgical re-roll so already-good
    shots are NEVER re-billed accidentally.
  - `--plan-only` dry-run to inspect exact resolved payloads & cost scope before calling APIs.
  - `--scan-only` to probe manually generated MP4 clips (Hailuo web UI / Kling / Veo / Seedance)
    in `public/clips/` and produce the same `clips_manifest.json` for Remotion.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import mimetypes
import os
import shutil
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any


TERMINAL_SUCCESS = {"success", "succeeded", "completed", "done"}
TERMINAL_FAIL = {"fail", "failed", "error", "canceled", "cancelled"}


def to_static_file_path(path: Path) -> str | None:
    parts = path.resolve().parts
    if "public" in parts:
        pub_idx = len(parts) - 1 - parts[::-1].index("public")
        return "/".join(parts[pub_idx + 1 :])
    return None


def file_sha256_short(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()[:12]


def resolve_media_uri(ref_value: str, base_dir: Path, inline_local: bool = True) -> tuple[str, str]:
    """Return (uri_or_data_url, fingerprint) for either an HTTP(S) URL or a local file."""
    val = ref_value.strip()
    if val.startswith(("http://", "https://", "data:")):
        return val, hashlib.sha256(val.encode("utf-8")).hexdigest()[:12]

    candidate = Path(val)
    if not candidate.is_absolute():
        candidate = (base_dir / val).resolve()
        if not candidate.is_file():
            candidate = Path(val).resolve()
    if not candidate.is_file():
        sys.exit(f"Error: reference media file not found: {ref_value}")

    fp = file_sha256_short(candidate)
    if not inline_local:
        return str(candidate), fp

    mime, _ = mimetypes.guess_type(str(candidate))
    if not mime:
        mime = "image/png"
    b64 = base64.b64encode(candidate.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}", fp


def probe_video_clip(clip_path: Path, target_fps: float) -> dict[str, Any]:
    ffprobe = shutil.which("ffprobe") or shutil.which("ffprobe.exe")
    if not ffprobe:
        return {
            "duration_sec": None,
            "duration_frames": None,
            "width": None,
            "height": None,
            "source_fps": None,
            "has_audio": None,
        }
    cmd = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration:stream=codec_type,width,height,r_frame_rate",
        "-of",
        "json",
        str(clip_path),
    ]
    raw = subprocess.check_output(cmd, text=True)
    data = json.loads(raw)
    duration = data.get("format", {}).get("duration")
    dur_sec = round(float(duration), 3) if duration else None

    width = height = source_fps = None
    has_audio = False
    for st in data.get("streams", []):
        ctype = st.get("codec_type")
        if ctype == "video" and width is None:
            width = st.get("width")
            height = st.get("height")
            rate = st.get("r_frame_rate", "")
            if "/" in rate:
                num, den = rate.split("/", 1)
                if float(den) > 0:
                    source_fps = round(float(num) / float(den), 3)
            elif rate:
                source_fps = round(float(rate), 3)
        elif ctype == "audio":
            has_audio = True

    return {
        "duration_sec": dur_sec,
        "duration_frames": int(round(dur_sec * target_fps)) if dur_sec is not None else None,
        "width": width,
        "height": height,
        "source_fps": source_fps,
        "has_audio": has_audio,
    }


def load_existing_manifest(manifest_path: Path) -> dict[str, dict[str, Any]]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        return {s["id"]: s for s in data.get("shots", []) if s.get("id")}
    except Exception:
        return {}


def build_minimax_payload(
    shot: dict[str, Any],
    spec: dict[str, Any],
    mode: str,
    api_version: str,
    model: str,
    resolution: str,
    aspect_ratio: str,
    shared_ref_map: dict[str, dict[str, Any]],
    base_dir: Path,
    inline_local: bool = True,
) -> tuple[dict[str, Any], str]:
    prompt = str(shot["prompt"])
    duration = int(shot.get("duration", 6))
    shot_ratio = str(shot.get("aspect_ratio") or aspect_ratio)
    shot_res = str(shot.get("resolution") or resolution)

    resolved_refs: list[dict[str, Any]] = []
    fingerprints: list[str] = []

    for ref_entry in shot.get("references", []):
        if isinstance(ref_entry, str):
            if ref_entry in shared_ref_map:
                ref_obj = dict(shared_ref_map[ref_entry])
            else:
                ref_obj = {"type": "image", "path": ref_entry}
        elif isinstance(ref_entry, dict):
            ref_obj = dict(ref_entry)
        else:
            continue
        raw_path = str(ref_obj.get("path") or ref_obj.get("url") or "")
        if not raw_path:
            continue
        uri, fp = resolve_media_uri(raw_path, base_dir, inline_local=inline_local)
        fingerprints.append(f"{ref_obj.get('type', 'image')}:{fp}")
        resolved_refs.append(
            {
                "type": str(ref_obj.get("type", "image")),
                "role": str(ref_obj.get("role", "reference")),
                "tag": ref_obj.get("tag"),
                "uri": uri,
            }
        )

    first_frame_uri = ""
    if shot.get("first_frame"):
        first_frame_uri, fp = resolve_media_uri(str(shot["first_frame"]), base_dir, inline_local=inline_local)
        fingerprints.append(f"first_frame:{fp}")

    last_frame_uri = ""
    if shot.get("last_frame"):
        last_frame_uri, fp = resolve_media_uri(str(shot["last_frame"]), base_dir, inline_local=inline_local)
        fingerprints.append(f"last_frame:{fp}")

    extra = dict(spec.get(mode, {}).get("extra") or {})
    if isinstance(shot.get("extra"), dict):
        extra.update(shot["extra"])

    if api_version == "v2":
        content: list[dict[str, Any]] = [{"type": "text", "text": prompt}]
        if first_frame_uri:
            content.append({"type": "image", "role": "first_frame", "image_url": first_frame_uri})
        if last_frame_uri:
            content.append({"type": "image", "role": "last_frame", "image_url": last_frame_uri})
        for r in resolved_refs:
            rtype = r["type"]
            if rtype == "video":
                content.append({"type": "video", "role": r["role"], "video_url": r["uri"]})
            elif rtype == "audio":
                content.append({"type": "audio", "role": r["role"], "audio_url": r["uri"]})
            else:
                content.append({"type": "image", "role": r["role"], "image_url": r["uri"]})
        payload: dict[str, Any] = {
            "model": model,
            "content": content,
            "resolution": shot_res,
            "duration": duration,
            "ratio": shot_ratio,
        }
    else:
        payload = {
            "model": model,
            "prompt": prompt,
            "resolution": shot_res,
            "duration": duration,
        }
        if first_frame_uri:
            payload["first_frame_image"] = first_frame_uri
        if last_frame_uri:
            payload["last_frame_image"] = last_frame_uri
        if resolved_refs:
            payload["subject_reference"] = [
                {"type": "character", "image": [r["uri"]]} for r in resolved_refs if r["type"] == "image"
            ]

    payload.update(extra)

    hash_basis = {
        "api_version": api_version,
        "model": model,
        "prompt": prompt,
        "duration": duration,
        "resolution": shot_res,
        "aspect_ratio": shot_ratio,
        "refs": fingerprints,
        "extra": extra,
    }
    cache_hash = hashlib.sha256(
        json.dumps(hash_basis, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:16]
    return payload, cache_hash


def http_json(url: str, api_key: str, method: str = "GET", body: dict[str, Any] | None = None) -> dict[str, Any]:
    headers = {"Authorization": f"Bearer {api_key}"}
    data = None
    if body is not None:
        headers["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: HTTP {exc.code} on {method} {url}: {detail}")


def run_minimax_task(
    base_url: str,
    api_key: str,
    api_version: str,
    payload: dict[str, Any],
    out_mp4: Path,
    poll_interval: float,
    timeout_sec: float,
) -> dict[str, Any]:
    root = base_url.rstrip("/")
    create_url = f"{root}/{api_version}/video_generation"
    created = http_json(create_url, api_key, method="POST", body=payload)
    base_resp = created.get("base_resp") or {}
    if base_resp.get("status_code", 0) != 0:
        sys.exit(f"Error: MiniMax create task failed: {created}")

    task_id = created.get("task_id") or (created.get("data") or {}).get("task_id")
    if not task_id:
        sys.exit(f"Error: MiniMax response did not contain `task_id`: {created}")
    print(f"  Submitted task_id={task_id} ({api_version}, model={payload.get('model')})")

    query_urls = [
        f"{root}/{api_version}/query/video_generation?task_id={urllib.parse.quote(str(task_id))}",
        f"{root}/v1/query/video_generation?task_id={urllib.parse.quote(str(task_id))}",
    ]
    start_t = time.monotonic()
    last_resp: dict[str, Any] = {}

    while True:
        if time.monotonic() - start_t > timeout_sec:
            sys.exit(f"Error: Timed out after {timeout_sec}s waiting for task_id={task_id}")
        time.sleep(poll_interval)

        queried = None
        for qurl in dict.fromkeys(query_urls):
            try:
                queried = http_json(qurl, api_key, method="GET")
                break
            except SystemExit:
                if qurl == query_urls[-1]:
                    raise
        assert queried is not None
        last_resp = queried
        status = str(queried.get("status") or (queried.get("data") or {}).get("status") or "").lower()
        print(f"  Poll task_id={task_id} -> status={status or 'unknown'}")

        if status in TERMINAL_SUCCESS:
            break
        if status in TERMINAL_FAIL:
            sys.exit(f"Error: Video generation failed for task_id={task_id}: {queried}")

    video_url = (
        last_resp.get("video_url")
        or (last_resp.get("data") or {}).get("video_url")
        or (last_resp.get("file") or {}).get("download_url")
    )
    file_id = last_resp.get("file_id") or (last_resp.get("data") or {}).get("file_id")
    if not video_url and file_id:
        ret_url = f"{root}/v1/files/retrieve?file_id={urllib.parse.quote(str(file_id))}"
        retrieved = http_json(ret_url, api_key, method="GET")
        video_url = (retrieved.get("file") or {}).get("download_url") or retrieved.get("download_url")

    if not video_url:
        sys.exit(f"Error: Task succeeded but no download URL found in response: {last_resp}")

    with urllib.request.urlopen(video_url, timeout=300) as dl:
        out_mp4.write_bytes(dl.read())

    return {"task_id": str(task_id), "file_id": str(file_id) if file_id else None}


def scan_existing_clips(out_dir: Path, fps: float, manifest_path: Path) -> None:
    clips = sorted(out_dir.glob("*.mp4"))
    if not clips:
        sys.exit(f"Error: No .mp4 clips found in {out_dir}")
    rows = []
    cursor_sec = 0.0
    for clip in clips:
        info = probe_video_clip(clip, fps)
        dur = info["duration_sec"]
        start_sec = round(cursor_sec, 3)
        end_sec = round(cursor_sec + dur, 3) if dur is not None else None
        if dur is not None:
            cursor_sec = end_sec or cursor_sec
        rows.append(
            {
                "id": clip.stem,
                "file": str(clip.resolve()),
                "static_file_path": to_static_file_path(clip),
                "source": "manual_scan",
                "suggested_start_sec": start_sec,
                "suggested_end_sec": end_sec,
                "suggested_start_frame": int(round(start_sec * fps)),
                "suggested_end_frame": int(round(end_sec * fps)) if end_sec is not None else None,
                **info,
            }
        )
    manifest = {
        "mode": "scan",
        "fps": fps,
        "total_duration_sec": round(cursor_sec, 3),
        "total_frames": int(round(cursor_sec * fps)),
        "shots": rows,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Scanned {len(rows)} clip(s) -> {manifest_path} (total: {manifest['total_duration_sec']}s)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate AI video shots (MiniMax H3) or scan local clips for Remotion."
    )
    parser.add_argument("--manifest", default="", help="Path to video/shots_manifest.json")
    parser.add_argument(
        "--out-dir", default="public/clips", help="Directory for output .mp4 clips (default: public/clips)"
    )
    parser.add_argument(
        "--mode",
        choices=["draft", "final"],
        default="draft",
        help="draft -> 768P fast tier; final -> 2K production tier",
    )
    parser.add_argument(
        "--api-version",
        choices=["v2", "v1"],
        default="",
        help="MiniMax endpoint schema: v2 (/v2/video_generation content array) or v1 (flat)",
    )
    parser.add_argument(
        "--base-url",
        default=os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com"),
        help="MiniMax API base URL (default: https://api.minimaxi.com; global: https://api.minimax.io)",
    )
    parser.add_argument("--model", default="", help="Override model ID (e.g. MiniMax-H3)")
    parser.add_argument("--resolution", default="", help="Override resolution (e.g. 768P, 2K)")
    parser.add_argument("--fps", type=float, default=0.0, help="Target Remotion FPS (default from manifest or 24)")
    parser.add_argument(
        "--shots",
        default="",
        help="Comma-separated shot IDs to selectively generate/re-roll (e.g. 'shot_02,shot_04')",
    )
    parser.add_argument("--poll-interval", type=float, default=5.0, help="Seconds between status polls")
    parser.add_argument("--timeout", type=float, default=600.0, help="Max wait per shot in seconds")
    parser.add_argument("--force", action="store_true", help="Ignore cache and regenerate selected shots")
    parser.add_argument("--plan-only", action="store_true", help="Dry-run: validate manifest & print plan without calling API")
    parser.add_argument(
        "--scan-only",
        action="store_true",
        help="Scan existing .mp4 files in --out-dir and build clips_manifest.json (for web-UI/manual clips)",
    )
    parser.add_argument("--health-only", action="store_true", help="Check MINIMAX_API_KEY and ffprobe readiness")
    args = parser.parse_args()

    if args.health_only:
        has_key = bool(os.environ.get("MINIMAX_API_KEY", "").strip())
        has_ffprobe = bool(shutil.which("ffprobe") or shutil.which("ffprobe.exe"))
        print(f"MINIMAX_API_KEY set: {has_key} | base_url: {args.base_url} | ffprobe: {has_ffprobe}")
        if not has_key:
            sys.exit("FAIL: Set MINIMAX_API_KEY (or use --scan-only with manually downloaded clips).")
        print("OK: MiniMax video generation environment ready.")
        return

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    clips_manifest_path = out_dir / "clips_manifest.json"

    if args.scan_only:
        scan_existing_clips(out_dir, args.fps or 24.0, clips_manifest_path)
        return

    if not args.manifest:
        sys.exit("Error: --manifest <video/shots_manifest.json> is required (or pass --scan-only / --health-only).")

    manifest_file = Path(args.manifest).resolve()
    if not manifest_file.is_file():
        sys.exit(f"Error: shots manifest not found: {manifest_file}")

    spec = json.loads(manifest_file.read_text(encoding="utf-8"))
    base_dir = manifest_file.parent.parent if manifest_file.parent.name == "video" else manifest_file.parent

    fps = args.fps or float(spec.get("fps", 24))
    api_version = args.api_version or str(spec.get("api_version", "v2"))
    aspect_ratio = str(spec.get("aspect_ratio", "16:9"))
    mode_cfg = spec.get(args.mode) if isinstance(spec.get(args.mode), dict) else {}

    default_model = (
        args.model
        or mode_cfg.get("model")
        or ("MiniMax-H3-Highspeed" if args.mode == "draft" else "MiniMax-H3")
    )
    default_res = args.resolution or mode_cfg.get("resolution") or ("768P" if args.mode == "draft" else "2K")

    shared_ref_map: dict[str, dict[str, Any]] = {}
    for ref in spec.get("shared_references", []):
        if isinstance(ref, dict) and ref.get("tag"):
            shared_ref_map[str(ref["tag"])] = ref

    selected_ids = {s.strip() for s in args.shots.split(",") if s.strip()} if args.shots.strip() else None
    existing_cache = {} if args.force else load_existing_manifest(clips_manifest_path)

    shots = spec.get("shots", [])
    if not shots:
        sys.exit("Error: shots manifest contains no `shots`.")

    if not args.plan_only:
        api_key = os.environ.get("MINIMAX_API_KEY", "").strip()
        if not api_key:
            sys.exit("Error: MINIMAX_API_KEY is required (or use --plan-only / --scan-only).")
    else:
        api_key = ""

    plan_rows = []
    manifest_rows = []
    cursor_sec = 0.0
    generated_count = 0
    cached_count = 0

    for idx, shot in enumerate(shots, start=1):
        shot_id = str(shot.get("id") or f"shot_{idx:02d}")
        out_mp4 = out_dir / f"{shot_id}.mp4"
        shot_model = str(shot.get("model") or default_model)

        payload, cache_hash = build_minimax_payload(
            shot=shot,
            spec=spec,
            mode=args.mode,
            api_version=api_version,
            model=shot_model,
            resolution=default_res,
            aspect_ratio=aspect_ratio,
            shared_ref_map=shared_ref_map,
            base_dir=base_dir,
            inline_local=not args.plan_only,
        )

        cached = existing_cache.get(shot_id)
        is_selected = selected_ids is None or shot_id in selected_ids
        hit_cache = (
            not args.force
            and cached is not None
            and cached.get("cache_hash") == cache_hash
            and out_mp4.is_file()
            and out_mp4.stat().st_size > 0
        )

        if args.plan_only:
            action = "SKIP (unselected)" if not is_selected else ("CACHE HIT" if hit_cache else "GENERATE")
            plan_rows.append(
                {
                    "id": shot_id,
                    "action": action,
                    "model": shot_model,
                    "resolution": payload.get("resolution"),
                    "duration": payload.get("duration"),
                    "api_version": api_version,
                    "cache_hash": cache_hash,
                    "out_mp4": str(out_mp4),
                }
            )
            continue

        task_meta: dict[str, Any] = {}
        if not is_selected:
            print(f"[{idx}/{len(shots)}] SKIP {shot_id} (not in --shots)")
        elif hit_cache:
            cached_count += 1
            print(f"[{idx}/{len(shots)}] CACHE HIT {shot_id} ({out_mp4.name})")
            task_meta = {"task_id": cached.get("task_id"), "file_id": cached.get("file_id")}
        else:
            generated_count += 1
            print(f"[{idx}/{len(shots)}] GENERATE {shot_id} [{args.mode}/{shot_model}/{payload.get('resolution')}]")
            task_meta = run_minimax_task(
                base_url=args.base_url,
                api_key=api_key,
                api_version=api_version,
                payload=payload,
                out_mp4=out_mp4,
                poll_interval=args.poll_interval,
                timeout_sec=args.timeout,
            )

        info = probe_video_clip(out_mp4, fps) if out_mp4.is_file() else {
            "duration_sec": shot.get("duration"),
            "duration_frames": int(round(float(shot.get("duration", 6)) * fps)),
            "width": None,
            "height": None,
            "source_fps": None,
            "has_audio": None,
        }
        dur = info["duration_sec"]
        start_sec = round(cursor_sec, 3)
        end_sec = round(cursor_sec + dur, 3) if dur is not None else None
        if dur is not None:
            cursor_sec = end_sec or cursor_sec

        manifest_rows.append(
            {
                "id": shot_id,
                "file": str(out_mp4),
                "static_file_path": to_static_file_path(out_mp4),
                "audio_mode": shot.get("audio_mode", "native"),
                "model": shot_model,
                "resolution": payload.get("resolution"),
                "cache_hash": cache_hash,
                "suggested_start_sec": start_sec,
                "suggested_end_sec": end_sec,
                "suggested_start_frame": int(round(start_sec * fps)),
                "suggested_end_frame": int(round(end_sec * fps)) if end_sec is not None else None,
                **task_meta,
                **info,
            }
        )

    if args.plan_only:
        print(json.dumps({"mode": args.mode, "api_version": api_version, "plan": plan_rows}, indent=2, ensure_ascii=False))
        return

    out_manifest = {
        "mode": args.mode,
        "provider": spec.get("provider", "minimax-h3"),
        "api_version": api_version,
        "fps": fps,
        "total_duration_sec": round(cursor_sec, 3),
        "total_frames": int(round(cursor_sec * fps)),
        "shots": manifest_rows,
    }
    clips_manifest_path.write_text(json.dumps(out_manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Done [{args.mode}]: {generated_count} generated, {cached_count} cached -> {clips_manifest_path} "
        f"(total: {out_manifest['total_duration_sec']}s / {out_manifest['total_frames']}f @ {fps}fps)"
    )


if __name__ == "__main__":
    main()
