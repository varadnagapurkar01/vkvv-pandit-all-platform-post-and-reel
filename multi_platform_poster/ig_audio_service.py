"""
Instagram Audio Repository Search & FFmpeg Image-to-Music-Video Builder.
Uses Meta Graph API (/ig_audio) to search Instagram's official music catalog
and FFmpeg to cleanly mux selected photos + audio into a universal 9:16 MP4.
"""

import os
import re
import time
import shutil
import tempfile
import subprocess
from pathlib import Path
from urllib.parse import urlparse

import requests
from PIL import Image, ImageOps, ImageFilter, ImageEnhance

from .config import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID

GRAPH_API_VERSION = "v21.0"
AUDIO_CACHE_DIR = Path(__file__).resolve().parent.parent / "uploaded_dashboard_images" / "audio_cache"
VIDEO_TEMP_DIR = Path(__file__).resolve().parent.parent / "uploaded_dashboard_images" / "generated_videos"


def find_ffmpeg() -> str:
    """Locate ffmpeg executable from PATH or known WinGet install directory."""
    exe = shutil.which("ffmpeg")
    if exe:
        return exe

    winget_root = Path.home() / "AppData" / "Local" / "Microsoft" / "WinGet" / "Packages"
    if winget_root.exists():
        for candidate in winget_root.rglob("ffmpeg.exe"):
            return str(candidate)

    raise FileNotFoundError(
        "FFmpeg executable not found. Please install FFmpeg or add it to PATH."
    )


def _format_duration(duration_ms: int | None) -> str:
    if not duration_ms:
        return "0:00"
    total_secs = max(0, int(round(duration_ms / 1000)))
    mins, secs = divmod(total_secs, 60)
    return f"{mins}:{secs:02d}"


def search_ig_audio(query: str = "", audio_type: str = "music") -> dict:
    """
    Search Instagram's official Audio Repo (/ig_audio).
    If query is empty, returns Instagram's trending audio tracks.
    """
    if not META_ACCESS_TOKEN or not INSTAGRAM_ACCOUNT_ID:
        return {
            "success": False,
            "error": "Instagram credentials (META_ACCESS_TOKEN / INSTAGRAM_ACCOUNT_ID) missing.",
            "tracks": [],
        }

    url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/ig_audio"
    params = {
        "audio_type": audio_type if audio_type in ("music", "original_sound") else "music",
        "user_id": INSTAGRAM_ACCOUNT_ID,
        "access_token": META_ACCESS_TOKEN,
    }
    clean_query = (query or "").strip()
    if clean_query:
        params["search_query"] = clean_query

    try:
        res = requests.get(url, params=params, timeout=15)
        data = res.json()
        if res.status_code != 200 or "error" in data:
            err_msg = data.get("error", {}).get("message", str(data))
            return {"success": False, "error": err_msg, "tracks": []}

        raw_tracks = data.get("audio", [])
        tracks = []
        for item in raw_tracks:
            download_url = item.get("download_url")
            audio_id = str(item.get("audio_id", "")).strip()
            if not audio_id or not download_url:
                continue
            duration_ms = item.get("duration_in_ms") or 0
            tracks.append({
                "audio_id": audio_id,
                "title": item.get("title") or "Untitled Track",
                "artist": item.get("display_artist") or "Instagram Audio",
                "duration_ms": duration_ms,
                "duration_label": _format_duration(duration_ms),
                "cover_url": item.get("cover_artwork_thumbnail_uri") or "",
                "audio_type": item.get("audio_type") or audio_type,
                "download_url": download_url,
            })

        return {"success": True, "tracks": tracks}
    except Exception as e:
        return {"success": False, "error": str(e), "tracks": []}


def download_ig_audio(download_url: str, audio_id: str) -> str:
    """
    Download an Instagram audio stream (.mp4 AAC) to local cache and return file path.
    """
    if not download_url:
        raise ValueError("Selected song does not have a download URL.")

    AUDIO_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    safe_id = re.sub(r"[^a-zA-Z0-9_-]", "", str(audio_id)) or str(int(time.time()))
    dest = AUDIO_CACHE_DIR / f"ig_audio_{safe_id}.mp4"

    # Refresh cache if missing or stale (> 12 hours)
    if dest.exists() and dest.stat().st_size > 1024 and (time.time() - dest.stat().st_mtime) < 43200:
        return str(dest)

    res = requests.get(download_url, timeout=30)
    if res.status_code != 200 or len(res.content) < 1024:
        raise RuntimeError(f"Failed to download Instagram audio stream (HTTP {res.status_code}).")

    dest.write_bytes(res.content)
    return str(dest)


def _render_vertical_frame(image_path: str, out_path: Path, width: int = 1080, height: int = 1920) -> None:
    """
    Render any photo cleanly onto a 1080x1920 vertical canvas with a blurred
    ambient backdrop so there is zero stretching or awkward cropping.
    """
    with Image.open(image_path) as img:
        img = ImageOps.exif_transpose(img) or img
        if img.mode != "RGB":
            img = img.convert("RGB")

        # Blurred full-bleed backdrop
        bg = ImageOps.fit(img, (width, height), method=Image.Resampling.LANCZOS)
        bg = bg.filter(ImageFilter.GaussianBlur(radius=36))
        bg = ImageEnhance.Brightness(bg).enhance(0.45)

        # Crisp centered foreground photo with safe margins
        fg = ImageOps.contain(img, (width - 60, height - 220), method=Image.Resampling.LANCZOS)
        x = (width - fg.width) // 2
        y = (height - fg.height) // 2
        bg.paste(fg, (x, y))

        bg.save(out_path, format="PNG")


