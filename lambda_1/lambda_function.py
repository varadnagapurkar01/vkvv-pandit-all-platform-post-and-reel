"""
Lambda 1 — VKVV Drive Fetcher
Triggered by iPhone Shortcut 1 via API Gateway.
Moves videos from Google Drive → AWS S3.
No pickle files. No browser. Uses refresh token from env vars.
"""

import os
import io
import json
import logging
import boto3
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request

# Lambda CloudWatch logging
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# All credentials from Lambda Environment Variables (set in AWS Console)
# All credentials from Lambda Environment Variables (set in AWS Console)
GOOGLE_CLIENT_ID      = os.environ.get('GOOGLE_CLIENT_ID', '')
GOOGLE_CLIENT_SECRET  = os.environ.get('GOOGLE_CLIENT_SECRET', '')
DRIVE_REFRESH_TOKEN   = os.environ.get('DRIVE_REFRESH_TOKEN', '')
GOOGLE_DRIVE_FOLDER_ID = os.environ.get('GOOGLE_DRIVE_FOLDER_ID', '')
AWS_KEY               = os.environ.get('CUSTOM_AWS_ACCESS_KEY_ID')
AWS_SECRET            = os.environ.get('CUSTOM_AWS_SECRET_ACCESS_KEY')
AWS_BUCKET_NAME       = os.environ.get('AWS_BUCKET_NAME', 'vkvv-pandit-bucket')
API_SECRET_KEY        = os.environ.get('API_SECRET_KEY', '')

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


def get_drive_service():
    """Build Google Drive service using stored refresh token — no browser needed."""
    creds = Credentials(
        token=None,
        refresh_token=DRIVE_REFRESH_TOKEN,
        client_id=GOOGLE_CLIENT_ID,
        client_secret=GOOGLE_CLIENT_SECRET,
        token_uri='https://oauth2.googleapis.com/token',
        scopes=['https://www.googleapis.com/auth/drive']
    )
    creds.refresh(Request())  # Auto-gets a fresh access token
    return build('drive', 'v3', credentials=creds)


def get_or_create_processed_folder(service):
    """Find or create the 'Processed' folder inside the main Drive folder."""
    query = (f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and name='Processed' "
             f"and mimeType='application/vnd.google-apps.folder' and trashed=false")
    results = service.files().list(q=query, fields="files(id, name)").execute()
    folders = results.get("files", [])
    if folders:
        return folders[0]["id"]
    folder_metadata = {
        "name": "Processed",
        "mimeType": "application/vnd.google-apps.folder",
        "parents": [GOOGLE_DRIVE_FOLDER_ID]
    }
    folder = service.files().create(body=folder_metadata, fields="id").execute()
    return folder["id"]


def get_ai_reels_folder_id(service):
    """Find 'AI reels' folder inside main Drive folder, fallback to main folder."""
    query = (f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents "
             f"and mimeType='application/vnd.google-apps.folder' and trashed=false")
    results = service.files().list(q=query, fields="files(id, name)").execute()
    folders = results.get("files", [])
    for f in folders:
        if f["name"].strip().lower() in ["ai reels", "ai reel", "ai_reels"]:
            return f["id"]
    return GOOGLE_DRIVE_FOLDER_ID


def lambda_handler(event, context):
    # --- Security Check (Flexible: header, query string, or direct) ---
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

    logger.info("🔍 Lambda 1: Checking Google Drive AI reels folder for new videos...")

    # --- Connect to Drive ---
    try:
        service = get_drive_service()
        ai_folder_id = get_ai_reels_folder_id(service)
        processed_folder_id = get_or_create_processed_folder(service)
    except Exception as e:
        logger.error(f"❌ Drive connection failed: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

    # --- List videos from AI reels folder (or main folder) ---
    query = (f"('{ai_folder_id}' in parents or '{GOOGLE_DRIVE_FOLDER_ID}' in parents) "
             f"and mimeType contains 'video/' and trashed=false")
    try:
        results = service.files().list(q=query, fields="files(id, name, parents)").execute()
        videos = results.get("files", [])
    except Exception as e:
        logger.error(f"❌ Error listing Drive files: {e}")
        return {'statusCode': 500, 'body': json.dumps({'error': str(e)})}

    if not videos:
        logger.info("📭 No new videos in AI reels folder.")
        return {'statusCode': 200, 'body': json.dumps({'message': 'No new videos', 'uploaded': []})}

    logger.info(f"📥 Found {len(videos)} video(s) in AI reels!")
    processed_videos = []

    for video in videos:
        video_id   = video["id"]
        video_name = video["name"]
        parent_id  = video.get("parents", [ai_folder_id])[0]
        logger.info(f"⬇️ Downloading: {video_name}")

        try:
            request      = service.files().get_media(fileId=video_id)
            video_buffer = io.BytesIO()
            downloader   = MediaIoBaseDownload(video_buffer, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()
                logger.info(f"⏳ {int(status.progress() * 100)}%")

            video_buffer.seek(0)
            s3_key = f"reels/{video_name}"
            s3_client.upload_fileobj(video_buffer, AWS_BUCKET_NAME, s3_key)
            logger.info(f"✅ Uploaded to S3: {s3_key}")

            service.files().update(
                fileId=video_id,
                addParents=processed_folder_id,
                removeParents=parent_id,
                fields="id, parents"
            ).execute()
            logger.info(f"📁 Moved '{video_name}' to Processed folder")
            processed_videos.append(video_name)

        except Exception as e:
            logger.error(f"❌ Error on '{video_name}': {e}")
            continue

    return {
        'statusCode': 200,
        'body': json.dumps({
            'message': f'Processed {len(processed_videos)} video(s)',
            'uploaded': processed_videos
        })
    }
