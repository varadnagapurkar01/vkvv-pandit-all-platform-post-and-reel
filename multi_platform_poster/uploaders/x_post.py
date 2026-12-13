import os
from pathlib import Path
import requests
from requests_oauthlib import OAuth1
from ..config import TWITTER_API_KEY, TWITTER_API_SECRET, TWITTER_ACCESS_TOKEN, TWITTER_ACCESS_TOKEN_SECRET


def post_to_x(local_image_paths: list[str] | str, tweet_text: str) -> dict:
    """
    Uploads up to 4 images and creates a Tweet on X (Twitter).
    """
    if not (TWITTER_API_KEY and TWITTER_API_SECRET and TWITTER_ACCESS_TOKEN and TWITTER_ACCESS_TOKEN_SECRET):
        return {
            "success": False,
            "skipped": True,
            "platform": "X (Twitter)",
            "error": "Twitter credentials missing in .env."
        }

    if isinstance(local_image_paths, str):
        local_image_paths = [local_image_paths]

    auth = OAuth1(
        TWITTER_API_KEY,
        client_secret=TWITTER_API_SECRET,
        resource_owner_key=TWITTER_ACCESS_TOKEN,
        resource_owner_secret=TWITTER_ACCESS_TOKEN_SECRET
    )

    media_ids = []
    try:
        # Step 1: Upload media items via Twitter v1.1 upload API (max 4 per tweet)
        upload_url = "https://upload.twitter.com/1.1/media/upload.json"
        for p in local_image_paths[:4]:
            path = Path(p).resolve()
            if not path.exists():
                continue
            with open(path, "rb") as f:
                res = requests.post(upload_url, auth=auth, files={"media": f}, timeout=30)
            res_json = res.json()
            mid = res_json.get("media_id_string")
            if mid:
                media_ids.append(mid)
            else:
                return {"success": False, "error": f"Twitter media upload failed: {res_json}"}

        # Step 2: Create Tweet via Twitter v2 API
        tweet_url = "https://api.twitter.com/2/tweets"
        payload = {"text": tweet_text}
        if media_ids:
            payload["media"] = {"media_ids": media_ids}

        tweet_res = requests.post(tweet_url, auth=auth, json=payload, timeout=20)
        res_json = tweet_res.json()

        if tweet_res.status_code in (200, 201) and "data" in res_json:
            return {"success": True, "post_id": res_json["data"].get("id"), "platform": "X (Twitter)"}
        else:
            return {"success": False, "error": f"Twitter Tweet Creation Error ({tweet_res.status_code}): {res_json}"}

    except Exception as e:
        return {"success": False, "error": str(e)}


def post_video_to_x(local_video_path: str, tweet_text: str) -> dict:
    """
    Uploads an MP4 video via Twitter chunked upload (INIT/APPEND/FINALIZE/STATUS)
    and creates a Tweet on X (Twitter).
    """
    import time

    if not (TWITTER_API_KEY and TWITTER_API_SECRET and TWITTER_ACCESS_TOKEN and TWITTER_ACCESS_TOKEN_SECRET):
        return {
            "success": False,
            "skipped": True,
            "platform": "X (Twitter)",
            "error": "Twitter credentials missing in .env.",
        }

    path = Path(local_video_path).resolve()
    if not path.exists():
        return {"success": False, "error": f"Video file not found: {path}"}

    auth = OAuth1(
        TWITTER_API_KEY,
        client_secret=TWITTER_API_SECRET,
        resource_owner_key=TWITTER_ACCESS_TOKEN,
        resource_owner_secret=TWITTER_ACCESS_TOKEN_SECRET,
    )
    upload_url = "https://upload.twitter.com/1.1/media/upload.json"

    try:
        total_bytes = path.stat().st_size
        init_res = requests.post(
            upload_url,
            auth=auth,
            data={
                "command": "INIT",
                "media_type": "video/mp4",
                "total_bytes": total_bytes,
                "media_category": "tweet_video",
            },
            timeout=30,
        )
        if init_res.status_code not in (200, 202):
            return {"success": False, "error": f"Twitter video INIT failed: {init_res.text}"}
        media_id = init_res.json().get("media_id_string") or str(init_res.json().get("media_id", ""))
        if not media_id:
            return {"success": False, "error": f"Twitter video INIT missing media_id: {init_res.text}"}

        chunk_size = 4 * 1024 * 1024
        with open(path, "rb") as f:
            seg = 0
            while True:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                app_res = requests.post(
                    upload_url,
                    auth=auth,
                    data={"command": "APPEND", "media_id": media_id, "segment_index": seg},
                    files={"media": chunk},
                    timeout=60,
                )
                if app_res.status_code not in (200, 204):
                    return {"success": False, "error": f"Twitter video APPEND failed (seg {seg}): {app_res.text}"}
                seg += 1

        fin_res = requests.post(
            upload_url,
            auth=auth,
            data={"command": "FINALIZE", "media_id": media_id},
            timeout=30,
        )
        if fin_res.status_code not in (200, 201):
            return {"success": False, "error": f"Twitter video FINALIZE failed: {fin_res.text}"}

        proc_info = fin_res.json().get("processing_info")
        for _ in range(20):
            if not proc_info:
                break
            state = proc_info.get("state")
            if state == "succeeded":
                break
            if state == "failed":
                return {"success": False, "error": f"Twitter video processing failed: {proc_info}"}
            time.sleep(proc_info.get("check_after_secs", 5))
            st_res = requests.get(
                upload_url,
                auth=auth,
                params={"command": "STATUS", "media_id": media_id},
                timeout=20,
            )
            proc_info = st_res.json().get("processing_info", {})

        tweet_res = requests.post(
            "https://api.twitter.com/2/tweets",
            auth=auth,
            json={"text": tweet_text, "media": {"media_ids": [media_id]}},
            timeout=20,
        )
        res_json = tweet_res.json()
        if tweet_res.status_code in (200, 201) and "data" in res_json:
            return {"success": True, "post_id": res_json["data"].get("id"), "platform": "X (Twitter Video)"}
        return {"success": False, "error": f"Twitter Video Tweet Error ({tweet_res.status_code}): {res_json}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
