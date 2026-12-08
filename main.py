import json
from s3_handler import get_all_videos_from_s3, delete_from_s3, generate_presigned_url
from drive_fetcher import copy_drive_videos_to_s3
from caption_generator import generate_caption
from uploader_instagram import upload_to_instagram
from uploader_facebook import upload_to_facebook
from uploader_youtube import get_authenticated_service, upload_short
from logger import get_logger

logger = get_logger(__name__)

def main():
    print("\n" + "="*60)
    print("      🤖 VKVV PANDIT - AI REEL AUTO POSTER 🤖")
    print("="*60)
    
    # 1. Always check Google Drive 'AI reels' folder first, then list S3
    print("\n🔍 Checking Google Drive 'AI reels' folder...")
    newly_fetched = copy_drive_videos_to_s3()
    all_videos = get_all_videos_from_s3()

    if not all_videos:
        print("\n📭 No AI videos found in Google Drive 'AI reels' folder or S3.")
        return

    if newly_fetched:
        fetched_keys = {v.get('s3_key') for v in newly_fetched if v.get('s3_key')}
        matched = [v for v in all_videos if v['path'] in fetched_keys]
        video_data = matched[0] if matched else all_videos[0]
    else:
        video_data = all_videos[0]
    video_path = video_data['path']
    video_title = video_data['title']
    print(f"\n🎬 Processing AI Reel: {video_title}")

    # 2. AI Audio Analysis & Caption Generation
    print("🧠 Gemini AI analyzing video audio & generating viral captions...")
    raw_caption = generate_caption(video_path, category="AI Video", extra_context="")
    
    if not raw_caption:
        logger.error("❌ Caption generation failed. Aborting upload.")
        return
        
    try:
        data = json.loads(raw_caption)
        title = data.get("title", "Spiritual Wisdom & Insights! 🔥")
        yt_caption = data.get("youtube_short_caption", "")
        ig_caption = data.get("instagram_caption", "")
        fb_caption = data.get("facebook_caption", "")
        hashtags = data.get("hashtags", [])
    except Exception as e:
        logger.error(f"❌ JSON Parsing Error: {e}")
        return
    
    clean_tags = [tag.replace("#", "") for tag in hashtags]
    print(f"📝 Title: {title}")

    # 3. Upload to YouTube Shorts
    print("\n▶️ Uploading to YouTube Shorts...")
    yt_service = get_authenticated_service()
    yt_full_desc = f"{yt_caption}\n\n{' '.join(hashtags)}" if hashtags else yt_caption
    yt_success = upload_short(yt_service, video_path, title[:100], yt_full_desc, clean_tags)
    
    # 4. Upload to Instagram & Facebook 
    public_video_url = generate_presigned_url(video_path)
    if not public_video_url:
        logger.error("❌ Failed to generate presigned URL")
        return

    print("📸 Uploading to Instagram Reels...")
    ig_full_desc = f"{ig_caption}\n\n{' '.join(hashtags)}" if hashtags else ig_caption
    ig_success = upload_to_instagram(public_video_url, ig_full_desc)
    
    print("📘 Uploading to Facebook Reels...")
    fb_full_desc = f"{fb_caption}\n\n{' '.join(hashtags)}" if hashtags else fb_caption
    fb_success = upload_to_facebook(public_video_url, fb_full_desc)
    
    # 5. Cleanup
    if yt_success or ig_success or fb_success:
        delete_from_s3(video_path)
        print("\n🎉 Done! AI Reel posted successfully across all platforms.")
    else:
        print("\n⚠️ Uploads failed. Video preserved in S3.")

if __name__ == "__main__":
    main()