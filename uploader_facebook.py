import requests
from config import META_ACCESS_TOKEN, FACEBOOK_PAGE_ID
import time
from logger import get_logger
logger = get_logger(__name__)

def upload_to_facebook(video_url, caption):
    # Fetch Page Access Token using the User Token
    token_url = f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}?fields=access_token&access_token={META_ACCESS_TOKEN}"
    try:
        token_res = requests.get(token_url).json()
        page_access_token = token_res.get('access_token', META_ACCESS_TOKEN)
    except Exception as e:
        logger.error(f"Failed to fetch Page Access Token: {e}")
        page_access_token = META_ACCESS_TOKEN

    logger.info("Initializing Facebook Reels Upload...")
    start_url = f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/video_reels"
    start_payload = {
        "upload_phase": "start",
        "access_token": page_access_token
    }
    
    start_res = requests.post(start_url, data=start_payload).json()
    video_id = start_res.get('video_id')
    upload_url = start_res.get('upload_url')
    
    if not video_id or not upload_url:
        logger.error(f"Failed to initialize Facebook upload: {start_res}")
        return False
        
    logger.info(f"Uploading Video Data to Facebook (ID: {video_id})...")
    video_response = requests.get(video_url)
    video_data = video_response.content
    
    upload_headers = {
        "Authorization": f"OAuth {page_access_token}",
        "offset": "0",
        "X-Entity-Length": str(len(video_data))
    }
    
    upload_res = requests.post(
        upload_url, 
        data=video_data, 
        headers=upload_headers
    )
    
    if upload_res.status_code != 200:
        logger.error(f"Failed to upload video stream to Facebook: {upload_res.text}")
        return False
        
    logger.info("Publishing Facebook Reel...")
    finish_url = f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/video_reels"
    finish_payload = {
        "access_token": page_access_token,
        "upload_phase": "finish",
        "video_id": video_id,
        "video_state": "PUBLISHED",
        "description": caption
    }
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            response = requests.post(finish_url, data=finish_payload, timeout=60)
            if response.status_code == 200 and response.json().get('success'):
                logger.info("✅ Facebook Reel uploaded successfully!")
                return True
            else:
                logger.error(f"Facebook API Error on attempt {attempt+1}: {response.text}")
        except Exception as e:
            logger.error(f"Facebook Exception on attempt {attempt+1}: {e}")
        
        logger.warning("Retrying Facebook in 5 seconds...")
        time.sleep(5)
        
    logger.error("Failed to publish Facebook Reel after retries.")
    return False