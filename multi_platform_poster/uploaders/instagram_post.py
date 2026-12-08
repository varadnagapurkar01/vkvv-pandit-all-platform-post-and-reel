import time
import requests
from ..config import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID

GRAPH_API_VERSION = "v18.0"


def post_to_instagram(image_urls: list[str] | str, caption: str) -> dict:
    """
    Publishes single image or carousel to Instagram Feed.
    image_urls: single public URL or list of public URLs.
    """
    if not META_ACCESS_TOKEN or not INSTAGRAM_ACCOUNT_ID:
        return {"success": False, "error": "Instagram credentials (META_ACCESS_TOKEN / INSTAGRAM_ACCOUNT_ID) missing."}

    if isinstance(image_urls, str):
        image_urls = [image_urls]

    try:
        if len(image_urls) == 1:
            # Single Image Post
            img_url = image_urls[0]
            container_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media"
            container_payload = {
                "image_url": img_url,
                "caption": caption,
                "access_token": META_ACCESS_TOKEN
            }
            res = requests.post(container_url, data=container_payload, timeout=30)
            res_json = res.json()
            container_id = res_json.get("id")

            if not container_id:
                return {"success": False, "error": f"Failed to create Instagram container: {res_json}"}

            # Poll status briefly (images usually process in 1-3 seconds)
            time.sleep(3)

            # Publish Container
            pub_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media_publish"
            pub_res = requests.post(pub_url, data={"creation_id": container_id, "access_token": META_ACCESS_TOKEN}, timeout=30)
            pub_json = pub_res.json()

            if "id" in pub_json:
                return {"success": True, "post_id": pub_json["id"], "platform": "Instagram"}
            else:
                return {"success": False, "error": f"Failed to publish Instagram post: {pub_json}"}

        else:
            # Multi-Image Carousel Post
            item_ids = []
            container_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media"

            for idx, img_url in enumerate(image_urls[:10]):  # Instagram allows max 10 carousel items
                item_payload = {
                    "image_url": img_url,
                    "is_carousel_item": "true",
                    "access_token": META_ACCESS_TOKEN
                }
                item_res = requests.post(container_url, data=item_payload, timeout=30).json()
                if "id" in item_res:
                    item_ids.append(item_res["id"])
                else:
                    return {"success": False, "error": f"Failed on carousel item {idx+1}: {item_res}"}

            # Create Carousel Container
            carousel_payload = {
                "media_type": "CAROUSEL",
                "children": ",".join(item_ids),
                "caption": caption,
                "access_token": META_ACCESS_TOKEN
            }
            car_res = requests.post(container_url, data=carousel_payload, timeout=30).json()
            carousel_id = car_res.get("id")

            if not carousel_id:
                return {"success": False, "error": f"Failed to create Carousel container: {car_res}"}

            time.sleep(3)

            # Publish Carousel
            pub_url = f"https://graph.facebook.com/{GRAPH_API_VERSION}/{INSTAGRAM_ACCOUNT_ID}/media_publish"
            pub_res = requests.post(pub_url, data={"creation_id": carousel_id, "access_token": META_ACCESS_TOKEN}, timeout=30).json()

            if "id" in pub_res:
                return {"success": True, "post_id": pub_res["id"], "platform": "Instagram (Carousel)"}
            else:
                return {"success": False, "error": f"Failed to publish Instagram carousel: {pub_res}"}

    except Exception as e:
        return {"success": False, "error": str(e)}
