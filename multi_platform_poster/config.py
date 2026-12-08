import os
from pathlib import Path
from dotenv import load_dotenv

# Search for .env in current directory or parent directory
BASE_DIR = Path(__file__).resolve().parent
PARENT_DIR = BASE_DIR.parent

if (BASE_DIR / ".env").exists():
    load_dotenv(BASE_DIR / ".env")
elif (PARENT_DIR / ".env").exists():
    load_dotenv(PARENT_DIR / ".env")
else:
    load_dotenv()

# --- AWS S3 (Used for public image hosting required by Meta and Pinterest) ---
AWS_ACCESS_KEY_ID = os.getenv("AWS_ACCESS_KEY_ID")
AWS_SECRET_ACCESS_KEY = os.getenv("AWS_SECRET_ACCESS_KEY")
AWS_BUCKET_NAME = os.getenv("AWS_BUCKET_NAME", "vkvv-pandit-bucket")
AWS_REGION = os.getenv("AWS_REGION", "us-east-1")

# --- Meta (Instagram & Facebook) ---
META_ACCESS_TOKEN = os.getenv("META_ACCESS_TOKEN")
INSTAGRAM_ACCOUNT_ID = os.getenv("INSTAGRAM_ACCOUNT_ID")
FACEBOOK_PAGE_ID = os.getenv("FACEBOOK_PAGE_ID")

# --- Gemini AI ---
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

# --- LinkedIn ---
LINKEDIN_ACCESS_TOKEN = os.getenv("LINKEDIN_ACCESS_TOKEN")
LINKEDIN_AUTHOR_URN = os.getenv("LINKEDIN_AUTHOR_URN")

# --- X / Twitter ---
TWITTER_API_KEY = os.getenv("TWITTER_API_KEY")
TWITTER_API_SECRET = os.getenv("TWITTER_API_SECRET")
TWITTER_ACCESS_TOKEN = os.getenv("TWITTER_ACCESS_TOKEN")
TWITTER_ACCESS_TOKEN_SECRET = os.getenv("TWITTER_ACCESS_TOKEN_SECRET")

# --- Reddit ---
REDDIT_CLIENT_ID = os.getenv("REDDIT_CLIENT_ID")
REDDIT_CLIENT_SECRET = os.getenv("REDDIT_CLIENT_SECRET")
REDDIT_USERNAME = os.getenv("REDDIT_USERNAME")
REDDIT_PASSWORD = os.getenv("REDDIT_PASSWORD")
REDDIT_DEFAULT_SUBREDDIT = os.getenv("REDDIT_DEFAULT_SUBREDDIT", "test")

# --- Pinterest ---
PINTEREST_ACCESS_TOKEN = os.getenv("PINTEREST_ACCESS_TOKEN")
PINTEREST_BOARD_ID = os.getenv("PINTEREST_BOARD_ID")

# --- Threads ---
THREADS_ACCESS_TOKEN = os.getenv("THREADS_ACCESS_TOKEN") or META_ACCESS_TOKEN
THREADS_USER_ID = os.getenv("THREADS_USER_ID")


def get_platform_status() -> dict:
    """
    Returns a dictionary of all platforms and whether their credentials are configured.
    """
    return {
        "instagram": bool(META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID),
        "facebook": bool(META_ACCESS_TOKEN and FACEBOOK_PAGE_ID),
        "linkedin": bool(LINKEDIN_ACCESS_TOKEN and LINKEDIN_AUTHOR_URN),
        "x_twitter": bool(TWITTER_API_KEY and TWITTER_API_SECRET and TWITTER_ACCESS_TOKEN and TWITTER_ACCESS_TOKEN_SECRET),
        "reddit": bool(REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET and REDDIT_USERNAME and REDDIT_PASSWORD),
        "pinterest": bool(PINTEREST_ACCESS_TOKEN and PINTEREST_BOARD_ID),
        "threads": bool(THREADS_ACCESS_TOKEN and THREADS_USER_ID),
    }


def print_status_summary():
    status = get_platform_status()
    print("\n" + "=" * 50)
    print("      MULTI-PLATFORM CREDENTIAL STATUS")
    print("=" * 50)
    for plat, is_ready in status.items():
        emoji = "READY" if is_ready else "WAITING FOR KEYS"
        print(f"  [{emoji:16}] {plat.capitalize()}")
    print("=" * 50 + "\n")