def _probe_audio_duration(ffmpeg_exe: str, audio_path: str) -> float:
    """Determine audio duration in seconds using ffprobe or fallback to 30s."""
    ffprobe_exe = str(Path(ffmpeg_exe).with_name("ffprobe.exe" if os.name == "nt" else "ffprobe"))
    if not Path(ffprobe_exe).exists():
        ffprobe_exe = shutil.which("ffprobe") or ""
    if not ffprobe_exe:
        return 30.0
    try:
        proc = subprocess.run(
            [
                ffprobe_exe,
                "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                audio_path,
            ],
            capture_output=True,
            text=True,
            timeout=10,
        )
        val = float((proc.stdout or "").strip())
        return val if val > 1.0 else 30.0
    except Exception:
        return 30.0


def build_music_video_from_images(
    image_paths: list[str],
    audio_file_path: str,
    target_duration_sec: float | None = None,
) -> str:
    """
    Convert 1 or more images + a downloaded IG audio file into a universal
    9:16 1080x1920 H.264 + AAC MP4 ready for IG Reels, FB Reels, Threads,
    LinkedIn, X, and Pinterest.
    """
    if not image_paths:
        raise ValueError("At least one image is required to build a music video.")
    if not Path(audio_file_path).exists():
        raise FileNotFoundError(f"Audio file not found: {audio_file_path}")

    ffmpeg_exe = find_ffmpeg()
    VIDEO_TEMP_DIR.mkdir(parents=True, exist_ok=True)

    audio_duration = _probe_audio_duration(ffmpeg_exe, audio_file_path)
    if target_duration_sec is None:
        # Single photo -> 15s; multi-photo -> 4s per photo (min 12s, max 30s)
        desired = 15.0 if len(image_paths) == 1 else max(12.0, min(30.0, len(image_paths) * 4.0))
    else:
        desired = float(target_duration_sec)

    final_duration = max(5.0, min(desired, audio_duration))
    fade_out_start = max(0.5, final_duration - 1.2)

    work_dir = Path(tempfile.mkdtemp(prefix="vkvv_vid_"))
    output_path = VIDEO_TEMP_DIR / f"vkvv_music_post_{int(time.time())}.mp4"

    try:
        rendered_frames: list[Path] = []
        for idx, img_p in enumerate(image_paths):
            frame_p = work_dir / f"frame_{idx:03d}.png"
            _render_vertical_frame(img_p, frame_p)
            rendered_frames.append(frame_p)

        audio_filter = f"afade=t=in:st=0:d=0.5,afade=t=out:st={fade_out_start:.2f}:d=1.2"

        if len(rendered_frames) == 1:
            cmd = [
                ffmpeg_exe,
                "-y",
                "-loop", "1",
                "-framerate", "30",
                "-i", str(rendered_frames[0]),
                "-i", str(audio_file_path),
                "-t", f"{final_duration:.2f}",
                "-vf", "scale=1080:1920,format=yuv420p",
                "-af", audio_filter,
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "22",
                "-pix_fmt", "yuv420p",
                "-r", "30",
                "-c:a", "aac",
                "-ar", "48000",
                "-ac", "2",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-shortest",
                str(output_path),
            ]
        else:
            per_image = final_duration / len(rendered_frames)
            concat_file = work_dir / "slides.txt"
            lines = []
            for fp in rendered_frames:
                escaped = fp.as_posix().replace("'", "'\\''")
                lines.append(f"file '{escaped}'")
                lines.append(f"duration {per_image:.3f}")
            # Concat demuxer requires the last file repeated without duration
            last_escaped = rendered_frames[-1].as_posix().replace("'", "'\\''")
            lines.append(f"file '{last_escaped}'")
            concat_file.write_text("\n".join(lines), encoding="utf-8")

            cmd = [
                ffmpeg_exe,
                "-y",
                "-f", "concat",
                "-safe", "0",
                "-i", str(concat_file),
                "-i", str(audio_file_path),
                "-t", f"{final_duration:.2f}",
                "-vf", "fps=30,scale=1080:1920,format=yuv420p",
                "-af", audio_filter,
                "-c:v", "libx264",
                "-preset", "veryfast",
                "-crf", "22",
                "-pix_fmt", "yuv420p",
                "-r", "30",
                "-c:a", "aac",
                "-ar", "48000",
                "-ac", "2",
                "-b:a", "192k",
                "-movflags", "+faststart",
                "-shortest",
                str(output_path),
            ]

        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
        if proc.returncode != 0 or not output_path.exists() or output_path.stat().st_size < 1024:
            raise RuntimeError(f"FFmpeg failed: {proc.stderr[-600:] if proc.stderr else 'Unknown error'}")

        return str(output_path)
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
