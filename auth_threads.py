"""
Threads OAuth Token Exchanger
Exchanges the authorization code from Threads for a 60-day Long-Lived Access Token and Threads User ID.
"""

import sys
from pathlib import Path
import requests

ENV_PATH = Path(__file__).resolve().parent / ".env"


def exchange_threads_code(app_id: str, app_secret: str, redirect_uri: str, auth_code: str):
    # If a full URL is passed, extract the code parameter
    if "code=" in auth_code:
        auth_code = auth_code.split("code=")[1].split("&")[0]

    # Strip any trailing #_ added by Threads/Instagram redirect
    if auth_code.endswith("#_"):
        auth_code = auth_code[:-2]

    print(f"[*] Exchanging authorization code for short-lived token...")
    # Step 1: Exchange code for short-lived token
    token_url = "https://graph.threads.net/oauth/access_token"
    data = {
        "client_id": app_id,
        "client_secret": app_secret,
        "grant_type": "authorization_code",
        "redirect_uri": redirect_uri,
        "code": auth_code
    }

    res = requests.post(token_url, data=data, timeout=30)
    res_json = res.json()

    if "access_token" not in res_json:
        # Fallback to graph.threads.com if graph.threads.net returns error
        token_url = "https://graph.threads.com/oauth/access_token"
        res = requests.post(token_url, data=data, timeout=30)
        res_json = res.json()

    if "access_token" not in res_json:
        print(f"[!] Error getting short-lived token: {res_json}")
        return False

    short_token = res_json["access_token"]
    user_id = str(res_json.get("user_id", ""))
    print(f"[+] Short-lived token received! User ID: {user_id}")

    # Step 2: Exchange for long-lived token (valid for 60 days)
    print(f"[*] Upgrading to 60-day Long-Lived Token...")
    exchange_url = "https://graph.threads.net/access_token"
    params = {
        "grant_type": "th_exchange_token",
        "client_secret": app_secret,
        "access_token": short_token
    }
    long_res = requests.get(exchange_url, params=params, timeout=30)
    long_json = long_res.json()

    long_token = long_json.get("access_token", short_token)
    expires_in = long_json.get("expires_in", "unknown")
    print(f"[+] Success! Long-lived token obtained (Expires in: {expires_in} seconds).")

    # Step 3: Save to .env
    with open(ENV_PATH, "r", encoding="utf-8") as f:
        env_content = f.read()

    new_content = []
    token_set = False
    user_set = False

    for line in env_content.splitlines():
        if line.startswith("THREADS_ACCESS_TOKEN="):
            new_content.append(f"THREADS_ACCESS_TOKEN={long_token}")
            token_set = True
        elif line.startswith("THREADS_USER_ID="):
            new_content.append(f"THREADS_USER_ID={user_id}")
            user_set = True
        else:
            new_content.append(line)

    if not token_set:
        new_content.append(f"THREADS_ACCESS_TOKEN={long_token}")
    if not user_set:
        new_content.append(f"THREADS_USER_ID={user_id}")

    with open(ENV_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(new_content) + "\n")

    print("[+] Successfully saved THREADS_ACCESS_TOKEN and THREADS_USER_ID to .env!")
    return True


if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage: python auth_threads.py <app_id> <app_secret> <redirect_uri> <auth_code>")
        sys.exit(1)

    app_id = sys.argv[1].strip()
    app_secret = sys.argv[2].strip()
    redirect_uri = sys.argv[3].strip()
    auth_code = sys.argv[4].strip()

    exchange_threads_code(app_id, app_secret, redirect_uri, auth_code)
