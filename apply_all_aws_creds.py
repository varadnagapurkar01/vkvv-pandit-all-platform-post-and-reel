import boto3
import os
import sys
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

# Credentials (loaded from .env — never hardcode secrets in repo)
client_id = os.getenv('GOOGLE_CLIENT_ID', '')
client_secret = os.getenv('GOOGLE_CLIENT_SECRET', '')
drive_refresh_token = os.getenv('DRIVE_REFRESH_TOKEN', '')
youtube_refresh_token = os.getenv('YOUTUBE_REFRESH_TOKEN', '')
api_secret_key = os.getenv('API_SECRET_KEY', '')

# 1. Update Lambda 1 (Drive Fetcher)
fn1 = 'VKVV-Pandit-Drive-to-S3-Fetcher'
cfg1 = lambda_client.get_function_configuration(FunctionName=fn1)
env1 = cfg1.get('Environment', {}).get('Variables', {})
env1['GOOGLE_CLIENT_ID'] = client_id
env1['GOOGLE_CLIENT_SECRET'] = client_secret
env1['DRIVE_REFRESH_TOKEN'] = drive_refresh_token
env1['GOOGLE_DRIVE_FOLDER_ID'] = os.getenv('GOOGLE_DRIVE_FOLDER_ID')
env1['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')
env1['API_SECRET_KEY'] = api_secret_key

print(f"Updating {fn1}...")
lambda_client.update_function_configuration(
    FunctionName=fn1,
    Environment={'Variables': env1}
)
print(f"✅ {fn1} updated successfully!")

# 2. Update Lambda 2 (Poster)
fn2 = 'VKVV-PANDIT-MULTI-PLATFORM-POSETER'
cfg2 = lambda_client.get_function_configuration(FunctionName=fn2)
env2 = cfg2.get('Environment', {}).get('Variables', {})
env2['GOOGLE_CLIENT_ID'] = client_id
env2['GOOGLE_CLIENT_SECRET'] = client_secret
env2['YOUTUBE_REFRESH_TOKEN'] = youtube_refresh_token
env2['META_ACCESS_TOKEN'] = os.getenv('META_ACCESS_TOKEN')
env2['INSTAGRAM_ACCOUNT_ID'] = os.getenv('INSTAGRAM_ACCOUNT_ID')
env2['FACEBOOK_PAGE_ID'] = os.getenv('FACEBOOK_PAGE_ID')
env2['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY')
env2['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')
env2['API_SECRET_KEY'] = api_secret_key

print(f"Updating {fn2}...")
lambda_client.update_function_configuration(
    FunctionName=fn2,
    Environment={'Variables': env2}
)
print(f"✅ {fn2} updated successfully!")
