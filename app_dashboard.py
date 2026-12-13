"""
VKVV PANDIT MISSION CONTROL - MASTER DASHBOARD SERVER
Flask-based backend powering single-click Reels, Selective Multi-Platform Posting,
Google Drive browsing, and Unified Inquiry Radar.
"""

import os
import sys
import time
import json
import threading
import imaplib
import requests
from pathlib import Path
from urllib.parse import urlparse
from flask import Flask, render_template, request, jsonify, send_from_directory, send_file
from werkzeug.utils import secure_filename

# Import Project Modules
from multi_platform_poster.config import get_platform_status
from multi_platform_poster.publisher import publish_multi_platform
from multi_platform_poster.caption_generator import generate_platform_captions as generate_multi_platform_captions
from multi_platform_poster.image_processor import prepare_images_list
from multi_platform_poster.ig_audio_service import search_ig_audio, download_ig_audio
from multi_platform_poster.uploaders.story_post import publish_stories, detect_story_media_type
from inbox_scanner import scan_all_inquiries
from drive_photo_picker import list_drive_photos, list_drive_media, download_drive_photo
from reel_pipelines import run_ai_reel, run_manual_reel
from bot_service import ask_ai_mitra

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_DIR = BASE_DIR / "uploaded_dashboard_images"
UPLOAD_DIR.mkdir(exist_ok=True)

app = Flask(__name__, template_folder=str(BASE_DIR / "templates"), static_folder=str(BASE_DIR / "static"))
app.config["SECRET_KEY"] = "vkvv_pandit_secret_key_2026"
app.config["UPLOAD_FOLDER"] = str(UPLOAD_DIR)
app.config["MAX_CONTENT_LENGTH"] = 250 * 1024 * 1024  # 250 MB for Reel/Story videos

# In-memory execution state and real-time logs
live_logs = []
execution_state = {
    "is_running": False,
    "current_task": None,
    "progress": 0,
    "last_result": None
}


def add_log(msg: str):
    timestamp = time.strftime("%H:%M:%S")
    entry = f"[{timestamp}] {msg}"
    print(entry)
    live_logs.append(entry)
    if len(live_logs) > 300:
        live_logs.pop(0)


# ==============================================================================
# ROUTE: MAIN DASHBOARD
# ==============================================================================
@app.route("/")
def index():
    return render_template("index.html")


# ==============================================================================
# ROUTE: PLATFORM HEALTH STATUS
# ==============================================================================
_token_cache = {}

def is_linkedin_valid() -> bool:
    from multi_platform_poster.config import LINKEDIN_ACCESS_TOKEN, LINKEDIN_AUTHOR_URN
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_AUTHOR_URN:
        return False
    now = time.time()
    if "linkedin" in _token_cache and (now - _token_cache["linkedin"]["time"] < 300):
        return _token_cache["linkedin"]["valid"]
    try:
        r = requests.get(
            "https://api.linkedin.com/v2/userinfo",
            headers={"Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}"},
            timeout=4
        )
        valid = (r.status_code == 200)
    except Exception:
        valid = False
    _token_cache["linkedin"] = {"valid": valid, "time": now}
    return valid

def is_pinterest_valid() -> bool:
    from multi_platform_poster.config import PINTEREST_ACCESS_TOKEN, PINTEREST_BOARD_ID
    if not PINTEREST_ACCESS_TOKEN or not PINTEREST_BOARD_ID:
        return False
    now = time.time()
    if "pinterest" in _token_cache and (now - _token_cache["pinterest"]["time"] < 300):
        return _token_cache["pinterest"]["valid"]
    try:
        r = requests.get(
            "https://api.pinterest.com/v5/user_account",
            headers={"Authorization": f"Bearer {PINTEREST_ACCESS_TOKEN}"},
            timeout=4
        )
        valid = (r.status_code == 200)
    except Exception:
        valid = False
    _token_cache["pinterest"] = {"valid": valid, "time": now}
    return valid

