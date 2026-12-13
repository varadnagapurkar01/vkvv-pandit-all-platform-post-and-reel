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


def post_video_to_linkedin(local_video_path: str, commentary: str) -> dict:
    """
    Publishes a video post (e.g., photo + Instagram song MP4) to LinkedIn via /rest/videos.
    """
    if not LINKEDIN_ACCESS_TOKEN or not LINKEDIN_AUTHOR_URN:
        return {
            "success": False,
            "skipped": True,
            "platform": "LinkedIn",
            "error": "LinkedIn credentials (LINKEDIN_ACCESS_TOKEN / LINKEDIN_AUTHOR_URN) not configured in .env.",
        }

    path = Path(local_video_path).resolve()
    if not path.exists():
        return {"success": False, "error": f"Video file not found: {path}"}

    headers = {
        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
        "LinkedIn-Version": "202401",
        "X-Restli-Protocol-Version": "2.0.0",
        "Content-Type": "application/json",
    }

    try:
        file_size = path.stat().st_size
        init_url = "https://api.linkedin.com/rest/videos?action=initializeUpload"
        init_payload = {
            "initializeUploadRequest": {
                "owner": LINKEDIN_AUTHOR_URN,
                "fileSizeBytes": file_size,
                "uploadCaptions": False,
                "uploadThumbnail": False,
            }
        }
        init_res = requests.post(init_url, headers=headers, json=init_payload, timeout=20)
        init_json = init_res.json()
        value = init_json.get("value", {})
        upload_instructions = value.get("uploadInstructions", [])
        video_urn = value.get("video")
        upload_token = value.get("uploadToken")

        if not upload_instructions or not video_urn:
            return {"success": False, "error": f"LinkedIn video init failed: {init_json}"}

        uploaded_part_ids = []
        with open(path, "rb") as f:
            for instr in upload_instructions:
                first_byte = instr["firstByte"]
                last_byte = instr["lastByte"]
                f.seek(first_byte)
                chunk_data = f.read(last_byte - first_byte + 1)
                put_res = requests.put(
                    instr["uploadUrl"],
                    data=chunk_data,
                    headers={
                        "Authorization": f"Bearer {LINKEDIN_ACCESS_TOKEN}",
                        "Content-Type": "application/octet-stream",
                    },
                    timeout=90,
                )
                if put_res.status_code not in (200, 201):
                    return {"success": False, "error": f"LinkedIn video chunk upload failed: {put_res.status_code}"}
                etag = put_res.headers.get("ETag")
                if not etag:
                    return {"success": False, "error": "LinkedIn video chunk response missing ETag."}
                uploaded_part_ids.append(etag)

        fin_url = "https://api.linkedin.com/rest/videos?action=finalizeUpload"
        fin_payload = {
            "finalizeUploadRequest": {
                "video": video_urn,
                "uploadToken": upload_token,
                "uploadedPartIds": uploaded_part_ids,
            }
        }
        fin_res = requests.post(fin_url, headers=headers, json=fin_payload, timeout=20)
        if fin_res.status_code not in (200, 204):
            return {"success": False, "error": f"LinkedIn video finalize failed: {fin_res.text}"}

        post_url = "https://api.linkedin.com/rest/posts"
        post_payload = {
            "author": LINKEDIN_AUTHOR_URN,
            "commentary": commentary,
            "visibility": "PUBLIC",
            "distribution": {
                "feedDistribution": "MAIN_FEED",
                "targetEntities": [],
                "thirdPartyDistributionChannels": [],
            },
            "content": {
                "media": {
                    "id": video_urn,
                }
            },
            "lifecycleState": "PUBLISHED",
        }
        post_res = requests.post(post_url, headers=headers, json=post_payload, timeout=20)
        if post_res.status_code in (200, 201):
            post_id = post_res.headers.get("x-restli-id", "success")
            return {"success": True, "post_id": post_id, "platform": "LinkedIn (Video)"}
        return {"success": False, "error": f"LinkedIn Video Post Error ({post_res.status_code}): {post_res.text}"}
    except Exception as e:
        return {"success": False, "error": str(e)}
