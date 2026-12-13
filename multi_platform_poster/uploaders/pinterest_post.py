import requests
from ..config import PINTEREST_ACCESS_TOKEN, PINTEREST_BOARD_ID


def post_to_pinterest(image_url: str, title: str, description: str, link: str = None) -> dict:
    """
    Creates a Pin on Pinterest using Pinterest API v5.
    Requires public image URL (hosted on S3).
    """
    if not PINTEREST_ACCESS_TOKEN or not PINTEREST_BOARD_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Pinterest",
            "error": "Pinterest credentials (PINTEREST_ACCESS_TOKEN / PINTEREST_BOARD_ID) not configured in .env."
        }

    headers = {
        "Authorization": f"Bearer {PINTEREST_ACCESS_TOKEN}",
        "Content-Type": "application/json"
    }

    payload = {
        "board_id": PINTEREST_BOARD_ID,
        "title": title[:100],
        "description": description[:800],
        "media_source": {
            "source_type": "image_url",
            "url": image_url
        }
    }
    if link:
        payload["link"] = link

    try:
        res = requests.post("https://api.pinterest.com/v5/pins", headers=headers, json=payload, timeout=25)
        res_json = res.json()

        if res.status_code in (200, 201) and "id" in res_json:
            return {"success": True, "pin_id": res_json["id"], "platform": "Pinterest"}
        else:
            return {"success": False, "error": f"Pinterest Pin Creation Error ({res.status_code}): {res_json}"}

    except Exception as e:
        return {"success": False, "error": str(e)}


def post_video_to_pinterest(
    local_video_path: str,
    cover_image_url: str | None,
    title: str,
    description: str,
    link: str = None,
) -> dict:
    """
    Creates a Video Pin on Pinterest using Pinterest API v5 (/v5/media + /v5/pins).
    """
    import time
    from pathlib import Path

    if not PINTEREST_ACCESS_TOKEN or not PINTEREST_BOARD_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Pinterest",
            "error": "Pinterest credentials (PINTEREST_ACCESS_TOKEN / PINTEREST_BOARD_ID) not configured in .env.",
        }

    path = Path(local_video_path).resolve()
    if not path.exists():
        return {"success": False, "error": f"Video file not found: {path}"}

    headers = {
        "Authorization": f"Bearer {PINTEREST_ACCESS_TOKEN}",
        "Content-Type": "application/json",
    }

    try:
        reg_res = requests.post(
            "https://api.pinterest.com/v5/media",
            headers=headers,
            json={"media_type": "video"},
            timeout=25,
        )
        reg_json = reg_res.json()
        media_id = reg_json.get("media_id")
        upload_url = reg_json.get("upload_url")
        upload_params = reg_json.get("upload_parameters") or {}

        if not media_id or not upload_url:
            return {"success": False, "error": f"Pinterest video register failed: {reg_json}"}

        with open(path, "rb") as f:
            up_res = requests.post(
                upload_url,
                data=upload_params,
                files={"file": (path.name, f, "video/mp4")},
                timeout=120,
            )
        if up_res.status_code not in (200, 201, 204):
            return {"success": False, "error": f"Pinterest video S3 upload failed ({up_res.status_code}): {up_res.text}"}

        ready = False
        for _ in range(20):
            time.sleep(4)
            st_res = requests.get(
                f"https://api.pinterest.com/v5/media/{media_id}",
                headers={"Authorization": f"Bearer {PINTEREST_ACCESS_TOKEN}"},
                timeout=15,
            )
            st_json = st_res.json()
            status = st_json.get("status")
            if status == "succeeded":
                ready = True
                break
            if status == "failed":
                return {"success": False, "error": f"Pinterest video processing failed: {st_json}"}

        if not ready:
            return {"success": False, "error": "Pinterest video processing timed out."}

        media_source = {"source_type": "video_id", "media_id": media_id}
        if cover_image_url:
            media_source["cover_image_url"] = cover_image_url
        else:
            media_source["cover_image_key_frame_time"] = 1

        payload = {
            "board_id": PINTEREST_BOARD_ID,
            "title": title[:100],
            "description": description[:800],
            "media_source": media_source,
        }
        if link:
            payload["link"] = link

        pin_res = requests.post("https://api.pinterest.com/v5/pins", headers=headers, json=payload, timeout=25)
        pin_json = pin_res.json()
        if pin_res.status_code in (200, 201) and "id" in pin_json:
            return {"success": True, "pin_id": pin_json["id"], "platform": "Pinterest (Video)"}
        return {"success": False, "error": f"Pinterest Video Pin Error ({pin_res.status_code}): {pin_json}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