@app.route("/api/status", methods=["GET"])
def api_status():
    status = get_platform_status()
    # Live validate LinkedIn and Pinterest to ensure user isn't misled by expired tokens
    status["linkedin"] = is_linkedin_valid()
    status["pinterest"] = is_pinterest_valid()

    # Add AWS, Gemini, YouTube
    from config import AWS_ACCESS_KEY_ID, GEMINI_API_KEY, YOUTUBE_CLIENT_SECRET_FILE
    status["aws_s3"] = bool(AWS_ACCESS_KEY_ID)
    status["gemini_ai"] = bool(GEMINI_API_KEY)
    status["youtube"] = bool(os.path.exists("token.pickle") or os.path.exists(YOUTUBE_CLIENT_SECRET_FILE or ""))
    return jsonify({"success": True, "status": status})


# ==============================================================================
# ROUTE: LIVE LOGS & EXECUTION STATE
# ==============================================================================
@app.route("/api/logs", methods=["GET"])
def api_logs():
    return jsonify({
        "logs": live_logs,
        "state": execution_state
    })


@app.route("/api/logs/clear", methods=["POST"])
def api_clear_logs():
    live_logs.clear()
    return jsonify({"success": True})


# ==============================================================================
# ROUTE: AI REEL PIPELINE EXECUTION
# ==============================================================================
@app.route("/api/reels/ai", methods=["POST"])
def trigger_ai_reel():
    if execution_state["is_running"]:
        return jsonify({"success": False, "error": "A pipeline is already running!"}), 400

    def task():
        execution_state["is_running"] = True
        execution_state["current_task"] = "AI Reel Dispatcher"
        execution_state["progress"] = 10
        add_log("🚀 Starting AI Reel Auto-Pipeline...")
        try:
            res = run_ai_reel(log_fn=add_log)
            execution_state["last_result"] = res
            execution_state["progress"] = 100
        except Exception as e:
            add_log(f"❌ Error in AI Reel pipeline: {e}")
            execution_state["last_result"] = {"success": False, "error": str(e)}
        finally:
            execution_state["is_running"] = False
            execution_state["current_task"] = None

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"success": True, "message": "AI Reel pipeline started in background."})


# ==============================================================================
# ROUTE: MANUAL REEL PIPELINE EXECUTION
# ==============================================================================
@app.route("/api/reels/manual", methods=["POST"])
def trigger_manual_reel():
    if execution_state["is_running"]:
        return jsonify({"success": False, "error": "A pipeline is already running!"}), 400

    data = request.json or {}
    category = data.get("category", "Laghurudra / Rudra Abhishekam")
    custom_context = data.get("custom_context", "")

    def task():
        execution_state["is_running"] = True
        execution_state["current_task"] = "Manual Reel Dispatcher"
        execution_state["progress"] = 10
        add_log(f"🎬 Starting Manual Reel Pipeline ({category})...")
        try:
            res = run_manual_reel(category=category, custom_context=custom_context, log_fn=add_log)
            execution_state["last_result"] = res
            execution_state["progress"] = 100
        except Exception as e:
            add_log(f"❌ Error in Manual Reel pipeline: {e}")
            execution_state["last_result"] = {"success": False, "error": str(e)}
        finally:
            execution_state["is_running"] = False
            execution_state["current_task"] = None

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"success": True, "message": "Manual Reel pipeline started in background."})


# ==============================================================================
# ROUTE: GOOGLE DRIVE PHOTOS BROWSER
# ==============================================================================
@app.route("/api/drive/photos", methods=["GET"])
def api_drive_photos():
    photos = list_drive_photos(limit=30)
    return jsonify({"success": True, "photos": photos})


@app.route("/api/drive/media", methods=["GET"])
def api_drive_media():
    media = list_drive_media(limit=36)
    return jsonify({"success": True, "media": media})


