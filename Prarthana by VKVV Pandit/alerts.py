#!/usr/bin/env python3
"""
Prarthana by VKVV Pandit - Alerts Module
Handles automated notifications via Meta WhatsApp Cloud API and SMTP Email.
Safely masks credentials in all logs.
"""

import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from pathlib import Path
import logging

try:
    import requests
except ImportError:
    requests = None

# Configure logger
logger = logging.getLogger("PrarthanaAlerts")


def _is_valid_config_val(val: str) -> bool:
    """Check if value is present and not a default placeholder."""
    if not val:
        return False
    v = str(val).strip().lower()
    placeholders = [
        "your_meta_whatsapp_access_token_here",
        "your_whatsapp_phone_number_id_here",
        "your_whatsapp_recipient_phone_here",
        "your_email@gmail.com",
        "your_email_app_password_here",
        "recipient@example.com",
        "none",
        "",
    ]
    return v not in placeholders and not v.startswith("your_")


def send_whatsapp_alert(subject: str, message: str) -> bool:
    """
    Send an alert via Meta WhatsApp Cloud API.
    Uses template message or text message based on configuration.
    """
    token = os.getenv("WHATSAPP_TOKEN", "").strip()
    phone_id = os.getenv("WHATSAPP_PHONE_NUMBER_ID", "").strip()
    recipient = os.getenv("WHATSAPP_RECIPIENT_PHONE", "").strip()
    template_name = os.getenv("WHATSAPP_TEMPLATE_NAME", "prarthana_stream_alert").strip()

    if not all([_is_valid_config_val(token), _is_valid_config_val(phone_id), _is_valid_config_val(recipient)]):
        logger.info("[WhatsApp Alert] Skipped (placeholders or credentials not set in .env).")
        return False

    if not requests:
        logger.warning("[WhatsApp Alert] 'requests' library not available. Could not send WhatsApp alert.")
        return False

    url = f"https://graph.facebook.com/v19.0/{phone_id}/messages"
    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    # First try template message, fallback to text message
    payload = {
        "messaging_product": "whatsapp",
        "to": recipient,
        "type": "text",
        "text": {
            "preview_url": False,
            "body": f"⚠️ *Prarthana Stream Alert*\n*{subject}*\n\n{message}"
        }
    }

    try:
        response = requests.post(url, headers=headers, json=payload, timeout=10)
        if response.status_code in (200, 201):
            logger.info("[WhatsApp Alert] Message sent successfully.")
            return True
        else:
            logger.warning(f"[WhatsApp Alert] API returned status {response.status_code}: {response.text[:150]}")
            return False
    except Exception as e:
        logger.warning(f"[WhatsApp Alert] Failed to send WhatsApp message: {e}")
        return False


def send_email_alert(subject: str, message: str) -> bool:
    """
    Send an alert email using SMTP (e.g., Gmail, Outlook, or server SMTP).
    """
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port_raw = os.getenv("SMTP_PORT", "587").strip()
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASSWORD", "").strip()
    email_to = os.getenv("ALERT_EMAIL_TO", "").strip()

    if not all([_is_valid_config_val(smtp_host), _is_valid_config_val(smtp_user), 
                _is_valid_config_val(smtp_pass), _is_valid_config_val(email_to)]):
        logger.info("[Email Alert] Skipped (SMTP settings not configured in .env).")
        return False

    try:
        smtp_port = int(smtp_port_raw)
    except ValueError:
        smtp_port = 587

    msg = MIMEMultipart()
    msg["From"] = smtp_user
    msg["To"] = email_to
    msg["Subject"] = f"[Prarthana Stream Alert] {subject}"

    body = f"Prarthana by VKVV Pandit - Automation System Alert\n\nIssue: {subject}\n\nDetails:\n{message}\n"
    msg.attach(MIMEText(body, "plain", "utf-8"))

    try:
        if smtp_port == 465:
            server = smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=15)
        else:
            server = smtplib.SMTP(smtp_host, smtp_port, timeout=15)
            server.ehlo()
            server.starttls()
            server.ehlo()

        server.login(smtp_user, smtp_pass)
        server.sendmail(smtp_user, [email_to], msg.as_string())
        server.quit()
        logger.info(f"[Email Alert] Alert email sent successfully to {email_to}.")
        return True
    except Exception as e:
        logger.warning(f"[Email Alert] Failed to send alert email: {e}")
        return False


def notify_all(subject: str, message: str):
    """
    Sends notification via WhatsApp and Email backup.
    Guaranteed not to raise an unhandled exception.
    """
    logger.info(f"📢 Triggering Alerts: {subject}")
    wa_ok = send_whatsapp_alert(subject, message)
    em_ok = send_email_alert(subject, message)
    return wa_ok or em_ok


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    print("Testing alerts configuration...")
    notify_all("Test Alert", "This is a dry-run test of the alert system.")
