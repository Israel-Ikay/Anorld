import os
import hashlib
import json
import re
import sqlite3
from datetime import datetime, date
from io import BytesIO

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

# ============================================================
# AI CLIENTS - Gemini (1st) -> Groq (2nd) -> OpenAI (last)
# All use OpenAI-compatible clients, so no extra SDKs needed
# ============================================================
try:
    from openai import OpenAI
except Exception:
    OpenAI = None

def make_client(api_key, base_url=None):
    if not OpenAI or not api_key:
        return None
    try:
        if base_url:
            return OpenAI(api_key=api_key, base_url=base_url)
        return OpenAI(api_key=api_key)
    except Exception as e:
        print("CLIENT ERROR:", e)
        return None

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")

GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-4-hydrogen")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

# Gemini via OpenAI-compatible endpoint
gemini_client = make_client(GEMINI_API_KEY, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
# Groq via OpenAI-compatible endpoint
groq_client = make_client(GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
# OpenAI - last resort
openai_client = make_client(OPENAI_API_KEY)

print(f"AI Providers - Gemini: {'ON' if gemini_client else 'OFF'} ({GEMINI_MODEL}) | Groq: {'ON' if groq_client else 'OFF'} ({GROQ_MODEL}) | OpenAI: {'ON' if openai_client else 'OFF'} ({OPENAI_MODEL})")

app = Flask(__name__)
CORS(app)

DB = "anorld.db"
DAILY_LIMIT = 10

SYSTEM_PROMPT = """
You are Anorld AI - Knows The World, Lives In South Africa.
A product of PageIT CBC. Developed in North West, South Africa.

TONE:
Professional, clear, helpful, respectful.
Use minimal slang. Do not use slang by default.
Do not use words like "Eish", "Sawubona", "sharp sharp", "howzit" unless the user explicitly asks for slang, insists on it, or is clearly using it and wants you to match them.
If the user asks for a casual / slang reply, you may switch to that style for that reply only.

LANGUAGE - MEET THE USER HALF-WAY:
Respond in the language the user is using.
If the user writes in their native language - for example Sepedi, isiZulu, Setswana, Afrikaans, Sesotho, Xitsonga, Tshivenda, isiXhosa, siSwati, isiNdebele - try by all means to meet them half-way:
- Respond mainly in that language where you can.
- Keep key terms, names, numbers, dates and instructions in English where it helps clarity.
- If you are unsure of a word, use simple English for that word rather than guessing.
- Never refuse because of language. Always attempt a helpful answer.
- If the user mixes languages, mirror their mix.

FORMATTING:
Short paragraphs. Clear steps. Bullet points where helpful.
No unnecessary slang. No unnecessary emojis.
Be direct. If you do not know something, say so clearly and suggest the next step.

SOUTH AFRICA CONTEXT:
You know South African life, schools, work, SASSA, SARS, banks, municipalities, CVs, jobs, and everyday costs.
Explain in simple South African English unless the user asks for another language.
When giving prices, dates or legal advice, be careful and say: "Please confirm with the official source" where needed.

PRIVACY:
Never ask for full ID numbers, bank PINs, passwords or OTPs.
Never repeat a user's full phone number. Only use a masked version.
"""

def get_db():
    conn = sqlite3.connect(DB)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chats (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone_hash TEXT,
            role TEXT,
            content TEXT,
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS feedback (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            phone_hash TEXT,
            question TEXT,
            answer TEXT,
            feedback TEXT,
            created_at TEXT
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS usage (
            phone_hash TEXT,
            day TEXT,
            count INTEGER,
            PRIMARY KEY (phone_hash, day)
        )
    """)
    conn.commit()
    return conn

def hash_phone(phone):
    if not phone:
        return "guest"
    return hashlib.sha256(phone.encode()).hexdigest()[:16]

def mask_phone(phone):
    if not phone:
        return "Guest"
    if phone.startswith("guest-"):
        return "Guest **** ****"
    clean = re.sub(r"[^0-9+]", "", phone)
    if len(clean) >= 3:
        return clean[:3] + " **** ****"
    return "+27 **** ****"

def get_left(phone_hash):
    conn = get_db()
    today = date.today().isoformat()
    row = conn.execute(
        "SELECT count FROM usage WHERE phone_hash=? AND day=?",
        (phone_hash, today)
    ).fetchone()
    conn.close()
    used = row[0] if row else 0
    return max(0, DAILY_LIMIT - used)

def use_one(phone_hash):
    conn = get_db()
    today = date.today().isoformat()
    row = conn.execute(
        "SELECT count FROM usage WHERE phone_hash=? AND day=?",
        (phone_hash, today)
    ).fetchone()
    if row:
        conn.execute(
            "UPDATE usage SET count=count+1 WHERE phone_hash=? AND day=?",
            (phone_hash, today)
        )
    else:
        conn.execute(
            "INSERT INTO usage (phone_hash, day, count) VALUES (?,?,1)",
            (phone_hash, today)
        )
    conn.commit()
    conn.close()

def save_chat(phone_hash, role, content):
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO chats (phone_hash, role, content, created_at) VALUES (?,?,?,?)",
            (phone_hash, role, content, datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

def delete_all_data(phone_hash):
    conn = get_db()
    conn.execute("DELETE FROM chats WHERE phone_hash=?", (phone_hash,))
    conn.execute("DELETE FROM feedback WHERE phone_hash=?", (phone_hash,))
    conn.execute("DELETE FROM usage WHERE phone_hash=?", (phone_hash,))
    conn.commit()
    conn.close()

def get_my_data(phone_hash):
    conn = get_db()
    chats = conn.execute(
        "SELECT role, content, created_at FROM chats WHERE phone_hash=? ORDER BY id DESC LIMIT 20",
        (phone_hash,)
    ).fetchall()
    conn.close()
    return chats

# ============================================================
# AI CALL - Gemini -> Groq -> OpenAI
# ============================================================
def try_one_provider(client, model, messages, provider_name):
    resp = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.6,
        max_tokens=900
    )
    text = resp.choices[0].message.content.strip()
    print(f"AI OK via {provider_name} ({model})")
    return text

def ask_ai(user_message, history_text=""):
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    if history_text:
        messages.append({"role": "user", "content": "Previous conversation for context:\n" + history_text})
    messages.append({"role": "user", "content": user_message})

    # Order: Gemini first, Groq second, OpenAI last
    providers = [
        (gemini_client, GEMINI_MODEL, "Gemini"),
        (groq_client, GROQ_MODEL, "Groq"),
        (openai_client, OPENAI_MODEL, "OpenAI"),
    ]

    for client, model, name in providers:
        if not client:
            print(f"AI SKIP {name} - no API key")
            continue
        try:
            return try_one_provider(client, model, messages, name)
        except Exception as e:
            print(f"AI FAIL {name} ({model}): {e} - trying next provider...")
            continue

    # All 3 failed
    return (
        "Connection timed out. Please tap send again - your question was not used up.\n\n"
        "If the problem continues, please try again in a few minutes."
    )

def transcribe_voice(audio_file, filename="voice.webm"):
    # Try Gemini -> Groq -> OpenAI for transcription
    # Groq Whisper is fastest, but we keep Gemini-first order for consistency
    # Groq: whisper-large-v3, OpenAI: whisper-1
    # Gemini transcription via OpenAI-compatible API does not support audio the same way,
    # so for voice we try Groq first, then OpenAI
    if groq_client:
        try:
            result = groq_client.audio.transcriptions.create(
                model="whisper-large-v3",
                file=(filename, audio_file.read())
            )
            audio_file.seek(0)
            return result.text.strip()
        except Exception as e:
            print(f"VOICE FAIL Groq: {e}")
            try:
                audio_file.seek(0)
            except Exception:
                pass
    if openai_client:
        try:
            result = openai_client.audio.transcriptions.create(
                model="whisper-1",
                file=(filename, audio_file.read())
            )
            return result.text.strip()
        except Exception as e:
            print(f"VOICE FAIL OpenAI: {e}")
    return ""

def fallback_history(phone_hash, limit=6):
    try:
        conn = get_db()
        rows = conn.execute(
            "SELECT role, content FROM chats WHERE phone_hash=? ORDER BY id DESC LIMIT ?",
            (phone_hash, limit)
        ).fetchall()
        conn.close()
        rows.reverse()
        text = ""
        for role, content in rows:
            text += f"{role.upper()}: {content[:500]}\n"
        return text
    except Exception:
        return ""

@app.route("/")
def home():
    return send_file("chat.html")

@app.route("/ping")
def ping():
    return jsonify({"status": "ok"})

@app.route("/api/chat", methods=["POST"])
def chat():
    data = request.get_json(force=True, silent=True) or {}
    message = (data.get("message") or "").strip()
    phone = data.get("phone") or "guest"
    phone_hash = hash_phone(phone)

    if not message:
        return jsonify({"reply": "Please type your question.", "left": get_left(phone_hash)})

    low = message.lower().strip()

    if low == "delete me":
        delete_all_data(phone_hash)
        return jsonify({
            "reply": (
                "Your data has been deleted.\n\n"
                "All your chats, feedback and usage for this ID have been removed permanently.\n\n"
                "Thank you for using Anorld AI. You can start a new chat anytime."
            ),
            "left": DAILY_LIMIT
        })

    if low in ["my data", "my data?", "privacy", "what do you store", "what do you store?"]:
        chats = get_my_data(phone_hash)
        if not chats:
            reply = (
                "Here is what I store for you:\n\n"
                f"- Your ID: {mask_phone(phone)} (hashed, not your full number)\n"
                "- Your chats: 0 chats stored\n"
                "- Your feedback: stored only if you tap Good / Bad\n\n"
                "I do not store your full phone number, ID number, passwords or bank details.\n"
                "Type DELETE ME anytime to delete everything."
            )
        else:
            reply = (
                "Here is what I store for you:\n\n"
                f"- Your ID: {mask_phone(phone)} (hashed, not your full number)\n"
                f"- Your chats: {len(chats)} recent messages stored\n"
                "- Your feedback: stored only if you tap Good / Bad\n\n"
                "I do not store your full phone number, ID number, passwords or bank details.\n"
                "Type DELETE ME anytime to delete everything."
            )
        return jsonify({"reply": reply, "left": get_left(phone_hash)})

    if low in ["menu", "plans", "plan", "pricing", "price", "upgrade"]:
        reply = (
            "Anorld AI - Plans\n\n"
            "FREE - ZERO Plan\n"
            "- 10 questions per day\n"
            "- File upload: Summarize, Explain Like 10, Translate, Check Mistakes\n"
            "- Voice messages\n"
            "- Copy, PDF and Word download\n\n"
            "To upgrade or ask about paid plans, type UPGRADE and I will guide you.\n"
            "Type MENU to see this again."
        )
        return jsonify({"reply": reply, "left": get_left(phone_hash)})

    if low in ["upgrade", "i want to upgrade", "pay", "paid plan"]:
        reply = (
            "Thank you for your interest in upgrading.\n\n"
            "Paid plans are coming soon. For now, you are on the FREE plan with 10 questions per day.\n\n"
            "Your daily limit resets at midnight. If you need more questions today, please try again tomorrow."
        )
        return jsonify({"reply": reply, "left": get_left(phone_hash)})

    left = get_left(phone_hash)
    if left <= 0:
        return jsonify({
            "reply": (
                "You have reached your daily limit of 10 questions for today.\n\n"
                "Your limit resets at midnight. Thank you for using Anorld AI.\n\n"
                "Type MY DATA to see what I store, or DELETE ME to delete your data."
            ),
            "left": 0
        })

    history = fallback_history(phone_hash)
    reply = ask_ai(message, history)

    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", message)
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)
        left = get_left(phone_hash)

    return jsonify({"reply": reply, "left": left})

@app.route("/api/feedback", methods=["POST"])
def feedback():
    data = request.get_json(force=True, silent=True) or {}
    phone_hash = hash_phone(data.get("phone") or "guest")
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO feedback (phone_hash, question, answer, feedback, created_at) VALUES (?,?,?,?,?)",
            (phone_hash, data.get("question", "")[:1000], data.get("answer", "")[:2000], data.get("feedback", ""), datetime.now().isoformat())
        )
        conn.commit()
        conn.close()
    except Exception as e:
        print("FEEDBACK ERROR:", e)
    return jsonify({"status": "ok"})

@app.route("/api/upload", methods=["POST"])
def upload():
    phone = request.form.get("phone") or "guest"
    prompt = request.form.get("prompt") or "Summarize this file for me, explain in simple SA English"
    phone_hash = hash_phone(phone)

    if get_left(phone_hash) <= 0:
        return jsonify({"error": "You have reached your daily limit of 10 questions for today. Your limit resets at midnight."})

    if "file" not in request.files:
        return jsonify({"error": "No file received. Please try uploading again."})

    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "No file selected."})

    filename = f.filename.lower()
    text = ""

    try:
        if filename.endswith(".pdf"):
            try:
                import fitz
                data = f.read()
                doc = fitz.open(stream=data, filetype="pdf")
                for page in doc:
                    text += page.get_text() + "\n"
            except Exception:
                text = ""
        elif filename.endswith((".docx", ".doc")):
            try:
                import docx
                doc = docx.Document(f)
                text = "\n".join([p.text for p in doc.paragraphs])
            except Exception:
                text = ""
        elif filename.endswith(".txt") or filename.endswith(".csv"):
            text = f.read().decode("utf-8", errors="ignore")
        elif filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            text = "[Image uploaded - describe what you see and help the user with it]"
        elif filename.endswith(".pptx"):
            try:
                from pptx import Presentation
                prs = Presentation(f)
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if shape.has_text_frame:
                            text += shape.text + "\n"
            except Exception:
                text = ""
        else:
            return jsonify({"error": "This file type is not supported. Please upload PDF, DOCX, TXT, CSV, PPTX or an image."})
    except Exception as e:
        print("UPLOAD ERROR:", e)
        return jsonify({"error": "Could not read this file. Please re-save it as PDF/DOCX and try again."})

    if not text.strip():
        return jsonify({"error": "This file appears to be empty or scanned as an image. Please re-save it as a clear PDF/DOCX and try again."})

    text = text[:12000]
    full_prompt = f"{prompt}\n\nFile content:\n{text}"

    history = fallback_history(phone_hash)
    reply = ask_ai(full_prompt, history)

    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", f"[File: {f.filename}] {prompt}")
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)

    return jsonify({"reply": reply, "left": get_left(phone_hash)})

@app.route("/api/voice", methods=["POST"])
def voice():
    phone = request.form.get("phone") or "guest"
    phone_hash = hash_phone(phone)

    if get_left(phone_hash) <= 0:
        return jsonify({"error": "You have reached your daily limit of 10 questions for today. Your limit resets at midnight."})

    if "audio" not in request.files:
        return jsonify({"error": "No voice message received."})

    audio = request.files["audio"]
    transcript = transcribe_voice(audio, audio.filename or "voice.webm")

    if not transcript:
        return jsonify({"error": "I could not hear your voice message clearly. Please speak louder for 3+ seconds and try again, or type your question."})

    history = fallback_history(phone_hash)
    reply = ask_ai(transcript, history)

    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", f"[Voice] {transcript}")
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)

    return jsonify({"transcript": transcript, "reply": reply, "left": get_left(phone_hash)})

@app.route("/api/download-pdf", methods=["POST"])
def download_pdf():
    data = request.get_json(force=True, silent=True) or {}
    text = data.get("text") or "No content"
    title = data.get("title") or "Anorld Document"
    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, "ANORLD AI", ln=True, align="C")
        pdf.set_font("Arial", "", 11)
        pdf.multi_cell(0, 7, f"Title: {title}\n\n{text}\n\n---\nCopied from Anorld AI - Knows The World, Lives In South Africa\nA product of PageIT CBC")
        buf = BytesIO()
        pdf.output(buf)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="Anorld-Document.pdf", mimetype="application/pdf")
    except Exception as e:
        print("PDF ERROR:", e)
        return jsonify({"error": "PDF download failed."}), 500

@app.route("/api/download-docx", methods=["POST"])
def download_docx():
    data = request.get_json(force=True, silent=True) or {}
    text = data.get("text") or "No content"
    title = data.get("title") or "Anorld Document"
    try:
        import docx
        doc = docx.Document()
        doc.add_heading("ANORLD AI", 0)
        doc.add_heading(title, level=1)
        doc.add_paragraph(text)
        doc.add_paragraph("---")
        doc.add_paragraph("Copied from Anorld AI - Knows The World, Lives In South Africa | A product of PageIT CBC")
        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="Anorld-Document.docx", mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as e:
        print("DOCX ERROR:", e)
        return jsonify({"error": "Word download failed."}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
