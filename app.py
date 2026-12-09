import os, requests, time, hmac, hashlib, collections, base64
from flask import Flask, request, jsonify
from memory import get_user, save_user, save_chat, get_history, forget_user, increment_questions
from agents import search_papers, search_sa_news, search_sa_prices, detect_language
from brain import anorld_think, get_left, get_trial_left, check_and_use
from pricing import MENU_TEXT, check_can_ask, is_code_question, check_code_limit
from auto_pay import get_payfast_link, verify_payfast, handle_payfast_payment
from research import search_research
from openai import OpenAI

openai_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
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

# ---------- WHATSAPP MEDIA DOWNLOAD ----------
def download_whatsapp_media(media_id):
    try:
        # 1. Get media URL
        r = requests.get(f"https://graph.facebook.com/v18.0/{media_id}", headers={"Authorization": f"Bearer {WHATSAPP_TOKEN}"}, timeout=15)
        url = r.json().get("url")
        if not url:
            print(f"Media URL failed: {r.text}")
            return None, None
        # 2. Download bytes
        r2 = requests.get(url, headers={"Authorization": f"Bearer {WHATSAPP_TOKEN}"}, timeout=30)
        mime = r2.headers.get("Content-Type", "")
        return r2.content, mime
    except Exception as e:
        print(f"Download media failed: {e}")
        return None, None

def transcribe_bytes(audio_bytes, filename="voice.ogg"):
    tmp = f"/tmp/voice_{hashlib.sha256(filename.encode()).hexdigest()[:10]}.ogg"
    try:
        with open(tmp, "wb") as f: f.write(audio_bytes)
        with open(tmp, "rb") as f:
            t = openai_client.audio.transcriptions.create(model="whisper-1", file=f)
        return t.text
    except Exception as e:
        print(f"Whisper failed: {e}")
        return ""
    finally:
        try: os.remove(tmp)
        except: pass

def extract_pdf_bytes(pdf_bytes):
    try:
        import fitz
        tmp = "/tmp/upload.pdf"
        with open(tmp, "wb") as f: f.write(pdf_bytes)
        doc = fitz.open(tmp)
        text = ""
        for page in doc:
            text += page.get_text() + "\n"
        doc.close()
        try: os.remove(tmp)
        except: pass
        return text[:8000]
    except Exception as e:
        print(f"PDF extract failed: {e}")
        return ""

def extract_image_bytes(img_bytes, mime="image/jpeg"):
    try:
        b64 = base64.b64encode(img_bytes).decode()
        resp = openai_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": [
                {"type": "text", "text": "Read this image fully. Transcribe all text, describe tables, handwriting, questions, diagrams. Be exact. If homework, copy question word for word."},
                {"type": "image_url", "image_url": {"url": f"data:{mime};base64,{b64}"}}
            ]}],
            max_tokens=1000
        )
        return resp.choices[0].message.content
    except Exception as e:
        print(f"Image read failed: {e}")
        return ""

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
        limit_text = "50 questions per month" if plan == "PRO" else "150 questions per month" if plan == "BUSINESS" else "5 questions per day"
        send_whatsapp(phone, f"PAYMENT RECEIVED!\n\nYou are now ANORLD {plan} - {limit_text} + Full code!\nNo code needed. I unlocked you automatically.\n\nAsk me anything. From NSFAS to NASA.")
        return "OK", 200
    return "Failed", 400

# ---------- WEB: CHAT ----------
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
    user["platform"] = "Web"
    plan = user.get("plan") or "ZERO"
    if text_lower == "menu":
        return jsonify({"reply": MENU_TEXT, "left": get_left(phone, plan), "plan": plan})
    if text_lower == "usage":
        from pricing import get_usage_text
        return jsonify({"reply": get_usage_text(user), "left": get_left(phone, plan), "plan": plan})
    if text_lower == "pro":
        link = get_payfast_link(phone, "PRO")
        return jsonify({"reply": f"Sharp! ANORLD PRO - R25/month\n\n50 questions TOTAL per month - Text + Voice + Upload share same 50\nFull code, no 20 line limit + Working research links\n\nPay here:\n{link}\n\nAfter you pay, I will unlock you AUTOMATICALLY in 10 seconds.\n\nNo sign-in. No password. Your number is your account.", "left": get_left(phone, plan), "plan": plan})
    if text_lower == "business":
        link = get_payfast_link(phone, "BUSINESS")
        return jsonify({"reply": f"Sharp! ANORLD BUSINESS - R50/month\n\nFor Spaza / Church / School / Clinic\n150 questions TOTAL per month - Text + Voice + Upload share same 150 + Posters + POPIA forms\n\nPay here:\n{link}\n\nAfter you pay, I unlock you AUTOMATICALLY.", "left": get_left(phone, plan), "plan": plan})
    if text_lower == "zero":
        return jsonify({"reply": "You are on ANORLD ZERO - 5 TOTAL per day (Text + 1 Voice trial + 1 Upload trial). Type MENU to upgrade to PRO.", "left": get_left(phone, plan), "plan": plan})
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
    papers = search_research(text) if len(text) > 5 else search_papers(text)
    news = search_sa_news(text)
    prices = search_sa_prices(text)
    reply = anorld_think(text, papers, news, prices, user, history, kind="text")
    save_chat(phone, "user", text)
    increment_questions(phone, is_code=is_code_question(text))
    save_chat(phone, "assistant", reply)
    left = get_left(phone, plan)
    return jsonify({"reply": reply, "left": left, "plan": plan, "trial": get_trial_left(phone)})

