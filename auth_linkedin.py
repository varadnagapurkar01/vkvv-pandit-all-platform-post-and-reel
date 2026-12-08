#!/usr/bin/env python3
"""
LinkedIn OAuth Runner (Root Helper)
"""
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from multi_platform_poster.auth_linkedin import main

if __name__ == "__main__":
    main()
