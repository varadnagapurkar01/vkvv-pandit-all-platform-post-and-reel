import sys
import argparse
from pathlib import Path

# Ensure local package can be loaded
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR.parent))

from multi_platform_poster.config import print_status_summary
from multi_platform_poster.publisher import publish_multi_platform


def main():
    parser = argparse.ArgumentParser(
        description="VKVV Pandit - One-Click Multi-Platform Image & Post Publisher"
    )
    parser.add_argument("--image", type=str, help="Path to single image file to post")
    parser.add_argument("--images", nargs="+", help="Paths to multiple images (for Carousel / Album)")
    parser.add_argument("--context", type=str, default="", help="Optional context/prompt for Gemini AI")
    parser.add_argument("--preview", action="store_true", help="Generate AI captions without actually publishing")
    parser.add_argument("--platforms", type=str, help="Comma-separated platforms (e.g. 'instagram,facebook')")
    parser.add_argument("--status", action="store_true", help="Check credentials readiness for all platforms")

    args = parser.parse_args()

    if args.status:
        print_status_summary()
        return

    # Determine image list
    image_paths = []
    if args.images:
        image_paths = args.images
    elif args.image:
        image_paths = [args.image]
    else:
        # Check input_images folder
        input_folder = BASE_DIR / "input_images"
        input_folder.mkdir(exist_ok=True)
        found = [str(p) for p in input_folder.glob("*") if p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp")]
        if found:
            print(f"📥 Found {len(found)} image(s) in input_images/ folder.")
            image_paths = found
        else:
            print("\n❌ No images specified!")
            print("Usage Examples:")
            print("  python multi_platform_poster/post_cli.py --image 'my_photo.jpg'")
            print("  python multi_platform_poster/post_cli.py --image 'my_photo.jpg' --preview")
            print("  python multi_platform_poster/post_cli.py --status")
            print("  or place images directly into: multi_platform_poster/input_images/\n")
            return

    selected_plat = [p.strip().lower() for p in args.platforms.split(",")] if args.platforms else None

    publish_multi_platform(
        image_paths=image_paths,
        extra_context=args.context,
        preview_only=args.preview,
        platforms=selected_plat
    )


if __name__ == "__main__":
    main()
