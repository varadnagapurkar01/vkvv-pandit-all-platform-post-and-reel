"""
Multi-Platform Story Publisher (Instagram Stories & Facebook Page Stories)
Supports both Image Stories (Posts) and Video Stories (Reels).
"""

import time
from pathlib import Path
import requests

from ..config import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID, FACEBOOK_PAGE_ID, get_platform_status
from ..image_processor import prepare_image
from ..s3_uploader import upload_media_to_s3, delete_from_s3_key
from .facebook_post import _get_page_access_token

GRAPH_API_VERSION = "v18.0"

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}
VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}


def detect_story_media_type(file_path: str) -> str:
    """Returns 'video' or 'image' based on file extension."""
    ext = Path(file_path).suffix.lower()
    if ext in VIDEO_EXTENSIONS:
        return "video"
    return "image"


def post_story_to_instagram(media_url: str, media_type: str = "image", log_fn=print) -> dict:
    """
    Publishes an Image or Video Story to Instagram via Meta Graph API.
    """
    if not META_ACCESS_TOKEN or not INSTAGRAM_ACCOUNT_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Instagram Story",
            "error": "Instagram credentials (META_ACCESS_TOKEN / INSTAGRAM_ACCOUNT_ID) missing."
        }

    try:
        container_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media"
        payload = {
            "media_type": "STORIES",
            "access_token": META_ACCESS_TOKEN,
        }
        if media_type == "video":
            payload["video_url"] = media_url
        else:
            payload["image_url"] = media_url

        res = requests.post(container_url, data=payload, timeout=30)
        res_json = res.json()
        container_id = res_json.get("id")

        if not container_id:
            return {"success": False, "platform": "Instagram Story", "error": f"Container creation failed: {res_json}"}

        log_fn(f"  ⏳ Instagram Story container created ({container_id}), waiting for processing...")

        # Poll status until FINISHED
        status_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{container_id}"
        max_attempts = 20 if media_type == "video" else 8
        sleep_secs = 6 if media_type == "video" else 2
        ready = False

        for attempt in range(max_attempts):
            time.sleep(sleep_secs)
            st_res = requests.get(
                status_url,
                params={"fields": "status_code,status", "access_token": META_ACCESS_TOKEN},
                timeout=15,
            )
            if st_res.status_code == 200:
                st_json = st_res.json()
                status_code = st_json.get("status_code")
                if status_code == "FINISHED":
                    ready = True
                    break
                if status_code == "ERROR":
                    return {
                        "success": False,
                        "platform": "Instagram Story",
                        "error": f"Instagram processing error: {st_json}",
                    }
            if attempt == max_attempts - 1 and media_type == "image":
                ready = True

        if not ready:
            return {"success": False, "platform": "Instagram Story", "error": "Instagram Story processing timed out."}

        pub_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media_publish"
        pub_res = requests.post(
            pub_url,
            data={"creation_id": container_id, "access_token": META_ACCESS_TOKEN},
            timeout=30,
        )
        pub_json = pub_res.json()

        if "id" in pub_json:
            return {"success": True, "post_id": pub_json["id"], "platform": "Instagram Story"}
        return {"success": False, "platform": "Instagram Story", "error": f"Publish failed: {pub_json}"}

    except Exception as e:
        return {"success": False, "platform": "Instagram Story", "error": str(e)}


