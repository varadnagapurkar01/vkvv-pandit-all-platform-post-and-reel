import os
import io
import pickle
import time
from googleapiclient.discovery import build
from googleapiclient.http import MediaIoBaseDownload
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
import boto3

from config import (
    YOUTUBE_CLIENT_SECRET_FILE,
    GOOGLE_DRIVE_FOLDER_ID,
    AWS_ACCESS_KEY_ID,
    AWS_SECRET_ACCESS_KEY,
    AWS_BUCKET_NAME,
    AWS_REGION
)
from logger import get_logger

logger = get_logger(__name__)

SCOPES = ["https://www.googleapis.com/auth/drive"]

def get_drive_service():
    creds = None
    if os.path.exists("drive_token.pickle"):
        with open("drive_token.pickle", "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file(
                YOUTUBE_CLIENT_SECRET_FILE, SCOPES)
            creds = flow.run_local_server(port=0)
        with open("drive_token.pickle", "wb") as token:
            pickle.dump(creds, token)

    return build("drive", "v3", credentials=creds)

def get_or_create_processed_folder(service):
    query = f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and name='Processed' and mimeType='application/vnd.google-apps.folder' and trashed=false"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    folders = results.get("files", [])

    if folders:
        return folders[0]["id"]
    else:
        folder_metadata = {
            "name": "Processed",
            "mimeType": "application/vnd.google-apps.folder",
            "parents": [GOOGLE_DRIVE_FOLDER_ID]
        }
        folder = service.files().create(body=folder_metadata, fields="id").execute()
        return folder["id"]

def get_ai_reels_folder_id(service):
    """Find 'AI reels' folder inside main Drive folder, fallback to main folder."""
    query = f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    folders = results.get("files", [])
    for f in folders:
        if f["name"].strip().lower() in ["ai reels", "ai reel", "ai_reels", "ai_reel"]:
            return f["id"]
    return GOOGLE_DRIVE_FOLDER_ID

def get_manual_reels_folder_id(service):
    """Find 'Manual reels' folder inside main Drive folder."""
    query = f"'{GOOGLE_DRIVE_FOLDER_ID}' in parents and mimeType='application/vnd.google-apps.folder' and trashed=false"
    results = service.files().list(q=query, fields="files(id, name)").execute()
    folders = results.get("files", [])
    for f in folders:
        if f["name"].strip().lower() in ["manual reels", "manual reel", "manual_reels", "manual"]:
            return f["id"]
    return None

def copy_manual_drive_videos_to_s3():
    logger.info("🔍 Checking Google Drive for videos in 'Manual reels' folder...")
    try:
        service = get_drive_service()
        manual_folder_id = get_manual_reels_folder_id(service)
        if not manual_folder_id:
            logger.warning("⚠️ 'Manual reels' folder not found in Drive.")
            return []
        processed_folder_id = get_or_create_processed_folder(service)
    except Exception as e:
        logger.error(f"❌ Failed to connect to Google Drive: {e}")
        return []

    return _transfer_folder_to_s3(service, manual_folder_id, processed_folder_id)

def _transfer_folder_to_s3(service, source_folder_id, processed_folder_id):
    s3_client = boto3.client(
        's3',
        aws_access_key_id=AWS_ACCESS_KEY_ID,
        aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
        region_name=AWS_REGION
    )

    video_extensions = ('.mp4', '.mov', '.avi', '.mkv', '.webm', '.m4v')
    query = f"'{source_folder_id}' in parents and mimeType != 'application/vnd.google-apps.folder' and trashed=false"
    try:
        results = service.files().list(
            q=query,
            fields="files(id, name, mimeType, parents)"
        ).execute()
        all_files = results.get("files", [])
        videos = [
            f for f in all_files
            if f.get("mimeType", "").startswith("video/")
            or f.get("name", "").lower().endswith(video_extensions)
        ]
    except Exception as e:
        logger.error(f"❌ Error fetching file list from Drive: {e}")
        return []

    if not videos:
        logger.info("📭 No videos found in folder.")
        return []

    logger.info(f"📥 Found {len(videos)} video(s)!")
    processed_videos = []

    for video in videos:
        video_id = video["id"]
        video_name = video["name"]
        logger.info(f"⬇️ Downloading from Drive: {video_name}")

        try:
            request = service.files().get_media(fileId=video_id)
            temp_file_path = "temp_video.mp4"
            with open(temp_file_path, "wb") as f:
                downloader = MediaIoBaseDownload(f, request)
                done = False
                while not done:
                    status, done = downloader.next_chunk()
                    if status:
                        logger.info(f"⏳ Drive Download Progress: {int(status.progress() * 100)}%")

            s3_key = f"reels/{video_name}"
            logger.info(f"☁️ Uploading to S3: {s3_key}")

            from boto3.s3.transfer import TransferConfig
            import sys
            
            class ProgressPercentage(object):
                def __init__(self, filename):
                    self._filename = filename
                    self._size = float(os.path.getsize(filename))
                    self._seen_so_far = 0
                def __call__(self, bytes_amount):
                    self._seen_so_far += bytes_amount
                    percentage = (self._seen_so_far / self._size) * 100
                    try:
                        sys.stdout.write(f"\rUploading to S3... {percentage:.1f}% ({int(self._seen_so_far)}/{int(self._size)} bytes)")
                        sys.stdout.flush()
                    except Exception:
                        pass

            print("")
            s3_client.upload_file(temp_file_path, AWS_BUCKET_NAME, s3_key, Config=TransferConfig(use_threads=False), Callback=ProgressPercentage(temp_file_path))
            print("\n")
            if os.path.exists(temp_file_path):
                os.remove(temp_file_path)
            
            s3_url = f"https://{AWS_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/{s3_key}"
            logger.info(f"✅ Uploaded to S3: {s3_url}")

            parent_id = ",".join(video.get("parents", [source_folder_id]))
            service.files().update(
                fileId=video_id,
                addParents=processed_folder_id,
                removeParents=parent_id,
                fields="id, parents"
            ).execute()
            logger.info(f"📁 Moved '{video_name}' to 'Processed' folder!")

            processed_videos.append({
                "s3_key": s3_key,
                "s3_url": s3_url,
                "title": video_name.replace(".mp4", "").replace("_", " "),
                "drive_file_id": video_id
            })
        except Exception as e:
            logger.error(f"❌ Error processing video '{video_name}': {e}")
            continue
        finally:
            if os.path.exists(temp_file_path):
                try:
                    os.remove(temp_file_path)
                except Exception:
                    pass

    return processed_videos

def copy_drive_videos_to_s3():
    logger.info("🔍 Checking Google Drive for new videos in AI reels...")

    try:
        service = get_drive_service()
        ai_folder_id = get_ai_reels_folder_id(service)
        processed_folder_id = get_or_create_processed_folder(service)
    except Exception as e:
        logger.error(f"❌ Failed to connect to Google Drive: {e}")
        return []

    processed = _transfer_folder_to_s3(service, ai_folder_id, processed_folder_id)
    if not processed and ai_folder_id != GOOGLE_DRIVE_FOLDER_ID:
        processed = _transfer_folder_to_s3(service, GOOGLE_DRIVE_FOLDER_ID, processed_folder_id)
    return processed

if __name__ == "__main__":
    copy_drive_videos_to_s3()