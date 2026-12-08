import boto3
import os
import sys
import time
import requests
import json
from dotenv import load_dotenv

sys.stdout.reconfigure(encoding='utf-8')
load_dotenv()

session = boto3.Session(
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION', 'us-east-1')
)
lambda_client = session.client('lambda')

client_id = os.getenv('GOOGLE_CLIENT_ID', '')
client_secret = os.getenv('GOOGLE_CLIENT_SECRET', '')
drive_refresh_token = os.getenv('DRIVE_REFRESH_TOKEN', '')
youtube_refresh_token = os.getenv('YOUTUBE_REFRESH_TOKEN', '')
api_secret_key = os.getenv('API_SECRET_KEY', '')

# ─────────────────────────────────────────────
# 1. LAMBDA 1: DRIVE FETCHER
# ─────────────────────────────────────────────
fn1 = 'VKVV-Pandit-Drive-to-S3-Fetcher'
print(f"\n[1/2] Deploying to {fn1}...")

cfg1 = lambda_client.get_function_configuration(FunctionName=fn1)
env1 = cfg1.get('Environment', {}).get('Variables', {})
env1['GOOGLE_CLIENT_ID'] = client_id
env1['GOOGLE_CLIENT_SECRET'] = client_secret
env1['DRIVE_REFRESH_TOKEN'] = drive_refresh_token
env1['GOOGLE_DRIVE_FOLDER_ID'] = os.getenv('GOOGLE_DRIVE_FOLDER_ID')
env1['CUSTOM_AWS_ACCESS_KEY_ID'] = os.getenv('AWS_ACCESS_KEY_ID')
env1['CUSTOM_AWS_SECRET_ACCESS_KEY'] = os.getenv('AWS_SECRET_ACCESS_KEY')
env1['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')
env1['API_SECRET_KEY'] = api_secret_key

# Remove reserved keys if present
for k in ['AWS_REGION', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']:
    env1.pop(k, None)

lambda_client.update_function_configuration(FunctionName=fn1, Environment={'Variables': env1})
print("  - Configuration updated.")

time.sleep(2)
with open('lambda_1_fixed.zip', 'rb') as f:
    lambda_client.update_function_code(FunctionName=fn1, ZipFile=f.read())
print("  - Code zip uploaded.")

# ─────────────────────────────────────────────
# 2. LAMBDA 2: MULTI-PLATFORM POSTER
# ─────────────────────────────────────────────
fn2 = 'VKVV-PANDIT-MULTI-PLATFORM-POSETER'
print(f"\n[2/2] Deploying to {fn2}...")

cfg2 = lambda_client.get_function_configuration(FunctionName=fn2)
env2 = cfg2.get('Environment', {}).get('Variables', {})
env2['GOOGLE_CLIENT_ID'] = client_id
env2['GOOGLE_CLIENT_SECRET'] = client_secret
env2['YOUTUBE_REFRESH_TOKEN'] = youtube_refresh_token
env2['META_ACCESS_TOKEN'] = os.getenv('META_ACCESS_TOKEN')
env2['INSTAGRAM_ACCOUNT_ID'] = os.getenv('INSTAGRAM_ACCOUNT_ID')
env2['FACEBOOK_PAGE_ID'] = os.getenv('FACEBOOK_PAGE_ID')
env2['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY')
env2['CUSTOM_AWS_ACCESS_KEY_ID'] = os.getenv('AWS_ACCESS_KEY_ID')
env2['CUSTOM_AWS_SECRET_ACCESS_KEY'] = os.getenv('AWS_SECRET_ACCESS_KEY')
env2['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')
env2['API_SECRET_KEY'] = api_secret_key

# Remove reserved keys if present
for k in ['AWS_REGION', 'AWS_ACCESS_KEY_ID', 'AWS_SECRET_ACCESS_KEY']:
    env2.pop(k, None)

lambda_client.update_function_configuration(FunctionName=fn2, Environment={'Variables': env2})
print("  - Configuration updated.")

time.sleep(2)
with open('lambda_2_fixed.zip', 'rb') as f:
    lambda_client.update_function_code(FunctionName=fn2, ZipFile=f.read())
print("  - Code zip uploaded.")

print("\nWaiting for Lambdas to be Active...")
for fn in [fn1, fn2]:
    for i in range(15):
        c = lambda_client.get_function(FunctionName=fn)['Configuration']
        if c.get('State') == 'Active' and c.get('LastUpdateStatus') == 'Successful':
            print(f"  {fn} is Active!")
            break
        time.sleep(2)

print("\n" + "=" * 60)
print("TESTING LIVE TRIGGER ENDPOINTS")
print("=" * 60)

headers = {'x-api-key': api_secret_key}

url1 = 'https://15bt98245e.execute-api.us-east-1.amazonaws.com/default/VKVV-Pandit-Drive-to-S3-Fetcher'
print(f"\nTriggering Drive Fetcher: {url1}")
r1 = requests.post(url1, headers=headers, timeout=30)
print(f"Status: {r1.status_code} | Body: {r1.text}")

url2 = 'https://1yweaxjks3.execute-api.us-east-1.amazonaws.com/default/VKVV-PANDIT-MULTI-PLATFORM-POSETER'
print(f"\nTriggering Multi-Platform Poster: {url2}")
r2 = requests.post(url2, headers=headers, timeout=90)
print(f"Status: {r2.status_code} | Body: {r2.text}")
