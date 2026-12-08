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
logs_client = session.client('logs')

fn = 'VKVV-PANDIT-MULTI-PLATFORM-POSETER'

# Wait until function is Active
print("Checking Lambda function status...")
for i in range(10):
    cfg = lambda_client.get_function(FunctionName=fn)
    state = cfg['Configuration']['State']
    last_update_status = cfg['Configuration'].get('LastUpdateStatus', 'Successful')
    print(f"State: {state}, LastUpdateStatus: {last_update_status}")
    if state == 'Active' and last_update_status == 'Successful':
        break
    time.sleep(2)

print("\nFetching latest CloudWatch logs...")
log_group = f"/aws/lambda/{fn}"
try:
    streams = logs_client.describe_log_streams(
        logGroupName=log_group,
        orderBy='LastEventTime',
        descending=True,
        limit=2
    )
    if streams.get('logStreams'):
        latest_stream = streams['logStreams'][0]['logStreamName']
        events = logs_client.get_log_events(
            logGroupName=log_group,
            logStreamName=latest_stream,
            limit=25
        )
        for ev in events.get('events', []):
            print(f"  {ev['message'].strip()}")
except Exception as e:
    print(f"Log fetch error: {e}")
