"""
One-Click Google OAuth Authenticator for Gmail Inquiries
Uses existing client_secret.json to grant read-only access to vkvvpandit@gmail.com
Saves credentials to gmail_token.pickle
"""

import os
import pickle
from googleapiclient.discovery import build
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from config import YOUTUBE_CLIENT_SECRET_FILE

SCOPES = ["https://www.googleapis.com/auth/gmail.readonly"]


def authenticate_gmail():
    creds = None
    token_file = "gmail_token.pickle"

    if os.path.exists(token_file):
        with open(token_file, "rb") as token:
            creds = pickle.load(token)

    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            print("[*] Refreshing expired Gmail token...")
            creds.refresh(Request())
        else:
            print("[*] Launching 1-Click Google OAuth for Gmail...")
            flow = InstalledAppFlow.from_client_secrets_file(
                YOUTUBE_CLIENT_SECRET_FILE or "client_secret.json",
                SCOPES
            )
            creds = flow.run_local_server(port=0)

        with open(token_file, "wb") as token:
            pickle.dump(creds, token)

    print("[+] Successfully authenticated Gmail! Saved to gmail_token.pickle")
    return creds


def get_gmail_service():
    creds = None
    token_file = "gmail_token.pickle"

    if os.path.exists(token_file):
        with open(token_file, "rb") as token:
            creds = pickle.load(token)

    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            with open(token_file, "wb") as token:
                pickle.dump(creds, token)
        except Exception:
            creds = None

    if not creds or not creds.valid:
        return None

    return build("gmail", "v1", credentials=creds)


if __name__ == "__main__":
    authenticate_gmail()
