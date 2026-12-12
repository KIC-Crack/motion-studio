#!/usr/bin/env python3
"""Build 3D assets via `wrong-nebula/sculta` (`sculta-3d`) for Remotion compositions.

Features:
  - Auto-discovers native `sculta` binary or falls back to `npx.cmd -y sculta-3d` (Windows-safe).
  - Exports watertight `.glb` (into Remotion `public/models/`), zero-GPU quad `.png` preview,
    and optional orthographic blueprint `.svg` in a single deterministic run.
  - Runs `--strict --critique` zero-visual-token manifold & contact checks by default.
  - SHA-256 incremental cache skips rebuilds when `.sculta` source and flags are unchanged.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import Any


def resolve_sculta_cmd() -> list[str]:
    native = shutil.which("sculta.exe") or shutil.which("sculta")
    if native:
        return [native]
    npx = shutil.which("npx.cmd") or shutil.which("npx")
    if npx:
        return [npx, "-y", "sculta-3d"]
    sys.exit("Error: Neither `sculta` nor `npx` is found on PATH. Install Node.js or sculta binary.")


def compute_hash(source_text: str, options: dict[str, Any]) -> str:
    payload = {"source": source_text, "options": options}
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def to_static_file_path(path: Path | None) -> str | None:
    if path is None:
        return None
    parts = path.resolve().parts
    if "public" in parts:
        pub_idx = len(parts) - 1 - parts[::-1].index("public")
        return "/".join(parts[pub_idx + 1 :])
    return None


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build Sculta 3D assets (.glb / preview .png / blueprint .svg) for Remotion."
    )
    parser.add_argument("--input", default="", help="Path to .sculta script file")
    parser.add_argument(
        "--out-glb", default="", help="Output mesh path (e.g. public/models/hero.glb)"
    )
    parser.add_argument(
        "--preview", default="", help="Output studio preview PNG (e.g. build/3d_preview/hero_quad.png)"
    )
    parser.add_argument(
        "--draw", default="", help="Optional orthographic blueprint SVG (e.g. public/assets/blueprints/hero.svg)"
    )
    parser.add_argument(
        "--view",
        choices=["quad", "front", "back", "right", "left", "top", "iso"],
        default="quad",
        help="Preview camera angle (default: quad)",
    )
    parser.add_argument("--size", type=int, default=768, help="Preview PNG size in pixels (default: 768)")
    parser.add_argument(
        "--unit",
        choices=["m", "cm", "mm", "um", "in", "ft"],
        default="m",
        help="Model unit (default: m)",
    )
    parser.add_argument(
        "--no-scene",
        action="store_true",
        help="Export only the last-modified part instead of the full --scene assembly",
    )
    parser.add_argument(
        "--no-strict", action="store_true", help="Disable strict watertight manifold check"
    )
    parser.add_argument(
        "--no-critique", action="store_true", help="Skip Sculta deterministic craftsmanship lint"
    )
    parser.add_argument(
        "--manifest",
        default="build/3d_preview/sculta_manifest.json",
        help="Manifest & cache JSON path (default: build/3d_preview/sculta_manifest.json)",
    )
    parser.add_argument("--force", action="store_true", help="Bypass incremental cache and rebuild")
    parser.add_argument(
        "--spec",
        nargs="?",
        const="__ALL__",
        default="",
        help="Print live Sculta-Pipe grammar (optional topic: deform|curves|uv|remesh|scene) and exit",
    )
    parser.add_argument("--health-only", action="store_true", help="Check sculta availability and exit")
    args = parser.parse_args()

    base_cmd = resolve_sculta_cmd()

    if args.health_only:
        proc = subprocess.run(base_cmd + ["--version"], capture_output=True, text=True, check=False)
        if proc.returncode != 0:
            sys.exit(f"FAIL: sculta health check failed: {proc.stderr.strip() or proc.stdout.strip()}")
        print(f"OK: {proc.stdout.strip()} (cmd: {' '.join(base_cmd)})")
        return

    if args.spec:
        spec_cmd = base_cmd + ["spec"]
        if args.spec != "__ALL__":
            spec_cmd += ["--topic", args.spec]
        proc = subprocess.run(spec_cmd, check=False)
        sys.exit(proc.returncode)

    if not args.input:
        sys.exit("Error: --input <file.sculta> is required (or pass --spec / --health-only).")

    input_path = Path(args.input).resolve()
    if not input_path.is_file():
        sys.exit(f"Error: .sculta file not found: {input_path}")

    stem = input_path.stem
    out_glb = Path(args.out_glb).resolve() if args.out_glb else Path(f"public/models/{stem}.glb").resolve()
    preview_png = (
        Path(args.preview).resolve()
        if args.preview
        else Path(f"build/3d_preview/{stem}_{args.view}.png").resolve()
    )
    draw_svg = Path(args.draw).resolve() if args.draw else None
    manifest_path = Path(args.manifest).resolve()

    out_glb.parent.mkdir(parents=True, exist_ok=True)
    preview_png.parent.mkdir(parents=True, exist_ok=True)
    if draw_svg:
        draw_svg.parent.mkdir(parents=True, exist_ok=True)
    manifest_path.parent.mkdir(parents=True, exist_ok=True)

    source_text = input_path.read_text(encoding="utf-8")
    options = {
        "scene": not args.no_scene,
        "unit": args.unit,
        "strict": not args.no_strict,
        "critique": not args.no_critique,
        "view": args.view,
        "size": args.size,
        "out_glb": str(out_glb),
        "preview": str(preview_png),
        "draw": str(draw_svg) if draw_svg else None,
    }
    cache_hash = compute_hash(source_text, options)

    manifest_data: dict[str, Any] = {"models": {}}
    if manifest_path.is_file():
        try:
            manifest_data = json.loads(manifest_path.read_text(encoding="utf-8"))
            if "models" not in manifest_data or not isinstance(manifest_data["models"], dict):
                manifest_data = {"models": {}}
        except Exception:
            manifest_data = {"models": {}}

    cached = manifest_data["models"].get(stem)
    outputs_exist = (
        out_glb.is_file()
        and out_glb.stat().st_size > 0
        and preview_png.is_file()
        and preview_png.stat().st_size > 0
        and (draw_svg is None or (draw_svg.is_file() and draw_svg.stat().st_size > 0))
    )
    if not args.force and cached and cached.get("cache_hash") == cache_hash and outputs_exist:
        print(f"CACHE HIT `{stem}` (0.0s) -> {out_glb} | staticFile: {cached.get('static_glb_path')}")
        return

    cmd = base_cmd + ["eval"]
    if not args.no_scene:
        cmd.append("--scene")
    cmd += [
        "--unit",
        args.unit,
        "--strict" if not args.no_strict else "--no-strict",
        "--out",
        str(out_glb),
        "--render",
        str(preview_png),
        "--view",
        args.view,
        "--size",
        str(args.size),
        "--json",
    ]
    if not args.no_critique:
        cmd.append("--critique")
    if draw_svg:
        cmd += ["--draw", str(draw_svg)]
    cmd.append(str(input_path))

    t0 = time.perf_counter()
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    elapsed = round(time.perf_counter() - t0, 2)

    if proc.returncode != 0:
        sys.stderr.write(proc.stdout)
        sys.stderr.write(proc.stderr)
        sys.exit(f"Error: sculta eval failed (exit {proc.returncode}) on {input_path}")

    observation: Any = None
    raw_out = proc.stdout.strip()
    if raw_out:
        try:
            observation = json.loads(raw_out)
        except json.JSONDecodeError:
            observation = raw_out

    record = {
        "name": stem,
        "source": str(input_path),
        "glb": str(out_glb),
        "static_glb_path": to_static_file_path(out_glb),
        "preview_png": str(preview_png),
        "static_preview_path": to_static_file_path(preview_png),
        "blueprint_svg": str(draw_svg) if draw_svg else None,
        "static_blueprint_path": to_static_file_path(draw_svg),
        "unit": args.unit,
        "scene": not args.no_scene,
        "cache_hash": cache_hash,
        "build_sec": elapsed,
        "observation": observation,
    }
    manifest_data["models"][stem] = record
    manifest_path.write_text(json.dumps(manifest_data, indent=2, ensure_ascii=False), encoding="utf-8")

    print(
        f"BUILT `{stem}` in {elapsed}s -> {out_glb.name} ({out_glb.stat().st_size} bytes) "
        f"| preview: {preview_png.name}"
        + (f" | blueprint: {draw_svg.name}" if draw_svg else "")
        + (f" | staticFile('{record['static_glb_path']}')" if record["static_glb_path"] else "")
    )


if __name__ == "__main__":
    main()
