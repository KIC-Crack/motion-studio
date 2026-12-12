#!/usr/bin/env python3
"""Unified fast TTS generator for motion-studio (Draft -> Final two-stage pipeline).

Features:
  - Draft mode (--mode draft): Free, ultra-fast concurrent `edge-tts` (2-4s for full video).
  - Final mode (--mode final): High-quality cloud APIs (`minimax`, `doubao`, `qwen`) or
    local/compatible endpoints (`voicestudio`, `openai-compat`).
  - Identical output filenames (`<id>.mp3` by default) across Draft and Final so Remotion
    JSX needs zero path changes when upgrading to Final audio.
  - SHA-256 incremental cache: skips unchanged lines (0s) when re-running after copy edits.
  - Concurrent synthesis (--workers) + automatic `ffprobe` duration & Remotion frame math.
"""

from __future__ import annotations

import argparse
import asyncio
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path
from typing import Any


PROVIDERS = ("edge", "minimax", "doubao", "qwen", "voicestudio", "openai-compat")


def compute_cache_hash(
    provider: str,
    model: str,
    voice: str,
    text: str,
    fmt: str,
    extra: dict[str, Any] | None,
) -> str:
    payload = {
        "provider": provider,
        "model": model,
        "voice": voice,
        "text": text,
        "format": fmt,
        "extra": extra or {},
    }
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def load_existing_cache(manifest_path: Path) -> dict[str, dict[str, Any]]:
    if not manifest_path.is_file():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
        cache: dict[str, dict[str, Any]] = {}
        for line in data.get("lines", []):
            line_id = line.get("id")
            if line_id:
                cache[line_id] = line
        return cache
    except Exception:
        return {}


