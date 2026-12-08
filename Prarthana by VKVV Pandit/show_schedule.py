#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - Show Schedule CLI
Prints a friendly schedule table with columns in this exact order:
region | local time | India time | enabled | video path
"""

import sys
from pathlib import Path

# Ensure local modules can be imported
sys.path.insert(0, str(Path(__file__).resolve().parent))

from config_loader import load_config, generate_schedule_markdown_table, compute_day_number


def main():
    cfg = load_config()
    start_date = cfg.get("start_date", "2026-11-17")
    day_n = compute_day_number(start_date)
    video_name = cfg.get("video", {}).get("video_name", "Devotional Prayer")

    print(f"=== PRARTHANA BY VKVV PANDIT - SCHEDULE ===")
    print(f"Current Video: {video_name}")
    print(f"Start Date: {start_date} | Today: Day {day_n}\n")
    print(generate_schedule_markdown_table(cfg))


if __name__ == "__main__":
    main()
