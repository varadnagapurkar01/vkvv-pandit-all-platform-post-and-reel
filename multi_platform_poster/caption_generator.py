import json
import time
from pathlib import Path
from PIL import Image
from google import genai
from .config import GEMINI_API_KEY

_gemini_client = None

def get_gemini_client():
    global _gemini_client
    if _gemini_client is None:
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is missing from environment variables!")
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    return _gemini_client


PROMPT_TEMPLATE = """You are a world-class Social Media Strategist, Cultural Copywriter, and Viral Content Specialist.

Analyze the provided image(s) thoroughly (visuals, sacred atmosphere, rituals, devotion, aesthetics, colors, text, and context).
Additional Context from User: {extra_context}

Your objective: Generate tailored, platform-specific copy designed for maximum organic engagement, CTR, and audience resonance across 7 distinct social platforms.

LANGUAGE DETECTION & HARMONY:
- If the image contains text or context primarily in Marathi, create Marathi (Devanagari) copy with English technical balance.
- If in Hindi, create high-impact Hindi (Devanagari).
- If in English or universal, create compelling bilingual/English copy.

PLATFORM SPECIFIC REQUIREMENTS:
1. LinkedIn (Professional & Insightful):
   - Strong intellectual/cultural hook.
   - Core insight on discipline, leadership, ancient wisdom, mindfulness, or spiritual significance.
   - 1 actionable life/mindset takeaway.
   - Discussion-triggering CTA.
   - 3-5 professional hashtags.

2. Instagram (Aesthetic & High Engagement):
   - Scroll-stopping first line hook.
   - Poetic, emotionally resonant micro-story.
   - Engaging question to trigger saves and comments.
   - High-traffic aesthetic & devotional hashtags.
   - Append Contact Signature at the end.

3. Facebook (Warm & Community-Driven):
   - Heartwarming, culturally rich storytelling.
   - Family, tradition, and blessing orientation.
   - Friendly sharing prompt.
   - Append Contact Signature at the end.

4. X / Twitter (Punchy & Viral):
   - Ultra-sharp, thought-provoking hook strictly UNDER 260 CHARACTERS.
   - Include 2-3 top trending hashtags.

5. Threads (Conversational & Authentic):
   - Casual, relatable, conversational insight.

6. Reddit (Authentic & Community Discussion):
   - Title: Engaging, non-promotional, curiosity-driven discussion title.
   - Body: Meaningful context, history/ritual significance, and an open question for community discussion.

7. Pinterest (SEO & Discovery):
   - Title: Search-optimized, catchy title (max 80 chars).
   - Description: Rich keywords, devotional/aesthetic inspiration, and search-friendly tags.

CONTACT SIGNATURE (Append ONLY to Instagram and Facebook captions):
🙏 Perform Hindu Rituals Online | Authentic | Live Participation 🙏
📞 NRIs  Call/WhatsApp: +91 8600671512
🌍 Alternative : +91 94222211645
📧 Email: vkvvpandit@gmail.com
▶️ YouTube: VKVV PANDIT
📸 Instagram: @vkvv_pandit19
📘 Facebook: vkvv-pandit

Return ONLY a valid raw JSON object (strictly no markdown ```json blocks):
{{
  "detected_topic": "Short summary of image subject",
  "linkedin_post": "...",
  "instagram_caption": "...",
  "facebook_caption": "...",
  "x_tweet": "...",
  "threads_post": "...",
  "reddit_post": {{
    "title": "...",
    "body": "..."
  }},
  "pinterest_pin": {{
    "title": "...",
    "description": "..."
  }}
}}
"""


def generate_platform_captions(image_paths: list[str] | str, extra_context: str = "") -> dict:
    """
    Generates platform-tailored copy using Gemini Multimodal AI.
    Accepts single image path or list of image paths.
    """
    if isinstance(image_paths, str):
        image_paths = [image_paths]

    client = get_gemini_client()

    # Open images with PIL
    pil_images = []
    for p in image_paths:
        path = Path(p).resolve()
        if not path.exists():
            raise FileNotFoundError(f"Image not found: {path}")
        pil_images.append(Image.open(path))

    prompt = PROMPT_TEMPLATE.format(extra_context=extra_context if extra_context else "Authentic spiritual / cultural devotional image")

    contents = pil_images + [prompt]

    models_to_try = [
        "gemini-3-flash-preview",
        "gemini-3.8-flash",
        "gemini-flash-latest",
        "gemini-flash-lite-latest"
    ]

    response = None
    last_err = None

    for mod in models_to_try:
        try:
            response = client.models.generate_content(
                model=mod,
                contents=contents
            )
            if response and response.text:
                break
        except Exception as e:
            last_err = e
            time.sleep(1)

    if not response or not response.text:
        raise RuntimeError(f"Gemini caption generation failed with all models: {last_err}")

    raw_text = response.text.strip()
    # Strip markdown wrappers if present
    if raw_text.startswith("```json"):
        raw_text = raw_text[7:]
    if raw_text.startswith("```"):
        raw_text = raw_text[3:]
    if raw_text.endswith("```"):
        raw_text = raw_text[:-3]
    raw_text = raw_text.strip()

    try:
        data = json.loads(raw_text)
        return data
    except Exception as e:
        raise ValueError(f"Failed to parse Gemini JSON response: {e}\nRaw output: {raw_text[:200]}")