# ==============================================================================
# ROUTE: LOCAL MEDIA UPLOAD (PHOTOS & REEL VIDEOS)
# ==============================================================================
@app.route("/api/post/upload", methods=["POST"])
@app.route("/api/story/upload", methods=["POST"])
def upload_local_file():
    if "file" not in request.files:
        return jsonify({"success": False, "error": "No file uploaded"}), 400

    file = request.files["file"]
    if file.filename == "":
        return jsonify({"success": False, "error": "Empty filename"}), 400

    fname = secure_filename(file.filename)
    dest_path = UPLOAD_DIR / fname
    file.save(dest_path)
    media_type = detect_story_media_type(fname)

    return jsonify({
        "success": True,
        "file_path": str(dest_path),
        "file_name": fname,
        "media_type": media_type,
        "preview_url": f"/uploaded_images/{fname}"
    })


@app.route("/uploaded_images/<filename>")
def serve_uploaded_image(filename):
    return send_from_directory(str(UPLOAD_DIR), filename)


# ==============================================================================
# ROUTE: GENERATE AI CAPTIONS PREVIEW
# ==============================================================================
@app.route("/api/post/generate-captions", methods=["POST"])
def api_generate_captions():
    data = request.json or {}
    image_paths = data.get("image_paths", [])
    drive_file_ids = data.get("drive_file_ids", [])
    context = data.get("context", "")

    # Download any Drive files if selected
    for item in drive_file_ids:
        local_p = download_drive_photo(item["id"], item["name"])
        if local_p:
            image_paths.append(local_p)

    if not image_paths:
        return jsonify({"success": False, "error": "No images provided."}), 400

    add_log(f"🧠 Generating Gemini AI captions for {len(image_paths)} images...")
    captions = generate_multi_platform_captions(image_paths, context)
    return jsonify({"success": True, "captions": captions, "image_paths": image_paths})


# ==============================================================================
# ROUTE: INSTAGRAM AUDIO REPO SEARCH & PREVIEW
# ==============================================================================
@app.route("/api/audio/search", methods=["GET"])
def api_audio_search():
    query = request.args.get("q", "").strip()
    audio_type = request.args.get("type", "music").strip()
    res = search_ig_audio(query=query, audio_type=audio_type)
    status_code = 200 if res.get("success") else 400
    return jsonify(res), status_code


@app.route("/api/audio/preview", methods=["GET"])
def api_audio_preview():
    audio_id = request.args.get("audio_id", "").strip()
    url = request.args.get("url", "").strip()
    if not audio_id or not url:
        return jsonify({"success": False, "error": "Missing audio_id or url"}), 400

    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme != "https" or not (
        host.endswith("fbcdn.net") or host.endswith("facebook.com") or host.endswith("instagram.com")
    ):
        return jsonify({"success": False, "error": "Invalid audio preview host"}), 400

    try:
        local_path = download_ig_audio(url, audio_id)
        return send_file(local_path, mimetype="audio/mp4")
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ==============================================================================
# ROUTE: PUBLISH TO SELECTED PLATFORMS
# ==============================================================================
@app.route("/api/post/publish", methods=["POST"])
def api_publish_post():
    if execution_state["is_running"]:
        return jsonify({"success": False, "error": "Another operation is running."}), 400

    data = request.json or {}
    image_paths = data.get("image_paths", [])
    drive_file_ids = data.get("drive_file_ids", [])
    context = data.get("context", "")
    platforms = data.get("platforms", ["instagram", "facebook", "linkedin", "x", "threads", "pinterest"])
    selected_song = data.get("selected_song")

    # Download any Drive files if selected
    for item in drive_file_ids:
        local_p = download_drive_photo(item["id"], item["name"])
        if local_p:
            image_paths.append(local_p)

    if not image_paths:
        return jsonify({"success": False, "error": "No images selected to publish."}), 400

    def task():
        execution_state["is_running"] = True
        song_label = f" + 🎵 {selected_song.get('title')}" if selected_song and selected_song.get("title") else ""
        execution_state["current_task"] = f"Publishing to {len(platforms)} Platforms{song_label}"
        add_log(f"🚀 Publishing {len(image_paths)} image(s){song_label} to: {', '.join(platforms)}...")
        try:
            report = publish_multi_platform(
                image_paths=image_paths,
                extra_context=context,
                preview_only=False,
                platforms=platforms,
                selected_song=selected_song
            )
            execution_state["last_result"] = report
            for plat, res in (report or {}).items():
                if isinstance(res, dict):
                    if res.get("success"):
                        add_log(f"  ✅ {plat}: Published ({res.get('post_id') or res.get('pin_id') or 'OK'})")
                    elif res.get("skipped"):
                        add_log(f"  ⏸️ {plat}: Skipped ({res.get('error', '')})")
                    else:
                        add_log(f"  ❌ {plat}: Failed ({res.get('error', 'Unknown error')})")
            add_log("✅ Publishing completed! Check final report.")
        except Exception as e:
            add_log(f"❌ Error during multi-platform publish: {e}")
            execution_state["last_result"] = {"success": False, "error": str(e)}
        finally:
            execution_state["is_running"] = False
            execution_state["current_task"] = None

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"success": True, "message": "Multi-platform publishing initiated."})


