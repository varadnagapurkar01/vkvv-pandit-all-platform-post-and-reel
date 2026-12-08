import boto3
import os
import json
import requests
from dotenv import load_dotenv

load_dotenv()

session = boto3.Session(
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION', 'us-east-1')
)
lambda_client = session.client('lambda')

fn2 = 'VKVV-PANDIT-MULTI-PLATFORM-POSETER'
cfg = lambda_client.get_function_configuration(FunctionName=fn2)
current_env = cfg.get('Environment', {}).get('Variables', {})

print("Current Lambda META_ACCESS_TOKEN in AWS:", current_env.get('META_ACCESS_TOKEN', '')[:20] + '...')
new_token = os.getenv('META_ACCESS_TOKEN')

if current_env.get('META_ACCESS_TOKEN') != new_token:
    print("Updating Lambda environment variables with new META_ACCESS_TOKEN in AWS...")
    current_env['META_ACCESS_TOKEN'] = new_token
    res = lambda_client.update_function_configuration(
        FunctionName=fn2,
        Environment={'Variables': current_env}
    )
    print("Lambda 2 environment variables updated successfully!")
else:
    print("Lambda 2 already has the newest META_ACCESS_TOKEN in AWS!")

# Also upload the newest code zip (lambda_2_fixed.zip) to AWS Lambda!
print("Uploading latest lambda_2_fixed.zip to AWS Lambda...")
with open('lambda_2_fixed.zip', 'rb') as f:
    zip_bytes = f.read()

lambda_client.update_function_code(
    FunctionName=fn2,
    ZipFile=zip_bytes
)
print("Lambda 2 code updated in AWS!")

# Test endpoint with 30s timeout
url = 'https://1yweaxjks3.execute-api.us-east-1.amazonaws.com/default/VKVV-PANDIT-MULTI-PLATFORM-POSETER'
headers = {'x-api-key': os.getenv('API_SECRET_KEY', '')}
print(f"Testing {url}...")
r = requests.post(url, headers=headers, timeout=30)
print("Status:", r.status_code, "Body:", r.text)
