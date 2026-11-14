"""Transcribe the audio of a video/audio file with Groq Whisper (word-level timestamps).

Extracts mono 16 kHz MP3 via ffmpeg, splits long audio into chunks (Groq upload limit),
calls whisper-large-v3 with verbose_json + word/segment timestamps, merges chunks.

Output is ElevenLabs-Scribe-compatible ("words" with type word/spacing, start, end,
speaker_id), so video-use helpers (pack_transcripts.py, render.py) read it as is.

Usage:
    python transcribe.py <media>                       # -> <media_dir>/<stem>.transcript.json/.srt/.txt
    python transcribe.py <media> --language ru
    python transcribe.py <media> --edit-dir <dir>      # -> <dir>/transcripts/<stem>.json (video-use cache)
    python transcribe.py <media> -o out.json --model whisper-large-v3-turbo

Key: GROQ_API_KEY from env, else ~/.claude/secrets/groq.env.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import requests

API_URL = "https://api.groq.com/openai/v1/audio/transcriptions"
KEY_FILE = Path.home() / ".claude" / "secrets" / "groq.env"
CHUNK_SEC = 1200  # 20 min of 16 kHz mono 48 kbps mp3 ~ 7 MB, well under the 25 MB limit


def load_api_key() -> str:
    v = os.environ.get("GROQ_API_KEY", "").strip()
    if v:
        return v
    if KEY_FILE.exists():
        for line in KEY_FILE.read_text(encoding="utf-8").splitlines():
            k, _, val = line.partition("=")
            if k.strip() == "GROQ_API_KEY" and val.strip():
                return val.strip().strip('"').strip("'")
    sys.exit(f"GROQ_API_KEY not found in env or {KEY_FILE}")


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True,
    )
    try:
        return float(out.stdout.strip())
    except ValueError:
        sys.exit(f"ffprobe could not read duration of {path}")


def extract_chunk(src: Path, dest: Path, start: float, dur: float, audio_track: int) -> None:
    cmd = [
        "ffmpeg", "-y", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", str(src),
        "-map", f"0:a:{audio_track}", "-vn", "-ac", "1", "-ar", "16000",
        "-c:a", "libmp3lame", "-b:a", "48k", str(dest),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


def call_groq(audio: Path, key: str, model: str, language: str | None, prompt: str | None) -> dict:
    data = [
        ("model", model),
        ("response_format", "verbose_json"),
        ("temperature", "0"),
        ("timestamp_granularities[]", "word"),
        ("timestamp_granularities[]", "segment"),
    ]
    if language:
        data.append(("language", language))
    if prompt:
        data.append(("prompt", prompt))
    for attempt in range(4):
        with open(audio, "rb") as f:
            resp = requests.post(
                API_URL,
                headers={"Authorization": f"Bearer {key}"},
                files={"file": (audio.name, f, "audio/mpeg")},
                data=data,
                timeout=600,
            )
        if resp.status_code == 200:
            return resp.json()
        if resp.status_code in (429, 500, 502, 503) and attempt < 3:
            wait = float(resp.headers.get("retry-after", 5 * (attempt + 1)))
            print(f"  groq {resp.status_code}, retry in {wait:.0f}s", flush=True)
            time.sleep(wait)
            continue
        raise RuntimeError(f"Groq returned {resp.status_code}: {resp.text[:500]}")
    raise RuntimeError("Groq: retries exhausted")


def to_scribe_words(words: list[dict]) -> list[dict]:
    """Groq words -> Scribe-like list with spacing entries between words."""
    out: list[dict] = []
    prev_end: float | None = None
    for w in words:
        start, end = float(w["start"]), float(w["end"])
        if prev_end is not None and start > prev_end:
            out.append({"text": " ", "start": prev_end, "end": start, "type": "spacing", "speaker_id": "speaker_0"})
        out.append({"text": w["word"].strip(), "start": start, "end": end, "type": "word", "speaker_id": "speaker_0"})
        prev_end = end
    return out


def srt_time(t: float) -> str:
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(segments: list[dict], path: Path) -> None:
    lines = []
    for i, seg in enumerate(segments, 1):
        lines += [str(i), f"{srt_time(seg['start'])} --> {srt_time(seg['end'])}", seg["text"].strip(), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def transcribe(src: Path, key: str, model: str, language: str | None, prompt: str | None, audio_track: int) -> dict:
    total = probe_duration(src)
    raw_words: list[dict] = []
    segments: list[dict] = []
    texts: list[str] = []
    lang = language
    with tempfile.TemporaryDirectory() as tmp:
        start = 0.0
        idx = 0
        while start < total - 0.05:
            dur = min(CHUNK_SEC, total - start)
            chunk = Path(tmp) / f"chunk{idx:03d}.mp3"
            extract_chunk(src, chunk, start, dur, audio_track)
            print(f"  chunk {idx}: {start:.1f}-{start + dur:.1f}s ({chunk.stat().st_size / 1e6:.1f} MB)", flush=True)
            res = call_groq(chunk, key, model, language, prompt)
            lang = lang or res.get("language")
            texts.append(res.get("text", "").strip())
            for w in res.get("words") or []:
                raw_words.append({"word": w["word"], "start": w["start"] + start, "end": w["end"] + start})
            for s in res.get("segments") or []:
                segments.append({"start": s["start"] + start, "end": s["end"] + start, "text": s["text"]})
            start += dur
            idx += 1
    return {
        "source": "groq",
        "model": model,
        "language_code": lang,
        "duration": total,
        "text": " ".join(t for t in texts if t),
        "words": to_scribe_words(raw_words),
        "segments": segments,
    }


def main() -> None:
    ap = argparse.ArgumentParser(description="Transcribe media with Groq Whisper (word timestamps)")
    ap.add_argument("media", type=Path)
    ap.add_argument("-o", "--output", type=Path, default=None, help="JSON path (default: <media_dir>/<stem>.transcript.json)")
    ap.add_argument("--edit-dir", type=Path, default=None, help="video-use mode: write <edit-dir>/transcripts/<stem>.json")
    ap.add_argument("--language", default=None, help="ISO code, e.g. ru / en. Omit to auto-detect")
    ap.add_argument("--model", default="whisper-large-v3", help="whisper-large-v3 (accurate) or whisper-large-v3-turbo (fast)")
    ap.add_argument("--prompt", default=None, help="Spelling hints: names, terms (Claude Code, HyperFrames...)")
    ap.add_argument("--audio-track", type=int, default=0, help="Zero-based audio stream index")
    ap.add_argument("--force", action="store_true", help="Re-transcribe even if output exists")
    args = ap.parse_args()

    src = args.media.resolve()
    if not src.exists():
        sys.exit(f"not found: {src}")

    if args.edit_dir:
        suffix = "" if args.audio_track == 0 else f".track{args.audio_track}"
        out = args.edit_dir.resolve() / "transcripts" / f"{src.stem}{suffix}.json"
    else:
        out = (args.output or src.with_name(f"{src.stem}.transcript.json")).resolve()

    if out.exists() and not args.force:
        print(f"cached: {out}")
        return

    t0 = time.time()
    data = transcribe(src, load_api_key(), args.model, args.language, args.prompt, args.audio_track)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    if not args.edit_dir:
        write_srt(data["segments"], out.with_suffix(".srt"))
        out.with_suffix(".txt").write_text(data["text"], encoding="utf-8")

    n_words = sum(1 for w in data["words"] if w["type"] == "word")
    print(f"saved: {out} ({n_words} words, lang={data['language_code']}, {time.time() - t0:.1f}s)")


if __name__ == "__main__":
    main()