# ==============================================================================
# ROUTE: STORIES STUDIO PUBLISHER (INSTAGRAM & FACEBOOK STORIES)
# ==============================================================================
@app.route("/api/story/publish", methods=["POST"])
def api_publish_story():
    if execution_state["is_running"]:
        return jsonify({"success": False, "error": "Another operation is running."}), 400

    data = request.json or {}
    media_paths = list(data.get("media_paths", []))
    drive_file_ids = list(data.get("drive_file_ids", []))
    platforms = data.get("platforms", ["instagram", "facebook"])

    if not media_paths and not drive_file_ids:
        return jsonify({"success": False, "error": "No photo or reel selected for Story."}), 400

    if not platforms:
        return jsonify({"success": False, "error": "Please select at least one Story platform."}), 400

    def task():
        execution_state["is_running"] = True
        execution_state["current_task"] = f"Publishing Story ({len(platforms)} Platforms)"
        all_paths = list(media_paths)

        try:
            for item in drive_file_ids:
                add_log(f"⬇️ Downloading '{item['name']}' from Google Drive for Story...")
                local_p = download_drive_photo(item["id"], item["name"])
                if local_p:
                    all_paths.append(local_p)
                else:
                    add_log(f"⚠️ Failed to download '{item['name']}' from Google Drive.")

            if not all_paths:
                add_log("❌ No valid story media files to publish.")
                execution_state["last_result"] = {"success": False, "error": "No valid story media files."}
                return

            add_log(f"✨ Publishing {len(all_paths)} Story slide(s) to: {', '.join(platforms)}...")
            report = publish_stories(media_paths=all_paths, platforms=platforms, log_fn=add_log)
            execution_state["last_result"] = report
            if report.get("success"):
                add_log("🎉 Story publishing finished successfully!")
            else:
                add_log("⚠️ Story publishing finished with issues. Check details above.")
        except Exception as e:
            add_log(f"❌ Error during Story publish: {e}")
            execution_state["last_result"] = {"success": False, "error": str(e)}
        finally:
            execution_state["is_running"] = False
            execution_state["current_task"] = None

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"success": True, "message": "Story publishing initiated in background!"})


# ==============================================================================
# ROUTE: LAUNCH 1-CLICK GOOGLE OAUTH FOR GMAIL
# ==============================================================================
@app.route("/api/email/oauth", methods=["POST"])
def api_email_oauth():
    def task():
        add_log("🔑 Launching Google OAuth for Gmail (vkvvpandit@gmail.com)...")
        try:
            from auth_gmail import authenticate_gmail
            authenticate_gmail()
            add_log("✅ Google Gmail OAuth successfully authenticated! gmail_token.pickle created.")
        except Exception as e:
            add_log(f"❌ Google OAuth error: {e}")

    threading.Thread(target=task, daemon=True).start()
    return jsonify({"success": True, "message": "Google Authentication started! Please check your browser window to approve."})


