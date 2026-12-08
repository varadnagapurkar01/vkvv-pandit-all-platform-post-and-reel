import requests
from ..config import REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET, REDDIT_USERNAME, REDDIT_PASSWORD, REDDIT_DEFAULT_SUBREDDIT

USER_AGENT = "VKVVPanditAutoPoster/1.0 by Varad"


def _get_reddit_token() -> str:
    auth = requests.auth.HTTPBasicAuth(REDDIT_CLIENT_ID, REDDIT_CLIENT_SECRET)
    data = {
        "grant_type": "password",
        "username": REDDIT_USERNAME,
        "password": REDDIT_PASSWORD
    }
    headers = {"User-Agent": USER_AGENT}
    res = requests.post("https://www.reddit.com/api/v1/access_token", auth=auth, data=data, headers=headers, timeout=15)
    return res.json().get("access_token")


def post_to_reddit(title: str, text: str, image_url: str = None, subreddit: str = None) -> dict:
    """
    Submits a post to a subreddit or personal Reddit profile.
    """
    if not (REDDIT_CLIENT_ID and REDDIT_CLIENT_SECRET and REDDIT_USERNAME and REDDIT_PASSWORD):
        return {
            "success": False,
            "skipped": True,
            "platform": "Reddit",
            "error": "Reddit credentials missing in .env."
        }

    sub = subreddit or REDDIT_DEFAULT_SUBREDDIT or f"u_{REDDIT_USERNAME}"

    try:
        token = _get_reddit_token()
        if not token:
            return {"success": False, "error": "Failed to authenticate with Reddit OAuth."}

        headers = {
            "Authorization": f"Bearer {token}",
            "User-Agent": USER_AGENT
        }

        # If image_url is provided, post as link; otherwise as self text post
        if image_url:
            payload = {
                "sr": sub,
                "kind": "link",
                "title": title[:300],
                "url": image_url,
                "resubmit": "true"
            }
        else:
            payload = {
                "sr": sub,
                "kind": "self",
                "title": title[:300],
                "text": text
            }

        res = requests.post("https://oauth.reddit.com/api/submit", headers=headers, data=payload, timeout=20)
        res_json = res.json()

        if res.status_code == 200 and res_json.get("success", False) or "json" in res_json:
            post_data = res_json.get("json", {}).get("data", {})
            return {"success": True, "post_url": post_data.get("url"), "platform": f"Reddit (r/{sub})"}
        else:
            return {"success": False, "error": f"Reddit submission error: {res_json}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
