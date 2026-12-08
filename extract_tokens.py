import pickle

print("=" * 60)
print("VKVV - Token Extractor for Lambda Setup")
print("=" * 60)

print("\n--- YOUTUBE TOKEN ---")
try:
    with open('token.pickle', 'rb') as f:
        creds = pickle.load(f)
    print(f"YOUTUBE_REFRESH_TOKEN = {creds.refresh_token}")
    print(f"GOOGLE_CLIENT_ID      = {creds.client_id}")
    print(f"GOOGLE_CLIENT_SECRET  = {creds.client_secret}")
except Exception as e:
    print(f"ERROR reading token.pickle: {e}")

print("\n--- GOOGLE DRIVE TOKEN ---")
try:
    with open('drive_token.pickle', 'rb') as f:
        creds = pickle.load(f)
    print(f"DRIVE_REFRESH_TOKEN   = {creds.refresh_token}")
    print("(CLIENT_ID and CLIENT_SECRET are the same as YouTube above)")
except Exception as e:
    print(f"ERROR reading drive_token.pickle: {e}")

print("\n" + "=" * 60)
print("Copy each value above into the Lambda Environment Variables.")
print("=" * 60)