def post_story_to_facebook(media_url: str, media_type: str = "image", local_path: str | None = None, log_fn=print) -> dict:
    """
    Publishes an Image or Video Story to Facebook Page via Meta Graph API.
    """
    if not META_ACCESS_TOKEN or not FACEBOOK_PAGE_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Facebook Story",
            "error": "Facebook credentials (META_ACCESS_TOKEN / FACEBOOK_PAGE_ID) missing."
        }

    page_token = _get_page_access_token()

    try:
        if media_type == "image":
            # Step 1: Upload unpublished photo
            photo_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/photos"
            photo_res = requests.post(
                photo_url,
                data={
                    "url": media_url,
                    "published": "false",
                    "access_token": page_token,
                },
                timeout=30,
            ).json()

            photo_id = photo_res.get("id")
            if not photo_id:
                return {"success": False, "platform": "Facebook Story", "error": f"Photo upload failed: {photo_res}"}

            # Step 2: Publish as Facebook Page Photo Story
            story_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/photo_stories"
            story_res = requests.post(
                story_url,
                data={
                    "photo_id": photo_id,
                    "access_token": page_token,
                },
                timeout=30,
            ).json()

            if story_res.get("success") or "post_id" in story_res:
                return {
                    "success": True,
                    "post_id": story_res.get("post_id", photo_id),
                    "platform": "Facebook Story",
                }
            return {"success": False, "platform": "Facebook Story", "error": f"Facebook photo_stories error: {story_res}"}

        else:
            # Video Story 3-step upload flow
            start_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/video_stories"
            start_res = requests.post(
                start_url,
                data={"upload_phase": "start", "access_token": page_token},
                timeout=30,
            ).json()

            video_id = start_res.get("video_id")
            upload_url = start_res.get("upload_url")
            if not video_id or not upload_url:
                return {"success": False, "platform": "Facebook Story", "error": f"Facebook video_stories start failed: {start_res}"}

            log_fn(f"  ⏳ Uploading video stream to Facebook Story (ID: {video_id})...")
            if local_path and Path(local_path).exists():
                video_data = Path(local_path).read_bytes()
            else:
                video_data = requests.get(media_url, timeout=120).content

            upload_headers = {
                "Authorization": f"OAuth {page_token}",
                "offset": "0",
                "file_size": str(len(video_data)),
                "X-Entity-Length": str(len(video_data)),
            }
            upload_res = requests.post(upload_url, data=video_data, headers=upload_headers, timeout=180)
            if upload_res.status_code != 200:
                return {
                    "success": False,
                    "platform": "Facebook Story",
                    "error": f"Facebook video stream upload failed ({upload_res.status_code}): {upload_res.text}",
                }

            # Finish and publish video story (retry briefly if processing)
            for attempt in range(3):
                finish_res = requests.post(
                    start_url,
                    data={
                        "upload_phase": "finish",
                        "video_id": video_id,
                        "access_token": page_token,
                    },
                    timeout=60,
                )
                finish_json = finish_res.json()
                if finish_res.status_code == 200 and (finish_json.get("success") or "post_id" in finish_json):
                    return {
                        "success": True,
                        "post_id": finish_json.get("post_id", video_id),
                        "platform": "Facebook Story",
                    }
                if attempt < 2:
                    time.sleep(5)

            return {"success": False, "platform": "Facebook Story", "error": f"Facebook video_stories finish failed: {finish_res.text}"}

    except Exception as e:
        return {"success": False, "platform": "Facebook Story", "error": str(e)}


def publish_stories(
    media_paths: list[str],
    platforms: list[str] | None = None,
    log_fn=print,
) -> dict:
    """
    Orchestrates publishing one or more Story slides (photos or video reels)
    to selected Story-capable platforms (Instagram, Facebook).
    """
    target_platforms = platforms or ["instagram", "facebook"]
    active_status = get_platform_status()

    report = {"slides": [], "success": True}
    any_succeeded = False
    s3_keys_to_cleanup = []

    for idx, raw_path in enumerate(media_paths, start=1):
        path = Path(raw_path).resolve()
        if not path.exists():
            log_fn(f"❌ Slide {idx}: File not found ({raw_path})")
            report["slides"].append({"file": str(raw_path), "error": "File not found"})
            continue

        media_type = detect_story_media_type(str(path))
        log_fn(f"📸 Preparing Story Slide {idx}/{len(media_paths)}: {path.name} ({media_type.upper()})")

        upload_path = str(path)
        if media_type == "image":
            try:
                upload_path = prepare_image(str(path))
            except Exception as e:
                log_fn(f"⚠️ Image optimization skipped ({e}), using original image.")

        try:
            presigned_url, s3_key = upload_media_to_s3(upload_path, folder="stories", expiration=10800)
            s3_keys_to_cleanup.append(s3_key)
            log_fn(f"☁️ Uploaded Story media to S3 ({s3_key})")
        except Exception as e:
            err = f"S3 upload failed: {e}"
            log_fn(f"❌ {err}")
            report["slides"].append({"file": path.name, "error": err})
            continue

        slide_results = {}

        if "instagram" in target_platforms:
            if active_status.get("instagram"):
                log_fn("⏳ Publishing to Instagram Stories...")
                ig_res = post_story_to_instagram(presigned_url, media_type=media_type, log_fn=log_fn)
                slide_results["Instagram"] = ig_res
                if ig_res.get("success"):
                    any_succeeded = True
                    log_fn(f"✅ Instagram Story live! ID: {ig_res.get('post_id')}")
                else:
                    log_fn(f"❌ Instagram Story failed: {ig_res.get('error')}")
            else:
                slide_results["Instagram"] = {"success": False, "skipped": True, "error": "Instagram credentials missing."}

        if "facebook" in target_platforms:
            if active_status.get("facebook"):
                log_fn("⏳ Publishing to Facebook Page Stories...")
                fb_res = post_story_to_facebook(presigned_url, media_type=media_type, local_path=upload_path, log_fn=log_fn)
                slide_results["Facebook"] = fb_res
                if fb_res.get("success"):
                    any_succeeded = True
                    log_fn(f"✅ Facebook Story live! ID: {fb_res.get('post_id')}")
                else:
                    log_fn(f"❌ Facebook Story failed: {fb_res.get('error')}")
            else:
                slide_results["Facebook"] = {"success": False, "skipped": True, "error": "Facebook credentials missing."}

        report["slides"].append({
            "file": path.name,
            "media_type": media_type,
            "results": slide_results,
        })

    # Clean up temporary S3 files
    for key in s3_keys_to_cleanup:
        delete_from_s3_key(key)

    report["success"] = any_succeeded
    return report
