"""
Unified Inquiry and Message Scanner for VKVV Pandit
Intelligently classifies incoming emails, comments, and DMs into verified inquiries.
"""

import os
import re
import imaplib
import email
from email.header import decode_header
import requests
from config import META_ACCESS_TOKEN, INSTAGRAM_ACCOUNT_ID, FACEBOOK_PAGE_ID

# Keywords indicating spiritual / pooja / consultation inquiries
INQUIRY_KEYWORDS = [
    # Marathi / Hindi keywords
    "पूजा", "पुजा", "विधी", "अभिषेक", "लघुरुद्र", "रुद्राभिषेक", "रुद्र", "हवन", "होम", 
    "वास्तु", "वास्तुशांती", "नवचंडी", "सत्यनारायण", "गणपती", "मुहूर्त", "मुहुरत", "कुंडली", 
    "पत्रिका", "दोष", "शांती", "पंडित", "गुरुजी", "बुकिंग", "तारीख", "वेळ", "नियोजन", 
    "मार्गदर्शन", "शुल्क", "खर्च", "दक्षिणा", "पत्ता", "संपर्क", "फोन", "नंबर",
    # English keywords
    "pooja", "puja", "vidhi", "abhishekam", "abhishek", "rudrabhishek", "rudra", 
    "havan", "homam", "vastu", "shanti", "navchandi", "satyanarayan", "muhurat", 
    "kundali", "horoscope", "consultation", "booking", "book", "appointment", 
    "guruji", "panditji", "charges", "fees", "cost", "date", "time", "contact"
]

# Automated / Promotional filters to ignore spam
IGNORE_SENDERS = [
    "no-reply", "noreply", "newsletter", "promotions", "notification", 
    "alert", "billing", "mailer-daemon", "support@google", "security@", 
    "facebookmail", "instagram.com", "threads.net"
]


def decode_str(val):
    if not val:
        return ""
    try:
        parts = decode_header(val)
        decoded = []
        for content, encoding in parts:
            if isinstance(content, bytes):
                decoded.append(content.decode(encoding or "utf-8", errors="replace"))
            else:
                decoded.append(str(content))
        return "".join(decoded)
    except Exception:
        return str(val)


def is_spiritual_inquiry(subject: str, body: str, sender: str = "") -> tuple[bool, str]:
    """
    Two-line verification flow:
    1. Checks if sender is promotional/automated spam (ignored).
    2. Searches subject & body for ritual, booking, muhurat, or guidance keywords.
    Returns (is_inquiry, inquiry_category).
    """
    sender_lower = (sender or "").lower()
    for ignore in IGNORE_SENDERS:
        if ignore in sender_lower:
            return False, "Automated / Notification"

    text_to_scan = f"{subject} {body}".lower()

    # Category matching
    if any(k in text_to_scan for k in ["booking", "बुकिंग", "तारीख", "appointment", "date", "नियोजन", "शुल्क", "charges", "fees"]):
        return True, "Puja / Event Booking"
    elif any(k in text_to_scan for k in ["मुहूर्त", "muhurat", "वेळ", "time", "shubh"]):
        return True, "Shubh Muhurat Inquiry"
    elif any(k in text_to_scan for k in ["कुंडली", "kundali", "पत्रिका", "horoscope", "दोष"]):
        return True, "Kundali & Astrology Consultation"
    elif any(k in text_to_scan for k in INQUIRY_KEYWORDS):
        return True, "Spiritual & Ritual Guidance"

    return False, "General"


def scan_gmail_api(limit: int = 15) -> list[dict]:
    """
    Fetches latest emails via Gmail API and applies intelligent inquiry classification.
    """
    results = []
    try:
        from auth_gmail import get_gmail_service
        service = get_gmail_service()
        if not service:
            return results

        response = service.users().messages().list(userId='me', q='is:inbox', maxResults=limit).execute()
        messages = response.get('messages', [])

        for msg_info in messages:
            msg_id = msg_info['id']
            msg = service.users().messages().get(
                userId='me',
                id=msg_id,
                format='metadata',
                metadataHeaders=['Subject', 'From', 'Date']
            ).execute()

            headers = {h['name'].lower(): h['value'] for h in msg.get('payload', {}).get('headers', [])}
            subject = headers.get('subject', '(No Subject)')
            sender = headers.get('from', 'Unknown')
            date_str = headers.get('date', '')
            snippet = msg.get('snippet', '')

            # Intelligent Inquiry Classification
            is_inq, category = is_spiritual_inquiry(subject, snippet, sender)
            if is_inq:
                results.append({
                    "platform": "Gmail",
                    "type": "Email Inquiry",
                    "category": category,
                    "sender": sender,
                    "text": subject,
                    "time": date_str,
                    "context": snippet or "Click to view full message"
                })
    except Exception as e:
        print(f"[!] Error in scan_gmail_api: {e}")

    return results


