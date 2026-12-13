import json
import requests
from ..config import META_ACCESS_TOKEN, FACEBOOK_PAGE_ID

GRAPH_API_VERSION = "v18.0"


def _get_page_access_token() -> str:
    token_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}?fields=access_token&access_token={META_ACCESS_TOKEN}"
    try:
        res = requests.get(token_url, timeout=15).json()
        return res.get("access_token", META_ACCESS_TOKEN)
    except Exception:
        return META_ACCESS_TOKEN


def post_to_facebook(image_urls: list[str] | str, caption: str) -> dict:
    """
    Publishes a single photo or multi-photo album to Facebook Page.
    """
    if not META_ACCESS_TOKEN or not FACEBOOK_PAGE_ID:
        return {"success": False, "error": "Facebook credentials (META_ACCESS_TOKEN / FACEBOOK_PAGE_ID) missing."}

    if isinstance(image_urls, str):
        image_urls = [image_urls]

    page_token = _get_page_access_token()

    try:
        if len(image_urls) == 1:
            # Single photo post
            photo_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/photos"
            payload = {
                "url": image_urls[0],
                "caption": caption,
                "access_token": page_token
            }
            res = requests.post(photo_url, data=payload, timeout=30).json()

            if "id" in res or "post_id" in res:
                return {"success": True, "post_id": res.get("post_id", res.get("id")), "platform": "Facebook"}
            else:
                return {"success": False, "error": f"Facebook Photo Upload Error: {res}"}

        else:
            # Multi-photo album post
            photo_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/photos"
            uploaded_ids = []

            for idx, img_url in enumerate(image_urls):
                payload = {
                    "url": img_url,
                    "published": "false",
                    "access_token": page_token
                }
                res = requests.post(photo_url, data=payload, timeout=30).json()
                if "id" in res:
                    uploaded_ids.append(res["id"])
                else:
                    return {"success": False, "error": f"Failed uploading Facebook photo {idx+1}: {res}"}

            # Create Feed post with attached media
            feed_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/feed"
            attached_media = [{"media_fbid": pid} for pid in uploaded_ids]
            feed_payload = {
                "message": caption,
                "attached_media": json.dumps(attached_media),
                "access_token": page_token
            }
            feed_res = requests.post(feed_url, data=feed_payload, timeout=30).json()

            if "id" in feed_res:
                return {"success": True, "post_id": feed_res["id"], "platform": "Facebook (Album)"}
            else:
                return {"success": False, "error": f"Failed creating Facebook multi-photo post: {feed_res}"}

    except Exception as e:
        return {"success": False, "error": str(e)}


def post_video_to_facebook(video_url: str, caption: str, local_video_path: str | None = None) -> dict:
    """
    Publishes a video (e.g., photo + Instagram song MP4) as a Facebook Page Reel.
    """
    if not META_ACCESS_TOKEN or not FACEBOOK_PAGE_ID:
        return {"success": False, "error": "Facebook credentials (META_ACCESS_TOKEN / FACEBOOK_PAGE_ID) missing."}

    import time
    from pathlib import Path

    page_token = _get_page_access_token()

    try:
        start_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{FACEBOOK_PAGE_ID}/video_reels"
        start_res = requests.post(
            start_url,
            data={"upload_phase": "start", "access_token": page_token},
            timeout=30,
        ).json()

        video_id = start_res.get("video_id")
        upload_url = start_res.get("upload_url")
        if not video_id or not upload_url:
            return {"success": False, "error": f"Facebook Reel init failed: {start_res}"}

        if local_video_path and Path(local_video_path).exists():
            video_data = Path(local_video_path).read_bytes()
        else:
            video_data = requests.get(video_url, timeout=120).content

        upload_headers = {
            "Authorization": f"OAuth {page_token}",
            "offset": "0",
            "X-Entity-Length": str(len(video_data)),
        }
        upload_res = requests.post(upload_url, data=video_data, headers=upload_headers, timeout=180)
        if upload_res.status_code != 200:
            return {"success": False, "error": f"Facebook video stream upload failed ({upload_res.status_code}): {upload_res.text}"}

        finish_payload = {
            "access_token": page_token,
            "upload_phase": "finish",
            "video_id": video_id,
            "video_state": "PUBLISHED",
            "description": caption,
        }
        for _ in range(3):
            fin_res = requests.post(start_url, data=finish_payload, timeout=60)
            fin_json = fin_res.json()
            if fin_res.status_code == 200 and fin_json.get("success"):
                return {"success": True, "post_id": video_id, "platform": "Facebook (Music Reel)"}
            time.sleep(5)

        return {"success": False, "error": f"Facebook Reel publish failed: {fin_res.text}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
