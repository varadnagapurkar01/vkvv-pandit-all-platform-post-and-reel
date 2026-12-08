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

fn1 = 'VKVV-Pandit-Drive-to-S3-Fetcher'
cfg = lambda_client.get_function_configuration(FunctionName=fn1)
env = cfg.get('Environment', {}).get('Variables', {})

print("Current Lambda 1 Environment in AWS:")
for k, v in env.items():
    print(f"  {k}: {v}")

print("\nUpdating Lambda 1 Environment to match local .env exactly...")
env['AWS_BUCKET_NAME'] = os.getenv('AWS_BUCKET_NAME')
env['GOOGLE_DRIVE_FOLDER_ID'] = os.getenv('GOOGLE_DRIVE_FOLDER_ID')

lambda_client.update_function_configuration(
    FunctionName=fn1,
    Environment={'Variables': env}
)
print("Updated Lambda 1 Environment in AWS successfully!")
