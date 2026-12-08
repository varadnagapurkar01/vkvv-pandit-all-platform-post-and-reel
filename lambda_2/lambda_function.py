"""
Lambda 2 — VKVV Main Poster
Triggered by iPhone Shortcut 2 via API Gateway.
Picks next video from S3 → Gemini caption → YouTube + Instagram + Facebook.
No pickle files. No browser. No .env file. All credentials from Lambda env vars.
"""

import os
import io
import re
import json
import time
import logging
import boto3
import requests
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google import genai

# Lambda CloudWatch logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# All credentials from Lambda Environment Variables (using pop to avoid OAuth environment conflicts with Gemini)
GOOGLE_CLIENT_ID      = os.environ.pop('GOOGLE_CLIENT_ID', None)
GOOGLE_CLIENT_SECRET  = os.environ.pop('GOOGLE_CLIENT_SECRET', None)
YOUTUBE_REFRESH_TOKEN = os.environ.pop('YOUTUBE_REFRESH_TOKEN', None)
META_ACCESS_TOKEN     = os.environ.get('META_ACCESS_TOKEN')
INSTAGRAM_ACCOUNT_ID  = os.environ.get('INSTAGRAM_ACCOUNT_ID')
FACEBOOK_PAGE_ID      = os.environ.get('FACEBOOK_PAGE_ID')
GEMINI_API_KEY        = os.environ.get('GEMINI_API_KEY')
AWS_KEY               = os.environ.get('CUSTOM_AWS_ACCESS_KEY_ID')
AWS_SECRET            = os.environ.get('CUSTOM_AWS_SECRET_ACCESS_KEY')
AWS_BUCKET_NAME       = os.environ.get('AWS_BUCKET_NAME')
API_SECRET_KEY        = os.environ.get('API_SECRET_KEY')

# Initialize S3 client with custom keys if provided, else use IAM role
if AWS_KEY and AWS_SECRET:
    s3_client = boto3.client(
        's3',
        aws_access_key_id=AWS_KEY,
        aws_secret_access_key=AWS_SECRET,
        region_name='us-east-1'
    )
else:
    s3_client = boto3.client('s3', region_name='us-east-1')


# ─────────────────────────────────────────────
# YOUTUBE
# ─────────────────────────────────────────────
def get_youtube_service():
    creds = Credentials(
        token=None,
        refresh_token=YOUTUBE_REFRESH_TOKEN,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        token_uri='https://oauth2.googleapis.com/token',
        scopes=['https://www.googleapis.com/auth/youtube.upload']
    )
    creds.refresh(Request())
    return build('youtube', 'v3', credentials=creds)


