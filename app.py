import os, requests, time, hmac, hashlib, collections
from flask import Flask, request, jsonify
from memory import get_user, save_user, save_chat, get_history, forget_user, increment_questions
from agents import search_papers, search_sa_news, search_sa_prices, detect_language
from brain import anorld_think, get_left
from pricing import MENU_TEXT, check_can_ask, is_code_question, check_code_limit
from auto_pay import get_payfast_link, verify_payfast, handle_payfast_payment

app = Flask(__name__)
WHATSAPP_TOKEN = os.getenv("WHATSAPP_TOKEN")
PHONE_NUMBER_ID = os.getenv("PHONE_NUMBER_ID")
VERIFY_TOKEN = os.getenv("VERIFY_TOKEN", "anorld123")
WHATSAPP_APP_SECRET = os.getenv("WHATSAPP_APP_SECRET", "")

RATE_LIMIT = {}
RATE_MAX = 10
RATE_WINDOW = 60

def is_rate_limited(phone):
    now = time.time()
    q = RATE_LIMIT.get(phone, collections.deque())
    while q and now - q[0] > RATE_WINDOW:
        q.popleft()
    if len(q) >= RATE_MAX:
        return True
    q.append(now)
    RATE_LIMIT[phone] = q
    return False

def verify_whatsapp_signature():
    if not WHATSAPP_APP_SECRET:
        print("WARNING: WHATSAPP_APP_SECRET not set - signature check skipped")
        return True
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not signature.startswith("sha256="):
        print("SECURITY: Blocked webhook - no signature")
        return False
    expected = "sha256=" + hmac.new(WHATSAPP_APP_SECRET.encode(), request.get_data(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(expected, signature):
        print("SECURITY: Blocked webhook - bad signature")
        return False
    return True

def is_sa_number(phone):
    if phone.startswith("27") and len(phone) == 11:
        return True
    if phone.startswith("0") and len(phone) == 10:
        return True
    return False

def send_whatsapp(to, text):
    url = f"https://graph.facebook.com/v18.0/{PHONE_NUMBER_ID}/messages"
    headers = {"Authorization": f"Bearer {WHATSAPP_TOKEN}", "Content-Type": "application/json"}
    chunks = [text[i:i+3500] for i in range(0, len(text), 3500)]
    for chunk in chunks:
        data = {"messaging_product": "whatsapp", "to": to, "type": "text", "text": {"body": chunk}}
        requests.post(url, headers=headers, json=data)

# --- FIXED: Show chat.html website ---
@app.route("/", methods=["GET"])
def home():
    try:
        with open("chat.html", "r", encoding="utf-8") as f:
            html = f.read()
        html = html.replace("__FIREBASE_API_KEY__", os.getenv("FIREBASE_API_KEY", ""))
        html = html.replace("__FIREBASE_AUTH_DOMAIN__", os.getenv("FIREBASE_AUTH_DOMAIN", ""))
        html = html.replace("__FIREBASE_PROJECT_ID__", os.getenv("FIREBASE_PROJECT_ID", ""))
        html = html.replace("__FIREBASE_STORAGE_BUCKET__", os.getenv("FIREBASE_STORAGE_BUCKET", ""))
        html = html.replace("__FIREBASE_MESSAGING_SENDER_ID__", os.getenv("FIREBASE_MESSAGING_SENDER_ID", ""))
        html = html.replace("__FIREBASE_APP_ID__", os.getenv("FIREBASE_APP_ID", ""))
        html = html.replace("__FIREBASE_MEASUREMENT_ID__", os.getenv("FIREBASE_MEASUREMENT_ID", ""))
        return html
    except FileNotFoundError:
        return "Anorld AI v2.1.2 is LIVE on WhatsApp. Knows The World, Lives In South Africa."

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Wrong token", 403

@app.route("/payfast-notify", methods=["POST"])
def payfast_notify():
    data = request.form.to_dict()
    print("PayFast Notify:", data)
    if not verify_payfast(data):
        print("PayFast signature FAILED")
        return "Invalid", 400
    success, plan, phone = handle_payfast_payment(data)
    if success:
        if plan == "PRO":
            limit_text = "50 questions per month"
        elif plan == "BUSINESS":
            limit_text = "150 questions per month"
        else:
            limit_text = "5 questions per day"
        send_whatsapp(phone,
            f"PAYMENT RECEIVED!\n\n"
            f"You are now ANORLD {plan} - {limit_text} + Full code!\n"
            f"No code needed. I unlocked you automatically.\n\n"
            f"Ask me anything. From NSFAS to NASA."
        )
        return "OK", 200
    return "Failed", 400

# --- FIXED: Website Guest = Same limits + PRO as WhatsApp ---
@app.route("/api/chat", methods=["POST"])
def api_chat():
    data = request.json or {}
    text = data.get("message") or data.get("text") or ""
    phone = data.get("phone") or "web-guest"
    if not text:
        return jsonify({"reply": "Type something first."})
    text_lower = text.lower().strip()

    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    plan = user.get("plan") or "ZERO"

    if text_lower == "menu":
        return jsonify({"reply": MENU_TEXT, "left": get_left(phone, plan), "plan": plan})
    if text_lower == "usage":
        from pricing import get_usage_text
        return jsonify({"reply": get_usage_text(user), "left": get_left(phone, plan), "plan": plan})
    if text_lower == "pro":
        link = get_payfast_link(phone, "PRO")
        return jsonify({"reply": f"Sharp! ANORLD PRO - R25/month\n\n50 questions per month + Full code, no 20 line limit\n\nPay here:\n{link}\n\nAfter you pay, I will unlock you AUTOMATICALLY in 10 seconds.\n\nNo sign-in. No password. Your number is your account.", "left": get_left(phone, plan), "plan": plan})
    if text_lower == "business":
        link = get_payfast_link(phone, "BUSINESS")
        return jsonify({"reply": f"Sharp! ANORLD BUSINESS - R50/month\n\nFor Spaza / Church / School / Clinic\n150 questions per month + Posters + POPIA forms\n\nPay here:\n{link}\n\nAfter you pay, I unlock you AUTOMATICALLY.", "left": get_left(phone, plan), "plan": plan})
    if text_lower == "zero":
        return jsonify({"reply": "You are on ANORLD ZERO - 5 free questions per day, 2 code per day. Type MENU to upgrade to PRO.", "left": get_left(phone, plan), "plan": plan})
    if text_lower in ["forget me", "delete me", "forget", "delete my data"]:
        return jsonify({"reply": forget_user(phone), "left": 0, "plan": plan})

    can_ask, limit_msg = check_can_ask(user)
    if not can_ask:
        return jsonify({"reply": limit_msg, "left": 0, "plan": plan})

    if is_code_question(text):
        can_code, code_msg = check_code_limit(user)
        if not can_code:
            return jsonify({"reply": code_msg, "left": get_left(phone, plan), "plan": plan})

    lang = detect_language(text)
    if lang != "English":
        save_user(phone, language=lang)

    history = get_history(phone, limit=5)
    papers = search_papers(text)
    news = search_sa_news(text)
    prices = search_sa_prices(text)
    reply = anorld_think(text, papers, news, prices, user, history)

    save_chat(phone, "user", text)
    increment_questions(phone, is_code=is_code_question(text))
    save_chat(phone, "assistant", reply)
    left = get_left(phone, plan)
    return jsonify({"reply": reply, "left": left, "plan": plan})

@app.route("/chat", methods=["POST"])
def web_chat():
    data = request.json or {}
    phone = data.get("phone") or "guest"
    text = data.get("text") or ""
    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    plan = user.get("plan") or "ZERO"
    history = get_history(phone, limit=5)
    papers = search_papers(text)
    news = search_sa_news(text)
    prices = search_sa_prices(text)
    reply = anorld_think(text, papers, news, prices, user, history)
    save_chat(phone, "user", text)
    save_chat(phone, "assistant", reply)
    left = get_left(phone, plan)
    return jsonify({"reply": reply, "left": left, "plan": plan})

@app.route("/webhook", methods=["POST"])
def webhook():
    if not verify_whatsapp_signature():
        return jsonify({"status": "forbidden"}), 403
    data = request.json
    try:
        entry = data["entry"][0]["changes"][0]["value"]
        if "messages" not in entry:
            return jsonify({"status": "ok"})
        msg = entry["messages"][0]
        user_text = msg["text"]["body"]
        phone = msg["from"]
        text_lower = user_text.lower().strip()

        if not is_sa_number(phone):
            print(f"SECURITY: Blocked non-SA number {phone}")
            return jsonify({"status": "ok"})

        if is_rate_limited(phone):
            print(f"SECURITY: Rate limited {phone}")
            send_whatsapp(phone, "Eish, slow down bhuti/sisi. You sent 10 messages in 1 minute. Wait 60 seconds, then try again. I need to breathe too.")
            return jsonify({"status": "ok"})

        if text_lower in ["forget me", "delete me", "forget", "delete my data"]:
            send_whatsapp(phone, forget_user(phone))
            return jsonify({"status": "ok"})

        user = get_user(phone)

        if not user:
            save_user(phone)
            save_chat(phone, "user", user_text)
            welcome = (
                "Sawubona! Dumela! Thobela! Hallo! Avuxeni!\n"
                "I am Anorld - Knows The World, Lives In South Africa.\n\n"
                "You are on ANORLD ZERO (Free)\n"
                "5 questions per day\n"
                "2 code questions per day\n"
                "All 11 languages\n"
                "News + March and March + Current Affairs\n\n"
                "What is your name and province? (e.g. Thabo, Limpopo)\n"
                "Type MENU anytime to see PRO plans.\n"
                "Type Forget me anytime to delete everything.\n"
                "I store your name, province and last 20 chats to remember you. I never sell your data. - POPIA Compliant"
            )
            send_whatsapp(phone, welcome)
            return jsonify({"status": "ok"})

        if "," in user_text and not user["name"]:
            parts = user_text.split(",")
            save_user(phone, name=parts[0].strip(), province=parts[1].strip())
            save_chat(phone, "user", user_text)
            send_whatsapp(phone, f"Sharp sharp {parts[0].strip()} from {parts[1].strip()}! I remember you now. You are on {user['plan']}. Ask me anything. Type MENU for PRO.")
            return jsonify({"status": "ok"})

        if text_lower == "menu":
            send_whatsapp(phone, MENU_TEXT)
            return jsonify({"status": "ok"})
        if text_lower == "usage":
            from pricing import get_usage_text
            send_whatsapp(phone, get_usage_text(user))
            return jsonify({"status": "ok"})
        if text_lower == "pro":
            link = get_payfast_link(phone, "PRO")
            send_whatsapp(phone,
                f"Sharp! ANORLD PRO - R25/month\n\n"
                f"50 questions per month + Full code, no 20 line limit\n\n"
                f"Pay here:\n{link}\n\n"
                f"After you pay, I will unlock you AUTOMATICALLY in 10 seconds.\n"
                f"No code. No waiting for me.\n\n"
                f"No sign-in. No password. Your number is your account."
            )
            return jsonify({"status": "ok"})
        if text_lower == "business":
            link = get_payfast_link(phone, "BUSINESS")
            send_whatsapp(phone,
                f"Sharp! ANORLD BUSINESS - R50/month\n\n"
                f"For Spaza / Church / School / Clinic\n"
                f"150 questions per month + Posters + POPIA forms\n\n"
                f"Pay here:\n{link}\n\n"
                f"After you pay, I unlock you AUTOMATICALLY."
            )
            return jsonify({"status": "ok"})
        if text_lower == "zero":
            send_whatsapp(phone, "You are on ANORLD ZERO - 5 free questions per day, 2 code per day. Type MENU to upgrade to PRO.")
            return jsonify({"status": "ok"})

        if "news march" in text_lower or "march and march" in text_lower or text_lower == "explain march":
            send_whatsapp(phone, "Searching latest March and March news... I will be back in 10 seconds")
            news_march = search_sa_news("March and March South Africa")
            if news_march:
                send_whatsapp(phone,
                    f"LATEST - MARCH AND MARCH\n\n"
                    f"{news_march}\n\n"
                    f"Source: NewsAPI - Today\n\n"
                    f"Want me to explain what this means in your language?\n"
                    f"Type: EXPLAIN MARCH in Sepedi / Zulu / Afrikaans\n\n"
                    f"Remember: Protesting is legal if peaceful + approved route (Constitution Sec 17). If it turns violent, leave."
                )
            else:
                send_whatsapp(phone,
                    "Eish, I could not fetch live news now.\n\n"
                    "Last I have: Durban High Court 30 Oct 2026 allowed marches 9am-3pm, no weapons, no face coverings.\n"
                    "Source: IOL.\n\n"
                    "Try again in 10 mins, or type MENU."
                )
            return jsonify({"status": "ok"})

        can_ask, limit_msg = check_can_ask(user)
        if not can_ask:
            send_whatsapp(phone, limit_msg)
            return jsonify({"status": "ok"})

        if is_code_question(user_text):
            can_code, code_msg = check_code_limit(user)
            if not can_code:
                send_whatsapp(phone, code_msg)
                return jsonify({"status": "ok"})

        lang = detect_language(user_text)
        if lang != "English":
            save_user(phone, language=lang)

        save_chat(phone, "user", user_text)
        history = get_history(phone, limit=5)

        if any(w in text_lower for w in ["news", "latest", "today", "price", "how much", "cost", "happened"]):
            send_whatsapp(phone, "Searching SA live... I will be back in 10 seconds")

        papers = search_papers(user_text)
        news = search_sa_news(user_text)
        prices = search_sa_prices(user_text)
        reply = anorld_think(user_text, papers, news, prices, user, history)

        increment_questions(phone, is_code=is_code_question(user_text))
        save_chat(phone, "assistant", reply)
        send_whatsapp(phone, reply)

    except Exception as e:
        print("Error:", e)
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(port=5000)
