import boto3
import os
from config import AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY, AWS_BUCKET_NAME, AWS_REGION

s3_client = boto3.client(
    's3',
    aws_access_key_id=AWS_ACCESS_KEY_ID,
    aws_secret_access_key=AWS_SECRET_ACCESS_KEY,
    region_name=AWS_REGION
)

def upload_to_s3(file_path, s3_filename):
    try:
        s3_client.upload_file(file_path, AWS_BUCKET_NAME, s3_filename)
        url = f"https://{AWS_BUCKET_NAME}.s3.{AWS_REGION}.amazonaws.com/{s3_filename}"
        print(f"Uploaded to S3: {url}")
        return url
    except Exception as e:
        print(f"S3 Upload Error: {e}")
        return None

def delete_from_s3(s3_filename):
    try:
        s3_client.delete_object(Bucket=AWS_BUCKET_NAME, Key=s3_filename)
        print(f"Deleted from S3: {s3_filename}")
    except Exception as e:
        print(f"S3 Delete Error: {e}")

def get_all_videos_from_s3():
    try:
        response = s3_client.list_objects_v2(Bucket=AWS_BUCKET_NAME, Prefix='reels/')
        if 'Contents' not in response:
            return []
        
        # Filter out folder keys and sort by LastModified descending (newest first)
        valid_files = [
            f for f in response['Contents'] 
            if f['Key'] != 'reels/' and not f['Key'].endswith('/')
        ]
        valid_files.sort(key=lambda x: x['LastModified'], reverse=True)
        return [{'path': f['Key'], 'title': os.path.basename(f['Key']), 'last_modified': f['LastModified']} for f in valid_files]
    except Exception as e:
        print(f"Error fetching from S3: {e}")
        return []

def get_next_video_from_s3():
    videos = get_all_videos_from_s3()
    if videos:
        return videos[0]  # Newest first
    return None

def generate_presigned_url(s3_key, expiration=10800):  # 3 hours — Meta needs time to download
    try:
        url = s3_client.generate_presigned_url('get_object',
                                               Params={'Bucket': AWS_BUCKET_NAME, 'Key': s3_key},
                                               ExpiresIn=expiration)
        return url
    except Exception as e:
        print(f"Error generating presigned URL: {e}")
        return None



    