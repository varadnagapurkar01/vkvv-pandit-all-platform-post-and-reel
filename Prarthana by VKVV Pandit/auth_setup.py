#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - YouTube OAuth Re-Authentication & Scope Checker
Verifies and configures OAuth 2.0 credentials for YouTube Live Streaming and Comments.

Required Scopes:
- https://www.googleapis.com/auth/youtube
- https://www.googleapis.com/auth/youtube.force-ssl
"""

import os
import sys
import pickle
import logging
from pathlib import Path

from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials

# Set up logging
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("AuthSetup")

# Base paths
BASE_DIR = Path(__file__).resolve().parent
CREDENTIALS_DIR = BASE_DIR / "credentials"
CLIENT_SECRET_FILE = CREDENTIALS_DIR / "client_secret.json"
TOKEN_PICKLE_FILE = CREDENTIALS_DIR / "token.pickle"

REQUIRED_SCOPES = [
    "https://www.googleapis.com/auth/youtube",
    "https://www.googleapis.com/auth/youtube.force-ssl"
]


def check_token_scopes(creds: Credentials) -> tuple[bool, list]:
    """
    Check if the credentials object has the required scopes for live streaming and comments.
    """
    if not creds or not hasattr(creds, "scopes") or not creds.scopes:
        return False, []

    current_scopes = set(creds.scopes)
    missing = [s for s in REQUIRED_SCOPES if s not in current_scopes]
    return len(missing) == 0, list(current_scopes)


def get_youtube_credentials(force_reauth: bool = False, headless: bool = False) -> Credentials:
    """
    Loads or creates valid OAuth credentials with full YouTube + YouTube.force-ssl scopes.
    """
    creds = None

    if TOKEN_PICKLE_FILE.exists() and not force_reauth:
        try:
            with open(TOKEN_PICKLE_FILE, "rb") as token_file:
                creds = pickle.load(token_file)
            logger.info("Found existing token.pickle in credentials folder.")
        except Exception as e:
            logger.warning(f"Could not read existing token.pickle: {e}")
            creds = None

    # Check scopes of existing token
    if creds:
        has_scopes, current_scopes = check_token_scopes(creds)
        if not has_scopes:
            logger.warning("⚠️ Existing token is MISSING required scopes for Live Streaming and Comments!")
            logger.warning(f"   Current scopes: {current_scopes}")
            logger.warning(f"   Required scopes: {REQUIRED_SCOPES}")
            logger.warning("   Re-authentication is required to grant Live Streaming permissions.")
            creds = None
        else:
            logger.info("✅ Existing token has all required scopes.")

    # Refresh expired credentials if possible
    if creds and creds.expired and creds.refresh_token:
        logger.info("Token expired. Refreshing token via Google OAuth...")
        try:
            creds.refresh(Request())
            logger.info("✅ Token refreshed successfully.")
            with open(TOKEN_PICKLE_FILE, "wb") as token_file:
                pickle.dump(creds, token_file)
            return creds
        except Exception as e:
            logger.warning(f"Token refresh failed: {e}. Initiating re-auth...")
            creds = None

    # Run OAuth flow if needed
    if not creds or not creds.valid:
        if not CLIENT_SECRET_FILE.exists():
            raise FileNotFoundError(
                f"Missing client secret file at {CLIENT_SECRET_FILE}!\n"
                f"Please ensure client_secret.json is copied into the credentials directory."
            )

        logger.info("Starting YouTube OAuth Authentication flow...")
        flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET_FILE), REQUIRED_SCOPES)

        if headless:
            # Headless / VM Mode: prints URL to terminal, accepts code
            print("\n" + "=" * 70)
            print("HEADLESS AUTHENTICATION (For Cloud VM or Remote Terminals)")
            print("1. Open this URL in your web browser:")
            auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
            print(f"\n{auth_url}\n")
            print("2. Log in with the VKVV Pandit YouTube channel Google account.")
            print("3. Grant permissions for YouTube Management and comments.")
            print("4. Copy the authorization code provided by Google and paste it below.")
            print("=" * 70 + "\n")
            code = input("Enter the authorization code: ").strip()
            flow.fetch_token(code=code)
            creds = flow.credentials
        else:
            # Desktop Mode: opens local browser window automatically
            print("\n" + "=" * 70)
            print("LOCAL BROWSER AUTHENTICATION")
            print("A browser window will open automatically.")
            print("Please select the VKVV Pandit Google / YouTube account and approve permissions.")
            print("=" * 70 + "\n")
            try:
                creds = flow.run_local_server(port=0, prompt="consent")
            except Exception as e:
                logger.warning(f"Local browser server could not start ({e}). Falling back to manual flow...")
                auth_url, _ = flow.authorization_url(prompt="consent", access_type="offline")
                print(f"Please open URL manually:\n{auth_url}")
                code = input("Enter authorization code: ").strip()
                flow.fetch_token(code=code)
                creds = flow.credentials

        # Save the new token
        with open(TOKEN_PICKLE_FILE, "wb") as token_file:
            pickle.dump(creds, token_file)

        logger.info(f"✅ Authentication Successful! Credentials saved to {TOKEN_PICKLE_FILE}")

    return creds


def main():
    import argparse
    parser = argparse.ArgumentParser(description="YouTube OAuth Setup & Scope Verification")
    parser.add_argument("--force", action="store_true", help="Force re-authentication even if token exists")
    parser.add_argument("--headless", action="store_true", help="Headless / VM mode (terminal-based code input)")
    parser.add_argument("--check-only", action="store_true", help="Check current token status and scopes only")
    args = parser.parse_args()

    if args.check_only:
        if not TOKEN_PICKLE_FILE.exists():
            print(f"❌ No token file found at {TOKEN_PICKLE_FILE}")
            sys.exit(1)
        with open(TOKEN_PICKLE_FILE, "rb") as f:
            creds = pickle.load(f)
        has_scopes, scopes = check_token_scopes(creds)
        print(f"Token file: {TOKEN_PICKLE_FILE}")
        print(f"Expired: {creds.expired}")
        print(f"Has refresh token: {bool(creds.refresh_token)}")
        print(f"Scopes: {scopes}")
        if has_scopes:
            print("✅ All required scopes (youtube + youtube.force-ssl) are present!")
        else:
            print("⚠️ Token is MISSING required live streaming/comment scopes.")
            print("Run 'python auth_setup.py' to perform the one-time re-authentication.")
        return

    get_youtube_credentials(force_reauth=args.force, headless=args.headless)


if __name__ == "__main__":
    main()
