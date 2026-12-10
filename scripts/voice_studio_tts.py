#!/usr/bin/env python3
"""Synthesize voiceover clips via local Voice Studio REST API and measure exact durations."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path


def check_health(base_url: str) -> None:
    url = f"{base_url.rstrip('/')}/openapi.json"
    req = urllib.request.Request(url, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=5) as resp:
            if resp.status >= 400:
                sys.exit(f"Error: Voice Studio health check returned HTTP {resp.status} at {url}")
    except urllib.error.URLError as exc:
        sys.exit(
            f"Error: Cannot reach Voice Studio at {base_url} ({exc}). "
            "Start Voice Studio locally or pass --base-url / VOICE_STUDIO_URL."
        )


def synthesize_line(
    base_url: str,
    api_key: str,
    model: str,
    voice: str,
    text: str,
    response_format: str,
    out_path: Path,
    extra: dict | None = None,
) -> None:
    url = f"{base_url.rstrip('/')}/v1/audio/speech"
    payload = {
        "model": model,
        "voice": voice,
        "input": text,
        "response_format": response_format,
    }
    if extra:
        payload.update(extra)

    body = json.dumps(payload).encode("utf-8")
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    req = urllib.request.Request(url, data=body, headers=headers, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            out_path.write_bytes(resp.read())
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: Voice Studio TTS failed (HTTP {exc.code}): {detail}")


def measure_duration(audio_file: Path) -> float | None:
    if not shutil.which("ffprobe"):
        return None
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(audio_file),
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return round(float(out), 3) if out else None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate VO lines with Voice Studio and output vo_manifest.json."
    )
    parser.add_argument("--script", required=True, help="Path to vo_script.json")
    parser.add_argument("--out-dir", required=True, help="Directory to store synthesized clips")
    parser.add_argument(
        "--base-url",
        default=os.environ.get("VOICE_STUDIO_URL", "http://localhost:3900"),
        help="Voice Studio base URL (default: http://localhost:3900)",
    )
    parser.add_argument(
        "--api-key",
        default=os.environ.get("VOICE_STUDIO_API_KEY", "local"),
        help="API key if configured (default: local)",
    )
    parser.add_argument(
        "--model",
        default=os.environ.get("VOICE_STUDIO_MODEL", ""),
        help="Override model/engine in vo_script.json (e.g. k2-fsa/OmniVoice)",
    )
    parser.add_argument("--voice", default="", help="Override voice profile_id in vo_script.json")
    parser.add_argument(
        "--fps",
        type=float,
        default=30.0,
        help="Target Remotion composition FPS for frame calculations (default: 30)",
    )
    parser.add_argument("--health-only", action="store_true", help="Only verify Voice Studio health")
    args = parser.parse_args()

    check_health(args.base_url)
    if args.health_only:
        print(f"OK: Voice Studio is reachable at {args.base_url}")
        return

    script_path = Path(args.script).resolve()
    if not script_path.is_file():
        sys.exit(f"Error: VO script file not found: {script_path}")

    spec = json.loads(script_path.read_text(encoding="utf-8"))
    default_model = args.model or spec.get("model") or "k2-fsa/OmniVoice"
    default_voice = args.voice or spec.get("voice")
    if not default_voice:
        sys.exit("Error: No voice profile_id specified (set `voice` in JSON or pass --voice).")

    fmt = spec.get("response_format", "wav")
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    manifest_lines = []
    total_duration = 0.0
    cursor_sec = 0.0

    for idx, item in enumerate(spec.get("lines", []), start=1):
        line_id = item.get("id") or f"line_{idx:02d}"
        text = item["text"]
        voice = item.get("voice") or default_voice
        model = item.get("model") or default_model
        extra = item.get("extra")
        pause_after = float(item.get("pause_after_sec", 0.4))
        out_file = out_dir / f"{line_id}.{fmt}"

        print(f"[{idx}] Synthesizing {line_id} ({voice}) -> {out_file.name}")
        synthesize_line(
            base_url=args.base_url,
            api_key=args.api_key,
            model=model,
            voice=voice,
            text=text,
            response_format=fmt,
            out_path=out_file,
            extra=extra,
        )
        duration = measure_duration(out_file)
        suggested_start = round(cursor_sec, 3)
        suggested_end = None
        duration_frames = None
        suggested_start_frame = int(round(suggested_start * args.fps))
        suggested_end_frame = None
        if duration is not None:
            total_duration += duration
            suggested_end = round(cursor_sec + duration, 3)
            duration_frames = int(round(duration * args.fps))
            suggested_end_frame = int(round(suggested_end * args.fps))
            cursor_sec = round(cursor_sec + duration + pause_after, 3)

        static_rel = None
        parts = out_file.parts
        if "public" in parts:
            pub_idx = len(parts) - 1 - parts[::-1].index("public")
            static_rel = "/".join(parts[pub_idx + 1 :])

        manifest_lines.append(
            {
                "id": line_id,
                "file": str(out_file),
                "static_file_path": static_rel,
                "beat_start": item.get("beat_start"),
                "pause_after_sec": pause_after,
                "suggested_start_sec": suggested_start,
                "suggested_end_sec": suggested_end,
                "suggested_start_frame": suggested_start_frame,
                "suggested_end_frame": suggested_end_frame,
                "text": text,
                "voice": voice,
                "duration_sec": duration,
                "duration_frames": duration_frames,
            }
        )

    manifest = {
        "provider": "voice-studio",
        "base_url": args.base_url,
        "fps": args.fps,
        "total_vo_duration": round(total_duration, 3),
        "suggested_timeline_duration": round(cursor_sec, 3),
        "suggested_timeline_frames": int(round(cursor_sec * args.fps)),
        "lines": manifest_lines,
    }
    manifest_path = out_dir / "vo_manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done. Wrote {manifest_path} (total VO: {manifest['total_vo_duration']}s)")


if __name__ == "__main__":
    main()