def transcode_audio_if_needed(src_bytes: bytes, src_ext: str, dst_path: Path, target_fmt: str) -> None:
    src_ext_clean = src_ext.lower().lstrip(".")
    target_clean = target_fmt.lower().lstrip(".")
    if src_ext_clean == target_clean:
        dst_path.write_bytes(src_bytes)
        return

    ffmpeg = shutil.which("ffmpeg") or shutil.which("ffmpeg.exe")
    if not ffmpeg:
        sys.exit(
            f"Error: Provider returned `{src_ext_clean}` audio but target format is `{target_clean}`, "
            "and `ffmpeg` is not found on PATH for transcoding."
        )

    with tempfile.NamedTemporaryFile(suffix=f".{src_ext_clean}", delete=False) as tmp:
        tmp.write(src_bytes)
        tmp_path = Path(tmp.name)
    try:
        cmd = [ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", str(tmp_path)]
        if target_clean == "mp3":
            cmd += ["-c:a", "libmp3lame", "-b:a", "192k"]
        elif target_clean == "wav":
            cmd += ["-c:a", "pcm_s16le", "-ar", "48000"]
        cmd.append(str(dst_path))
        subprocess.run(cmd, check=True)
    finally:
        tmp_path.unlink(missing_ok=True)


def measure_duration(audio_file: Path) -> float | None:
    ffprobe = shutil.which("ffprobe") or shutil.which("ffprobe.exe")
    if not ffprobe:
        return None
    cmd = [
        ffprobe,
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


# ---------------------------------------------------------------------------
# Provider backends
# ---------------------------------------------------------------------------

def find_edge_tts_cli() -> str | None:
    return shutil.which("edge-tts") or shutil.which("edge-tts.exe")


def synthesize_edge(
    text: str,
    voice: str,
    target_fmt: str,
    out_path: Path,
    extra: dict[str, Any] | None = None,
) -> None:
    extra = extra or {}
    rate = str(extra.get("rate", "+0%"))
    volume = str(extra.get("volume", "+0%"))
    pitch = str(extra.get("pitch", "+0Hz"))

    try:
        import edge_tts  # type: ignore

        async def _run(dst: Path) -> None:
            comm = edge_tts.Communicate(text=text, voice=voice, rate=rate, volume=volume, pitch=pitch)
            await comm.save(str(dst))

        def _synth_to_mp3(dst: Path) -> None:
            asyncio.run(_run(dst))
    except ImportError:
        cli = find_edge_tts_cli()
        if not cli:
            sys.exit(
                "Error: `edge-tts` is not installed (neither Python module nor `edge-tts` CLI on PATH). "
                "Run: pip install edge-tts"
            )

        def _synth_to_mp3(dst: Path) -> None:
            cmd = [
                cli,
                "--voice",
                voice,
                f"--rate={rate}",
                f"--volume={volume}",
                f"--pitch={pitch}",
                "--text",
                text,
                "--write-media",
                str(dst),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)

    if target_fmt.lower() == "mp3":
        _synth_to_mp3(out_path)
    else:
        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
            tmp_mp3 = Path(tmp.name)
        try:
            _synth_to_mp3(tmp_mp3)
            transcode_audio_if_needed(tmp_mp3.read_bytes(), "mp3", out_path, target_fmt)
        finally:
            tmp_mp3.unlink(missing_ok=True)


def synthesize_minimax(
    text: str,
    voice: str,
    model: str,
    target_fmt: str,
    out_path: Path,
    extra: dict[str, Any] | None = None,
) -> None:
    api_key = os.environ.get("MINIMAX_API_KEY", "").strip()
    if not api_key:
        sys.exit("Error: MINIMAX_API_KEY environment variable is required for provider `minimax`.")

    base_url = os.environ.get("MINIMAX_BASE_URL", "https://api.minimaxi.com").rstrip("/")
    url = f"{base_url}/v1/t2a_v2"
    group_id = os.environ.get("MINIMAX_GROUP_ID", "").strip()
    if group_id:
        url = f"{url}?GroupId={group_id}"

    extra = extra or {}
    api_fmt = "mp3" if target_fmt.lower() == "mp3" else "wav"
    voice_setting: dict[str, Any] = {
        "voice_id": voice,
        "speed": float(extra.get("speed", 1.0)),
        "vol": float(extra.get("vol", 1.0)),
        "pitch": int(extra.get("pitch", 0)),
    }
    if extra.get("emotion"):
        voice_setting["emotion"] = extra["emotion"]

    payload: dict[str, Any] = {
        "model": model,
        "text": text,
        "stream": False,
        "voice_setting": voice_setting,
        "audio_setting": {
            "sample_rate": int(extra.get("sample_rate", 32000)),
            "bitrate": int(extra.get("bitrate", 128000)),
            "format": api_fmt,
            "channel": 1,
        },
        "output_format": "hex",
    }
    if extra.get("language_boost"):
        payload["language_boost"] = extra["language_boost"]

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: MiniMax TTS HTTP {exc.code}: {detail}")

    base_resp = data.get("base_resp", {})
    if base_resp.get("status_code", 0) != 0:
        sys.exit(f"Error: MiniMax TTS failed: {base_resp}")

    hex_audio = (data.get("data") or {}).get("audio", "")
    if not hex_audio:
        sys.exit(f"Error: MiniMax TTS returned empty audio payload: {data}")
    raw_bytes = bytes.fromhex(hex_audio)
    transcode_audio_if_needed(raw_bytes, api_fmt, out_path, target_fmt)


def synthesize_doubao(
    text: str,
    voice: str,
    target_fmt: str,
    out_path: Path,
    extra: dict[str, Any] | None = None,
) -> None:
    app_id = os.environ.get("DOUBAO_APP_ID", "").strip()
    token = os.environ.get("DOUBAO_ACCESS_TOKEN", "").strip()
    if not app_id or not token:
        sys.exit(
            "Error: DOUBAO_APP_ID and DOUBAO_ACCESS_TOKEN environment variables are required "
            "for provider `doubao`."
        )

    extra = extra or {}
    cluster = str(extra.get("cluster") or os.environ.get("DOUBAO_CLUSTER", "volcano_tts"))
    url = os.environ.get("DOUBAO_BASE_URL", "https://openspeech.bytedance.com/api/v1/tts")
    encoding = "mp3" if target_fmt.lower() == "mp3" else "wav"

    audio_cfg: dict[str, Any] = {
        "voice_type": voice,
        "encoding": encoding,
        "speed_ratio": float(extra.get("speed_ratio", extra.get("speed", 1.0))),
        "volume_ratio": float(extra.get("volume_ratio", 1.0)),
        "pitch_ratio": float(extra.get("pitch_ratio", 1.0)),
    }
    if extra.get("emotion"):
        audio_cfg["emotion"] = extra["emotion"]

    payload = {
        "app": {
            "appid": app_id,
            "token": token,
            "cluster": cluster,
        },
        "user": {"uid": str(extra.get("uid", "motion-studio"))},
        "audio": audio_cfg,
        "request": {
            "reqid": str(uuid.uuid4()),
            "text": text,
            "text_type": str(extra.get("text_type", "plain")),
            "operation": "query",
        },
    }

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer;{token}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: Doubao TTS HTTP {exc.code}: {detail}")

    if data.get("code") != 3000:
        sys.exit(f"Error: Doubao TTS failed: code={data.get('code')} message={data.get('message')}")

    b64_audio = data.get("data", "")
    if not b64_audio:
        sys.exit("Error: Doubao TTS returned empty audio data.")
    raw_bytes = base64.b64decode(b64_audio)
    transcode_audio_if_needed(raw_bytes, encoding, out_path, target_fmt)


def synthesize_qwen(
    text: str,
    voice: str,
    model: str,
    target_fmt: str,
    out_path: Path,
    extra: dict[str, Any] | None = None,
) -> None:
    api_key = os.environ.get("DASHSCOPE_API_KEY", "").strip()
    if not api_key:
        sys.exit("Error: DASHSCOPE_API_KEY environment variable is required for provider `qwen`.")

    base_url = os.environ.get(
        "DASHSCOPE_BASE_URL",
        "https://dashscope.aliyuncs.com/api/v1/services/aigc/multimodal-generation/generation",
    )
    extra = extra or {}
    input_obj: dict[str, Any] = {
        "text": text,
        "voice": voice,
        "language_type": str(extra.get("language_type", "Auto")),
    }
    if extra.get("instructions") or extra.get("instruct"):
        input_obj["instructions"] = extra.get("instructions") or extra.get("instruct")

    payload = {
        "model": model,
        "input": input_obj,
    }

    req = urllib.request.Request(
        base_url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: DashScope Qwen3-TTS HTTP {exc.code}: {detail}")

    audio_obj = (data.get("output") or {}).get("audio") or {}
    audio_url = audio_obj.get("url") or audio_obj.get("audio_url")
    b64_data = audio_obj.get("data")

    if audio_url:
        with urllib.request.urlopen(audio_url, timeout=120) as dl:
            raw_bytes = dl.read()
        src_ext = "wav" if ".wav" in audio_url.lower() else "mp3"
    elif b64_data:
        raw_bytes = base64.b64decode(b64_data)
        src_ext = "wav"
    else:
        sys.exit(f"Error: DashScope Qwen3-TTS returned no audio URL/data: {data}")

    transcode_audio_if_needed(raw_bytes, src_ext, out_path, target_fmt)


def synthesize_openai_compat(
    text: str,
    voice: str,
    model: str,
    target_fmt: str,
    out_path: Path,
    base_url: str,
    api_key: str,
    extra: dict[str, Any] | None = None,
) -> None:
    url = f"{base_url.rstrip('/')}/v1/audio/speech"
    api_fmt = target_fmt.lower()
    payload: dict[str, Any] = {
        "model": model,
        "voice": voice,
        "input": text,
        "response_format": api_fmt,
    }
    if extra:
        payload.update(extra)

    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            raw_bytes = resp.read()
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        sys.exit(f"Error: OpenAI-compat/VoiceStudio TTS HTTP {exc.code} at {url}: {detail}")

    out_path.write_bytes(raw_bytes)


def default_model_for(provider: str) -> str:
    defaults = {
        "edge": "edge-tts",
        "minimax": os.environ.get("MINIMAX_TTS_MODEL", "speech-02-turbo"),
        "doubao": "doubao-tts",
        "qwen": os.environ.get("QWEN_TTS_MODEL", "qwen3-tts-flash"),
        "voicestudio": os.environ.get("VOICE_STUDIO_MODEL", "k2-fsa/OmniVoice"),
        "openai-compat": os.environ.get("OPENAI_TTS_MODEL", "gpt-4o-mini-tts"),
    }
    return defaults[provider]


def default_voice_for(provider: str) -> str:
    defaults = {
        "edge": os.environ.get("EDGE_TTS_VOICE", "zh-CN-YunxiNeural"),
        "minimax": os.environ.get("MINIMAX_TTS_VOICE", "male-qn-jingying"),
        "doubao": os.environ.get("DOUBAO_TTS_VOICE", "zh_male_M392_conversation_wvae_bigtts"),
        "qwen": os.environ.get("QWEN_TTS_VOICE", "Ethan"),
        "voicestudio": os.environ.get("VOICE_STUDIO_VOICE", ""),
        "openai-compat": os.environ.get("OPENAI_TTS_VOICE", "alloy"),
    }
    return defaults[provider]


def check_provider_health(provider: str, base_url: str) -> None:
    if provider == "edge":
        try:
            import edge_tts  # noqa: F401

            print("OK: provider `edge` is ready (Python edge_tts module).")
        except ImportError:
            cli = find_edge_tts_cli()
            if not cli:
                sys.exit("FAIL: `edge-tts` is not installed. Run: pip install edge-tts")
            print(f"OK: provider `edge` is ready (CLI: {cli}).")
    elif provider == "minimax":
        if not os.environ.get("MINIMAX_API_KEY"):
            sys.exit("FAIL: MINIMAX_API_KEY is not set.")
        print("OK: provider `minimax` env MINIMAX_API_KEY is set.")
    elif provider == "doubao":
        if not os.environ.get("DOUBAO_APP_ID") or not os.environ.get("DOUBAO_ACCESS_TOKEN"):
            sys.exit("FAIL: DOUBAO_APP_ID and/or DOUBAO_ACCESS_TOKEN is not set.")
        print("OK: provider `doubao` env vars are set.")
    elif provider == "qwen":
        if not os.environ.get("DASHSCOPE_API_KEY"):
            sys.exit("FAIL: DASHSCOPE_API_KEY is not set.")
        print("OK: provider `qwen` env DASHSCOPE_API_KEY is set.")
    elif provider == "voicestudio":
        url = f"{base_url.rstrip('/')}/openapi.json"
        try:
            with urllib.request.urlopen(urllib.request.Request(url, method="GET"), timeout=5) as resp:
                if resp.status >= 400:
                    sys.exit(f"FAIL: Voice Studio health check returned HTTP {resp.status}")
        except urllib.error.URLError as exc:
            sys.exit(f"FAIL: Cannot reach Voice Studio at {base_url} ({exc})")
        print(f"OK: provider `voicestudio` is reachable at {base_url}.")
    elif provider == "openai-compat":
        if not os.environ.get("OPENAI_API_KEY") and base_url == "https://api.openai.com":
            sys.exit("FAIL: OPENAI_API_KEY is not set.")
        print(f"OK: provider `openai-compat` configured ({base_url}).")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Fast Draft/Final TTS generator with incremental cache and Remotion frame manifest."
    )
    parser.add_argument("--script", default="", help="Path to audio/vo_script.json")
    parser.add_argument("--out-dir", default="public/audio/vo", help="Output directory (default: public/audio/vo)")
    parser.add_argument(
        "--mode",
        choices=["draft", "final"],
        default="draft",
        help="draft -> defaults to free fast `edge`; final -> defaults to cloud provider",
    )
    parser.add_argument(
        "--provider",
        choices=PROVIDERS,
        default="",
        help="Explicit TTS provider (overrides --mode default and vo_script.json)",
    )
    parser.add_argument("--model", default="", help="Override model ID")
    parser.add_argument("--voice", default="", help="Override voice / profile ID")
    parser.add_argument("--format", default="", help="Output audio format: mp3 (default) or wav")
    parser.add_argument("--fps", type=float, default=30.0, help="Remotion FPS for frame math (default: 30)")
    parser.add_argument(
        "--workers",
        type=int,
        default=0,
        help="Concurrent workers (default: 6 for edge/cloud, 1 for local voicestudio)",
    )
    parser.add_argument(
        "--base-url",
        default="",
        help="Override base URL for `voicestudio` (default http://localhost:3900) or `openai-compat`",
    )
    parser.add_argument("--api-key", default="", help="Override API key for `voicestudio`/`openai-compat`")
    parser.add_argument("--force", action="store_true", help="Ignore cache and regenerate all lines")
    parser.add_argument("--health-only", action="store_true", help="Check provider readiness and exit")
    args = parser.parse_args()

    spec: dict[str, Any] = {}
    if args.script:
        script_path = Path(args.script).resolve()
        if not script_path.is_file():
            sys.exit(f"Error: VO script file not found: {script_path}")
        spec = json.loads(script_path.read_text(encoding="utf-8"))

    # Resolve provider priority: CLI --provider > mode-specific config > env > mode default
    if args.provider:
        provider = args.provider
    elif args.mode == "draft":
        provider = spec.get("draft_provider") or "edge"
    else:
        provider = (
            spec.get("final_provider")
            or spec.get("provider")
            or os.environ.get("MOTION_STUDIO_FINAL_TTS_PROVIDER")
            or "minimax"
        )
    if provider not in PROVIDERS:
        sys.exit(f"Error: unsupported provider `{provider}`. Choose from {PROVIDERS}.")

    base_url = (
        args.base_url
        or (
            os.environ.get("VOICE_STUDIO_URL", "http://localhost:3900")
            if provider == "voicestudio"
            else os.environ.get("OPENAI_TTS_BASE_URL", "https://api.openai.com")
        )
    )
    api_key = (
        args.api_key
        or (
            os.environ.get("VOICE_STUDIO_API_KEY", "local")
            if provider == "voicestudio"
            else os.environ.get("OPENAI_API_KEY", "local")
        )
    )

    if args.health_only:
        check_provider_health(provider, base_url)
        return

    if not args.script:
        sys.exit("Error: --script is required unless --health-only is passed.")

    check_provider_health(provider, base_url)

    mode_key = "draft" if args.mode == "draft" else "final"
    mode_cfg = spec.get(mode_key) if isinstance(spec.get(mode_key), dict) else {}

    default_model = (
        args.model
        or mode_cfg.get("model")
        or (spec.get("model") if args.mode == "final" else "")
        or default_model_for(provider)
    )
    default_voice = (
        args.voice
        or mode_cfg.get("voice")
        or (spec.get("voice") if args.mode == "final" else "")
        or default_voice_for(provider)
    )
    if not default_voice:
        sys.exit(f"Error: No voice specified for provider `{provider}` (pass --voice or configure in vo_script.json).")

    fmt = (args.format or spec.get("response_format") or "mp3").lower().lstrip(".")
    out_dir = Path(args.out_dir).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    manifest_path = out_dir / "vo_manifest.json"
    existing_cache = {} if args.force else load_existing_cache(manifest_path)

    lines = spec.get("lines", [])
    if not lines:
        sys.exit("Error: vo_script.json contains no `lines`.")

    workers = args.workers or (1 if provider == "voicestudio" else min(6, max(1, len(lines))))

    t0 = time.perf_counter()

    def process_line(idx: int, item: dict[str, Any]) -> tuple[int, dict[str, Any], bool]:
        line_id = str(item.get("id") or f"line_{idx:02d}")
        text = str(item["text"])
        if args.mode == "draft":
            line_voice = str(item.get("draft_voice") or default_voice)
            line_model = str(item.get("draft_model") or default_model)
        else:
            line_voice = str(item.get("final_voice") or item.get("voice") or default_voice)
            line_model = str(item.get("final_model") or item.get("model") or default_model)

        extra = dict(mode_cfg.get("extra") or {})
        if args.mode == "final" and isinstance(item.get("extra"), dict):
            extra.update(item["extra"])
        mode_extra = item.get(f"{mode_key}_extra")
        if isinstance(mode_extra, dict):
            extra.update(mode_extra)
        out_file = out_dir / f"{line_id}.{fmt}"
        cache_hash = compute_cache_hash(provider, line_model, line_voice, text, fmt, extra)

        cached = existing_cache.get(line_id)
        if (
            cached
            and cached.get("cache_hash") == cache_hash
            and out_file.is_file()
            and out_file.stat().st_size > 0
        ):
            duration = cached.get("duration_sec") or measure_duration(out_file)
            return idx, {
                "id": line_id,
                "file": str(out_file),
                "text": text,
                "voice": line_voice,
                "model": line_model,
                "cache_hash": cache_hash,
                "duration_sec": duration,
                "item": item,
            }, True

        if provider == "edge":
            synthesize_edge(text, line_voice, fmt, out_file, extra)
        elif provider == "minimax":
            synthesize_minimax(text, line_voice, line_model, fmt, out_file, extra)
        elif provider == "doubao":
            synthesize_doubao(text, line_voice, fmt, out_file, extra)
        elif provider == "qwen":
            synthesize_qwen(text, line_voice, line_model, fmt, out_file, extra)
        else:
            synthesize_openai_compat(text, line_voice, line_model, fmt, out_file, base_url, api_key, extra)

        duration = measure_duration(out_file)
        return idx, {
            "id": line_id,
            "file": str(out_file),
            "text": text,
            "voice": line_voice,
            "model": line_model,
            "cache_hash": cache_hash,
            "duration_sec": duration,
            "item": item,
        }, False

    results: dict[int, dict[str, Any]] = {}
    cached_hits = 0
    generated_count = 0

    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {pool.submit(process_line, idx, item): idx for idx, item in enumerate(lines, start=1)}
        for fut in as_completed(futures):
            idx, rec, was_cached = fut.result()
            results[idx] = rec
            if was_cached:
                cached_hits += 1
                print(f"[{idx}/{len(lines)}] CACHE HIT {rec['id']} ({rec['duration_sec']}s)")
            else:
                generated_count += 1
                print(
                    f"[{idx}/{len(lines)}] SYNTH {rec['id']} via {provider} "
                    f"({rec['voice']}, {rec['duration_sec']}s)"
                )

    manifest_lines = []
    total_duration = 0.0
    cursor_sec = 0.0

    for idx in range(1, len(lines) + 1):
        rec = results[idx]
        item = rec["item"]
        out_file = Path(rec["file"])
        pause_after = float(item.get("pause_after_sec", 0.4))
        duration = rec["duration_sec"]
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
                "id": rec["id"],
                "file": str(out_file),
                "static_file_path": static_rel,
                "beat_start": item.get("beat_start"),
                "pause_after_sec": pause_after,
                "suggested_start_sec": suggested_start,
                "suggested_end_sec": suggested_end,
                "suggested_start_frame": suggested_start_frame,
                "suggested_end_frame": suggested_end_frame,
                "text": rec["text"],
                "voice": rec["voice"],
                "model": rec["model"],
                "duration_sec": duration,
                "duration_frames": duration_frames,
                "cache_hash": rec["cache_hash"],
            }
        )

    elapsed = round(time.perf_counter() - t0, 2)
    manifest = {
        "mode": args.mode,
        "provider": provider,
        "format": fmt,
        "fps": args.fps,
        "total_vo_duration": round(total_duration, 3),
        "suggested_timeline_duration": round(cursor_sec, 3),
        "suggested_timeline_frames": int(round(cursor_sec * args.fps)),
        "lines": manifest_lines,
    }
    manifest_path.write_text(json.dumps(manifest, indent=2, ensure_ascii=False), encoding="utf-8")
    print(
        f"Done in {elapsed}s [{args.mode}/{provider}]: "
        f"{generated_count} synthesized, {cached_hits} cached -> {manifest_path} "
        f"(VO: {manifest['total_vo_duration']}s, timeline: {manifest['suggested_timeline_duration']}s)"
    )


if __name__ == "__main__":
    main()
