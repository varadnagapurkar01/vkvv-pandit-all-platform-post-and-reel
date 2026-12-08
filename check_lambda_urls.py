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

functions = ['VKVV-Pandit-Drive-to-S3-Fetcher', 'VKVV-PANDIT-MULTI-PLATFORM-POSETER']

for fn in functions:
    print("=" * 60)
    print(f"Checking Lambda: {fn}")
    print("=" * 60)
    # Check Function URL
    try:
        url_cfg = lambda_client.get_function_url_config(FunctionName=fn)
        print(f"  [Function URL FOUND]: {url_cfg.get('FunctionUrl')}")
        print(f"  AuthType: {url_cfg.get('AuthType')}")
    except Exception as e:
        print(f"  Function URL status: {e}")
    
    # Check Resource Policy / Triggers
    try:
        policy_res = lambda_client.get_policy(FunctionName=fn)
        policy_json = json.loads(policy_res.get('Policy', '{}'))
        print(f"\n  Resource Policy Statements: {len(policy_json.get('Statement', []))}")
        for st in policy_json.get('Statement', []):
            print(f"    - Sid: {st.get('Sid')}")
            print(f"      Principal: {st.get('Principal')}")
            print(f"      Action: {st.get('Action')}")
            print(f"      Condition: {json.dumps(st.get('Condition'))}")
    except Exception as e:
        print(f"  Policy status: {e}")
