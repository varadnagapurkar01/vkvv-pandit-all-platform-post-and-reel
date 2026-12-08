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
