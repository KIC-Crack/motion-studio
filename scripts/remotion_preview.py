#!/usr/bin/env python3
"""Render anchor frames via `npx remotion render --frames` and stitch compact contact sheets.

Designed for token-efficient holistic creative critique without rendering the entire MP4.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import shutil
import subprocess
import sys
from pathlib import Path


def require_tool(names: list[str]) -> str:
    for name in names:
        path = shutil.which(name)
        if path:
            return path
    sys.exit(f"Error: Required tool not found on PATH: {' / '.join(names)}")


def parse_frames(frames_arg: str, times_arg: str, fps: float) -> list[int]:
    frames: list[int] = []
    if frames_arg.strip():
        for token in frames_arg.split(","):
            token = token.strip()
            if not token:
                continue
            frames.append(max(0, int(token)))
    elif times_arg.strip():
        for token in times_arg.split(","):
            token = token.strip()
            if not token:
                continue
            frames.append(max(0, int(round(float(token) * fps))))
    else:
        sys.exit("Error: Provide either --frames (e.g. '0,45,180') or --times (e.g. '0,1.5,6.0').")

    # Deduplicate while preserving ascending order
    return sorted(set(frames))


def extract_frame_number(path: Path) -> int:
    match = re.search(r"(\d+)(?=\.[^.]+$)", path.name)
    return int(match.group(1)) if match else 0


def stitch_contact_sheets(
    ordered_frames: list[Path],
    out_dir: Path,
    cols: int,
    rows: int,
    tile_width: int,
) -> list[Path]:
    if not ordered_frames:
        return []

    tmp_seq = out_dir / "_seq_tmp"
    if tmp_seq.exists():
        shutil.rmtree(tmp_seq)
    tmp_seq.mkdir(parents=True, exist_ok=True)

    try:
        for idx, src in enumerate(ordered_frames, start=1):
            shutil.copy2(src, tmp_seq / f"tile_{idx:04d}.png")

        effective_rows = min(rows, max(1, math.ceil(len(ordered_frames) / cols)))
        vf = (
            f"scale={tile_width}:-2,"
            f"tile={cols}x{effective_rows}:padding=4:margin=4:color=0x111111"
        )
        pattern_out = out_dir / "contact_sheet_%02d.jpg"
        for old in out_dir.glob("contact_sheet_*.jpg"):
            old.unlink()

        cmd = [
            "ffmpeg",
            "-y",
            "-hide_banner",
            "-loglevel",
            "error",
            "-framerate",
            "1",
            "-i",
            str(tmp_seq / "tile_%04d.png"),
            "-vf",
            vf,
            "-q:v",
            "3",
            str(pattern_out),
        ]
        subprocess.run(cmd, check=True)
        return sorted(out_dir.glob("contact_sheet_*.jpg"))
    finally:
        shutil.rmtree(tmp_seq, ignore_errors=True)


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Render Remotion anchor frames and stitch into compact contact sheets."
    )
    parser.add_argument(
        "--project-dir", default=".", help="Remotion project directory (default: current directory)"
    )
    parser.add_argument("--composition", required=True, help="Remotion composition ID")
    parser.add_argument(
        "--out-dir", default="build/preview", help="Preview output directory (default: build/preview)"
    )
    parser.add_argument(
        "--frames", default="", help="Comma-separated frame indices (e.g. '0,45,180,420')"
    )
    parser.add_argument(
        "--times",
        default="",
        help="Comma-separated anchor timestamps in seconds (converted using --fps)",
    )
    parser.add_argument("--fps", type=float, default=30.0, help="Composition FPS (default: 30)")
    parser.add_argument(
        "--props", default="", help="Optional --props JSON string or JSON file path for Remotion"
    )
    parser.add_argument("--cols", type=int, default=4, help="Contact sheet columns (default: 4)")
    parser.add_argument("--rows", type=int, default=4, help="Contact sheet rows (default: 4)")
    parser.add_argument(
        "--tile-width", type=int, default=480, help="Tile width in pixels (default: 480)"
    )
    args = parser.parse_args()

    npx_bin = require_tool(["npx.cmd", "npx"])
    require_tool(["ffmpeg.exe", "ffmpeg"])

    project_dir = Path(args.project_dir).resolve()
    if not project_dir.is_dir():
        sys.exit(f"Error: project directory not found: {project_dir}")

    frames = parse_frames(args.frames, args.times, args.fps)
    frames_csv = ",".join(str(f) for f in frames)

    out_dir = Path(args.out_dir)
    if not out_dir.is_absolute():
        out_dir = (project_dir / out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)

    frames_dir = out_dir / "frames"
    if frames_dir.exists():
        shutil.rmtree(frames_dir)
    frames_dir.mkdir(parents=True, exist_ok=True)

    render_cmd = [
        npx_bin,
        "remotion",
        "render",
        args.composition,
        str(frames_dir),
        f"--frames={frames_csv}",
        "--image-format=png",
    ]
    if args.props.strip():
        render_cmd.append(f"--props={args.props.strip()}")

    print(f"Rendering {len(frames)} anchor frame(s) for `{args.composition}`: [{frames_csv}]")
    proc = subprocess.run(render_cmd, cwd=str(project_dir), check=False)
    if proc.returncode != 0:
        sys.exit(f"Error: remotion anchor frame render failed with exit code {proc.returncode}")

    rendered_pngs = sorted(frames_dir.glob("*.png"), key=extract_frame_number)
    if not rendered_pngs:
        sys.exit(f"Error: no PNG frames found in {frames_dir}")

    sheets = stitch_contact_sheets(rendered_pngs, out_dir, args.cols, args.rows, args.tile_width)

    samples = []
    for idx, png in enumerate(rendered_pngs, start=1):
        frame_num = extract_frame_number(png)
        samples.append(
            {
                "tile_index": idx,
                "frame": frame_num,
                "time_sec": round(frame_num / args.fps, 3) if args.fps > 0 else None,
                "file": str(png.relative_to(out_dir).as_posix()),
            }
        )

    index_path = out_dir / "preview_index.json"
    index_path.write_text(
        json.dumps(
            {
                "composition": args.composition,
                "fps": args.fps,
                "requested_frames": frames,
                "samples": samples,
                "contact_sheets": [p.name for p in sheets],
            },
            indent=2,
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    print(
        f"Done. Rendered {len(rendered_pngs)} frame(s) -> {len(sheets)} contact sheet(s) in {out_dir}"
    )


if __name__ == "__main__":
    main()
