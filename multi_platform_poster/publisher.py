import os
import sys
import time
from pathlib import Path

from .config import get_platform_status
from .image_processor import prepare_images_list
from .s3_uploader import upload_images_to_s3, upload_media_to_s3, delete_from_s3_key
from .caption_generator import generate_platform_captions
from .ig_audio_service import download_ig_audio, build_music_video_from_images

from .uploaders.instagram_post import post_to_instagram, post_video_to_instagram
from .uploaders.facebook_post import post_to_facebook, post_video_to_facebook
from .uploaders.linkedin_post import post_to_linkedin, post_video_to_linkedin
from .uploaders.x_post import post_to_x, post_video_to_x
from .uploaders.reddit_post import post_to_reddit
from .uploaders.pinterest_post import post_to_pinterest, post_video_to_pinterest
from .uploaders.threads_post import post_to_threads, post_video_to_threads


def publish_multi_platform(
    image_paths: list[str] | str,
    extra_context: str = "",
    preview_only: bool = False,
    platforms: list[str] = None,
    selected_song: dict | None = None,
) -> dict:
    """
    Main orchestration engine:
    1. Optimizes image(s) with Pillow.
    2. Uploads to S3 for public URL generation.
    3. Calls Gemini Multimodal AI for platform-tailored copy.
    4. Posts to all requested platforms simultaneously.
    5. Returns a structured execution report.
    """
    if isinstance(image_paths, str):
        image_paths = [image_paths]

    print("\n" + "=" * 65)
    print("      🚀 VKVV PANDIT - MULTI-PLATFORM POSTING ENGINE 🚀")
    print("=" * 65)
    print(f"📁 Input Images ({len(image_paths)}): {[Path(p).name for p in image_paths]}")
    if extra_context:
        print(f"📝 User Context: {extra_context}")

    # 1. Prepare and optimize images
    print("\n🖼️ Step 1: Optimizing image(s) for social platforms...")
    opt_paths = prepare_images_list(image_paths)
    print(f"✅ {len(opt_paths)} image(s) optimized (RGB JPEG format).")

    # 2. Upload to S3
    print("\n☁️ Step 2: Uploading image(s) to S3 (for Meta / Pinterest public URLs)...")
    try:
        s3_urls = upload_images_to_s3(opt_paths)
        print(f"✅ S3 Presigned URLs ready (valid 24h).")
    except Exception as e:
        print(f"⚠️ S3 Upload Warning: {e}")
        s3_urls = []

    # 3. Multimodal AI Caption Generation
    print("\n🧠 Step 3: Gemini Multimodal AI analyzing visual content & crafting copy...")
    captions = generate_platform_captions(opt_paths, extra_context=extra_context)
    detected_topic = captions.get("detected_topic", "Devotional / Spiritual Post")
    print(f"✅ Visual Analysis Complete! Subject: '{detected_topic}'")

    # Display Preview
    print("\n" + "-" * 65)
    print("📋 GENERATED PLATFORM PREVIEW:")
    print("-" * 65)
    print(f"📸 INSTAGRAM:\n{captions.get('instagram_caption', '')[:160]}...\n")
    print(f"📘 FACEBOOK:\n{captions.get('facebook_caption', '')[:160]}...\n")
    print(f"💼 LINKEDIN:\n{captions.get('linkedin_post', '')[:160]}...\n")
    print(f"🐦 X (TWITTER):\n{captions.get('x_tweet', '')}\n")
    print("-" * 65)

    if preview_only:
        print("\n🔍 Preview Mode Active — Skipping actual publication.")
        return {"preview": True, "captions": captions, "image_urls": s3_urls}

    # 4. Optional: Build Music Video if an Instagram song was selected
    has_song = bool(selected_song and selected_song.get("download_url"))
    local_video_path = None
    video_s3_url = None
    video_s3_key = None

    if has_song:
        song_title = selected_song.get("title", "Selected Song")
        song_artist = selected_song.get("artist", "")
        print(f"\n🎵 Music Mode Active: '{song_title}' ({song_artist})")
        print("   ⬇️ Downloading Instagram audio stream & building 9:16 music video via FFmpeg...")
        audio_path = download_ig_audio(
            selected_song["download_url"],
            selected_song.get("audio_id", "track"),
        )
        local_video_path = build_music_video_from_images(opt_paths, audio_path)
        print(f"   ✅ Music video ready: {Path(local_video_path).name}")
        video_s3_url, video_s3_key = upload_media_to_s3(local_video_path, folder="posts")
        print("   ☁️ Music video uploaded to S3 for multi-platform publishing.")

    # 5. Dispatch to Platforms
    print("\n🚀 Step 4: Dispatching post across all platforms...")
    results = {}
    active_status = get_platform_status()

    target_platforms = platforms or ["instagram", "facebook", "linkedin", "x_twitter", "reddit", "pinterest", "threads"]

    try:
        # --- Instagram ---
        if "instagram" in target_platforms:
            if active_status["instagram"] and (video_s3_url if has_song else s3_urls):
                print("  ⏳ Posting to Instagram...")
                if has_song:
                    results["Instagram"] = post_video_to_instagram(video_s3_url, captions.get("instagram_caption", ""))
                else:
                    results["Instagram"] = post_to_instagram(s3_urls, captions.get("instagram_caption", ""))
            else:
                results["Instagram"] = {"success": False, "skipped": True, "error": "Missing Meta credentials or S3 URL."}

        # --- Facebook ---
        if "facebook" in target_platforms:
            if active_status["facebook"] and (video_s3_url if has_song else s3_urls):
                print("  ⏳ Posting to Facebook...")
                if has_song:
                    results["Facebook"] = post_video_to_facebook(video_s3_url, captions.get("facebook_caption", ""), local_video_path=local_video_path)
                else:
                    results["Facebook"] = post_to_facebook(s3_urls, captions.get("facebook_caption", ""))
            else:
                results["Facebook"] = {"success": False, "skipped": True, "error": "Missing Meta credentials or S3 URL."}

        # --- LinkedIn ---
        if "linkedin" in target_platforms:
            if active_status["linkedin"]:
                print("  ⏳ Posting to LinkedIn...")
                if has_song:
                    results["LinkedIn"] = post_video_to_linkedin(local_video_path, captions.get("linkedin_post", ""))
                else:
                    results["LinkedIn"] = post_to_linkedin(opt_paths[0], captions.get("linkedin_post", ""))
            else:
                results["LinkedIn"] = {"success": False, "skipped": True, "error": "Waiting for LINKEDIN_ACCESS_TOKEN in .env"}

        # --- X / Twitter ---
        if "x_twitter" in target_platforms or "x" in target_platforms:
            if active_status["x_twitter"]:
                print("  ⏳ Posting to X (Twitter)...")
                if has_song:
                    results["X (Twitter)"] = post_video_to_x(local_video_path, captions.get("x_tweet", ""))
                else:
                    results["X (Twitter)"] = post_to_x(opt_paths, captions.get("x_tweet", ""))
            else:
                results["X (Twitter)"] = {"success": False, "skipped": True, "error": "Waiting for TWITTER_API_KEY in .env"}

        # --- Reddit ---
        if "reddit" in target_platforms:
            if active_status["reddit"]:
                print("  ⏳ Posting to Reddit...")
                r_post = captions.get("reddit_post", {})
                r_title = r_post.get("title", detected_topic)
                r_body = r_post.get("body", "")
                img_u = s3_urls[0] if s3_urls else None
                results["Reddit"] = post_to_reddit(r_title, r_body, image_url=img_u)
            else:
                results["Reddit"] = {"success": False, "skipped": True, "error": "Waiting for REDDIT_CLIENT_ID in .env"}

        # --- Pinterest ---
        if "pinterest" in target_platforms:
            if active_status["pinterest"] and (local_video_path if has_song else s3_urls):
                print("  ⏳ Posting to Pinterest...")
                p_post = captions.get("pinterest_pin", {})
                p_title = p_post.get("title", detected_topic)
                p_desc = p_post.get("description", "")
                if has_song:
                    cover_u = s3_urls[0] if s3_urls else None
                    results["Pinterest"] = post_video_to_pinterest(local_video_path, cover_u, p_title, p_desc)
                else:
                    results["Pinterest"] = post_to_pinterest(s3_urls[0], p_title, p_desc)
            else:
                results["Pinterest"] = {"success": False, "skipped": True, "error": "Waiting for PINTEREST_ACCESS_TOKEN in .env"}

        # --- Threads ---
        if "threads" in target_platforms:
            if active_status["threads"] and (video_s3_url if has_song else s3_urls):
                print("  ⏳ Posting to Threads...")
                if has_song:
                    results["Threads"] = post_video_to_threads(video_s3_url, captions.get("threads_post", ""))
                else:
                    results["Threads"] = post_to_threads(s3_urls[0], captions.get("threads_post", ""))
            else:
                results["Threads"] = {"success": False, "skipped": True, "error": "Waiting for THREADS_ACCESS_TOKEN in .env"}
    finally:
        if video_s3_key:
            delete_from_s3_key(video_s3_key)
        if local_video_path and os.path.exists(local_video_path):
            try:
                os.remove(local_video_path)
            except Exception:
                pass

    # 5. Summary Table
    print("\n" + "=" * 65)
    print("                    FINAL PUBLISHING REPORT")
    print("=" * 65)
    print(f"{'Platform':<15} | {'Status':<10} | {'Details / Post ID'}")
    print("-" * 65)
    for plat, res in results.items():
        if res.get("success"):
            status_str = "✅ SUCCESS"
            detail = f"Post ID: {res.get('post_id') or res.get('post_url')}"
        elif res.get("skipped"):
            status_str = "⏸️ SKIPPED"
            detail = res.get("error", "Waiting for API keys")
        else:
            status_str = "❌ FAILED"
            detail = str(res.get("error", "Unknown error"))
        print(f"{plat:<15} | {status_str:<10} | {detail}")
    print("=" * 65 + "\n")

    return results
