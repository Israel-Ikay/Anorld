# app.py - Anorld v2.1.3 - WEB + WHATSAPP - SA Only + Signature + Rate Limit + Auto PayFast
import os, requests, time, hmac, hashlib, collections, uuid
from flask import Flask, request, jsonify, render_template_string, session
from memory import get_user, save_user, save_chat, get_history, forget_user, increment_questions
from agents import search_papers, search_sa_news, search_sa_prices, detect_language
from brain import anorld_think
from pricing import MENU_TEXT, check_can_ask, is_code_question, check_code_limit, get_usage_text
from auto_pay import get_payfast_link, verify_payfast, handle_payfast_payment

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "anorld-secret-123")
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
        return True
    signature = request.headers.get("X-Hub-Signature-256", "")
    if not signature.startswith("sha256="):
        return False
    expected = "sha256=" + hmac.new(WHATSAPP_APP_SECRET.encode(), request.get_data(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(expected, signature)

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

# --- SHARED BRAIN LOGIC FOR WEB + WHATSAPP ---
def process_message(phone, user_text):
    text_lower = user_text.lower().strip()

    if text_lower in ["forget me", "delete me", "forget", "delete my data"]:
        return forget_user(phone)

    user = get_user(phone)
    if not user:
        save_user(phone)
        save_chat(phone, "user", user_text)
        return (
            "Sawubona! Dumela! Thobela! Hallo! Avuxeni! 👋\n"
            "I'm Anorld 🤖 *Knows The World, Lives In South Africa.*\n\n"
            "You are on *ANORLD ZERO (Free)*\n"
            "✅ 10 questions per day\n✅ 2 code questions per day\n✅ All 11 languages\n✅ News + March and March + Current Affairs\n\n"
            "What's your name and province? (e.g. Thabo, Limpopo)\n"
            "Type *MENU* anytime to see PRO plans."
        )

    if "," in user_text and not user["name"]:
        parts = user_text.split(",")
        save_user(phone, name=parts[0].strip(), province=parts[1].strip())
        save_chat(phone, "user", user_text)
        return f"Sharp sharp {parts[0].strip()} from {parts[1].strip()}! 🔥 I remember you now. You are on *{user['plan']}*. Ask me anything. Type MENU for PRO."

    if text_lower == "menu":
        return MENU_TEXT
    if text_lower == "usage":
        return get_usage_text(user)
    if text_lower == "pro":
        link = get_payfast_link(phone, "PRO")
        return f"Sharp! *ANORLD PRO — R25/month* 🔥\n\nPay here:\n👉 {link}\n\nAfter you pay, I will unlock you AUTOMATICALLY in 10 seconds."
    if text_lower == "business":
        link = get_payfast_link(phone, "BUSINESS")
        return f"Sharp! *ANORLD BUSINESS — R50/month* 💼\n\nFor Spaza / Church / School / Clinic\n\nPay here:\n👉 {link}\n\nAfter you pay, I unlock you AUTOMATICALLY."
    if text_lower == "zero":
        return "You are on *ANORLD ZERO* — 10 free questions per day, 2 code per day. Type MENU to upgrade to PRO."

    if "news march" in text_lower or "march and march" in text_lower or text_lower == "explain march":
        news_march = search_sa_news("March and March South Africa")
        if news_march:
            return f"*LATEST - MARCH AND MARCH* 📰\n\n{news_march}\n\nSource: NewsAPI - Today\n\nWant me to explain what this means in your language?\nType: EXPLAIN MARCH in Sepedi / Zulu / Afrikaans\n\nRemember: Protesting is legal if peaceful + approved route (Constitution Sec 17). If it turns violent, leave."
        else:
            return "Eish, I couldn't fetch live news now.\n\nLast I have: Durban High Court 30 Oct 2026 allowed marches 9am-3pm, no weapons, no face coverings.\nSource: IOL."

    can_ask, limit_msg = check_can_ask(user)
    if not can_ask:
        return limit_msg
    if is_code_question(user_text):
        can_code, code_msg = check_code_limit(user)
        if not can_code:
            return code_msg

    lang = detect_language(user_text)
    if lang != "English":
        save_user(phone, language=lang)
    save_chat(phone, "user", user_text)
    history = get_history(phone, limit=5)
    papers = search_papers(user_text)
    news = search_sa_news(user_text)
    prices = search_sa_prices(user_text)
    reply = anorld_think(user_text, papers, news, prices, user, history)
    increment_questions(phone, is_code=is_code_question(user_text))
    save_chat(phone, "assistant", reply)
    return reply

# --- WEB CHAT PAGE ---
HTML = """
<!DOCTYPE html><html><head><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Anorld 🤖</title><style>
body{font-family:sans-serif;background:#111;color:white;margin:0;padding:12px}
#chat{height:75vh;overflow-y:auto;display:flex;flex-direction:column;gap:8px}
.msg{padding:10px 14px;border-radius:18px;max-width:85%;white-space:pre-wrap}
.me{background:#0084ff;align-self:flex-end}
.bot{background:#333;align-self:flex-start}
#box{display:flex;gap:8px;margin-top:10px}
input{flex:1;padding:12px;border-radius:20px;border:none;outline:none}
button{padding:12px 18px;border-radius:20px;border:none;background:#0084ff;color:white;font-weight:bold}
</style></head><body>
<h2>🤖 Anorld — Knows The World, Lives In South Africa</h2>
<p style="color:#aaa;font-size:13px">Type MENU for PRO plans • Type USAGE to check balance</p>
<div id="chat"><div class="msg bot">Sawubona! I'm Anorld 👋 What's your name and province? (e.g. Thabo, Limpopo)</div></div>
<div id="box"><input id="inp" placeholder="Type a message..."><button onclick="send()">Send</button></div>
<script>
async function send(){
 let inp=document.getElementById('inp'); let text=inp.value; if(!text) return;
 let chat=document.getElementById('chat');
 chat.innerHTML+='<div class="msg me">'+text+'</div>'; inp.value='';
 let r=await fetch('/chat',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({message:text})});
 let d=await r.json(); chat.innerHTML+='<div class="msg bot">'+d.reply+'</div>'; chat.scrollTop=chat.scrollHeight;
}
document.getElementById('inp').addEventListener('keydown',e=>{if(e.key==='Enter')send()});
</script></body></html>
"""

@app.route("/", methods=["GET"])
def home():
    return render_template_string(HTML)

@app.route("/chat", methods=["POST"])
def web_chat():
    data = request.get_json() or {}
    user_text = data.get("message","")
    if "web_id" not in session:
        session["web_id"] = "WEB-" + str(uuid.uuid4())[:8]
    phone = session["web_id"]
    if is_rate_limited(phone):
        return jsonify({"reply": "Eish, slow down 😅 You sent 10 messages in 1 minute. Wait 60 seconds."})
    try:
        reply = process_message(phone, user_text)
    except Exception as e:
        print("Web Error:", e)
        reply = "Eish, something went wrong. Try again."
    return jsonify({"reply": reply})

@app.route("/webhook", methods=["GET"])
def verify():
    if request.args.get("hub.verify_token") == VERIFY_TOKEN:
        return request.args.get("hub.challenge")
    return "Wrong token", 403

@app.route("/payfast-notify", methods=["POST"])
def payfast_notify():
    data = request.form.to_dict()
    if not verify_payfast(data):
        return "Invalid", 400
    success, plan, phone = handle_payfast_payment(data)
    if success:
        send_whatsapp(phone, f"✅ *PAYMENT RECEIVED!*\n\nYou are now *ANORLD {plan}* — Unlimited questions + Unlimited code!\nNo code needed. I unlocked you automatically.\n\nAsk me anything. From NSFAS to NASA. 🔥")
        return "OK", 200
    return "Failed", 400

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
        if not is_sa_number(phone):
            return jsonify({"status": "ok"})
        if is_rate_limited(phone):
            send_whatsapp(phone, "Eish, slow down bhuti/sisi 😅 You sent 10 messages in 1 minute. Wait 60 seconds.")
            return jsonify({"status": "ok"})
        reply = process_message(phone, user_text)
        send_whatsapp(phone, reply)
    except Exception as e:
        print("Error:", e)
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
