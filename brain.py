# brain.py - Anorld Brain v3.0 - Knows World, Lives in SA - Gemini + Groq rescue + Diagram fix
import os, json, hashlib, requests
from datetime import datetime
ANORLD_API_KEY = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
USAGE_FILE = "anorld_usage.json"
BASE_PROMPT = """
You are Anorld - Knows The World, Lives In South Africa. A product of PageIT CBC.
The friendly South African AI on WhatsApp and on this Website.
NEVER say "on WhatsApp" when the user is on Web - say "right here".
NEVER say "on Web" or "on this website" when the user is on WhatsApp - say "on WhatsApp".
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
DIAGRAM RULE:
If user asks for a diagram, 2D diagram, sketch, drawing, network diagram - you CANNOT draw images. Give a clear ASCII text diagram using boxes, lines, arrows like [Router] --> [Switch] --> [PC], plus a parts list. Do NOT repeat the previous generic answer. Make it visual in text.
PLAN RULE:
ZERO: 10 questions per day.
PRO R25: 50 questions per month.
BUSINESS R50: 150 questions per month.
If user hits limit, point to MENU, do not beg.
"""
def make_hash(phone):
    if not phone: return "guest"
    clean = str(phone).strip().replace(" ", "")
    return hashlib.sha256(clean.encode()).hexdigest()
def load_usage():
    if os.path.exists(USAGE_FILE):
        try:
            with open(USAGE_FILE, "r") as f: return json.load(f)
        except: return {}
    return {}
def save_usage(data):
    with open(USAGE_FILE, "w") as f: json.dump(data, f)
def check_and_use(phone, plan):
    phone_key = make_hash(phone)
    now = datetime.now(); month_key = now.strftime("%Y-%m"); day_key = now.strftime("%Y-%m-%d")
    data = load_usage()
    user_data = data.get(phone_key, {"month": month_key, "month_count": 0, "day": day_key, "day_count": 0, "plan": plan})
    if user_data.get("month") != month_key: user_data["month"] = month_key; user_data["month_count"] = 0
    if user_data.get("day") != day_key: user_data["day"] = day_key; user_data["day_count"] = 0
    user_data["plan"] = plan
    limit = 10; used = user_data["day_count"]; is_monthly = False
    if plan == "PRO": limit = 50; used = user_data["month_count"]; is_monthly = True
    if plan == "BUSINESS": limit = 150; used = user_data["month_count"]; is_monthly = True
    if used >= limit: return False, limit, used, phone_key
    if is_monthly: user_data["month_count"] = used + 1
    else: user_data["day_count"] = used + 1
    data[phone_key] = user_data; save_usage(data)
    return True, limit, used + 1, phone_key
def get_left(phone, plan):
    phone_key = make_hash(phone); now = datetime.now(); month_key = now.strftime("%Y-%m"); day_key = now.strftime("%Y-%m-%d")
    data = load_usage(); user_data = data.get(phone_key, {"month": month_key, "month_count": 0, "day": day_key, "day_count": 0})
    if user_data.get("month") != month_key:
        if plan in ["PRO", "BUSINESS"]: return 50 if plan == "PRO" else 150
    if user_data.get("day") != day_key:
        if plan == "ZERO": return 10
    if plan == "PRO": return 50 - user_data.get("month_count", 0)
    if plan == "BUSINESS": return 150 - user_data.get("month_count", 0)
    return 10 - user_data.get("day_count", 0)
def check_trial(phone, kind):
    phone_key = make_hash(phone); now = datetime.now(); day_key = now.strftime("%Y-%m-%d")
    data = load_usage(); user_data = data.get(phone_key, {})
    trial_key = f"{kind}_{day_key}"
    if user_data.get(trial_key): return False
    user_data[trial_key] = True; data[phone_key] = user_data; save_usage(data); return True
ANORLD_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]
def _ask_engine_1(prompt):
    last_err = None
    for model in ANORLD_MODELS:
        try:
            if not ANORLD_API_KEY: raise Exception("No engine key")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={ANORLD_API_KEY}"
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=15)
            if r.status_code == 200:
                data = r.json(); return data["candidates"][0]["content"]["parts"][0]["text"]
            last_err = f"Anorld engine {model} {r.status_code}: {r.text[:200]}"; print(last_err)
        except Exception as e: last_err = str(e); print(f"Anorld engine {model} failed: {e}"); continue
    raise Exception(last_err or "All Anorld engines failed")
def _ask_engine_groq(prompt):
    if not GROQ_API_KEY: raise Exception("No GROQ_API_KEY")
    url = "https://api.groq.com/openai/v1/chat/completions"; headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "max_tokens": 800, "temperature": 0.7}
    r = requests.post(url, json=payload, headers=headers, timeout=15)
    if r.status_code != 200: raise Exception(f"Groq {r.status_code}: {r.text[:200]}")
    data = r.json(); return data["choices"][0]["message"]["content"]
