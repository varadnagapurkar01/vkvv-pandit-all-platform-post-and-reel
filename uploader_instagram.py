import requests
from config import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID
from logger import get_logger
logger = get_logger(__name__)

def upload_to_instagram(video_url, caption):
    try:
        # Step 1: Create container
        container_url = f"https://graph.facebook.com/v18.0/{INSTAGRAM_ACCOUNT_ID}/media"
        container_payload = {
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption,
            "access_token": META_ACCESS_TOKEN
        }
        container_res = requests.post(container_url, data=container_payload)
        container_id = container_res.json().get("id")

        if not container_id:
            logger.error(f"Instagram Container Error: {container_res.json()}")
            return False

        logger.info(f"Instagram Container created: {container_id} — waiting for processing...")

        # Step 2: Poll for completion before publish
        import time
        status_url = f"https://graph.facebook.com/v18.0/{container_id}"
        status_params = {
            "fields": "status_code",
            "access_token": META_ACCESS_TOKEN
        }

        max_attempts = 12
        attempt = 0
        ready = False

        while attempt < max_attempts:
            logger.info(f"Instagram checking container status (Attempt {attempt+1}/{max_attempts})...")
            status_res = requests.get(status_url, params=status_params)
            
            if status_res.status_code == 200:
                status = status_res.json().get("status_code")
                if status == "FINISHED":
                    logger.info("Instagram container processing FINISHED!")
                    ready = True
                    break
                elif status == "ERROR":
                    logger.error("Instagram container processing failed on Instagram side.")
                    return False
                else:
                    time.sleep(10)
            else:
                logger.warning(f"Instagram status check error: {status_res.text}")
                time.sleep(10)
            
            attempt += 1


        if not ready:
            print("Instagram processing timed out.")
            return False

        publish_url = f"https://graph.facebook.com/v18.0/{INSTAGRAM_ACCOUNT_ID}/media_publish"
        publish_payload = {
            "creation_id": container_id,
            "access_token": META_ACCESS_TOKEN
        }
        publish_res = requests.post(publish_url, data=publish_payload)

        if publish_res.status_code == 200:
            logger.info("✅ Instagram Reel uploaded successfully!")
            return True
        else:
            logger.error(f"Instagram Publish Error: {publish_res.json()}")
            return False

    except Exception as e:
        logger.error(f"Instagram Exception: {e}")
        return False