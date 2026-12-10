#!/usr/bin/env python3
"""Extract timestamped contact sheets and rough scene cuts from a reference video."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def require_tool(name: str) -> str:
    path = shutil.which(name)
    if not path:
        sys.exit(f"Error: `{name}` is required on PATH.")
    return path


def probe_video(video: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-select_streams",
        "v:0",
        "-show_entries",
        "stream=width,height,r_frame_rate:format=duration",
        "-of",
        "json",
        str(video),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def detect_scene_cuts(video: Path, threshold: float) -> list[float]:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(video),
        "-vf",
        f"select='gt(scene,{threshold})',showinfo",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    cuts = [0.0]
    for match in re.finditer(r"pts_time:([0-9.]+)", proc.stderr):
        ts = round(float(match.group(1)), 3)
        if ts - cuts[-1] >= 0.2:
            cuts.append(ts)
    return cuts


def build_contact_sheets(
    video: Path,
    out_dir: Path,
    interval: float,
    cols: int,
    rows: int,
    tile_width: int,
) -> list[Path]:
    fps_expr = f"1/{interval}"
    vf = (
        f"fps={fps_expr},"
        f"scale={tile_width}:-2,"
        f"drawbox=x=0:y=0:w=135:h=28:color=black@0.65:t=fill,"
        f"drawtext=text='%{{pts\\:hms}}':x=8:y=6:fontsize=16:fontcolor=white,"
        f"tile={cols}x{rows}:padding=4:margin=4:color=0x111111"
    )
    pattern = out_dir / "contact_sheet_%02d.jpg"
    cmd = [
        "ffmpeg",
        "-y",
        "-hide_banner",
        "-loglevel",
        "error",
        "-i",
        str(video),
        "-vf",
        vf,
        "-q:v",
        "3",
        str(pattern),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        # Fallback without drawtext in case fontconfig is unavailable on the host OS
        vf_plain = (
            f"fps={fps_expr},"
            f"scale={tile_width}:-2,"
            f"tile={cols}x{rows}:padding=4:margin=4:color=0x111111"
        )
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-hide_banner",
                "-loglevel",
                "error",
                "-i",
                str(video),
                "-vf",
                vf_plain,
                "-q:v",
                "3",
                str(pattern),
            ],
            check=True,
        )
    return sorted(out_dir.glob("contact_sheet_*.jpg"))


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Extract timestamped contact sheets and scene cuts from a reference video."
    )
    parser.add_argument("--video", required=True, help="Path to reference video file")
    parser.add_argument("--out-dir", required=True, help="Output directory")
    parser.add_argument(
        "--interval", type=float, default=0.5, help="Seconds between sampled frames (default: 0.5)"
    )
    parser.add_argument("--cols", type=int, default=4, help="Contact sheet columns (default: 4)")
    parser.add_argument("--rows", type=int, default=4, help="Contact sheet rows (default: 4)")
    parser.add_argument(
        "--tile-width", type=int, default=480, help="Width of each tile in pixels (default: 480)"
    )
    parser.add_argument(
        "--scene-threshold",
        type=float,
        default=0.35,
        help="FFmpeg scene change threshold (default: 0.35)",
    )
    args = parser.parse_args()

    require_tool("ffmpeg")
    require_tool("ffprobe")

    video = Path(args.video).resolve()
    if not video.is_file():
        sys.exit(f"Error: reference video not found: {video}")

    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    meta = probe_video(video)
    cuts = detect_scene_cuts(video, args.scene_threshold)
    sheets = build_contact_sheets(
        video, out_dir, args.interval, args.cols, args.rows, args.tile_width
    )

    summary = {
        "video": str(video),
        "probe": meta,
        "scene_threshold": args.scene_threshold,
        "scene_cuts_sec": cuts,
        "contact_sheets": [str(p) for p in sheets],
    }
    out_json = out_dir / "scene_cuts.json"
    out_json.write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"Done. Wrote {len(sheets)} contact sheet(s) and {out_json}")


if __name__ == "__main__":
    main()