# ---------- WEB: UPLOAD (PDF / IMAGE / TXT) ----------
@app.route("/api/upload", methods=["POST"])
def api_upload():
    phone = request.form.get("phone") or "web-guest"
    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    user["platform"] = "Web"
    plan = user.get("plan") or "ZERO"
    allowed, limit, used, _, reason = check_and_use(phone, plan, kind="upload")
    if not allowed:
        if reason == "upload_trial_used":
            return jsonify({"error": "🔒 You used your 1 free Upload trial today. Upgrade to PRO R25 for 50 Upload + Text + Voice per month. Type PRO."}), 403
        return jsonify({"error": f"You used all {limit} questions. Type MENU to upgrade."}), 403
    file = request.files.get("file")
    if not file:
        return jsonify({"error": "No file uploaded."}), 400
    filename = file.filename or "upload"
    user_prompt = request.form.get("prompt") or "Summarize this file for me, explain in simple SA English, and answer any questions in it."
    fname = filename.lower()
    extracted = ""
    raw = file.read()
    if fname.endswith(".pdf"):
        extracted = extract_pdf_bytes(raw)
        if not extracted:
            return jsonify({"error": "I couldn't read that PDF - it might be scanned images. Try a clearer PDF or take a photo of the page."}), 400
    elif fname.endswith((".jpg", ".jpeg", ".png", ".webp")):
        mime = "image/png" if fname.endswith(".png") else "image/jpeg"
        extracted = extract_image_bytes(raw, mime)
    elif fname.endswith((".txt", ".csv", ".md")):
        extracted = raw.decode(errors="ignore")[:8000]
    else:
        return jsonify({"error": "Use PDF, JPG, PNG, or TXT."}), 400
    full_q = f"User uploaded file: {filename}\n\nFILE CONTENT:\n{extracted}\n\nUSER QUESTION: {user_prompt}\n\nAnswer based on file content. If homework, explain step by step."
    papers = search_research(user_prompt)
    history = get_history(phone, limit=5)
    reply = anorld_think(full_q, papers, "", "", user, history, kind="upload", already_counted=True)
    save_chat(phone, "user", f"[Uploaded {filename}] {user_prompt}")
    save_chat(phone, "assistant", reply)
    return jsonify({"reply": reply, "plan": plan, "left": get_left(phone, plan)})

# ---------- WEB: VOICE ----------
@app.route("/api/voice", methods=["POST"])
def api_voice():
    phone = request.form.get("phone") or "web-guest"
    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    user["platform"] = "Web"
    plan = user.get("plan") or "ZERO"
    allowed, limit, used, _, reason = check_and_use(phone, plan, kind="voice")
    if not allowed:
        if reason == "voice_trial_used":
            return jsonify({"error": "🔒 You used your 1 free Voice trial today. Upgrade to PRO R25 for 50 Voice + Text + Upload per month. Type PRO."}), 403
        return jsonify({"error": f"You used all {limit} questions. Type MENU to upgrade."}), 403
    audio = request.files.get("audio")
    transcript = request.form.get("transcript") or ""
    if audio and not transcript:
        raw = audio.read()
        transcript = transcribe_bytes(raw, audio.filename or "voice.ogg")
    if not transcript or len(transcript.strip()) < 2:
        return jsonify({"error": "I couldn't hear that clearly - try again, speak closer to mic."}), 400
    papers = search_research(transcript)
    reply = anorld_think(transcript, papers, "", "", user, get_history(phone, limit=5), kind="voice", already_counted=True)
    save_chat(phone, "user", f"[Voice] {transcript}")
    save_chat(phone, "assistant", reply)
    return jsonify({"reply": reply, "plan": plan, "left": get_left(phone, plan), "transcript": transcript})

