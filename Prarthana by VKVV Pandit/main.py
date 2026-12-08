#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - Main Entrypoint
CLI and scheduler runner for daily automated YouTube prayer streams.

Usage:
  python main.py                  # Show schedule and current status
  python main.py --dry-run        # Run complete validation without calling YouTube/ffmpeg
  python main.py --test-now       # Run 1-minute real test stream (unlisted)
  python main.py --slot "<name>"  # Run specific slot immediately
  python main.py --wait-and-run   # Wait until exact slot time and run
"""

import sys
import time
import argparse
import logging
from datetime import datetime, date
from pathlib import Path
from zoneinfo import ZoneInfo

# Ensure local imports work
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

from config_loader import load_config, generate_schedule_markdown_table, compute_day_number
from youtube_streamer import YouTubeStreamManager

logger = logging.getLogger("PrarthanaMain")


def find_active_slot(config: dict, slot_name: str = None) -> dict:
    """Find the requested slot or the first enabled slot."""
    slots = config.get("slots", [])
    if slot_name:
        for s in slots:
            if s.get("region_name", "").strip().lower() == slot_name.strip().lower():
                return s
        raise ValueError(f"Slot '{slot_name}' not found in config.yaml!")

    # Find first enabled slot
    for s in slots:
        if s.get("enabled", False):
            return s

    raise ValueError("No enabled slots found in config.yaml! Please enable at least one slot.")


def wait_until_slot_time(slot: dict):
    """
    Computes exact seconds until the slot's local time today,
    logs friendly countdown, and waits until the exact moment.
    """
    time_str = slot.get("local_time", "06:30").strip()
    tz_str = slot.get("timezone", "America/New_York").strip()
    region = slot.get("region_name", "US East")

    hour, minute = map(int, time_str.split(":"))
    slot_tz = ZoneInfo(tz_str)
    now_slot_tz = datetime.now(slot_tz)
    target_dt = now_slot_tz.replace(hour=hour, minute=minute, second=0, microsecond=0)

    wait_seconds = (target_dt - now_slot_tz).total_seconds()
    if wait_seconds < -300:
        # Slot time already passed more than 5 minutes ago today
        print(f"⚠️ Slot time ({time_str} {tz_str}) has already passed today for {region}.")
        print("Waiting for tomorrow's slot or run with --dry-run / --test-now to test immediately.")
        return False
    elif wait_seconds > 0:
        print(f"⏳ Waiting {int(wait_seconds)} seconds until exact slot time ({time_str} {tz_str})...")
        time.sleep(wait_seconds)

    return True


def main():
    parser = argparse.ArgumentParser(description="Prarthana by VKVV Pandit - Daily Live Streamer")
    parser.add_argument("--dry-run", action="store_true", help="Simulate execution without YouTube API or FFmpeg calls")
    parser.add_argument("--test-now", action="store_true", help="Run 1-minute real test broadcast (unlisted)")
    parser.add_argument("--slot", type=str, help="Specific slot region name to run (e.g. 'US East + Canada')")
    parser.add_argument("--wait-and-run", action="store_true", help="Wait until exact scheduled slot time, then stream")
    args = parser.parse_args()

    config = load_config()
    start_date = config.get("start_date", "2026-11-17")
    day_n = compute_day_number(start_date)

    print("================================================================================")
    print("                    PRARTHANA BY VKVV PANDIT                                   ")
    print("================================================================================")
    print(f"Start Date: {start_date} | Today: Day {day_n}")
    print(f"Current Video: {config.get('video', {}).get('video_name')}")
    print(f"Video File: {config.get('video', {}).get('video_path')}\n")

    print(generate_schedule_markdown_table(config))
    print("================================================================================\n")

    # If no flags provided, just print schedule and instructions
    if not (args.dry_run or args.test_now or args.slot or args.wait_and_run):
        print("💡 Quick Commands:")
        print("  python main.py --dry-run       : Test complete logic safely without YouTube/FFmpeg")
        print("  python main.py --test-now      : Run 1-minute live test stream (unlisted)")
        print("  python main.py --wait-and-run  : Wait until today's slot time and start automatically")
        print("  python auth_setup.py           : Check or perform one-time OAuth re-authentication")
        print("  python show_schedule.py        : Display schedule table\n")
        return

    slot = find_active_slot(config, args.slot)
    print(f"Selected Slot: {slot.get('region_name')} ({slot.get('local_time')} {slot.get('timezone')})")

    if args.wait_and_run:
        should_run = wait_until_slot_time(slot)
        if not should_run:
            sys.exit(0)

    streamer = YouTubeStreamManager(config, is_test=args.test_now, dry_run=args.dry_run)
    streamer.run_flow(slot)


if __name__ == "__main__":
    main()
