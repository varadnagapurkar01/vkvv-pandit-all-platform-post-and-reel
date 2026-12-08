import os
from dotenv import load_dotenv

# .env फाईल लोड करा
load_dotenv()

# AWS Settings
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_BUCKET_NAME = os.getenv("AWS_BUCKET_NAME")
AWS_REGION = os.getenv("AWS_REGION")

# Google Settings
YOUTUBE_CLIENT_SECRET_FILE = os.getenv("YOUTUBE_CLIENT_SECRET_FILE")
GOOGLE_DRIVE_FOLDER_ID = os.getenv("GOOGLE_DRIVE_FOLDER_ID")

# Social Media API Settings
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")

# Gemini API Settings
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# चेक करा की सर्व आवश्यक कीज लोड झाल्या आहेत का
if not all([AWS_ACCESS_KEY_ID, AWS_BUCKET_NAME, META_ACCESS_TOKEN, GEMINI_API_KEY]):
   print("⚠️ सावधान: काही महत्त्वाच्या कन्फिगुरेशन कीज .env फाईलमध्ये सापडल्या नाहीत!")