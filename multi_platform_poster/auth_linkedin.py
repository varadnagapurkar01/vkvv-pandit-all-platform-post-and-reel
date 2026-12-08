import os
import sys
import time
import urllib.parse
import webbrowser
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path
import requests
from dotenv import load_dotenv

# Base directory setup
BASE_DIR = Path(__file__).resolve().parent
ROOT_DIR = BASE_DIR.parent
ENV_FILE = ROOT_DIR / ".env" if (ROOT_DIR / ".env").exists() else BASE_DIR / ".env"

if ENV_FILE.exists():
    load_dotenv(ENV_FILE)

# Load values from .env
CLIENT_ID = os.getenv("LINKEDIN_CLIENT_ID", "")
CLIENT_SECRET = os.getenv("LINKEDIN_CLIENT_SECRET", "")
REDIRECT_URI = os.getenv("LINKEDIN_REDIRECT_URI", "http://localhost:8080/callback")

SCOPES = "w_member_social openid profile"

auth_code = None


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        global auth_code
        parsed_url = urllib.parse.urlparse(self.path)

        if parsed_url.path == "/favicon.ico":
            self.send_response(204)
            self.end_headers()
            return

        if parsed_url.path == "/callback":
            query_params = urllib.parse.parse_qs(parsed_url.query)
            if "code" in query_params:
                auth_code = query_params["code"][0]
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                html = """
                <!DOCTYPE html>
                <html>
                <head>
                    <title>VKVV Pandit - LinkedIn Connected</title>
                    <style>
                        body { background: #0c1220; color: #f8fafc; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; display: flex; align-items: center; justify-content: center; height: 100vh; margin: 0; text-align: center; }
                        .card { background: #11182c; padding: 40px; border-radius: 20px; border: 1px solid #f59e0b; box-shadow: 0 10px 30px rgba(0,0,0,0.5); max-width: 480px; }
                        h1 { color: #f59e0b; margin-bottom: 12px; }
                        p { color: #94a3b8; font-size: 16px; line-height: 1.5; }
                        .badge { background: rgba(16, 185, 129, 0.2); color: #34d399; padding: 6px 14px; border-radius: 999px; font-weight: bold; font-size: 14px; display: inline-block; margin-bottom: 20px; border: 1px solid rgba(16, 185, 129, 0.4); }
                    </style>
                </head>
                <body>
                    <div class="card">
                        <div class="badge">✅ LinkedIn Connected Successfully!</div>
                        <h1>ॐ VKVV PANDIT</h1>
                        <p>LinkedIn Authorization यशस्वी झाली आहे! ऑथरायझेशन कोड कॅप्चर झाला आहे.</p>
                        <p style="color: #cbd5e1; font-size: 14px; margin-top: 20px;">तुम्ही ही ब्राऊझर विंडो बंद करू शकता आणि डॅशबोर्डवर परत जाऊ शकता.</p>
                    </div>
                </body>
                </html>
                """
                self.wfile.write(html.encode("utf-8"))
            elif "error" in query_params:
                error = query_params.get("error_description", ["Unknown error"])[0]
                self.send_response(400)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.end_headers()
                html = f"""
                <!DOCTYPE html>
                <html>
                <body style="background: #0c1220; color: #f8fafc; font-family: sans-serif; text-align: center; padding: 50px;">
                    <h1 style="color: #ef4444;">Authorization Error ❌</h1>
                    <p style="color: #cbd5e1;">{error}</p>
                </body>
                </html>
                """
                self.wfile.write(html.encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Suppress standard logging to keep terminal clean
        return


def update_env_file(access_token: str, author_urn: str):
    """Updates .env with new LinkedIn credentials."""
    if not ENV_FILE.exists():
        print(f"⚠️ .env file not found at {ENV_FILE}")
        return

    content = ENV_FILE.read_text(encoding="utf-8")
    lines = content.splitlines()
    new_lines = []

    for line in lines:
        if line.startswith("LINKEDIN_ACCESS_TOKEN="):
            new_lines.append(f"LINKEDIN_ACCESS_TOKEN={access_token}")
        elif line.startswith("LINKEDIN_AUTHOR_URN="):
            new_lines.append(f"LINKEDIN_AUTHOR_URN={author_urn}")
        else:
            new_lines.append(line)

    ENV_FILE.write_text("\n".join(new_lines) + "\n", encoding="utf-8")
    print(f"✅ .env successfully updated with LINKEDIN_ACCESS_TOKEN and LINKEDIN_AUTHOR_URN!")


def main():
    print("\n" + "=" * 65)
    print("      LINKEDIN ONE-CLICK OAUTH SETUP")
    print("=" * 65)
    print(f"Client ID: {CLIENT_ID}")
    print(f"Redirect URI: {REDIRECT_URI}")
    print(f"Scopes: {SCOPES}\n")

    auth_params = {
        "response_type": "code",
        "client_id": CLIENT_ID,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
    }
    auth_url = f"https://www.linkedin.com/oauth/v2/authorization?{urllib.parse.urlencode(auth_params)}"

    print("Opening browser for LinkedIn login...")
    print(f"If browser doesn't open automatically, open this URL:\n{auth_url}\n")
    webbrowser.open(auth_url)

    server_address = ("localhost", 8080)
    httpd = HTTPServer(server_address, OAuthCallbackHandler)
    httpd.timeout = 1
    print("⏳ Waiting for login approval on http://localhost:8080/callback (Listening for 180s)...")

    start_t = time.time()
    while not auth_code and (time.time() - start_t < 180):
        httpd.handle_request()

    httpd.server_close()

    if not auth_code:
        print("\n⚠️ Callback not received automatically.")
        manual_url = input("👉 If your browser was redirected, please paste the full URL or code here (or press Enter to exit): ").strip()
        if manual_url:
            if "code=" in manual_url:
                parsed = urllib.parse.urlparse(manual_url)
                params = urllib.parse.parse_qs(parsed.query)
                auth_code = params.get("code", [None])[0]
            else:
                auth_code = manual_url

    if not auth_code:
        print("\n❌ Authorization failed or no code received.")
        sys.exit(1)

    print("\n🔄 Exchanging authorization code for Access Token...")
    token_url = "https://www.linkedin.com/oauth/v2/accessToken"
    token_data = {
        "grant_type": "authorization_code",
        "code": auth_code,
        "redirect_uri": REDIRECT_URI,
        "client_id": CLIENT_ID,
        "client_secret": CLIENT_SECRET,
    }
    headers = {"Content-Type": "application/x-www-form-urlencoded"}

    token_res = requests.post(token_url, data=token_data, headers=headers, timeout=20)
    token_json = token_res.json()

    access_token = token_json.get("access_token")
    if not access_token:
        print(f"❌ Failed to get access token: {token_json}")
        sys.exit(1)

    print("✅ Access token received successfully!")

    # Step 2: Get Person URN
    print("🔍 Fetching LinkedIn Profile URN...")
    author_urn = None

    # Try OpenID userinfo
    try:
        userinfo_res = requests.get(
            "https://api.linkedin.com/v2/userinfo",
            headers={"Authorization": f"Bearer {access_token}"},
            timeout=15
        )
        if userinfo_res.status_code == 200:
            sub = userinfo_res.json().get("sub")
            if sub:
                author_urn = f"urn:li:person:{sub}"
                name = userinfo_res.json().get("name", "User")
                print(f"✅ Found Profile: {name} (URN: {author_urn})")
    except Exception as e:
        print(f"Note: userinfo query error: {e}")

    # Fallback to legacy /me
    if not author_urn:
        try:
            me_res = requests.get(
                "https://api.linkedin.com/v2/me",
                headers={"Authorization": f"Bearer {access_token}"},
                timeout=15
            )
            if me_res.status_code == 200:
                mid = me_res.json().get("id")
                if mid:
                    author_urn = f"urn:li:person:{mid}"
                    print(f"✅ Found Profile ID: {mid} (URN: {author_urn})")
        except Exception:
            pass

    if not author_urn:
        author_urn = "urn:li:person:YOUR_PERSON_ID"
        print("⚠️ Could not auto-fetch Person URN. Please check permissions.")

    # Save to .env
    update_env_file(access_token, author_urn)

    print("\n" + "=" * 65)
    print("🎉 LINKEDIN SETUP COMPLETE! YOU ARE READY TO POST TO LINKEDIN!")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    main()