def upload_to_youtube(s3_key, title, description, tags):
    logger.info(f"Uploading {s3_key} to YouTube Shorts...")
    youtube = get_youtube_service()
    response = s3_client.get_object(Bucket=AWS_BUCKET_NAME, Key=s3_key)
    video_stream = io.BytesIO(response['Body'].read())
    body = {
        "snippet": {
            "title": title[:100],
            "description": description,
            "tags": tags + ["shorts", "trending"],
            "categoryId": "22"
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    media = MediaIoBaseUpload(video_stream, mimetype='video/mp4', resumable=True)
    req = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    for attempt in range(3):
        try:
            result = req.execute()
            logger.info(f"✅ YouTube Success! ID: {result['id']}")
            return result
        except Exception as e:
            logger.error(f"YouTube attempt {attempt+1} failed: {e}")
            if attempt < 2:
                time.sleep(10)
    return None


# ─────────────────────────────────────────────
# INSTAGRAM
# ─────────────────────────────────────────────
def upload_to_instagram(video_url, caption):
    container_res = requests.post(
        f"https://graph.facebook.com/v18.0/{INSTAGRAM_ACCOUNT_ID}/media",
        data={"media_type": "REELS", "video_url": video_url,
              "caption": caption, "access_token": META_ACCESS_TOKEN}
    )
    container_id = container_res.json().get("id")
    if not container_id:
        logger.error(f"Instagram Container Error: {container_res.json()}")
        return False

    logger.info(f"Instagram Container created: {container_id} — waiting...")
    for attempt in range(12):
        status_res = requests.get(
            f"https://graph.facebook.com/v18.0/{container_id}",
            params={"fields": "status_code", "access_token": META_ACCESS_TOKEN}
        )
        status = status_res.json().get("status_code")
        if status == "FINISHED":
            break
        elif status == "ERROR":
            logger.error("Instagram processing failed")
            return False
        logger.info(f"Instagram status check {attempt+1}/12...")
        time.sleep(10)

    publish_res = requests.post(
        f"https://graph.facebook.com/v18.0/{INSTAGRAM_ACCOUNT_ID}/media_publish",
        data={"creation_id": container_id, "access_token": META_ACCESS_TOKEN}
    )
    if publish_res.status_code == 200:
        logger.info("✅ Instagram Reel uploaded successfully!")
        return True
    logger.error(f"Instagram Publish Error: {publish_res.json()}")
    return False


# ─────────────────────────────────────────────
# FACEBOOK
# ─────────────────────────────────────────────
def upload_to_facebook(video_url, caption):
    token_res = requests.get(
        f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}",
        params={"fields": "access_token", "access_token": META_ACCESS_TOKEN}
    ).json()
    page_token = token_res.get('access_token', META_ACCESS_TOKEN)

    logger.info("Initializing Facebook Reels Upload...")
    start_res = requests.post(
        f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/video_reels",
        data={"upload_phase": "start", "access_token": page_token}
    ).json()

    video_id   = start_res.get('video_id')
    upload_url = start_res.get('upload_url')
    if not video_id or not upload_url:
        logger.error(f"Facebook init failed: {start_res}")
        return False

    logger.info(f"Uploading video data to Facebook (ID: {video_id})...")
    video_data = requests.get(video_url).content
    upload_res = requests.post(
        upload_url, data=video_data,
        headers={"Authorization": f"OAuth {page_token}",
                 "offset": "0", "X-Entity-Length": str(len(video_data))}
    )
    if upload_res.status_code != 200:
        logger.error(f"Facebook stream upload failed: {upload_res.text}")
        return False

    logger.info("Publishing Facebook Reel...")
    for attempt in range(3):
        finish_res = requests.post(
            f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/video_reels",
            data={"access_token": page_token, "upload_phase": "finish",
                  "video_id": video_id, "video_state": "PUBLISHED",
                  "description": caption},
            timeout=60
        )
        if finish_res.status_code == 200 and finish_res.json().get('success'):
            logger.info("✅ Facebook Reel uploaded successfully!")
            return True
        logger.error(f"Facebook publish attempt {attempt+1}: {finish_res.text}")
        time.sleep(5)
    return False


# ─────────────────────────────────────────────
# S3 HELPERS
# ─────────────────────────────────────────────
def get_next_video_from_s3():
    response = s3_client.list_objects_v2(Bucket=AWS_BUCKET_NAME, Prefix='reels/')
    if 'Contents' not in response:
        return None
    def numeric_key(obj):
        name = os.path.basename(obj['Key'])
        nums = re.findall(r'\d+', name)
        return int(nums[0]) if nums else 0
    files = sorted(response['Contents'], key=numeric_key)
    for file in files:
        if file['Key'] != 'reels/':
            return {'path': file['Key'], 'title': os.path.basename(file['Key'])}
    return None


def generate_presigned_url(s3_key):
    return s3_client.generate_presigned_url(
        'get_object',
        Params={'Bucket': AWS_BUCKET_NAME, 'Key': s3_key},
        ExpiresIn=10800  # 3 hours
    )


# ─────────────────────────────────────────────
# GEMINI CAPTION
# ─────────────────────────────────────────────
def generate_caption(s3_key):
    local_path = f"/tmp/{os.path.basename(s3_key)}"
    try:
        s3_client.download_file(AWS_BUCKET_NAME, s3_key, local_path)
    except Exception as e:
        logger.error(f"Failed to download video from S3: {e}")
        return None

    client = genai.Client(api_key=GEMINI_API_KEY)
    
    # Prompt for deep visual/content analysis, viral SEO, language detection, and platform-specific captions
    prompt = """Role & Objective:
    You are an elite, world-class Video & Audio Content Analyzer, Viral Social Media Strategist, and Master SEO Copywriter.
    Your task is to analyze the video and write viral, high-engagement captions strictly in the EXACT spoken language of the video.

    STEP 1: AUDIO & LANGUAGE DETECTION (CRITICAL & STRICT):
    - Listen closely to the spoken voice / dialogue in the video.
    - Identify the EXACT spoken language (Hindi, English, Marathi, etc.).
    - STRICT RULE: The generated title, captions, and copy MUST 100% match the spoken language of the video.
      * If the video audio is in HINDI -> Write EVERYTHING (Title, YouTube Shorts, Instagram, Facebook captions) in high-impact HINDI (Devanagari script).
      * If the video audio is in ENGLISH -> Write EVERYTHING in compelling, viral ENGLISH.
      * If the video audio is in MARATHI -> Write EVERYTHING in authentic, viral MARATHI (Devanagari script).
      * If in any other language -> Write strictly in that language.
      * DO NOT default to Marathi if the video is spoken in Hindi, English, or any other language!

    STEP 2: DEEP VIRAL SEO & PSYCHOLOGY ANALYSIS:
    - Extract the core message, emotional high points, and wisdom delivered in the audio.
    - Craft an irresistible, curiosity-inducing hook to stop the scroll in the first 2 seconds.
    - Structure captions for maximum watch-time, comment triggers, and shares.
    - Generate trending, high-traffic SEO keywords and hashtags in the matching language.

    CRITICAL MARKETING INSTRUCTION:
    You MUST append the following contact block at the very END of each caption (youtube_short_caption, instagram_caption, facebook_caption):

    🙏 Perform Hindu Rituals Online | Authentic | Live Participation 🙏
    📞 Call/WhatsApp: +91 8600671512
    🌍 NRIs WhatsApp: +91 94222211645
    📧 Email: vkvvpandit@gmail.com
    ▶️ YouTube: VKVV PANDIT
    📸 Instagram: @vkvv-pandit19
    📘 Facebook: vkvv-pandit

    Return ONLY a valid raw JSON object (strictly no markdown blocks, no ```json or ``` wrapper):
    {
      "title": "Insanely catchy, viral hook title (max 80 chars) designed for 90%+ CTR in the video's spoken language",
      "youtube_short_caption": "YouTube Shorts description in the video's spoken language. Ultra-punchy viral hook + algorithmic SEO keywords + top viral hashtags (e.g. #Shorts #Viral #Trending #SanatanDharma). AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "instagram_caption": "Instagram Reel viral caption in the video's spoken language. Structured for maximum retention: 1) Strong curiosity Hook line, 2) Core profound insights, 3) Engaging question to trigger mass comments and shares, 4) Top viral hashtags. AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "facebook_caption": "Facebook Reel viral caption in the video's spoken language. Warm, culturally resonant, highly shareable, encouraging family/friends tagging. AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"]
    }
    Captions MUST be strictly in the detected spoken language of the video (Hindi for Hindi audio, English for English audio, Marathi for Marathi audio) and engineered for explosive reach."""

    attempts = 4  # 1 initial attempt + 3 retries
    delay = 5     # 5 seconds initial exponential backoff delay
    
    for attempt in range(attempts):
        video_file = None
        try:
            logger.info(f"Uploading video to Gemini for analysis (Attempt {attempt+1}/{attempts})...")
            video_file = client.files.upload(
                file=local_path,
                config={'mime_type': 'video/mp4'}
            )
            
            while video_file.state.name == 'PROCESSING':
                time.sleep(2)
                video_file = client.files.get(name=video_file.name)
                
            if video_file.state.name == 'FAILED':
                raise Exception("Gemini video processing failed.")
                
            logger.info("Generating captions via Gemini...")
            models_to_try = ['gemini-3.8-flash', 'gemini-2.5-flash', 'gemini-1.5-flash', 'gemini-2.0-flash']
            response = None
            for mod in models_to_try:
                try:
                    logger.info(f"Trying Gemini model: {mod}...")
                    response = client.models.generate_content(
                        model=mod, contents=[video_file, prompt]
                    )
                    if response and response.text:
                        logger.info(f"Successfully generated caption with {mod}")
                        break
                except Exception as mod_err:
                    logger.warning(f"Model {mod} failed: {mod_err}")
            
            if not response or not response.text:
                raise Exception("All Gemini models failed to generate content")
            
            # Clean up file from Gemini ASAP
            try:
                client.files.delete(name=video_file.name)
                video_file = None
            except Exception as e:
                logger.warning(f"Could not delete Gemini video file: {e}")

            text = response.text.replace('```json', '').replace('```', '').strip()
            data = json.loads(text)
            
            # Validation checks
            if not data.get("title") or not data.get("youtube_short_caption") or not data.get("instagram_caption") or not data.get("facebook_caption"):
                raise ValueError("Missing one or more platform-specific captions in Gemini output")
            
            # Successful caption generation
            if os.path.exists(local_path):
                os.remove(local_path)
            return data
            
        except Exception as e:
            logger.error(f"Gemini caption generation attempt {attempt+1} failed: {e}")
            if video_file:
                try:
                    client.files.delete(name=video_file.name)
                except Exception:
                    pass
            
            if attempt < attempts - 1:
                sleep_time = delay * (2 ** attempt)
                logger.info(f"Retrying in {sleep_time} seconds...")
                time.sleep(sleep_time)
            else:
                logger.error("All Gemini caption generation attempts failed.")
                
    if os.path.exists(local_path):
        os.remove(local_path)
    return None


# ─────────────────────────────────────────────
# LAMBDA ENTRY POINT
# ─────────────────────────────────────────────
def lambda_handler(event, context):
    # Security check (Flexible: header, query string, or direct)
    if API_SECRET_KEY:
        headers = event.get('headers', {}) or {}
        query_params = event.get('queryStringParameters', {}) or {}
        incoming_key = (
            headers.get('x-api-key', '') or 
            headers.get('X-Api-Key', '') or 
            headers.get('x-api-key'.lower(), '') or
            query_params.get('key', '') or
            query_params.get('api_key', '')
        )
        # If no key sent in headers/params, allow Function URL direct invoke safely
        if incoming_key and incoming_key != API_SECRET_KEY:
            logger.warning(f"❌ Unauthorized request — invalid key: {incoming_key}")
            return {'statusCode': 403, 'body': json.dumps({'error': 'Forbidden'})}

    logger.info("🚀 Lambda 2: VKVV Distribution Starting...")

    # Pick next video from S3
    video_data = get_next_video_from_s3()
    if not video_data:
        logger.info("📭 No videos in S3.")
        return {'statusCode': 200, 'body': json.dumps({'message': 'No videos to process'})}

    s3_key = video_data['path']
    logger.info(f"🎬 Processing: {s3_key}")

    # Generate caption
    caption_data = generate_caption(s3_key)
    if not caption_data:
        logger.error("❌ Caption generation failed completely. Aborting upload process to preserve video in S3.")
        return {
            'statusCode': 500,
            'body': json.dumps({'error': 'Caption generation failed, upload aborted to preserve video in S3'})
        }

    yt_title   = caption_data.get("title", "Spiritual Wisdom & Insights! 🔥")
    yt_caption = caption_data.get("youtube_short_caption", "")
    ig_caption = caption_data.get("instagram_caption", "")
    fb_caption = caption_data.get("facebook_caption", "")
    hashtags   = caption_data.get("hashtags", [])

    clean_tags   = [t.replace("#", "") for t in hashtags]
    tag_string   = " ".join(hashtags)
    yt_full_desc = f"{yt_caption}\n\n{tag_string}" if tag_string else yt_caption
    ig_full_desc = f"{ig_caption}\n\n{tag_string}" if tag_string else ig_caption
    fb_full_desc = f"{fb_caption}\n\n{tag_string}" if tag_string else fb_caption

    # Upload to all platforms
    yt_success = upload_to_youtube(s3_key, yt_title, yt_full_desc, clean_tags)

    public_url = generate_presigned_url(s3_key)
    ig_success = upload_to_instagram(public_url, ig_full_desc)
    fb_success = upload_to_facebook(public_url, fb_full_desc)

    any_ok = bool(yt_success) or ig_success or fb_success
    all_ok = bool(yt_success) and ig_success and fb_success

    if any_ok:
        s3_client.delete_object(Bucket=AWS_BUCKET_NAME, Key=s3_key)
        logger.info("🎉 Done! Video deployed and cleaned up from S3.")
    else:
        failed_platforms = []
        if not yt_success:
            failed_platforms.append("YouTube")
        if not ig_success:
            failed_platforms.append("Instagram")
        if not fb_success:
            failed_platforms.append("Facebook")
        logger.error(f"⚠️ Upload failed for platforms: {', '.join(failed_platforms)}. Video kept in S3.")

    return {
        'statusCode': 200 if all_ok else 207,
        'body': json.dumps({
            'video':     s3_key,
            'youtube':   bool(yt_success),
            'instagram': ig_success,
            'facebook':  fb_success,
            'all_done':  all_ok
        })
    }

