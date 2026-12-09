# pricing.py - Anorld Pricing v2.4 - ZERO now 10/day for testing
import datetime
import os
import json
import hashlib
from brain import get_left, make_hash, load_usage

PLANS = {
    "ZERO": {"price": 0, "daily_limit": 10, "monthly_limit": 0, "code_limit": 2, "label": "ANORLD ZERO (Free)"},
    "PRO": {"price": 25, "daily_limit": 0, "monthly_limit": 50, "code_limit": 9999, "label": "ANORLD PRO (R25/month)"},
    "BUSINESS": {"price": 50, "daily_limit": 0, "monthly_limit": 150, "code_limit": 9999, "label": "ANORLD BUSINESS (R50/month)"},
}

MENU_TEXT = """ANORLD - Knows The World, Lives In South Africa.

CHOOSE YOUR ANORLD:

1. ANORLD ZERO - R0
10 TOTAL questions per day - Text + Voice + Upload share same 10
1 Voice Note trial per day 🎤
1 Upload trial per day 📎 - PDF / Photo
2 code questions per day
All 11 languages
News + March and March + Current Affairs
Real sources, Rands
No research links
Reply ZERO to stay free

2. ANORLD PRO - R25/month - Most Popular ⭐
50 TOTAL questions per month - Text + Voice + Upload share same 50
Voice Notes included 🎤 - no trial limit
Uploads included 📎 - PDF / Photo, no trial limit
Working research links - Semantic Scholar + OpenAlex + Crossref + PubMed
Full code, no 20 line limit
I remember everything
Priority - No waiting
Price + News alerts
Reply PRO to upgrade

3. ANORLD BUSINESS - R50/month
For Spaza / Church / School
150 TOTAL questions per month - Text + Voice + Upload share same 150
Voice + Upload included, no trial limit
Working research links
Posters + POPIA forms + Price checks
Reply BUSINESS to upgrade

TRY NOW:
Type NEWS MARCH AND MARCH for latest March news
Type NEWS for SA news today
Type USAGE to see how many you have left
Send a Voice Note or Upload a PDF / Photo - FREE users get 1 trial each per day

Which one do you want?"""

def generate_code(plan):
    import random, string
    prefix = "ANORLD-PRO" if plan == "PRO" else "ANORLD-BUS"
    num = ''.join(random.choices(string.digits, k=4))
    return f"{prefix}-{num}"

def get_plan_info(plan):
    return PLANS.get(plan, PLANS["ZERO"])

def is_code_question(text):
    t = text.lower()
    keywords = ["code", "python", "html", "website", "app", "vibe", "build me", "javascript", "css", "create app", "make me app", "fix my code", "error", "program"]
    return any(k in t for k in keywords)

def get_trial_left(phone):
    # Fixed: brain.py v2.3 has check_trial() but no get_trial_left()
    # So we read usage file here - same source, no crash
    try:
        phone_key = make_hash(phone)
        day_key = datetime.datetime.now().strftime("%Y-%m-%d")
        data = load_usage()
        user_data = data.get(phone_key, {})
        voice_left = 0 if user_data.get(f"voice_{day_key}") else 1
        upload_left = 0 if user_data.get(f"upload_{day_key}") else 1
        return {"voice": voice_left, "upload": upload_left}
    except:
        return {"voice": 1, "upload": 1}

def check_code_limit(user):
    if user.get("plan") in ["PRO", "BUSINESS"]:
        return True, ""
    today = datetime.datetime.now().strftime("%Y-%m-%d")
    if user.get("last_reset") != today:
        return True, ""
    if (user.get("code_today") or 0) >= 2:
        return False, (
            "Eish, you have used your 2 free code help for today.\n\n"
            "Code / Vibe Coding uses a LOT of my Anorld engine credit, so I have to protect it.\n\n"
            "Code is a PRO feature.\n"
            "Upgrade to PRO R25/month for 50 questions TOTAL per month - Text + Voice + Upload.\n\n"
            "Type PRO to upgrade, or ask me a non-code question (NSFAS, homework, prices, news, March and March)."
        )
    return True, ""

def get_usage_text(user):
    plan = user.get("plan", "ZERO")
    phone = user.get("phone") or user.get("phone_hashed") or "guest"
    # Use brain.py as single source of truth - so Web + WhatsApp + Voice + Upload all count together
    left = get_left(phone, plan)
    trial = get_trial_left(phone)
    if plan == "ZERO":
        code_left = 2 - (user.get("code_today") or 0)
        return (
            f"You're on ZERO | Questions left today: {max(0, left)}/10 TOTAL (Text + Voice + Upload)\n"
            f"Voice trial left today: {trial.get('voice', 0)}/1 🎤 | Upload trial left today: {trial.get('upload', 0)}/1 📎\n"
            f"Free code left: {max(0, code_left)}/2\n"
            f"Type MENU to upgrade to PRO R25 for 50 TOTAL per month."
        )
    if plan == "PRO":
        return f"You're on PRO | Questions left this month: {max(0, left)}/50 TOTAL (Text + Voice + Upload) | Voice + Upload included, no trial limit | Code: Full code, no limit\nType MENU to upgrade to BUSINESS R50 for 150 TOTAL."
    if plan == "BUSINESS":
        return f"You're on BUSINESS | Questions left this month: {max(0, left)}/150 TOTAL (Text + Voice + Upload) | Voice + Upload included, no trial limit | Code: Full code, no limit\nThank you for using Anorld Business."
    return f"You're on {plan}"

def check_can_ask(user):
    # Expiry check only - counting is done in brain.py check_and_use()
    # This stops double-counting (old bug: pricing + brain both counted = 1 question used 2)
    plan = user.get("plan", "ZERO")
    expires = user.get("plan_expires")
    if plan in ["PRO", "BUSINESS"] and expires:
        try:
            exp = datetime.datetime.fromisoformat(expires)
            if datetime.datetime.now() > exp:
                return False, f"Your {plan} expired on {exp.strftime('%d %b %Y')}.\n\nBack to ANORLD ZERO - 10 TOTAL free questions per day (Text + 1 Voice trial + 1 Upload trial).\nType MENU to renew."
        except:
            pass
    return True, ""