def scan_gmail_inquiries(email_user: str, app_password: str, limit: int = 15) -> list[dict]:
    """
    Fallback: Fetches latest emails via IMAP and applies intelligent inquiry classification.
    """
    results = []
    if not email_user or not app_password:
        return results

    try:
        mail = imaplib.IMAP4_SSL("imap.gmail.com")
        mail.login(email_user, app_password)
        mail.select("inbox")

        status, messages = mail.search(None, "ALL")
        if status != "OK" or not messages[0]:
            mail.logout()
            return results

        msg_ids = messages[0].split()
        latest_ids = msg_ids[-limit:]
        latest_ids.reverse()

        for mid in latest_ids:
            res, data = mail.fetch(mid, "(RFC822)")
            if res != "OK":
                continue

            raw_email = data[0][1]
            msg = email.message_from_bytes(raw_email)

            subject = decode_str(msg.get("Subject", "(No Subject)"))
            sender = decode_str(msg.get("From", "Unknown"))
            date_str = msg.get("Date", "")

            body_snippet = ""
            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    cdispo = str(part.get("Content-Disposition"))
                    if ctype == "text/plain" and "attachment" not in cdispo:
                        payload = part.get_payload(decode=True)
                        if payload:
                            body_snippet = payload.decode("utf-8", errors="replace")[:140]
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body_snippet = payload.decode("utf-8", errors="replace")[:140]

            is_inq, category = is_spiritual_inquiry(subject, body_snippet, sender)
            if is_inq:
                results.append({
                    "platform": "Gmail",
                    "type": "Email Inquiry",
                    "category": category,
                    "sender": sender,
                    "text": subject,
                    "time": date_str,
                    "context": body_snippet.strip() or "Click to view email"
                })

        mail.logout()
    except Exception as e:
        print(f"[!] Error scanning Gmail IMAP: {e}")

    return results


def scan_all_inquiries() -> dict:
    inquiries = []
    errors = []

    # 1. Instagram Comments
    if META_ACCESS_TOKEN and INSTAGRAM_ACCOUNT_ID:
        try:
            url = f"https://graph.facebook.com/v18.0/{INSTAGRAM_ACCOUNT_ID}/media"
            params = {
                "fields": "id,caption,timestamp,comments{text,username,timestamp}",
                "limit": 8,
                "access_token": META_ACCESS_TOKEN
            }
            res = requests.get(url, params=params, timeout=10).json()
            items = res.get("data", [])
            for item in items:
                comments = item.get("comments", {}).get("data", [])
                for c in comments:
                    text = c.get("text", "")
                    is_inq, category = is_spiritual_inquiry(text, text, c.get("username", ""))
                    # Include all user comments or categorised inquiries
                    inquiries.append({
                        "platform": "Instagram",
                        "type": "Comment",
                        "category": category if is_inq else "Devotee Comment",
                        "sender": f"@{c.get('username', 'user')}",
                        "text": text,
                        "time": c.get("timestamp", ""),
                        "context": (item.get("caption", "") or "")[:60] + "..."
                    })
        except Exception as e:
            errors.append(f"Instagram: {str(e)}")

    # 2. Facebook Page Comments
    if META_ACCESS_TOKEN and FACEBOOK_PAGE_ID:
        try:
            url = f"https://graph.facebook.com/v18.0/{FACEBOOK_PAGE_ID}/feed"
            params = {
                "fields": "id,message,created_time,comments{message,from,created_time}",
                "limit": 8,
                "access_token": META_ACCESS_TOKEN
            }
            res = requests.get(url, params=params, timeout=10).json()
            items = res.get("data", [])
            for item in items:
                comments = item.get("comments", {}).get("data", [])
                for c in comments:
                    sender_name = c.get("from", {}).get("name", "Facebook User")
                    text = c.get("message", "")
                    is_inq, category = is_spiritual_inquiry(text, text, sender_name)
                    inquiries.append({
                        "platform": "Facebook",
                        "type": "Comment",
                        "category": category if is_inq else "Devotee Comment",
                        "sender": sender_name,
                        "text": text,
                        "time": c.get("created_time", ""),
                        "context": (item.get("message", "") or "")[:60] + "..."
                    })
        except Exception as e:
            errors.append(f"Facebook: {str(e)}")

    # 3. Gmail Inbox Scanner
    gmail_oauth_results = scan_gmail_api(limit=15)
    if gmail_oauth_results or os.path.exists("gmail_token.pickle"):
        inquiries.extend(gmail_oauth_results)
        email_status = "Active (vkvvpandit@gmail.com - Verified via Google OAuth)"
    else:
        email_user = os.getenv("EMAIL_USER", "vkvvpandit@gmail.com")
        email_pass = os.getenv("EMAIL_APP_PASSWORD", "")
        if email_user and email_pass:
            gmail_inquiries = scan_gmail_inquiries(email_user, email_pass, limit=15)
            inquiries.extend(gmail_inquiries)
            email_status = f"Active ({email_user})"
        else:
            email_status = "vkvvpandit@gmail.com (Ready to Connect)"

    return {
        "success": True,
        "total_inquiries": len(inquiries),
        "inquiries": inquiries,
        "email_status": email_status,
        "errors": errors
    }
