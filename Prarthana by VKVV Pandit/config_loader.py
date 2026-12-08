#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - Configuration Loader & Schedule Calculator
Handles config.yaml parsing, slot timing, IST conversion, and Day N calculation.
Includes built-in fallback parser so it works even if PyYAML is not installed.
"""

import os
import re
from datetime import datetime, date, time
from zoneinfo import ZoneInfo
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parent
CONFIG_PATH = BASE_DIR / "config.yaml"
INDIA_TZ = ZoneInfo("Asia/Kolkata")


def _parse_yaml_fallback(filepath: Path) -> dict:
    """
    Lightweight, robust YAML reader for config.yaml when PyYAML is not installed.
    Supports comments, key-values, nested dictionaries, and list of dictionaries.
    """
    with open(filepath, "r", encoding="utf-8") as f:
        lines = f.readlines()

    config = {"video": {}, "youtube": {}, "slots": []}
    current_section = None
    current_slot = None

    for raw_line in lines:
        # Strip comments
        line = re.sub(r"#.*$", "", raw_line).rstrip()
        stripped = line.strip()
        if not stripped:
            continue

        indent = len(line) - len(line.lstrip())

        # Top-level sections or keys
        if indent == 0 and ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            if val:
                config[key] = val
                current_section = None
            else:
                current_section = key
                if current_section == "slots" and "slots" not in config:
                    config["slots"] = []
            continue

        # Inside video or youtube section
        if current_section in ("video", "youtube") and ":" in stripped:
            key, val = stripped.split(":", 1)
            key = key.strip()
            val = val.strip().strip('"').strip("'")
            # Convert booleans
            if val.lower() == "true":
                val = True
            elif val.lower() == "false":
                val = False
            config[current_section][key] = val
            continue

        # Inside slots section
        if current_section == "slots":
            if stripped.startswith("- "):
                # Start of a new slot item
                current_slot = {}
                config["slots"].append(current_slot)
                item_content = stripped[2:].strip()
                if ":" in item_content:
                    k, v = item_content.split(":", 1)
                    k = k.strip()
                    v = v.strip().strip('"').strip("'")
                    if v.lower() == "true":
                        v = True
                    elif v.lower() == "false":
                        v = False
                    current_slot[k] = v
            elif current_slot is not None and ":" in stripped:
                k, v = stripped.split(":", 1)
                k = k.strip()
                v = v.strip().strip('"').strip("'")
                if v.lower() == "true":
                    v = True
                elif v.lower() == "false":
                    v = False
                current_slot[k] = v

    return config


def load_config() -> dict:
    """Load config.yaml using PyYAML if available, or fallback parser."""
    try:
        import yaml
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            cfg = yaml.safe_load(f)
    except (ImportError, Exception):
        cfg = _parse_yaml_fallback(CONFIG_PATH)

    # Sanity defaults
    if not cfg:
        cfg = {}
    if "video" not in cfg:
        cfg["video"] = {}
    if "slots" not in cfg:
        cfg["slots"] = []
    if "youtube" not in cfg:
        cfg["youtube"] = {}

    return cfg


def compute_day_number(start_date_str: str, target_date: date = None) -> int:
    """
    Compute Day N = (today - start_date) + 1.
    If target_date is before start_date, returns 1.
    """
    if target_date is None:
        target_date = date.today()

    try:
        # Handles "YYYY-MM-DD"
        start_d = datetime.strptime(str(start_date_str).strip(), "%Y-%m-%d").date()
    except Exception:
        start_d = target_date

    diff = (target_date - start_d).days
    day_n = diff + 1
    return max(1, day_n)


def get_slot_india_time(slot: dict, on_date: date = None) -> str:
    """
    Converts a slot's local_time and timezone to Indian Standard Time (IST).
    Handles daylight saving time (DST) automatically via standard zoneinfo.
    """
    if on_date is None:
        on_date = date.today()

    time_str = slot.get("local_time", "06:30").strip()
    tz_str = slot.get("timezone", "America/New_York").strip()

    try:
        hour, minute = map(int, time_str.split(":"))
        slot_tz = ZoneInfo(tz_str)
        local_dt = datetime.combine(on_date, time(hour, minute), tzinfo=slot_tz)
        ist_dt = local_dt.astimezone(INDIA_TZ)
        return ist_dt.strftime("%I:%M %p IST")
    except Exception as e:
        return f"Error: {e}"


def get_schedule_rows(config: dict = None, on_date: date = None) -> list:
    """
    Returns schedule rows formatted in the exact order:
    [region, local time, India time, enabled, video path]
    """
    if config is None:
        config = load_config()
    if on_date is None:
        on_date = date.today()

    video_path = config.get("video", {}).get("video_path", "videos/atharvashirsha.mp4")
    slots = config.get("slots", [])

    rows = []
    for slot in slots:
        region = slot.get("region_name", "Unknown")
        local_time_val = slot.get("local_time", "00:00")
        tz_val = slot.get("timezone", "UTC")
        local_col = f"{local_time_val} {tz_val}"
        india_col = get_slot_india_time(slot, on_date)
        enabled_val = str(slot.get("enabled", False)).lower()
        rows.append({
            "region": region,
            "local_time": local_col,
            "india_time": india_col,
            "enabled": enabled_val,
            "video_path": video_path,
        })
    return rows


def generate_schedule_markdown_table(config: dict = None, on_date: date = None) -> str:
    """
    Generates a Markdown table with the exact columns:
    region | local time | India time | enabled | video path
    """
    rows = get_schedule_rows(config, on_date)
    table_lines = [
        "| region | local time | India time | enabled | video path |",
        "|---|---|---|---|---|",
    ]
    for r in rows:
        table_lines.append(
            f"| {r['region']} | {r['local_time']} | {r['india_time']} | {r['enabled']} | {r['video_path']} |"
        )
    return "\n".join(table_lines)


if __name__ == "__main__":
    cfg = load_config()
    print(f"Config loaded: Video={cfg.get('video', {}).get('video_name')}")
    print(f"Start date: {cfg.get('start_date')}, Day={compute_day_number(cfg.get('start_date'))}")
    print("\n" + generate_schedule_markdown_table(cfg))
