import json
import time
import os
import boto3
from config import GEMINI_API_KEY, AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_BUCKET_NAME, AWS_REGION
from logger import get_logger
from google import genai

logger = get_logger(__name__)

# Configure new Gemini API client
if GEMINI_API_KEY:
    client = genai.Client(api_key=GEMINI_API_KEY)
else:
    logger.error("⚠️ GEMINI_API_KEY not found in config!")
    client = None

# S3 Client for downloading the video
s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

def download_video_from_s3(s3_key, local_path):
    try:
        s3_client.download_file(AWS_BUCKET_NAME, s3_key, local_path)
        return True
    except Exception as e:
        logger.error(f"Failed to download video from S3: {e}")
        return False

def generate_caption(s3_key, category="AI Video", extra_context=""):
    logger.info(f"Generating caption for video: {s3_key} (Category: {category}) using Gemini multimodal analysis")
    
    base_name = os.path.basename(s3_key)
    if not base_name.lower().endswith(('.mp4', '.mov', '.avi', '.mkv', '.webm')):
        base_name += ".mp4"
    local_video_path = f"temp_{base_name}"
    
    # We must download the video so Gemini can actually watch/listen to it
    if not download_video_from_s3(s3_key, local_video_path):
        return json.dumps({"title": "Spiritual Wisdom & Insights! 🔥", "youtube_short_caption": "Powerful thought! #Shorts", "instagram_caption": "Must watch this video! #Motivation", "facebook_caption": "Must watch this video! #Viral", "hashtags": ["#Spiritual", "#Wisdom"]})
    
    if category == "AI Video":
        analysis_instruction = """Role & Objective:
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
    - Generate trending, high-traffic SEO keywords and hashtags in the matching language."""
    else:
        analysis_instruction = f"""Role & Objective:
    You are an elite, world-class Video Content Analyzer and Devotional/Spiritual Media Copywriter.
    - CATEGORY: {category}
    - CONTEXT / DETAILS: {extra_context if extra_context else 'Real video / ritual footage'}
    - NOTE: This is a real ritual/temple footage (may have Vedic chants or BGM).
    
    1. Observe the visuals, sacred atmosphere, rituals, devotion, and aesthetic work/vibes.
    2. Write deeply authentic, inspiring, and engaging captions resonant with {category}.
    3. Language: Default to Marathi (Devanagari) or Hindi/English based on context and cultural resonance.
    4. Perform Viral SEO & Audience Psychology analysis with high-traffic devotional hashtags."""

    prompt = f"""{analysis_instruction}

    CRITICAL MARKETING INSTRUCTION:
    You MUST append the following contact block at the very END of each caption (youtube_short_caption, instagram_caption, facebook_caption):

    🙏 Perform Hindu Rituals Online | Authentic | Live Participation 🙏
    📞 NRIs  Call/WhatsApp: +91 8600671512
    🌍 Alternative : +91 94222211645
    📧 Email: vkvvpandit@gmail.com
    ▶️ YouTube: VKVV PANDIT
    📸 Instagram: @vkvv_pandit19
    📘 Facebook: vkvv-pandit

    Based on the video analysis, return ONLY valid raw JSON in the following format (strictly no markdown blocks, no ```json wrapper):
    {{
      "title": "Insanely catchy, viral hook title (max 80 chars) designed to achieve 90%+ CTR in the video's spoken language",
      "youtube_short_caption": "YouTube Short description in the video's spoken language. Ultra-punchy viral hook + algorithmic SEO keywords + top viral hashtags (e.g. #Shorts #Viral #Trending #SanatanDharma). AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "instagram_caption": "Instagram Reel viral caption in the video's spoken language. Structured for maximum retention: 1) Strong curiosity Hook line, 2) Core profound insights/essence, 3) Engaging question to trigger comments/shares, 4) Top viral hashtags. AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "facebook_caption": "Facebook Reel viral caption in the video's spoken language. Warm, culturally resonant, highly shareable, encouraging family/friends tagging. AT THE END, APPEND THE CONTACT BLOCK EXACTLY AS PROVIDED ABOVE.",
      "hashtags": ["#tag1", "#tag2", "#tag3", "#tag4", "#tag5"]
    }}
    Captions MUST be strictly in the detected spoken language of the video (Hindi for Hindi audio, English for English audio, Marathi for Marathi audio) and engineered for explosive reach."""

    attempts = 4
    delay = 5
    
    for attempt in range(attempts):
        video_file = None
        try:
            if not client:
                raise Exception("Gemini client not initialized")
                
            logger.info(f"Uploading video to Gemini for analysis (Attempt {attempt+1}/{attempts})...")
            video_file = client.files.upload(
                file=local_video_path,
                config={'mime_type': 'video/mp4'}
            )
            
            logger.info("Waiting for video processing on Gemini servers...")
            while video_file.state.name == 'PROCESSING':
                time.sleep(2)
                video_file = client.files.get(name=video_file.name)
                
            if video_file.state.name == 'FAILED':
                raise Exception("Gemini video processing failed.")
                
            logger.info("Video processed. Analyzing context and generating captions...")
            
            models_to_try = ['gemini-3-flash-preview', 'gemini-3.8-flash', 'gemini-flash-latest', 'gemini-flash-lite-latest', 'gemini-3.5-flash-lite']
            response = None
            last_err = None
            
            for mod in models_to_try:
                try:
                    logger.info(f"Trying Gemini model: {mod}...")
                    response = client.models.generate_content(
                        model=mod,
                        contents=[video_file, prompt],
                    )
                    if response and response.text:
                        logger.info(f"Successfully generated caption with {mod}")
                        break
                except Exception as mod_err:
                    logger.warning(f"Model {mod} failed/overloaded: {mod_err}. Trying next model...")
                    last_err = mod_err
                    time.sleep(2)
            
            if not response or not response.text:
                raise Exception(f"All model attempts failed. Last error: {last_err}")
            
            # Clean up Gemini remote file
            try:
                client.files.delete(name=video_file.name)
                video_file = None
            except Exception as e:
                logger.warning(f"Could not delete Gemini video file: {e}")
            
            # Clean up local temp file
            if os.path.exists(local_video_path):
                os.remove(local_video_path)
                
            text = response.text.replace('```json', '').replace('```', '').strip()
            
            # Basic validation
            data = json.loads(text)
            if not data.get("title") or not data.get("youtube_short_caption") or not data.get("instagram_caption") or not data.get("facebook_caption"):
                raise ValueError("Missing one or more platform-specific captions in Gemini output")
                
            return text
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

    if os.path.exists(local_video_path):
        os.remove(local_video_path)
    return None