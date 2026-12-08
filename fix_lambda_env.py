import boto3
import os
import json
from dotenv import load_dotenv

load_dotenv()

session = boto3.Session(
    aws_access_key_id=os.getenv('AWS_ACCESS_KEY_ID'),
    aws_secret_access_key=os.getenv('AWS_SECRET_ACCESS_KEY'),
    region_name=os.getenv('AWS_REGION', 'us-east-1')
)
lambda_client = session.client('lambda')

fn = 'VKVV-PANDIT-MULTI-PLATFORM-POSETER'
cfg = lambda_client.get_function_configuration(FunctionName=fn)
env = cfg.get('Environment', {}).get('Variables', {})

print("Current Lambda Environment in AWS:")
for k, v in env.items():
    print(f"  {k}: {v}")

print("\nUpdating Lambda Environment to match local .env exactly...")
env['INSTAGRAM_ACCOUNT_ID'] = os.getenv('INSTAGRAM_ACCOUNT_ID')
env['FACEBOOK_PAGE_ID'] = os.getenv('FACEBOOK_PAGE_ID')
env['META_ACCESS_TOKEN'] = os.getenv('META_ACCESS_TOKEN')
env['GEMINI_API_KEY'] = os.getenv('GEMINI_API_KEY')
env['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')

lambda_client.update_function_configuration(
    FunctionName=fn,
    Environment={'Variables': env}
)
print("Updated Lambda Environment in AWS successfully!")
