"""
Unified Non-blocking Reel Pipeline Runners for VKVV Pandit Dashboard
Provides single-call execution for both AI and Manual reels without terminal prompts.
"""

import json
from s3_handler import get_all_videos_from_s3, delete_from_s3, generate_presigned_url
from drive_fetcher import copy_drive_videos_to_s3, copy_manual_drive_videos_to_s3
from caption_generator import generate_caption
from uploader_instagram import upload_to_instagram
from uploader_facebook import upload_to_facebook
from uploader_youtube import get_authenticated_service, upload_short
from logger import get_logger

logger = get_logger(__name__)


def run_ai_reel(log_fn=print) -> dict:
    """
    Complete end-to-end AI Reel execution:
    1. Fetches from Google Drive 'AI reels' -> S3
    2. Analyzes audio with Gemini AI & generates captions
    3. Posts to YouTube Shorts, Instagram Reels, Facebook Reels
    4. Cleans up S3
    """
    log_fn("🔍 Step 1: Checking Google Drive 'AI reels' folder and syncing to S3...")
    newly_fetched = copy_drive_videos_to_s3()
    all_videos = get_all_videos_from_s3()

    if not all_videos:
        log_fn("📭 No AI videos found in Google Drive 'AI reels' folder or S3.")
        return {"success": False, "error": "No videos found in Drive or S3."}

    if newly_fetched:
        fetched_keys = {v.get('s3_key') for v in newly_fetched if v.get('s3_key')}
        matched = [v for v in all_videos if v['path'] in fetched_keys]
        video_data = matched[0] if matched else all_videos[0]
    else:
        video_data = all_videos[0]

    video_path = video_data['path']
    video_title = video_data['title']
    log_fn(f"🎬 Processing AI Reel: {video_title}")

    # 2. AI Audio Analysis & Caption Generation
    log_fn("🧠 Step 2: Gemini AI analyzing video audio & generating viral captions...")
    raw_caption = generate_caption(video_path, category="AI Video", extra_context="")

    if not raw_caption:
        log_fn("❌ Caption generation failed.")
        return {"success": False, "error": "Gemini caption generation failed."}

    try:
        data = json.loads(raw_caption)
        title = data.get("title", "Spiritual Wisdom & Insights! 🔥")
        yt_caption = data.get("youtube_short_caption", "")
        ig_caption = data.get("instagram_caption", "")
        fb_caption = data.get("facebook_caption", "")
        hashtags = data.get("hashtags", [])
    except Exception as e:
        log_fn(f"❌ JSON Parsing Error: {e}")
        return {"success": False, "error": str(e)}

    clean_tags = [tag.replace("#", "") for tag in hashtags]
    log_fn(f"📝 Title: {title}")

    results = {}

    # 3. Upload to YouTube Shorts
    try:
        log_fn("▶️ Step 3: Uploading to YouTube Shorts...")
        yt_service = get_authenticated_service()
        if yt_service:
            yt_id = upload_short(yt_service, video_path, title, yt_caption, clean_tags)
            results["YouTube"] = yt_id
            log_fn(f"✅ YouTube Shorts uploaded! ID: {yt_id}")
    except Exception as e:
        log_fn(f"⚠️ YouTube error: {e}")
        results["YouTube"] = None

    # 4. Generate S3 Presigned URL for Meta
    presigned_url = generate_presigned_url(video_path)
    if not presigned_url:
        log_fn("❌ Failed to generate presigned S3 URL.")
        return {"success": False, "error": "Presigned URL failed."}

    # 5. Upload to Instagram
    try:
        log_fn("📸 Step 4: Uploading to Instagram Reels...")
        ig_id = upload_to_instagram(presigned_url, ig_caption)
        results["Instagram"] = ig_id
        log_fn(f"✅ Instagram Reel uploaded! ID: {ig_id}")
    except Exception as e:
        log_fn(f"⚠️ Instagram error: {e}")
        results["Instagram"] = None

    # 6. Upload to Facebook
    try:
        log_fn("📘 Step 5: Uploading to Facebook Reels...")
        fb_id = upload_to_facebook(presigned_url, fb_caption, title)
        results["Facebook"] = fb_id
        log_fn(f"✅ Facebook Reel uploaded! ID: {fb_id}")
    except Exception as e:
        log_fn(f"⚠️ Facebook error: {e}")
        results["Facebook"] = None

    # 7. Clean up S3
    try:
        log_fn("🧹 Step 6: Cleaning up S3 storage...")
        delete_from_s3(video_path)
        log_fn("✅ S3 cleanup complete.")
    except Exception as e:
        log_fn(f"⚠️ Cleanup error: {e}")

    log_fn("🎉 AI Reel pipeline finished successfully!")
    return {"success": True, "title": title, "results": results}


