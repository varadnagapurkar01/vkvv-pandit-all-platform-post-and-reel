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


def post_video_to_threads(video_url: str, text: str) -> dict:
    """
    Publishes a video post (e.g., photo + Instagram song MP4) to Threads via Threads API.
    """
    if not THREADS_ACCESS_TOKEN or not THREADS_USER_ID:
        return {
            "success": False,
            "skipped": True,
            "platform": "Threads",
            "error": "Threads credentials (THREADS_ACCESS_TOKEN / THREADS_USER_ID) not configured in .env.",
        }

    try:
        container_url = f"https://graph.threads.net/v1.0/{THREADS_USER_ID}/threads"
        payload = {
            "media_type": "VIDEO",
            "video_url": video_url,
            "text": text[:500],
            "access_token": THREADS_ACCESS_TOKEN,
        }
        res = requests.post(container_url, data=payload, timeout=30).json()
        container_id = res.get("id")
        if not container_id:
            return {"success": False, "error": f"Threads video container error: {res}"}

        # Poll container status until FINISHED
        status_url = f"https://graph.threads.net/v1.0/{container_id}"
        ready = False
        for _ in range(18):
            time.sleep(5)
            st_res = requests.get(
                status_url,
                params={"fields": "status,error_message", "access_token": THREADS_ACCESS_TOKEN},
                timeout=15,
            )
            if st_res.status_code == 200:
                st_json = st_res.json()
                status = st_json.get("status")
                if status == "FINISHED":
                    ready = True
                    break
                if status in ("ERROR", "EXPIRED"):
                    return {"success": False, "error": f"Threads video processing failed: {st_json}"}

        if not ready:
            return {"success": False, "error": "Threads video processing timed out."}

        publish_url = f"https://graph.threads.net/v1.0/{THREADS_USER_ID}/threads_publish"
        pub_res = requests.post(
            publish_url,
            data={"creation_id": container_id, "access_token": THREADS_ACCESS_TOKEN},
            timeout=25,
        ).json()

        if "id" in pub_res:
            return {"success": True, "post_id": pub_res["id"], "platform": "Threads (Video)"}
        return {"success": False, "error": f"Threads video publish error: {pub_res}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
