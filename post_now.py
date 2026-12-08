#!/usr/bin/env python3
"""
VKVV Pandit - Multi-Platform Image & Post Publisher (Root Entrypoint)

Usage:
  python post_now.py --image "path/to/image.jpg"
  python post_now.py --image "path/to/image.jpg" --preview
  python post_now.py --status
"""
import sys
from pathlib import Path

# Add current workspace root to sys.path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from multi_platform_poster.post_cli import main

if __name__ == "__main__":
    main()