def run_manual_reel(category="Laghurudra / Rudra Abhishekam", custom_context="", log_fn=print) -> dict:
    """
    Complete end-to-end Manual Reel execution without terminal prompts:
    1. Fetches from Google Drive 'Manual reels' -> S3
    2. Generates ritual-specific caption via Gemini AI
    3. Posts to YouTube, Instagram, Facebook
    4. Cleans up S3
    """
    log_fn("🔍 Step 1: Checking Google Drive 'Manual reels' folder...")
    copy_manual_drive_videos_to_s3()
    all_videos = get_all_videos_from_s3()

    if not all_videos:
        log_fn("📭 No videos found in Google Drive 'Manual reels' folder or S3.")
        return {"success": False, "error": "No videos found in Drive or S3."}

    video_data = all_videos[0]
    video_path = video_data['path']
    video_title = video_data['title']
    log_fn(f"🎬 Processing Manual Reel: {video_title} (Category: {category})")

    # 2. Caption Generation
    log_fn("🧠 Step 2: Gemini AI generating devotional captions...")
    raw_caption = generate_caption(video_path, category=category, extra_context=custom_context)

    if not raw_caption:
        log_fn("❌ Caption generation failed.")
        return {"success": False, "error": "Caption generation failed."}

    try:
        data = json.loads(raw_caption)
        title = data.get("title", f"पवित्र {category} विधी दर्शन 🕉️")
        yt_caption = data.get("youtube_short_caption", "")
        ig_caption = data.get("instagram_caption", "")
        fb_caption = data.get("facebook_caption", "")
        hashtags = data.get("hashtags", [])
    except Exception as e:
        log_fn(f"❌ JSON Parsing Error: {e}")
        return {"success": False, "error": str(e)}

    clean_tags = [tag.replace("#", "") for tag in hashtags]
    log_fn(f"📝 Title: {title}")

    results = {}

    # 3. Upload to YouTube Shorts
    try:
        log_fn("▶️ Step 3: Uploading to YouTube Shorts...")
        yt_service = get_authenticated_service()
        if yt_service:
            yt_id = upload_short(yt_service, video_path, title, yt_caption, clean_tags)
            results["YouTube"] = yt_id
            log_fn(f"✅ YouTube Shorts uploaded! ID: {yt_id}")
    except Exception as e:
        log_fn(f"⚠️ YouTube error: {e}")
        results["YouTube"] = None

    # 4. Generate S3 Presigned URL for Meta
    presigned_url = generate_presigned_url(video_path)
    if not presigned_url:
        log_fn("❌ Failed to generate presigned S3 URL.")
        return {"success": False, "error": "Presigned URL failed."}

    # 5. Upload to Instagram
    try:
        log_fn("📸 Step 4: Uploading to Instagram Reels...")
        ig_id = upload_to_instagram(presigned_url, ig_caption)
        results["Instagram"] = ig_id
        log_fn(f"✅ Instagram Reel uploaded! ID: {ig_id}")
    except Exception as e:
        log_fn(f"⚠️ Instagram error: {e}")
        results["Instagram"] = None

    # 6. Upload to Facebook
    try:
        log_fn("📘 Step 5: Uploading to Facebook Reels...")
        fb_id = upload_to_facebook(presigned_url, fb_caption, title)
        results["Facebook"] = fb_id
        log_fn(f"✅ Facebook Reel uploaded! ID: {fb_id}")
    except Exception as e:
        log_fn(f"⚠️ Facebook error: {e}")
        results["Facebook"] = None

    # 7. Clean up S3
    try:
        log_fn("🧹 Step 6: Cleaning up S3 storage...")
        delete_from_s3(video_path)
        log_fn("✅ S3 cleanup complete.")
    except Exception as e:
        log_fn(f"⚠️ Cleanup error: {e}")

    log_fn("🎉 Manual Reel pipeline finished successfully!")
    return {"success": True, "title": title, "results": results}
