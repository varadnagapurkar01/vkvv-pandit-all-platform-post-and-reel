#!/usr/bin/env bash
# ==============================================================================
# PRARTHANA BY VKVV PANDIT - ORACLE CLOUD UBUNTU VM SETUP SCRIPT
# ==============================================================================
# This script configures the Oracle Cloud Always Free Ubuntu VM:
# 1. Installs FFmpeg, Python 3, venv, and system packages.
# 2. Sets up the Python virtual environment and installs dependencies.
# 3. Creates and registers the systemd service and timer for automated runs.
# ==============================================================================

set -e

# Determine the absolute directory where this project is located
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CURRENT_USER="$(whoami)"

echo "================================================================================"
echo " Starting Setup for: Prarthana by VKVV Pandit"
echo " Directory: $PROJECT_DIR"
echo " User: $CURRENT_USER"
echo "================================================================================"

# 1. Update package list and install system dependencies
echo "📦 Step 1: Installing system packages (FFmpeg, Python3, venv, tzdata)..."
sudo apt update
sudo apt install -y python3 python3-pip python3-venv ffmpeg tzdata curl

# 2. Create Python virtual environment
echo "🐍 Step 2: Setting up Python virtual environment..."
cd "$PROJECT_DIR"
if [ ! -d "venv" ]; then
    python3 -m venv venv
    echo "✅ Virtual environment created at $PROJECT_DIR/venv"
fi

# 3. Install Python dependencies
echo "📚 Step 3: Installing required Python packages..."
"$PROJECT_DIR/venv/bin/pip" install --upgrade pip
"$PROJECT_DIR/venv/bin/pip" install -r "$PROJECT_DIR/requirements.txt"

# 4. Create necessary folders
echo "📁 Step 4: Ensuring logs and videos directories exist..."
mkdir -p "$PROJECT_DIR/logs"
mkdir -p "$PROJECT_DIR/videos"
mkdir -p "$PROJECT_DIR/credentials"

# 5. Create systemd Service file
echo "⚙️ Step 5: Creating systemd service file..."
SERVICE_FILE="/etc/systemd/system/prarthana.service"

sudo bash -c "cat <<EOF > $SERVICE_FILE
[Unit]
Description=Prarthana by VKVV Pandit - Daily YouTube Live Streamer
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=$CURRENT_USER
WorkingDirectory=$PROJECT_DIR
EnvironmentFile=$PROJECT_DIR/.env
ExecStart=$PROJECT_DIR/venv/bin/python $PROJECT_DIR/main.py --wait-and-run
StandardOutput=journal
StandardError=journal
TimeoutStartSec=14400

[Install]
WantedBy=multi-user.target
EOF"

# 6. Create systemd Timer file
# Note: Triggers daily at 06:20 America/New_York (10 mins before 06:30 AM slot).
# main.py --wait-and-run will wake up, prepare stream, and start at exact 06:30 AM!
echo "⏱️ Step 6: Creating systemd timer file..."
TIMER_FILE="/etc/systemd/system/prarthana.timer"

sudo bash -c "cat <<EOF > $TIMER_FILE
[Unit]
Description=Timer for Prarthana by VKVV Pandit Daily Live Stream
Requires=prarthana.service

[Timer]
# Runs daily at 06:20 AM New York time (EST/EDT)
OnCalendar=*-*-* 06:20:00 America/New_York
Persistent=true
AccuracySec=1s

[Install]
WantedBy=timers.target
EOF"

# 7. Reload systemd daemon and enable timer
echo "🔄 Step 7: Enabling and starting systemd timer..."
sudo systemctl daemon-reload
sudo systemctl enable prarthana.timer
sudo systemctl restart prarthana.timer

echo "================================================================================"
echo "✅ SETUP COMPLETE!"
echo ""
echo "Timer status:"
systemctl status prarthana.timer --no-pager
echo ""
echo "To check scheduled runs: systemctl list-timers prarthana.timer"
echo "To test run manually:    $PROJECT_DIR/venv/bin/python $PROJECT_DIR/main.py --test-now"
echo "To view live logs:       journalctl -u prarthana.service -f"
echo "================================================================================"