# ==============================================================================
# ROUTE: CONNECT GMAIL VIA APP PASSWORD
# ==============================================================================
@app.route("/api/email/connect", methods=["POST"])
def api_connect_email():
    data = request.json or {}
    email_user = data.get("email_user", "vkvvpandit@gmail.com").strip()
    app_password = data.get("app_password", "").strip().replace(" ", "")

    if not app_password:
        return jsonify({"success": False, "error": "App password cannot be empty."}), 400

    # Verify IMAP connection to Gmail
    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_user, app_password)
        mail.logout()
    except Exception as e:
        return jsonify({"success": False, "error": f"Gmail login failed: {str(e)}. Please check your 16-character App Password."}), 400

    # Save to .env
    env_file = BASE_DIR / ".env"
    with open(env_file, "r", encoding="utf-8") as f:
        content = f.read()

    new_lines = []
    user_found = False
    pass_found = False
    for line in content.splitlines():
        if line.startswith("EMAIL_USER="):
            new_lines.append(f"EMAIL_USER={email_user}")
            user_found = True
        elif line.startswith("EMAIL_APP_PASSWORD="):
            new_lines.append(f"EMAIL_APP_PASSWORD={app_password}")
            pass_found = True
        else:
            new_lines.append(line)

    if not user_found:
        new_lines.append(f"EMAIL_USER={email_user}")
    if not pass_found:
        new_lines.append(f"EMAIL_APP_PASSWORD={app_password}")

    with open(env_file, "w", encoding="utf-8") as f:
        f.write("\n".join(new_lines) + "\n")

    os.environ["EMAIL_USER"] = email_user
    os.environ["EMAIL_APP_PASSWORD"] = app_password

    add_log(f"✅ Successfully connected Gmail: {email_user}!")
    return jsonify({"success": True, "message": f"Successfully connected {email_user}!"})


# ==============================================================================
# ROUTE: UNIFIED INBOX & INQUIRY SCANNER
# ==============================================================================
@app.route("/api/inbox/scan", methods=["GET"])
def api_inbox_scan():
    try:
        add_log("🔍 Scanning all platforms for recent inquiries and messages...")
        res = scan_all_inquiries()
        add_log(f"✅ Inquiry scan complete: Found {res.get('total_inquiries', 0)} recent interactions.")
        return jsonify(res)
    except Exception as e:
        add_log(f"⚠️ Error during inquiry scan: {e}")
        return jsonify({
            "success": False,
            "error": str(e),
            "inquiries": [],
            "email_status": "Scan encountered a temporary issue"
        }), 500


# ==============================================================================
# ROUTE: VKVV AI MITRA - CONVERSATIONAL DIAGNOSTIC BOT
# ==============================================================================
@app.route("/api/bot/chat", methods=["POST"])
def api_bot_chat():
    data = request.get_json() or {}
    user_query = data.get("query", "").strip()
    if not user_query:
        return jsonify({"success": False, "error": "Query cannot be empty"}), 400

    reply = ask_ai_mitra(user_query, live_logs, execution_state)
    return jsonify({"success": True, "reply": reply})


# ==============================================================================
# ROUTE: RE-AUTHENTICATE LINKEDIN (1-CLICK HELPER)
# ==============================================================================
@app.route("/api/auth/linkedin", methods=["POST"])
def api_auth_linkedin():
    import subprocess
    try:
        # Launch auth_linkedin.py non-blocking
        subprocess.Popen([sys.executable, str(BASE_DIR / "auth_linkedin.py")])
        add_log("🔑 Launched LinkedIn OAuth helper in browser on http://localhost:8080/callback")
        return jsonify({"success": True, "message": "LinkedIn OAuth login page opened in browser. Please authorize!"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)}), 500


# ==============================================================================
# MAIN ENTRYPOINT
# ==============================================================================
if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5050))
    print(f"\n" + "=" * 65)
    print(f"      🪔 VKVV PANDIT MISSION CONTROL DASHBOARD ACTIVE 🪔")
    print(f"      👉 Access UI: http://localhost:{port}")
    print(f"=" * 65 + "\n")
    app.run(host="127.0.0.1", port=port, debug=False)
