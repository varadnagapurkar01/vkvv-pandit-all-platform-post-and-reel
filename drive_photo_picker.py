"""
Google Drive Photo Browser & Downloader for Multi-Platform Posting
"""

import os
import io
from pathlib import Path
from googleapiclient.http import MediaIoBaseDownload
from drive_fetcher import get_drive_service

TEMP_DIR = Path(__file__).resolve().parent / "temp_drive_images"
TEMP_DIR.mkdir(exist_ok=True)


def list_drive_photos(limit: int = 25) -> list[dict]:
    """
    Lists image files from Google Drive with their ID, name, and thumbnail link.
    """
    try:
        service = get_drive_service()
        query = "mimeType contains 'image/' and trashed=false"
        results = service.files().list(
            q=query,
            pageSize=limit,
            fields="files(id, name, mimeType, thumbnailLink, size, createdTime)"
        ).execute()
        files = results.get("files", [])
        return files
    except Exception as e:
        print(f"[!] Error listing Drive photos: {e}")
        return []


def list_drive_media(limit: int = 30) -> list[dict]:
    """
    Lists both image files and video/reel files from Google Drive for Stories Studio.
    """
    try:
        service = get_drive_service()
        query = "(mimeType contains 'image/' or mimeType contains 'video/') and trashed=false"
        results = service.files().list(
            q=query,
            pageSize=limit,
            orderBy="createdTime desc",
            fields="files(id, name, mimeType, thumbnailLink, size, createdTime)"
        ).execute()
        files = results.get("files", [])
        for f in files:
            mtype = f.get("mimeType", "")
            f["media_type"] = "video" if mtype.startswith("video/") else "image"
        return files
    except Exception as e:
        print(f"[!] Error listing Drive media: {e}")
        return []


def download_drive_photo(file_id: str, file_name: str) -> str:
    """
    Downloads a photo from Google Drive to local temp directory.
    Returns the local file path.
    """
    try:
        service = get_drive_service()
        dest_path = TEMP_DIR / file_name

        request = service.files().get_media(fileId=file_id)
        with open(dest_path, "wb") as f:
            downloader = MediaIoBaseDownload(f, request)
            done = False
            while not done:
                status, done = downloader.next_chunk()

        return str(dest_path)
    except Exception as e:
        print(f"[!] Error downloading {file_name}: {e}")
        return ""