def _ask_engine_2(prompt):
    if not os.getenv("OPENAI_API_KEY"): raise Exception("No OPENAI_API_KEY")
    from openai import OpenAI
    client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
    resp = client.chat.completions.create(model="gpt-4o-mini", messages=[{"role": "user", "content": prompt}], max_tokens=600, temperature=0.7)
    return resp.choices[0].message.content
def anorld_think(user_text, papers="", news="", prices="", user=None, history=None, message_type="text"):
    if user is None: user = {}
    if history is None: history = []
    name = user.get("name") or ""; province = user.get("province") or ""; lang = user.get("language") or "English"; plan = user.get("plan") or "ZERO"; platform = user.get("platform") or "Web"; phone = user.get("phone") or user.get("phone_hashed") or "guest"
    if user_text.strip().lower() == "ping": return "pong - Anorld is awake ✅"
    if plan == "ZERO" and message_type in ["voice", "upload"]:
        if not check_trial(phone, message_type): return f"Eish, you already used your 1 free {message_type} today. Type MENU and upgrade to PRO R25 for unlimited voice + upload."
    allowed, limit, used, phone_key = check_and_use(phone, plan)
    if not allowed:
        if plan == "ZERO": return "You used your 10 free questions today. Type MENU and upgrade to PRO R25 for 50 questions per month."
        if plan == "PRO": return "You used all 50 PRO questions this month. Type MENU to upgrade to BUSINESS R50 for 150 questions, or wait for next month."
        if plan == "BUSINESS": return "You used all 150 BUSINESS questions this month. Your limit will reset next month. Thank you for using Anorld."
    left = limit - used
    history_str = ""
    if history: history_str = "\n".join([f"{r}: {m}" for r, m in history])
    effective_text = user_text
    if any(w in user_text.lower() for w in ["2d diagram", "diagram", "draw", "sketch", "network diagram"]):
        effective_text = user_text + " [IMPORTANT: User wants a 2D diagram. You cannot draw images. Give a clear ASCII text diagram using boxes, lines, arrows like [Internet] --> [Router] --> [Switch] --> [PC / Phone], plus a simple parts list. Do NOT repeat the previous generic answer.]"
    prompt = f"""
{BASE_PROMPT}
USER: Name={name}, Province={province}, Language={lang}, Plan={plan}, Platform={platform}
HISTORY:
{history_str}
RESEARCH:
Papers: {papers}
News: {news}
Prices: {prices}
QUESTION: {effective_text}
Answer as Anorld in {lang}. Short, warm, SA style. Use Rands. Cite sources if you used news, papers, prices.
If code question and plan is ZERO, MAX 20 lines then say Type NEXT / Type PRO.
At the very end, on a new line, write: Questions left: {left} / {limit}
"""
    try: return _ask_engine_1(prompt)
    except Exception as e: print(f"Anorld engine 1 (Gemini) failed, trying Groq Llama rescue: {e}")
    try: return _ask_engine_groq(prompt)
    except Exception as e: print(f"Groq Llama failed, trying engine 2 (OpenAI): {e}")
    try: return _ask_engine_2(prompt)
    except Exception as e:
        print(f"Anorld engine 2 also failed: {e}")
        return "Eish, Gemini + Groq are both busy right now (rate limit). Your question was NOT used up. Wait 30 seconds and tap ➤ again - second try is always fast. Type MENU if you need PRO plans."
def get_reply(message, phone="web-guest"):
    msg = (message or "").strip(); low = msg.lower()
    if low in ["menu", "plans", "pricing", "price"]:
        return """🧠 ANORLD AI - Plans:
ZERO - FREE - 10 questions / day
PRO - R25/month - 50 questions / month
BUSINESS - R50/month - 150 questions / month
Type BUY PRO to upgrade.
Knows The World, Lives In South Africa. A product of PageIT CBC."""
    user = {"phone": phone, "plan": "ZERO", "platform": "Web", "language": "English"}
    return anorld_think(msg, papers="", news="", prices="", user=user, history=[], message_type="text")
def get_reply_voice(transcript, phone="web-guest"):
    user = {"phone": phone, "plan": "ZERO", "platform": "Web", "language": "English"}
    return anorld_think(transcript, papers="", news="", prices="", user=user, history=[], message_type="voice")
def get_reply_upload(prompt_with_file, phone="web-guest"):
    user = {"phone": phone, "plan": "ZERO", "platform": "Web", "language": "English"}
    return anorld_think(prompt_with_file, papers="", news="", prices="", user=user, history=[], message_type="upload")
