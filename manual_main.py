import json
import os
from s3_handler import get_all_videos_from_s3, delete_from_s3, generate_presigned_url
from drive_fetcher import copy_manual_drive_videos_to_s3
from caption_generator import generate_caption
from uploader_instagram import upload_to_instagram
from uploader_facebook import upload_to_facebook
from uploader_youtube import get_authenticated_service, upload_short
from logger import get_logger

logger = get_logger(__name__)

def manual_main():
    print("\n" + "="*60)
    print("      🕉️  VKVV PANDIT - MANUAL / EDITED REELS POSTER  🕉️")
    print("="*60)
    
    # 1. Fetch any new videos from Google Drive 'Manual reels' folder
    print("\n🔍 Checking Google Drive 'Manual reels' folder...")
    copy_manual_drive_videos_to_s3()
    all_videos = get_all_videos_from_s3()
        
    if not all_videos:
        print("\n📭 No videos found in Google Drive 'Manual reels' folder or S3.")
        print("💡 Tip: Upload your edited video into Google Drive 'Manual reels' folder and run again.")
        return

    # Select video if multiple
    if len(all_videos) == 1:
        video_data = all_videos[0]
    else:
        print("\n" + "="*50)
        print("📂 AVAILABLE MANUAL REELS:")
        for idx, vid in enumerate(all_videos, 1):
            print(f"  [{idx}] {vid['title']}")
        print("="*50)
        vid_choice = input(f"Select video to upload [1-{len(all_videos)}] (Default: 1): ").strip()
        try:
            chosen_idx = int(vid_choice) - 1 if vid_choice else 0
            video_data = all_videos[chosen_idx] if 0 <= chosen_idx < len(all_videos) else all_videos[0]
        except ValueError:
            video_data = all_videos[0]

    video_path = video_data['path']
    video_title = video_data['title']
    print(f"\n🎬 Selected Video: {video_title}")

    # 2. Select Category / Ritual Type
    print("\n" + "="*50)
    print("🎬 SELECT VIDEO TYPE / रील्स प्रकार निवडा:")
    print("  [1] Laghurudra / Rudra Abhishekam")
    print("  [2] Rudra Puja")
    print("  [3] Ganpati Bappa / Utsav")
    print("  [4] Custom / Other Ritual")
    print("="*50)
    
    choice = input("Enter choice [1-4] (Default: 1): ").strip()
    categories = {
        "1": "Laghurudra / Rudra Abhishekam",
        "2": "Rudra Puja",
        "3": "Ganpati Bappa / Utsav",
        "4": "Custom Ritual"
    }
    selected_category = categories.get(choice, "Laghurudra / Rudra Abhishekam")
    
    extra_context = input(f"📝 Enter short details for '{selected_category}' (or press Enter to skip): ").strip()
    
    # 3. Generate Captions with Gemini
    print(f"\n🧠 Generating specialized captions for '{selected_category}'...")
    raw_caption = generate_caption(video_path, category=selected_category, extra_context=extra_context)
    
    if not raw_caption:
        logger.error("❌ Caption generation failed. Aborting upload to preserve video in S3.")
        return
        
    try:
        data = json.loads(raw_caption)
        title = data.get("title", f"{selected_category} - VKVV Pandit")
        yt_caption = data.get("youtube_short_caption", "")
        ig_caption = data.get("instagram_caption", "")
        fb_caption = data.get("facebook_caption", "")
        hashtags = data.get("hashtags", [])
    except Exception as e:
        logger.error(f"❌ JSON Parsing Error: {e}")
        return
    
    clean_tags = [tag.replace("#", "") for tag in hashtags]

    print("\n" + "="*50)
    print("📋 GENERATED CAPTION PREVIEW:")
    print(f"Title: {title}")
    print(f"Hashtags: {' '.join(hashtags)}")
    print("="*50)
    
    confirm = input("\nProceed with publishing to YouTube, Instagram & Facebook? (y/n) [Default: y]: ").strip().lower()
    if confirm not in ['', 'y', 'yes']:
        print("⏸️ Upload cancelled by user. Video kept in S3.")
        return

    # 4. Upload to YouTube Shorts
    print("\n▶️ Uploading to YouTube Shorts...")
    yt_service = get_authenticated_service()
    yt_full_description = f"{yt_caption}\n\n{' '.join(hashtags)}" if hashtags else yt_caption
    yt_success = upload_short(yt_service, video_path, title[:100], yt_full_description, clean_tags)
    
    # 5. Upload to Instagram & Facebook 
    public_video_url = generate_presigned_url(video_path)
    if not public_video_url:
        logger.error("❌ Failed to generate presigned URL")
        return

    print("📸 Uploading to Instagram Reels...")
    ig_full_description = f"{ig_caption}\n\n{' '.join(hashtags)}" if hashtags else ig_caption
    ig_success = upload_to_instagram(public_video_url, ig_full_description)
    
    print("📘 Uploading to Facebook Reels...")
    fb_full_description = f"{fb_caption}\n\n{' '.join(hashtags)}" if hashtags else fb_caption
    fb_success = upload_to_facebook(public_video_url, fb_full_description)
    
    # 6. Cleanup
    if yt_success or ig_success or fb_success:
        delete_from_s3(video_path)
        print("\n🎉 Done! Manual Reel posted successfully across all platforms.")
    else:
        print("\n⚠️ ALL uploads failed. Video preserved in S3.")

if __name__ == "__main__":
    manual_main()
