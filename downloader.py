import yt_dlp
import os

def download_video(url, output_filename="video.mp4"):
    ydl_opts = {
        'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]',
        'outtmpl': output_filename,
        'merge_output_format': 'mp4',
    }

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=True)
            title = info.get('title', 'My Reel')
        print(f"✅ Video downloaded: {output_filename}")
        return output_filename, title
    except Exception as e:
        print(f"❌ Download Error: {e}")
        return None, None

if __name__ == "__main__":
    url = input("Enter video URL: ")
    download_video(url)