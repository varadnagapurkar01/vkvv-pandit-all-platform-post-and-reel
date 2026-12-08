import os
import time
import mimetypes
import boto3
from pathlib import Path
from .config import AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_BUCKET_NAME, AWS_REGION

_s3_client = None

def get_s3_client():
    global _s3_client
    if _s3_client is None:
        _s3_client = boto3.client(
            "s3",
            aws_access_key_id=AWS_ACCESS_KEY_ID,
            aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
            region_name=AWS_REGION
        )
    return _s3_client


def upload_media_to_s3(local_media_path: str, folder: str = "posts", expiration: int = 86400) -> tuple[str, str]:
    """
    Uploads an image or video to S3 and returns (presigned_url, s3_key).
    Default expiration: 24 hours (86400s).
    """
    path = Path(local_media_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Local media not found: {path}")

    s3 = get_s3_client()
    unique_prefix = f"{int(time.time())}_" if folder == "stories" else ""
    s3_key = f"{folder}/{unique_prefix}{path.name}"

    ext = path.suffix.lower()
    guessed_type, _ = mimetypes.guess_type(str(path))
    if ext in (".jpg", ".jpeg"):
        content_type = "image/jpeg"
    elif ext == ".png":
        content_type = "image/png"
    elif ext == ".webp":
        content_type = "image/webp"
    elif ext == ".mp4":
        content_type = "video/mp4"
    elif ext == ".mov":
        content_type = "video/quicktime"
    else:
        content_type = guessed_type or "application/octet-stream"

    s3.upload_file(
        str(path),
        AWS_BUCKET_NAME,
        s3_key,
        ExtraArgs={"ContentType": content_type}
    )

    presigned_url = s3.generate_presigned_url(
        "get_object",
        Params={"Bucket": AWS_BUCKET_NAME, "Key": s3_key},
        ExpiresIn=expiration
    )
    return presigned_url, s3_key


def delete_from_s3_key(s3_key: str):
    """Deletes a temporary object from S3 after publishing."""
    try:
        s3 = get_s3_client()
        s3.delete_object(Bucket=AWS_BUCKET_NAME, Key=s3_key)
    except Exception as e:
        print(f"⚠️ S3 cleanup warning ({s3_key}): {e}")


def upload_image_to_s3(local_image_path: str, expiration: int = 86400) -> str:
    """
    Uploads an image to S3 and returns a presigned URL valid for Meta/Pinterest download.
    Default expiration: 24 hours (86400s).
    """
    url, _ = upload_media_to_s3(local_image_path, folder="posts", expiration=expiration)
    return url


def upload_images_to_s3(local_paths: list[str]) -> list[str]:
    """Uploads multiple images to S3 and returns list of URLs."""
    return [upload_image_to_s3(p) for p in local_paths]
