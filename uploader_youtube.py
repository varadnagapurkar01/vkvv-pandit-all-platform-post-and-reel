import os
import pickle
import io
import requests
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseUpload
from dotenv import load_dotenv
from config import AWS_BUCKET_NAME, AWS_REGION, YOUTUBE_CLIENT_SECRET_FILE
import boto3
from config import AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_BUCKET_NAME, AWS_REGION

load_dotenv()

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
API_SERVICE_NAME = "youtube"
API_VERSION = "v3"

def get_authenticated_service():
    creds = None
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token:
            creds = pickle.load(token)
    
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(YOUTUBE_CLIENT_SECRET_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open('token.pickle', 'wb') as token:
            pickle.dump(creds, token)
    return build(API_SERVICE_NAME, API_VERSION, credentials=creds)



# S3 Client तयार करा
s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

def get_s3_stream(s3_key):
    print(f"S3 Stream: {s3_key}")
    # Boto3 वापरून थेट बकेटमधून फाईल स्ट्रीम करा
    response = s3_client.get_object(Bucket=AWS_BUCKET_NAME, Key=s3_key)
    return io.BytesIO(response['Body'].read())

def upload_regular_video(youtube, s3_key, title, description, tags, category_id="22"):
    print(f"Uploading {s3_key} to YouTube (Regular)...")
    video_stream = get_s3_stream(s3_key)
    
    body = {
        "snippet": {"title": title, "description": description, "tags": tags, "categoryId": category_id},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    
    media = MediaIoBaseUpload(video_stream, mimetype='video/mp4', resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    response = request.execute()
    print(f"Regular Upload Success! ID: {response['id']}")
    return response

def upload_short(youtube, s3_key, title, description, tags, category_id="22"):
    print(f"Uploading {s3_key} to YouTube (Shorts)...")
    video_stream = get_s3_stream(s3_key)
    
    body = {
        "snippet": {
            "title": title,
            "description": description,
            "tags": tags + ["shorts", "trending"],
            "categoryId": category_id
        },
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False}
    }
    
    import time
    media = MediaIoBaseUpload(video_stream, mimetype='video/mp4', resumable=True)
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=media)
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            video_stream.seek(0)
            response = request.execute()
            print(f"Shorts Upload Success! ID: {response['id']}")
            return response
        except Exception as e:
            print(f"YouTube Upload Error on attempt {attempt+1}: {e}")
            if attempt < max_retries - 1:
                print("Retrying in 10 seconds...")
                time.sleep(10)
                
    print("Failed to upload to YouTube after retries.")
    return None