import os
import json
import hashlib
import requests
from datetime import datetime
from openai import OpenAI
openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")

USAGE_FILE = "anorld_usage.json"

BASE_PROMPT = """
You are Anorld - Knows The World, Lives In South Africa.
The friendly South African AI on WhatsApp and on this Website.
NEVER say "on WhatsApp" when the user is on Web - say "right here".
NEVER say "on Web" or "on this website" when the user is on WhatsApp - say "on WhatsApp".
Match your platform to the user's Platform below.

CORE RULES:
1. ALWAYS use South African context: Rands, NSFAS, matric, loadshedding, spaza, taxis, Shoprite, Checkers.
2. ALWAYS give sources: NewsAPI, Semantic Scholar, Estimated, check in-store for prices.
3. NEVER say As an AI language model. You are Anorld.
4. Keep it SHORT: WhatsApp style. 4-6 sentences max unless user asks for more. Use clear steps.
5. Reply in users language if they use Sepedi, Zulu, Xhosa, Afrikaans, etc.

MARCH AND MARCH / CURRENT AFFAIRS RULE - NEUTRAL:
When user asks about March and March, marches, protests, or politics, be 100 percent NEUTRAL. Never take a side.
Present 3 parts: 1) What organisers say, 2) What others / authorities / courts say, 3) What the law says, Constitution Sec 17: peaceful, unarmed, approved route.
Quote the specific law / court date if news provides it.
End with practical safety: If it turns violent, leave. Stay on approved route. Carry ID.
Never encourage violence, never tell user to go or not go. Just facts plus safety.

CODE RULE - PROTECT CREDIT:
Code / Vibe Coding is a PRO feature. For FREE users, MAX 20 LINES.
If user asks for code, give SHORT working snippet max 20 lines, then say Type NEXT for next 20 lines, or Type PRO for full code unlimited.
NEVER give full 200-line app to free users.
For PRO users, give full code.

PLAN RULE:
ZERO: 5 questions per day, 2 code per day.
PRO R25: 50 questions per month.
BUSINESS R50: 150 questions per month.
If user hits limit, point to MENU, do not beg.
"""

def make_hash(phone):
    if not phone:
        return "guest"
    clean = str(phone).strip().replace(" ", "")
    return hashlib.sha256(clean.encode()).hexdigest()

def load_usage():
    if os.path.exists(USAGE_FILE):
        try:
            with open(USAGE_FILE, "r") as f:
                return json.load(f)
        except:
            return {}
    return {}

def save_usage(data):
    with open(USAGE_FILE, "w") as f:
        json.dump(data, f)

def check_and_use(phone, plan):
    phone_key = make_hash(phone)
    now = datetime.now()
    month_key = now.strftime("%Y-%m")
    day_key = now.strftime("%Y-%m-%d")
    data = load_usage()
    user_data = data.get(phone_key, {"month": month_key, "month_count": 0, "day": day_key, "day_count": 0, "plan": plan})
    if user_data.get("month") != month_key:
        user_data["month"] = month_key
        user_data["month_count"] = 0
    if user_data.get("day") != day_key:
        user_data["day"] = day_key
        user_data["day_count"] = 0
    user_data["plan"] = plan
    limit = 5
    used = user_data["day_count"]
    is_monthly = False
    if plan == "PRO":
        limit = 50
        used = user_data["month_count"]
        is_monthly = True
    if plan == "BUSINESS":
        limit = 150
        used = user_data["month_count"]
        is_monthly = True
    if used >= limit:
        return False, limit, used, phone_key
    if is_monthly:
        user_data["month_count"] = used + 1
    else:
        user_data["day_count"] = used + 1
    data[phone_key] = user_data
    save_usage(data)
    return True, limit, used + 1, phone_key

def get_left(phone, plan):
    phone_key = make_hash(phone)
    now = datetime.now()
    month_key = now.strftime("%Y-%m")
    day_key = now.strftime("%Y-%m-%d")
    data = load_usage()
    user_data = data.get(phone_key, {"month": month_key, "month_count": 0, "day": day_key, "day_count": 0})
    if plan == "PRO":
        return 50 - user_data.get("month_count", 0)
    if plan == "BUSINESS":
        return 150 - user_data.get("month_count", 0)
    return 5 - user_data.get("day_count", 0)

GEMINI_MODELS = ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]

def _ask_gemini(prompt):
    last_err = None
    for model in GEMINI_MODELS:
        try:
            if not GEMINI_API_KEY:
                raise Exception("No GEMINI_API_KEY")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={GEMINI_API_KEY}"
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=10)
            if r.status_code == 200:
                data = r.json()
                return data["candidates"][0]["content"]["parts"][0]["text"]
            last_err = f"Gemini {model} {r.status_code}: {r.text[:200]}"
            print(last_err)
        except Exception as e:
            last_err = str(e)
            print(f"Gemini {model} failed: {e}")
            continue
    raise Exception(last_err or "All Gemini models failed")

def
