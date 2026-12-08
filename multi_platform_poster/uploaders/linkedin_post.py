import json
from pathlib import Path
import requests
from ..config import LINKEDIN_ACCESS_TOKEN, LINKEDIN_AUTHOR_URN


def post_to_linkedin(local_image_path: str, commentary: str) -> dict:
    """
    Publishes an image post to LinkedIn personal profile or organization page.
    """
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_AUTHOR_URN:
        return {
            "success": False,
            "skipped": True,
            "platform": "LinkedIn",
            "error": "LinkedIn credentials (LINKEDIN_ACCESS_TOKEN / LINKEDIN_AUTHOR_URN) not configured in .env."
        }

    path = Path(local_image_path).resolve()
    if not path.exists():
        return {"success": False, "error": f"Image file not found: {path}"}

    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "LinkedIn-Version": "202401",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json"
    }

    try:
        # Step 1: Initialize Image Upload
        init_url = "https://api.linkedin.com/rest/images?action=initializeUpload"
        init_payload = {
            "initializeUploadRequest": {
                "owner": LINKEDIN_AUTHOR_URN
            }
        }
        init_res = requests.post(init_url, headers=headers, json=init_payload, timeout=20)
        init_json = init_res.json()

        value = init_json.get("value", {})
        upload_url = value.get("uploadUrl")
        image_urn = value.get("image")

        if not upload_url or not image_urn:
            return {"success": False, "error": f"LinkedIn upload initialization failed: {init_json}"}

        # Step 2: Upload Image Binary
        with open(path, "rb") as f:
            upload_res = requests.put(
                upload_url,
                data=f,
                headers={"Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}"},
                timeout=60
            )

        if upload_res.status_code not in (200, 201):
            return {"success": False, "error": f"Failed uploading image binary to LinkedIn: {upload_res.status_code}"}

        # Step 3: Create Post
        post_url = "https://api.linkedin.com/rest/posts"
        post_payload = {
            "author": LINKEDIN_AUTHOR_URN,
            "commentary": commentary,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": []
            },
            "content": {
                "media": {
                    "id": image_urn
                }
            },
            "lifecycleState": "PUBLISHED"
        }

        post_res = requests.post(post_url, headers=headers, json=post_payload, timeout=20)
        if post_res.status_code in (201, 200):
            post_id = post_res.headers.get("x-restli-id", "success")
            return {"success": True, "post_id": post_id, "platform": "LinkedIn"}
        else:
            return {"success": False, "error": f"LinkedIn Post Creation Error ({post_res.status_code}): {post_res.text}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
