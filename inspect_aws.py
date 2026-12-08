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

print("=" * 60)
print("  AWS LAMBDA FUNCTIONS")
print("=" * 60)
lambda_client = session.client('lambda')
try:
    funcs = lambda_client.list_functions()
    for f in funcs.get('Functions', []):
        fn_name = f['FunctionName']
        print(f"\nLambda: {fn_name}")
        print(f"  Runtime: {f.get('Runtime')}")
        print(f"  Handler: {f.get('Handler')}")
        print(f"  State: {f.get('State', 'N/A')}")
        cfg = lambda_client.get_function_configuration(FunctionName=fn_name)
        env_vars = cfg.get('Environment', {}).get('Variables', {})
        print(f"  Env variables: {list(env_vars.keys())}")
        if 'API_SECRET_KEY' in env_vars:
            print(f"  API_SECRET_KEY: {env_vars['API_SECRET_KEY']}")
except Exception as e:
    print(f"Lambda error: {e}")

print("\n" + "=" * 60)
print("  API GATEWAY (V2 - HTTP APIs)")
print("=" * 60)
apigw_v2 = session.client('apigatewayv2')
try:
    apis = apigw_v2.get_apis()
    for api in apis.get('Items', []):
        api_id = api.get('ApiId')
        print(f"\nAPI Name: {api.get('Name')} | ID: {api_id}")
        print(f"  Endpoint: {api.get('ApiEndpoint')}")
        stages = apigw_v2.get_stages(ApiId=api_id)
        for s in stages.get('Items', []):
            print(f"  Stage: {s.get('StageName')}")
        routes = apigw_v2.get_routes(ApiId=api_id)
        for r in routes.get('Items', []):
            print(f"  Route: {r.get('RouteKey')} -> Target: {r.get('Target')}")
        integrations = apigw_v2.get_integrations(ApiId=api_id)
        for i in integrations.get('Items', []):
            print(f"  Integration: {i.get('IntegrationId')} -> {i.get('IntegrationUri')}")
except Exception as e:
    print(f"API Gateway V2 error: {e}")

print("\n" + "=" * 60)
print("  API GATEWAY (V1 - REST APIs)")
print("=" * 60)
apigw_v1 = session.client('apigateway')
try:
    rest_apis = apigw_v1.get_rest_apis()
    for r_api in rest_apis.get('items', []):
        r_id = r_api.get('id')
        print(f"\nREST API: {r_api.get('name')} | ID: {r_id}")
        stages = apigw_v1.get_stages(restApiId=r_id)
        for s in stages.get('item', []):
            print(f"  Stage: {s.get('stageName')}")
        resources = apigw_v1.get_resources(restApiId=r_id)
        for res in resources.get('items', []):
            print(f"  Resource: {res.get('path')} (Methods: {list(res.get('resourceMethods', {}).keys())})")
except Exception as e:
    print(f"API Gateway V1 error: {e}")
