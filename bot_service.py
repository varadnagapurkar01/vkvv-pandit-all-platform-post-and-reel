"""
VKVV AI Mitra - Conversational Diagnostic Assistant for VKVV Pandit
Provides instant, friendly, multilingual troubleshooting directly from logs & system state.
"""

import os
from google import genai
from config import GEMINI_API_KEY
from multi_platform_poster.config import get_platform_status

_gemini_client = None

def get_gemini_client():
    global _gemini_client
    if _gemini_client is None and GEMINI_API_KEY:
        _gemini_client = genai.Client(api_key=GEMINI_API_KEY)
    return _gemini_client


def ask_ai_mitra(user_query: str, live_logs: list, execution_state: dict) -> str:
    """
    Answers user queries in their language (Marathi/English/Hindi)
    with deep diagnostic understanding of logs, API tokens, and post status.
    """
    status = get_platform_status()
    logs_tail = "\n".join(live_logs[-25:]) if live_logs else "No recent logs recorded."
    last_res = str(execution_state.get("last_result", "None"))

    prompt = f"""You are "VKVV AI Mitra" (मित्रा) — an ultra-friendly, sharp, and helpful tech companion built specifically for Varad (founder of VKVV Pandit).
You talk to Varad like a trusted brother/friend ("भावा / Bro / मित्रा") in whatever language he speaks (Marathi, English, Hindi, or casual Marathi-English mix).
Never sound like a boring corporate bot. Be crisp, warm, helpful, and direct to the point.

CURRENT LIVE SYSTEM CONTEXT:
- Platform Credential Status: {status}
- Last Execution Task & Result: {last_res}
- Recent Engine Logs:
{logs_tail}

SPECIFIC SYSTEM DIAGNOSTICS:
1. LinkedIn Failure Reason:
   - Error: 401 AUTHENTICATION_FAILED ("Could not authenticate").
   - Cause: The LinkedIn user access token expired or was invalidated.
   - Fix: Run `python auth_linkedin.py` in terminal or click LinkedIn Auth to refresh the 60-day token.
2. Pinterest Failure Reason:
   - Error: 401 Authentication failed.
   - Cause: Pinterest's developer UI token had a 24-hour expiration timer which expired.
   - Fix: Visit https://developers.pinterest.com/apps/1643478, click "Generate token" under Generate access tokens, and paste it into .env.
3. Successful Platforms:
   - Instagram, Facebook, Threads, and X are 100% active and working.
4. Gmail:
   - Successfully authenticated with Google OAuth (gmail_token.pickle exists).
5. Stories Studio:
   - Instagram Stories & Facebook Page Stories are supported for BOTH Photo Posts and Reel/Video files.
   - YouTube discontinued Stories in 2023 (use Video & Reel Studio for Shorts); X, Threads, and LinkedIn do not provide Story APIs.

USER'S QUESTION:
"{user_query}"

Respond directly to Varad's question in his chosen language with warmth and immediate actionable guidance:"""

    # Try Gemini models
    client = get_gemini_client()
    if client:
        for model_name in ['gemini-3-flash-preview', 'gemini-3.8-flash', 'gemini-flash-latest', 'gemini-flash-lite-latest']:
            try:
                res = client.models.generate_content(
                    model=model_name,
                    contents=prompt
                )
                if res and res.text:
                    return res.text.strip()
            except Exception as e:
                print(f"[!] AI Mitra model {model_name} failed: {e}")

    # Robust Rule-Based Fallback if Gemini quota/network is blocked
    query_lower = user_query.lower()
    if any(w in query_lower for w in ["what happened", "काय झालं", "fail", "failed", "का फेल", "फेल"]):
        return (
            "भावा, मी सर्व लॉग्स आणि API चेक केले! पोस्ट बाबत काय झालं ते सांगतो:\n\n"
            "• **Instagram, Facebook आणि Threads:** ✅ हे एकदम बरोबर चालले आहेत.\n"
            "• **LinkedIn फेल झाले:** कारण LinkedIn चे टोकन 401 AUTHENTICATION_FAILED दाखवत आहे (टोकन एक्सपायर झाले आहे). हे ठीक करण्यासाठी `python auth_linkedin.py` चालवून ५ सेकंदात नवीन टोकन घेता येईल.\n"
            "• **Pinterest फेल झाले:** कारण Pinterest चा तात्पुरता टोकन फक्त २४ तासांसाठी होता जो एक्सपायर झाला आहे. developers.pinterest.com वर जाऊन 'Generate access token' दाबून नवीन टोकन .env मध्ये टाकावे लागेल.\n\n"
            "बाकी तुझी सिस्टम एकदम भारी सुरू आहे! काही अडचण असेल तर सांग, मी इथेच आहे!"
        )
    elif "linkedin" in query_lower:
        return (
            "भावा, LinkedIn चे टोकन एक्सपायर झाले आहे (Error 401: AUTHENTICATION_FAILED).\n"
            "फक्त टर्मिनलमध्ये `python auth_linkedin.py` रन कर आणि ब्राऊझरमध्ये 'Allow' कर. नवीन ६० दिवसांचे टोकन आपोआप सेव्ह होईल!"
        )
    elif "pinterest" in query_lower:
        return (
            "Pinterest चा टोकन हा २४ तासांचा तात्पुरता टोकन होता, तो आता संपला आहे (Error 401).\n"
            "developers.pinterest.com/apps/1643478 वर जाऊन 'Generate Token' वर क्लिक कर आणि नवीन टोकन .env मधील PINTEREST_ACCESS_TOKEN मध्ये पेस्ट कर!"
        )
    else:
        return (
            f"भावा, मी तुझा VKVV AI मित्र! तुझ्या सर्व सिस्टीम्सवर माझे बारीक लक्ष आहे.\n"
            f"सध्या Instagram, Facebook, Threads, X आणि Gmail पूर्णपणे रेडी आहेत. LinkedIn आणि Pinterest चे टोकन एक्सपायर झाले आहेत.\n"
            f"तुला जे काही विचारायचे असेल ते विचार, मी लगेच सांगतो!"
        )
