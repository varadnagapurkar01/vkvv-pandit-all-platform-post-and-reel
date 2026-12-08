import os
from pathlib import Path
from PIL import Image, ImageOps

MAX_FILE_SIZE_BYTES = 8 * 1024 * 1024  # 8 MB (Meta/Twitter limit)


def prepare_image(image_path: str, output_dir: str = None) -> str:
    """
    Validates, auto-orients, converts to RGB JPEG, and optimizes the image.
    Returns path to the optimized image file.
    """
    path = Path(image_path).resolve()
    if not path.exists():
        raise FileNotFoundError(f"Image file not found: {path}")

    if output_dir:
        out_dir = Path(output_dir)
    else:
        out_dir = path.parent / "optimized_images"
    out_dir.mkdir(parents=True, exist_ok=True)

    with Image.open(path) as img:
        # 1. Correct EXIF orientation (e.g. smartphone camera orientation)
        img = ImageOps.exif_transpose(img) or img

        # 2. Convert RGBA / Palette images to RGB
        if img.mode in ("RGBA", "LA", "P"):
            background = Image.new("RGB", img.size, (255, 255, 255))
            if img.mode == "P":
                img = img.convert("RGBA")
            background.paste(img, mask=img.split()[-1] if "A" in img.mode else None)
            img = background
        elif img.mode != "RGB":
            img = img.convert("RGB")

        # 3. Save as optimized high-quality JPEG
        out_filename = f"opt_{path.stem}.jpg"
        out_path = out_dir / out_filename

        quality = 95
        img.save(out_path, format="JPEG", quality=quality, optimize=True)

        # 4. If file is larger than 8MB, iteratively lower quality to fit API limits
        while out_path.stat().st_size > MAX_FILE_SIZE_BYTES and quality > 70:
            quality -= 5
            img.save(out_path, format="JPEG", quality=quality, optimize=True)

    return str(out_path)


def prepare_images_list(image_paths: list[str]) -> list[str]:
    """
    Processes a list of images (for carousels / multi-image albums).
    """
    return [prepare_image(p) for p in image_paths]


def crop_to_aspect_ratio(image_path: str, ratio_width: int, ratio_height: int, output_suffix: str) -> str:
    """
    Crops image to a target aspect ratio centered (e.g. 1:1, 4:5, 16:9, 2:3).
    """
    path = Path(image_path).resolve()
    with Image.open(path) as img:
        img = ImageOps.exif_transpose(img) or img
        if img.mode != "RGB":
            img = img.convert("RGB")

        w, h = img.size
        target_ratio = ratio_width / ratio_height
        current_ratio = w / h

        if current_ratio > target_ratio:
            # Image is wider than target: crop left and right
            new_width = int(h * target_ratio)
            left = (w - new_width) // 2
            top = 0
            right = left + new_width
            bottom = h
        else:
            # Image is taller than target: crop top and bottom
            new_height = int(w / target_ratio)
            top = (h - new_height) // 2
            left = 0
            right = w
            bottom = top + new_height

        cropped = img.crop((left, top, right, bottom))

        out_path = path.parent / f"{path.stem}_{output_suffix}.jpg"
        cropped.save(out_path, format="JPEG", quality=92, optimize=True)
        return str(out_path)
