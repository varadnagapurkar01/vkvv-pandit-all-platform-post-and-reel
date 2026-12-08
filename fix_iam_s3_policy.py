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
iam = session.client('iam')
lambda_client = session.client('lambda')

roles = [
    ('VKVV-Pandit-Drive-to-S3-Fetcher', 'VKVV-Pandit-Drive-to-S3-Fetcher-role-'),
    ('VKVV-PANDIT-MULTI-PLATFORM-POSETER', 'VKVV-PANDIT-MULTI-PLATFORM-POSETER-role-')
]

s3_policy_document = {
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "s3:GetObject",
                "s3:PutObject",
                "s3:DeleteObject",
                "s3:ListBucket"
            ],
            "Resource": [
                "arn:aws:s3:::vkvv-pandit-bucket",
                "arn:aws:s3:::vkvv-pandit-bucket/*"
            ]
        }
    ]
}

for fn, prefix in roles:
    try:
        cfg = lambda_client.get_function_configuration(FunctionName=fn)
        role_arn = cfg['Role']
        role_name = role_arn.split('/')[-1]
        print(f"\nLambda: {fn}")
        print(f"  Role: {role_name}")
        
        # Put inline policy for S3 Access to vkvv-pandit-bucket
        iam.put_role_policy(
            RoleName=role_name,
            PolicyName='VKVVPanditS3Access',
            PolicyDocument=json.dumps(s3_policy_document)
        )
        print(f"  ✅ Added VKVVPanditS3Access policy to {role_name}")
    except Exception as e:
        print(f"  ❌ Error for {fn}: {e}")
