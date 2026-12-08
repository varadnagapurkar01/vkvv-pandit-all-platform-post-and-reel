import time
import requests
from ..config import THREADS_ACCESS_TOKEN, THREADS_USER_ID


def post_to_threads(image_url: str, text: str) -> dict:
    """
    Publishes an image post to Threads via Threads API.
    """
    if not THREADS_ACCESS_TOKEN or not THREADS_USER_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Threads",
            "error": "Threads credentials (THREADS_ACCESS_TOKEN / THREADS_USER_ID) not configured in .env."
        }

    try:
        # Step 1: Create Container
        container_url = f"https://graph.threads.net/v1.0/{THREADS_USER_ID}/threads"
        payload = {
            "text": text,
            "access_token": THREADS_ACCESS_TOKEN
        }
        if image_url:
            payload["media_type"] = "IMAGE"
            payload["image_url"] = image_url
        else:
            payload["media_type"] = "TEXT"

        res = requests.post(container_url, data=payload, timeout=25).json()
        container_id = res.get("id")

        if not container_id:
            return {"success": False, "error": f"Threads container error: {res}"}

        time.sleep(3)

        # Step 2: Publish Container
        publish_url = f"https://graph.threads.net/v1.0/{THREADS_USER_ID}/threads_publish"
        pub_res = requests.post(publish_url, data={"creation_id": container_id, "access_token": THREADS_ACCESS_TOKEN}, timeout=25).json()

        if "id" in pub_res:
            return {"success": True, "post_id": pub_res["id"], "platform": "Threads"}
        else:
            return {"success": False, "error": f"Threads publish error: {pub_res}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
