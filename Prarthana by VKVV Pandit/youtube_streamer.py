#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - YouTube Live Streaming Automation Engine
Automates creation, streaming, completion, and first comment posting for daily prayer broadcasts.
"""

import os
import sys
import time
import shutil
import subprocess
import logging
from datetime import datetime, date, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

from googleapiclient.discovery import build
from googleapiclient.errors import HttpError
from dotenv import load_dotenv

# Ensure local imports work
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from config_loader import load_config, compute_day_number, get_slot_india_time
from auth_setup import get_youtube_credentials
from alerts import notify_all

# Load .env file
load_dotenv(BASE_DIR / ".env")

# Set up logging
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)
LOG_FILE = LOG_DIR / f"stream_{date.today().strftime('%Y%m%d')}.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)
logger = logging.getLogger("PrarthanaStreamer")


def load_template(filename: str, context: dict) -> str:
    """Load a text template and substitute context placeholders."""
    filepath = BASE_DIR / filename
    if not filepath.exists():
        logger.warning(f"Template file {filename} not found. Using default placeholder.")
        return f"{context.get('video_name', 'Prarthana')} - Day {context.get('day', 1)}"

    with open(filepath, "r", encoding="utf-8") as f:
        content = f.read()

    # Replace placeholders
    for k, v in context.items():
        content = content.replace(f"{{{k}}}", str(v))
    return content.strip()


def check_video_codecs(video_path: Path) -> tuple[bool, str, str]:
    """
    Check if video is H.264 and audio is AAC using ffprobe.
    Returns (is_h264_aac, video_codec, audio_codec).
    """
    ffprobe_bin = shutil.which("ffprobe")
    if not ffprobe_bin:
        logger.info("ffprobe not found in PATH; defaulting to safe re-encode mode unless -c copy succeeds.")
        return False, "unknown", "unknown"

    try:
        cmd_v = [ffprobe_bin, "-v", "error", "-select_streams", "v:0",
                 "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)]
        v_codec = subprocess.check_output(cmd_v, text=True, stderr=subprocess.DEVNULL).strip().lower()

        cmd_a = [ffprobe_bin, "-v", "error", "-select_streams", "a:0",
                 "-show_entries", "stream=codec_name", "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)]
        a_codec = subprocess.check_output(cmd_a, text=True, stderr=subprocess.DEVNULL).strip().lower()

        is_ideal = (v_codec in ("h264", "avc1")) and (a_codec == "aac")
        return is_ideal, v_codec, a_codec
    except Exception as e:
        logger.warning(f"Error checking codecs via ffprobe: {e}")
        return False, "unknown", "unknown"


def build_ffmpeg_command(video_path: Path, rtmp_url: str, is_test: bool = False) -> list[str]:
    """
    Builds the ffmpeg streaming command.
    Uses -c copy when file is H.264 + AAC.
    Otherwise re-encodes safely with 1080p H.264, 2-second keyframes, AAC.
    """
    ffmpeg_bin = shutil.which("ffmpeg") or "ffmpeg"
    is_ideal, v_codec, a_codec = check_video_codecs(video_path)

    cmd = [ffmpeg_bin, "-re"]

    # If test mode, stream only first 60 seconds
    if is_test:
        cmd.extend(["-t", "60"])

    cmd.extend(["-i", str(video_path)])

    if is_ideal:
        logger.info(f"Video is optimal ({v_codec} + {a_codec}). Using zero-transcode stream (-c copy).")
        cmd.extend(["-c", "copy"])
    else:
        logger.info(f"Video codecs ({v_codec}/{a_codec}) require safe re-encode (1080p H.264, 2s keyframe, AAC).")
        cmd.extend([
            "-vf", "scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2",
            "-c:v", "libx264",
            "-preset", "veryfast",
            "-b:v", "4500k",
            "-maxrate", "4500k",
            "-bufsize", "9000k",
            "-pix_fmt", "yuv420p",
            "-g", "60",
            "-keyint_min", "60",
            "-c:a", "aac",
            "-b:a", "128k",
            "-ar", "44100"
        ])

    cmd.extend(["-f", "flv", rtmp_url])
    return cmd


class YouTubeStreamManager:
    def __init__(self, config: dict, is_test: bool = False, dry_run: bool = False):
        self.config = config
        self.is_test = is_test
        self.dry_run = dry_run
        self.youtube = None
        self.broadcast_id = None
        self.stream_id = None
        self.rtmp_url = None

    def initialize_api(self):
        """Authenticate with YouTube Data API."""
        if self.dry_run:
            logger.info("[Dry Run] Skipping YouTube API authentication.")
            return

        logger.info("Step 1: Authenticating with YouTube Data API v3...")
        creds = get_youtube_credentials()
        self.youtube = build("youtube", "v3", credentials=creds)
        logger.info("✅ YouTube Data API authenticated.")

    def prepare_metadata(self, slot: dict) -> dict:
        """
        Prepare Title, Description, and First Comment.
        Title format: <video_name> | Day <N> | <DD Mon YYYY> | Prarthana by VKVV Pandit
        NO 'Live' in title.
        """
        video_cfg = self.config.get("video", {})
        video_name = video_cfg.get("video_name", "Ganpati Atharvashirsha")
        start_date = self.config.get("start_date", "2026-11-17")
        today = date.today()
        day_n = compute_day_number(start_date, today)

        # Format: DD Mon YYYY (e.g. 17 Nov 2026)
        formatted_date = today.strftime("%d %b %Y")

        # Title without the word 'Live'
        title = f"{video_name} | Day {day_n} | {formatted_date} | Prarthana by VKVV Pandit"

        context = {
            "day": day_n,
            "date": formatted_date,
            "video_name": video_name,
            "chapters": "00:00 - प्रारंभ व संकल्प\n00:30 - श्री गणपती अथर्वशीर्ष पठण\n05:00 - आरती व सांगता",
            "link": "https://www.youtube.com/@vkvvpandit",
        }

        description = load_template("description.txt", context)
        first_comment = load_template("first_comment.txt", context)

        return {
            "title": title,
            "description": description,
            "first_comment": first_comment,
            "day": day_n,
            "date": formatted_date,
            "video_name": video_name,
        }

    def create_broadcast_and_stream(self, metadata: dict, slot: dict):
        """
        Step 2 & 3: Creates broadcast + stream, binds them.
        Enables auto-start and auto-stop.
        Handles liveStreamingNotEnabled error specifically.
        """
        if self.dry_run:
            logger.info(f"[Dry Run] Prepared Title: {metadata['title']}")
            logger.info(f"[Dry Run] Broadcast Privacy: {'unlisted' if self.is_test else 'public'}")
            logger.info("[Dry Run] RTMP URL: rtmp://a.rtmp.youtube.com/live2/mock-stream-key")
            self.broadcast_id = "mock_broadcast_123"
            self.rtmp_url = "rtmp://a.rtmp.youtube.com/live2/mock-stream-key"
            return

        privacy = "unlisted" if self.is_test else self.config.get("youtube", {}).get("privacy_status", "public")
        category_id = self.config.get("youtube", {}).get("category_id", "22")
        now_iso = datetime.now(timezone.utc).isoformat()

        logger.info(f"Step 2: Creating YouTube Live Broadcast: '{metadata['title']}' (Privacy: {privacy})...")
        try:
            # 1. Create Broadcast
            broadcast_body = {
                "snippet": {
                    "title": metadata["title"],
                    "description": metadata["description"],
                    "scheduledStartTime": now_iso,
                },
                "status": {
                    "privacyStatus": privacy,
                    "selfDeclaredMadeForKids": False,
                },
                "contentDetails": {
                    "enableAutoStart": True,
                    "enableAutoStop": True,
                    "recordFromStart": True,
                    "enableDvr": True,
                }
            }
            broadcast_req = self.youtube.liveBroadcasts().insert(
                part="snippet,status,contentDetails",
                body=broadcast_body
            )
            broadcast_res = broadcast_req.execute()
            self.broadcast_id = broadcast_res["id"]
            logger.info(f"✅ Live Broadcast created with ID: {self.broadcast_id}")

            # 2. Update categoryId on underlying video
            try:
                self.youtube.videos().update(
                    part="snippet",
                    body={
                        "id": self.broadcast_id,
                        "snippet": {
                            "title": metadata["title"],
                            "description": metadata["description"],
                            "categoryId": str(category_id)
                        }
                    }
                ).execute()
                logger.info(f"✅ Video category set to {category_id} and 'not made for kids' declared.")
            except Exception as e:
                logger.warning(f"Could not update categoryId via videos.update (non-critical): {e}")

            # 3. Create Live Stream
            logger.info("Creating RTMP Live Stream ingestion resource...")
            stream_body = {
                "snippet": {
                    "title": f"Stream for {metadata['title']}",
                },
                "cdn": {
                    "frameRate": "variable",
                    "ingestionType": "rtmp",
                    "resolution": "variable",
                }
            }
            stream_req = self.youtube.liveStreams().insert(
                part="snippet,cdn",
                body=stream_body
            )
            stream_res = stream_req.execute()
            self.stream_id = stream_res["id"]

            ingestion_info = stream_res["cdn"]["ingestionInfo"]
            self.rtmp_url = f"{ingestion_info['ingestionAddress']}/{ingestion_info['streamName']}"
            logger.info("✅ Live Stream resource created.")

            # 4. Bind Broadcast to Stream
            logger.info(f"Binding Broadcast {self.broadcast_id} to Stream {self.stream_id}...")
            self.youtube.liveBroadcasts().bind(
                id=self.broadcast_id,
                part="id,contentDetails",
                streamId=self.stream_id
            ).execute()
            logger.info("✅ Broadcast bound to Stream successfully.")

        except HttpError as err:
            err_content = err.content.decode("utf-8", errors="ignore") if hasattr(err, "content") else str(err)
            if "liveStreamingNotEnabled" in err_content or (err.resp.status == 403 and "live" in err_content.lower()):
                msg = "Live not enabled yet, takes up to 24 hours"
                print(f"\n❌ {msg}\n")
                logger.error(msg)
                notify_all("Live Streaming Not Enabled", 
                           "YouTube Live streaming is not enabled on this channel yet.\n"
                           "Google requires up to 24 hours to activate live streaming after requesting.\n"
                           "Once activated, daily streaming will function automatically.")
                raise RuntimeError(msg)
            elif "quotaExceeded" in err_content:
                msg = "YouTube API Quota exceeded for today."
                logger.error(msg)
                notify_all("YouTube Quota Exceeded", msg)
                raise RuntimeError(msg)
            else:
                logger.error(f"YouTube API HttpError: {err}")
                notify_all("YouTube Broadcast Creation Failed", str(err))
                raise

    def stream_video(self, video_path: Path):
        """
        Step 4: Stream video via ffmpeg to RTMP.
        Handles ffmpeg crashes, retry safely without creating duplicate broadcasts.
        """
        if not video_path.exists():
            if self.dry_run:
                logger.info(f"[Dry Run] Note: Video file '{video_path}' not placed yet. Simulating with placeholder.")
            else:
                msg = f"Video file not found at: {video_path}"
                logger.error(msg)
                notify_all("Missing Video File", msg)
                raise FileNotFoundError(msg)

        if not shutil.which("ffmpeg") and not self.dry_run:
            msg = "ffmpeg is not installed or not in PATH! Please run setup.sh or install ffmpeg."
            logger.error(msg)
            notify_all("FFmpeg Missing", msg)
            raise RuntimeError(msg)

        cmd = build_ffmpeg_command(video_path, self.rtmp_url, is_test=self.is_test)

        # Log sanitized command (mask stream key)
        safe_cmd = [c if not c.startswith("rtmp") else "rtmp://.../[STREAM_KEY_MASKED]" for c in cmd]
        logger.info(f"Step 4: Executing streaming command: {' '.join(safe_cmd)}")

        if self.dry_run:
            logger.info("[Dry Run] Simulated video stream completed successfully.")
            return

        max_retries = 2
        for attempt in range(1, max_retries + 1):
            logger.info(f"Starting FFmpeg stream transmission (Attempt {attempt}/{max_retries})...")
            try:
                proc = subprocess.Popen(
                    cmd,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.STDOUT,
                    text=True,
                    bufsize=1,
                    universal_newlines=True
                )

                # Monitor output
                for line in proc.stdout:
                    if "frame=" in line or "time=" in line:
                        # Log periodic progress
                        sys.stdout.write(f"\rStreaming Progress: {line.strip()[:80]}")
                        sys.stdout.flush()

                proc.wait()
                print()  # New line after progress
                if proc.returncode == 0:
                    logger.info("✅ FFmpeg streaming finished successfully with exit code 0.")
                    return
                else:
                    logger.warning(f"FFmpeg exited with non-zero code {proc.returncode}.")
                    if attempt < max_retries:
                        logger.info("Retrying stream transmission in 5 seconds without recreating broadcast...")
                        time.sleep(5)
                    else:
                        raise RuntimeError(f"FFmpeg failed after {max_retries} attempts.")
            except Exception as e:
                logger.error(f"Error during video streaming: {e}")
                if attempt >= max_retries:
                    notify_all("Video Stream Failed", f"Stream failed mid-way or crashed: {e}")
                    raise

    def end_broadcast(self):
        """
        Step 5: End the broadcast (status: complete) and verify termination.
        """
        if self.dry_run:
            logger.info("[Dry Run] Broadcast transition to 'complete' verified.")
            return

        logger.info("Step 5: Ending broadcast and transitioning status to complete...")
        try:
            self.youtube.liveBroadcasts().transition(
                broadcastStatus="complete",
                id=self.broadcast_id,
                part="id,status"
            ).execute()
            logger.info("Broadcast transition requested.")
        except Exception as e:
            logger.info(f"Auto-stop or transition note: {e}")

        # Verify broadcast ended
        logger.info("Verifying broadcast completion...")
        for _ in range(6):
            time.sleep(5)
            try:
                check = self.youtube.liveBroadcasts().list(part="status", id=self.broadcast_id).execute()
                items = check.get("items", [])
                if items:
                    status = items[0]["status"]["lifeCycleStatus"]
                    logger.info(f"Broadcast lifeCycleStatus: {status}")
                    if status in ("complete", "completeStarting"):
                        logger.info("✅ Broadcast completion verified.")
                        return
            except Exception as e:
                logger.warning(f"Status check attempt failed: {e}")

        logger.info("Broadcast completion phase completed.")

    def post_first_comment(self, comment_text: str):
        """
        Step 6: Post the first comment on the completed/live video.
        """
        if self.dry_run:
            logger.info(f"[Dry Run] First Comment posted preview:\n{comment_text}")
            return

        logger.info("Step 6: Posting first comment on the video...")
        try:
            self.youtube.commentThreads().insert(
                part="snippet",
                body={
                    "snippet": {
                        "videoId": self.broadcast_id,
                        "topLevelComment": {
                            "snippet": {
                                "textOriginal": comment_text
                            }
                        }
                    }
                }
            ).execute()
            logger.info("✅ First comment posted successfully!")
        except Exception as e:
            logger.warning(f"Could not post first comment: {e}")
            notify_all("First Comment Posting Failed", f"Video {self.broadcast_id} created but comment failed: {e}")

    def run_flow(self, slot: dict):
        """Execute the complete 7-step flow."""
        logger.info(f"=== STARTING PRARTHANA AUTOMATION FOR SLOT: {slot.get('region_name')} ===")
        video_path = BASE_DIR / self.config.get("video", {}).get("video_path", "videos/atharvashirsha.mp4")

        metadata = self.prepare_metadata(slot)
        logger.info(f"Title: {metadata['title']}")
        logger.info(f"Target Video File: {video_path}")

        try:
            self.initialize_api()
            self.create_broadcast_and_stream(metadata, slot)
            self.stream_video(video_path)
            self.end_broadcast()
            self.post_first_comment(metadata["first_comment"])
            logger.info("Step 7: Clean exit. All steps finished successfully! 🙏\n")
        except Exception as e:
            logger.error(f"Automation execution halted: {e}")
            raise