@app.route("/api/usage", methods=["GET"])
def api_usage():
    phone = request.args.get("phone") or "web-guest"
    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    plan = user.get("plan") or "ZERO"
    return jsonify({"plan": plan, "left": get_left(phone, plan), "trial": get_trial_left(phone)})

@app.route("/chat", methods=["POST"])
def web_chat():
    data = request.json or {}
    phone = data.get("phone") or "guest"
    text = data.get("text") or ""
    user = get_user(phone)
    if not user:
        save_user(phone)
        user = get_user(phone)
    user["platform"] = "Web"
    plan = user.get("plan") or "ZERO"
    history = get_history(phone, limit=5)
    papers = search_research(text)
    news = search_sa_news(text)
    prices = search_sa_prices(text)
    reply = anorld_think(text, papers, news, prices, user, history, kind="text")
    save_chat(phone, "user", text)
    save_chat(phone, "assistant", reply)
    left = get_left(phone, plan)
    return jsonify({"reply": reply, "left": left, "plan": plan})

# ---------- WHATSAPP ----------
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
        phone = msg["from"]
        msg_type = msg.get("type", "text")

        if not is_sa_number(phone):
            print(f"SECURITY: Blocked non-SA number {phone}")
            return jsonify({"status": "ok"})
        if is_rate_limited(phone):
            send_whatsapp(phone, "Eish, slow down bhuti/sisi. You sent 10 messages in 1 minute. Wait 60 seconds, then try again. I need to breathe too.")
            return jsonify({"status": "ok"})

        user = get_user(phone)
        if not user:
            save_user(phone)
            user = get_user(phone)
            welcome = (
                "Sawubona! Dumela! Thobela! Hallo! Avuxeni!\n"
                "I am Anorld - Knows The World, Lives In South Africa.\n\n"
                "You are on ANORLD ZERO (Free)\n"
                "5 TOTAL questions per day - Text + 1 Voice trial + 1 Upload trial\n"
                "All 11 languages\n"
                "News + March and March + Current Affairs\n\n"
                "What is your name and province? (e.g. Thabo, Limpopo)\n"
                "Type MENU anytime to see PRO plans.\n"
                "Type Forget me anytime to delete everything.\n"
                "I store your name, province and last 20 chats to remember you. I never sell your data. - POPIA Compliant"
            )
            send_whatsapp(phone, welcome)
            return jsonify({"status": "ok"})

        user["platform"] = "WhatsApp"

        # ===== VOICE NOTE =====
        if msg_type == "audio":
            media_id = msg["audio"]["id"]
            send_whatsapp(phone, "🎤 Got your voice note... listening now, 10 seconds...")
            audio_bytes, mime = download_whatsapp_media(media_id)
            if not audio_bytes:
                send_whatsapp(phone, "Eish, I couldn't download your voice note. Try sending it again.")
                return jsonify({"status": "ok"})
            transcript = transcribe_bytes(audio_bytes, "voice.ogg")
            if not transcript:
                send_whatsapp(phone, "I couldn't hear that clearly - speak closer to mic and try again.")
                return jsonify({"status": "ok"})
            allowed, limit, used, _, reason = check_and_use(phone, user.get("plan") or "ZERO", kind="voice")
            if not allowed:
                if reason == "voice_trial_used":
                    send_whatsapp(phone, "🔒 You used your 1 free Voice trial today. Upgrade to PRO R25 for 50 Voice + Text + Upload per month. Type PRO.")
                else:
                    send_whatsapp(phone, f"You used all {limit} questions. Type MENU to upgrade.")
                return jsonify({"status": "ok"})
            save_chat(phone, "user", f"[Voice] {transcript}")
            history = get_history(phone, limit=5)
            papers = search_research(transcript)
            reply = anorld_think(transcript, papers, "", "", user, history, kind="voice", already_counted=True)
            save_chat(phone, "assistant", reply)
            send_whatsapp(phone, f"🎤 You said: \"{transcript}\"\n\n{reply}")
            return jsonify({"status": "ok"})

        # ===== IMAGE / DOCUMENT UPLOAD =====
        if msg_type in ["image", "document"]:
            media_id = msg[msg_type]["id"]
            filename = msg[msg_type].get("filename", "upload.jpg") if msg_type == "document" else "photo.jpg"
            mime_in = msg[msg_type].get("mime_type", "")
            send_whatsapp(phone, "📎 Got your file... reading it now, 10 seconds...")
            file_bytes, mime = download_whatsapp_media(media_id)
            if not file_bytes:
                send_whatsapp(phone, "Eish, I couldn't download your file. Try sending it again.")
                return jsonify({"status": "ok"})
            allowed, limit, used, _, reason = check_and_use(phone, user.get("plan") or "ZERO", kind="upload")
            if not allowed:
                if reason == "upload_trial_used":
                    send_whatsapp(phone, "🔒 You used your 1 free Upload trial today. Upgrade to PRO R25 for 50 Upload + Text + Voice per month. Type PRO.")
                else:
                    send_whatsapp(phone, f"You used all {limit} questions. Type MENU to upgrade.")
                return jsonify({"status": "ok"})
            extracted = ""
            if "pdf" in mime_in or filename.lower().endswith(".pdf"):
                extracted = extract_pdf_bytes(file_bytes)
            elif "image" in mime_in or filename.lower().endswith((".jpg", ".jpeg", ".png", ".webp")):
                extracted = extract_image_bytes(file_bytes, mime or "image/jpeg")
            elif "text" in mime_in or filename.lower().endswith((".txt", ".csv")):
                extracted = file_bytes.decode(errors="ignore")[:8000]
            else:
                # Try image first
                extracted = extract_image_bytes(file_bytes, mime or "image/jpeg") or extract_pdf_bytes(file_bytes)
            if not extracted:
                send_whatsapp(phone, "I couldn't read that file - try a clearer photo or PDF.")
                return jsonify({"status": "ok"})
            save_chat(phone, "user", f"[Uploaded {filename}]")
            history = get_history(phone, limit=5)
            papers = search_research(f"File {filename}")
            reply = anorld_think(f"User uploaded file: {filename}\n\nFILE CONTENT:\n{extracted}\n\nUSER QUESTION: Summarize this file, explain in simple SA English, answer any questions in it.", papers, "", "", user, history, kind="upload", already_counted=True)
            save_chat(phone, "assistant", reply)
            send_whatsapp(phone, reply)
            return jsonify({"status": "ok"})

        # ===== TEXT (existing logic) =====
        if msg_type != "text":
            return jsonify({"status": "ok"})
        user_text = msg["text"]["body"]
        text_lower = user_text.lower().strip()

        if text_lower in ["forget me", "delete me", "forget", "delete my data"]:
            send_whatsapp(phone, forget_user(phone))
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
            send_whatsapp(phone, f"Sharp! ANORLD PRO - R25/month\n\n50 questions TOTAL per month - Text + Voice + Upload share same 50 + Full code, no 20 line limit + Working research links\n\nPay here:\n{link}\n\nAfter you pay, I will unlock you AUTOMATICALLY in 10 seconds.\nNo code. No waiting for me.\n\nNo sign-in. No password. Your number is your account.")
            return jsonify({"status": "ok"})
        if text_lower == "business":
            link = get_payfast_link(phone, "BUSINESS")
            send_whatsapp(phone, f"Sharp! ANORLD BUSINESS - R50/month\n\nFor Spaza / Church / School / Clinic\n150 questions TOTAL per month - Text + Voice + Upload share same 150 + Posters + POPIA forms\n\nPay here:\n{link}\n\nAfter you pay, I unlock you AUTOMATICALLY.")
            return jsonify({"status": "ok"})
        if text_lower == "zero":
            send_whatsapp(phone, "You are on ANORLD ZERO - 5 TOTAL per day (Text + 1 Voice trial + 1 Upload trial). Type MENU to upgrade to PRO.")
            return jsonify({"status": "ok"})
        if "news march" in text_lower or "march and march" in text_lower or text_lower == "explain march":
            send_whatsapp(phone, "Searching latest March and March news... I will be back in 10 seconds")
            news_march = search_sa_news("March and March South Africa")
            if news_march:
                send_whatsapp(phone, f"LATEST - MARCH AND MARCH\n\n{news_march}\n\nSource: NewsAPI - Today\n\nWant me to explain what this means in your language?\nType: EXPLAIN MARCH in Sepedi / Zulu / Afrikaans\n\nRemember: Protesting is legal if peaceful + approved route (Constitution Sec 17). If it turns violent, leave.")
            else:
                send_whatsapp(phone, "Eish, I could not fetch live news now.\n\nLast I have: Durban High Court 30 Oct 2026 allowed marches 9am-3pm, no weapons, no face coverings.\nSource: IOL.\n\nTry again in 10 mins, or type MENU.")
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
        papers = search_research(user_text)
        news = search_sa_news(user_text)
        prices = search_sa_prices(user_text)
        reply = anorld_think(user_text, papers, news, prices, user, history, kind="text")
        increment_questions(phone, is_code=is_code_question(user_text))
        save_chat(phone, "assistant", reply)
        send_whatsapp(phone, reply)
    except Exception as e:
        print("Error:", e)
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    app.run(port=5000)
