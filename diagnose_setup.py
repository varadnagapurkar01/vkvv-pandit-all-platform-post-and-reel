import os
import sys
import boto3
import requests
import pickle
from dotenv import load_dotenv

load_dotenv()

print("=" * 60)
print("  VKVV SYSTEM DIAGNOSTIC CHECK")
print("=" * 60)

print("\n[1/6] Environment Variables (.env)")
env_vars = ['AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY', 'AWS_BUCKET_NAME', 'AWS_REGION', 'META_ACCESS_TOKEN', 'INSTAGRAM_ACCOUNT_ID', 'FACEBOOK_PAGE_ID', 'GEMINI_API_KEY', 'GOOGLE_DRIVE_FOLDER_ID']
all_present = True
for v in env_vars:
    val = os.getenv(v)
    if val:
        print(f"  [OK] {v}: {val[:8]}...{val[-4:] if len(val) > 12 else ''}")
    else:
        print(f"  [MISSING] {v}")
        all_present = False

print("\n[2/6] AWS S3 Bucket Access")
try:
    s3 = boto3.client(
        's3',
        aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
        aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
        region_name=os.getenv('AWS_REGION', 'us-east-1')
    )
    bucket = os.getenv('AWS_BUCKET_NAME')
    res = s3.list_objects_v2(Bucket=bucket, Prefix='reels/')
    count = len([c for c in res.get('Contents', []) if c['Key'] != 'reels/'])
    print(f"  [OK] Successfully connected to S3: '{bucket}'")
    print(f"  [INFO] Pending reels in S3: {count}")
except Exception as e:
    print(f"  [ERROR] S3 Check failed: {e}")

print("\n[3/6] Meta Graph API (Instagram & Facebook)")
token = os.getenv('META_ACCESS_TOKEN')
ig_id = os.getenv('INSTAGRAM_ACCOUNT_ID')
fb_id = os.getenv('FACEBOOK_PAGE_ID')

try:
    ig_res = requests.get(f"https://graph.facebook.com/v18.0/{ig_id}?fields=username,name&access_token={token}").json()
    if 'error' in ig_res:
        print(f"  [ERROR] Instagram error: {ig_res['error']['message']}")
    else:
        print(f"  [OK] Instagram Account: @{ig_res.get('username')} ({ig_res.get('name')})")

    fb_res = requests.get(f"https://graph.facebook.com/v18.0/{fb_id}?fields=name,access_token&access_token={token}").json()
    if 'error' in fb_res:
        print(f"  [ERROR] Facebook error: {fb_res['error']['message']}")
    else:
        print(f"  [OK] Facebook Page: {fb_res.get('name')}")
except Exception as e:
    print(f"  [ERROR] Meta check failed: {e}")

print("\n[4/6] Gemini Multimodal AI")
try:
    from google import genai
    gemini_key = os.getenv('GEMINI_API_KEY')
    client = genai.Client(api_key=gemini_key)
    for mod in ['gemini-3.8-flash', 'gemini-3-flash-preview', 'gemini-flash-latest']:
        try:
            response = client.models.generate_content(
                model=mod,
                contents='Respond with: OK'
            )
            print(f"  [OK] Gemini Model ({mod}) working! Response: {response.text.strip()}")
            break
        except Exception:
            continue
except Exception as e:
    print(f"  [ERROR] Gemini API check failed: {e}")

print("\n[5/6] YouTube Service Authorization")
try:
    from google.auth.transport.requests import Request
    if os.path.exists('token.pickle'):
        with open('token.pickle', 'rb') as token_file:
            creds = pickle.load(token_file)
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        if creds.valid:
            print(f"  [OK] YouTube OAuth Token is valid and refreshed! (Scopes: {creds.scopes})")
        else:
            print("  [WARNING] YouTube credentials are invalid or need re-authorization.")
    else:
        print("  [INFO] token.pickle not found locally")
except Exception as e:
    print(f"  [ERROR] YouTube API check failed: {e}")

print("\n[6/6] Google Drive Service Authorization")
try:
    from googleapiclient.discovery import build
    if os.path.exists('drive_token.pickle'):
        with open('drive_token.pickle', 'rb') as f:
            drive_creds = pickle.load(f)
        drive_service = build('drive', 'v3', credentials=drive_creds)
        f_id = os.getenv('GOOGLE_DRIVE_FOLDER_ID')
        folder = drive_service.files().get(fileId=f_id, fields='name').execute()
        print(f"  [OK] Google Drive Folder: '{folder.get('name')}'")
    else:
        print("  [INFO] drive_token.pickle not found locally")
except Exception as e:
    print(f"  [ERROR] Google Drive check failed: {e}")

print("\n" + "=" * 60)
