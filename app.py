import os
import json
import base64
import io
import requests
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory, send_file

app = Flask(__name__)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Anorld2026")

@app.route('/')
def home():
    return send_from_directory('.', 'chat.html')
@app.route('/chat.html')
def chat_page():
    return send_from_directory('.', 'chat.html')

try:
    from brain import get_reply, get_left
    from pricing import MENU_TEXT, get_usage_text, check_can_ask
    print("✅ brain + pricing v2.3 loaded")
except Exception as e:
    print(f"❌ Import error: {e}")
    MENU_TEXT = "MENU - ZERO Free, PRO R25, BUSINESS R50"
    def get_left(phone, plan): return 10
    def get_usage_text(user): return "You're on ZERO"
    def check_can_ask(user): return True, ""
    def get_reply(message, phone):
        print(f"Brain fallback triggered: {e}")
        return "Sawubona! Eish, Anorld is restarting for 1 minute, please try again now - your question was not used. 🙏"

GEMINI_MODEL = "gemini-3.8-flash"

def transcribe_with_gemini(audio_bytes, mime="audio/webm"):
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return None, "NO_GEMINI_KEY"
    try:
        b64 = base64.b64encode(audio_bytes).decode('utf-8')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={api_key}"
        payload = {"contents": [{"parts": [{"text": "Transcribe this voice note exactly, word for word. The person may speak English, Zulu, Sotho, Tswana, Afrikaans, or mix them. Write what they said, keep their language. Only output the transcription."}, {"inline_data": {"mime_type": mime, "data": b64}}]}]}
        r = requests.post(url, json=payload, timeout=30)
        data = r.json()
        try:
            text = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            return text, None
        except:
            print("Gemini transcribe error:", data)
            return None, str(data)[:300]
    except Exception as e:
        return None, str(e)

def transcribe_with_groq_whisper(audio_bytes):
    groq_key = os.environ.get("GROQ_API_KEY", "")
    if not groq_key:
        return None, "NO_GROQ_KEY"
    try:
        files = {"file": ("voice.webm", audio_bytes, "audio/webm")}
        data = {"model": "whisper-large-v3", "response_format": "text"}
        headers = {"Authorization": f"Bearer {groq_key}"}
        r = requests.post("https://api.groq.com/openai/v1/audio/transcriptions", headers=headers, files=files, data=data, timeout=30)
        if r.status_code == 200:
            return r.text.strip(), None
        return None, f"Groq {r.status_code}: {r.text[:200]}"
    except Exception as e:
        return None, str(e)

def transcribe_with_openai(audio_path):
    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        with open(audio_path, "rb") as f:
            tr = client.audio.transcriptions.create(model="whisper-1", file=f)
        return tr.text, None
    except Exception as e:
        return None, str(e)

def _clean_text(text):
    t = (text or "").replace("**", "").replace("## ", "").replace("# ", "")
    return t

def make_pdf_bytes(title, text):
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
        from reportlab.lib.units import mm
        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        width, height = A4
        y = height - 20*mm
        c.setFont("Helvetica-Bold", 16)
        c.drawString(20*mm, y, _clean_text(title)[:70])
        y -= 10*mm
        c.setFont("Helvetica", 11)
        clean = _clean_text(text)
        lines = []
        for para in clean.split("\n"):
            words = para.split()
            line = ""
            for w in words:
                if len(line) + len(w) + 1 > 85:
                    lines.append(line)
                    line = w
                else:
                    line = (line + " " + w).strip()
            if line:
                lines.append(line)
            lines.append("")
        for line in lines:
            if y < 20*mm:
                c.showPage()
                c.setFont("Helvetica", 11)
                y = height - 20*mm
            c.drawString(20*mm, y, line[:95])
            y -= 6*mm
        c.setFont("Helvetica", 8)
        c.drawString(20*mm, 15*mm, "Created with Anorld AI - Knows The World, Lives In South Africa")
        c.save()
        buf.seek(0)
        return buf
    except Exception as e:
        buf = io.BytesIO(_clean_text(title + "\n\n" + text).encode('utf-8', errors='ignore'))
        buf.seek(0)
        return buf

def make_docx_bytes(title, text):
    import docx
    doc = docx.Document()
    doc.add_heading(_clean_text(title), level=1)
    for para in _clean_text(text).split("\n"):
        if para.strip():
            doc.add_paragraph(para)
    doc.add_paragraph("Created with Anorld AI")
    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf

@app.route('/api/download-pdf', methods=['POST'])
def download_pdf():
    try:
        data = request.get_json() or {}
        text = data.get('text') or data.get('content') or ""
        title = data.get('title') or "Anorld Document"
        if not text.strip():
            return jsonify({"error": "No content to download"}), 400
        buf = make_pdf_bytes(title, text)
        return send_file(buf, mimetype='application/pdf', as_attachment=True, download_name='Anorld-Document.pdf')
    except Exception as e:
        print("PDF error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/download-docx', methods=['POST'])
def download_docx():
    try:
        data = request.get_json() or {}
        text = data.get('text') or data.get('content') or ""
        title = data.get('title') or "Anorld Document"
        if not text.strip():
            return jsonify({"error": "No content to download"}), 400
        buf = make_docx_bytes(title, text)
        return send_file(buf, mimetype='application/vnd.openxmlformats-officedocument.wordprocessingml.document', as_attachment=True, download_name='Anorld-Document.docx')
    except Exception as e:
        print("DOCX error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/chat', methods=['POST'])
def api_chat():
    try:
        data = request.get_json() or {}
        message = (data.get('message') or '').strip()
        phone = data.get('phone', 'web-guest')
        if not message:
            return jsonify({"reply": "Type something first 🙂", "plan": "ZERO"}), 400
        low = message.lower().strip()
        user = {"phone": phone, "plan": "ZERO", "platform": "Web", "language": "English"}
        if low in ["menu", "plans", "pricing", "price"]:
            return jsonify({"reply": MENU_TEXT, "plan": "ZERO", "left": get_left(phone, "ZERO")})
        if low in ["usage", "usages", "how many left", "left", "how many do i have left"]:
            return jsonify({"reply": get_usage_text(user), "plan": "ZERO", "left": get_left(phone, "ZERO")})
        if low in ["pro", "buy pro", "upgrade", "upgrade to pro", "get pro", "pro r25", "business", "buy business", "upgrade to business", "business r50", "pay", "buy", "upgrade to business r50", "upgrade to pro r25"]:
            return jsonify({"reply": """⚠️ ANORLD PRO / BUSINESS - Currently Under Maintenance

Eish, thanks for wanting to upgrade! 🙏

PRO R25 and BUSINESS R50 payments are currently under maintenance while we connect seamless secure payment system. 

You are still on ZERO - FREE for now:
✅ 10 free questions per day
✅ 1 free voice + 1 free upload per day

We will announce here as soon as PRO is back online. No need to pay anyone on WhatsApp - please don't send money to anyone claiming to be Anorld.

Type MENU to go back, or just ask your question right here.""", "plan": "ZERO", "left": get_left(phone, "ZERO")})
        can, msg = check_can_ask(user)
        if not can:
            return jsonify({"reply": msg, "plan": "ZERO", "left": 0})
        reply = get_reply(message, phone)
        left = get_left(phone, "ZERO")
        return jsonify({"reply": reply, "plan": "ZERO", "left": left})
    except Exception as e:
        print("Chat error:", e)
        return jsonify({"reply": "Eish, connection error. Try again.", "error": str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def api_upload():
    try:
        phone = request.form.get('phone', 'web-guest')
        prompt = request.form.get('prompt', 'Summarize this file for me, explain in simple SA English')
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file uploaded"}), 400
        user = {"phone": phone, "plan": "ZERO", "platform": "Web"}
        can, msg = check_can_ask(user)
        if not can:
            return jsonify({"error": msg}), 403
        filename = file.filename or "upload"
        content = ""
        low = filename.lower()
        if low.endswith('.pdf'):
            try:
                import fitz
                file.seek(0)
                doc = fitz.open(stream=file.read(), filetype="pdf")
                for page in doc:
                    content += page.get_text() + "\n"
                content = content[:12000]
            except Exception as e:
                return jsonify({"error": f"Could not read PDF: {e}"}), 500
        elif low.endswith('.docx'):
            try:
                import docx
                file.seek(0)
                d = docx.Document(file)
                content = "\n".join([p.text for p in d.paragraphs])[:12000]
                if not content.strip():
                    content = "[DOCX was empty]"
            except Exception as e:
                return jsonify({"error": f"Could not read DOCX: {e}. Try PDF."}), 500
        elif low.endswith('.pptx'):
            try:
                from pptx import Presentation
                file.seek(0)
                prs = Presentation(file)
                texts = []
                for slide in prs.slides:
                    for shape in slide.shapes:
                        if hasattr(shape, "text"):
                            texts.append(shape.text)
                content = "\n".join(texts)[:12000]
            except Exception as e:
                content = f"[PPTX {filename} - could not read fully: {e}. Please send as PDF for best result.]"
        elif low.endswith(('.jpg', '.jpeg', '.png', '.webp')):
            gem_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if gem_key:
                try:
                    file.seek(0)
                    b64 = base64.b64encode(file.read()).decode('utf-8')
                    mime = "image/jpeg" if low.endswith(('.jpg','.jpeg')) else "image/png"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={gem_key}"
                    payload = {"contents": [{"parts": [{"text": f"Describe this photo in detail and answer: {prompt}. Explain in simple SA English."}, {"inline_data": {"mime_type": mime, "data": b64}}]}]}
                    r = requests.post(url, json=payload, timeout=30)
                    desc = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return jsonify({"reply": desc, "plan": "ZERO", "left": get_left(phone, "ZERO")})
                except Exception as e:
                    print("Gemini vision error:", e)
                    pass
            content = f"[User uploaded a photo named {filename}. Describe what you see and answer: {prompt}]"
        elif low.endswith(('.txt', '.csv', '.md')):
            try:
                file.seek(0)
                content = file.read().decode('utf-8', errors='ignore')[:12000]
            except:
                content = f"[File: {filename}]"
        else:
            try:
                file.seek(0)
                content = file.read().decode('utf-8', errors='ignore')[:12000]
                if not content.strip():
                    content = f"[File: {filename} - type not fully supported, please send as PDF or photo]"
            except:
                content = f"[File: {filename}]"
        full_prompt = f"{prompt}\n\nFILE CONTENT:\n{content[:10000]}"
        try:
            from brain import get_reply_upload
            reply = get_reply_upload(full_prompt, phone)
        except:
            reply = get_reply(full_prompt, phone)
        return jsonify({"reply": reply, "plan": "ZERO", "left": get_left(phone, "ZERO")})
    except Exception as e:
        print("Upload error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/voice', methods=['POST'])
def api_voice():
    try:
        phone = request.form.get('phone', 'web-guest')
        audio = request.files.get('audio')
        if not audio:
            return jsonify({"error": "No audio"}), 400
        user = {"phone": phone, "plan": "ZERO", "platform": "Web"}
        can, msg = check_can_ask(user)
        if not can:
            return jsonify({"error": msg}), 403
        audio_bytes = audio.read()
        if len(audio_bytes) < 1000:
            return jsonify({"error": "Voice too short. Hold 🎤, speak 3+ seconds loud, then tap ⏹️."}), 400
        transcript = None
        err = None
        gem_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        transcript, err = transcribe_with_groq_whisper(audio_bytes)
        print(f"Groq Whisper: {transcript} err: {err}")
        if not transcript and gem_key:
            transcript, err = transcribe_with_gemini(audio_bytes, mime="audio/webm")
            print(f"Gemini transcript: {transcript} err: {err}")
        if not transcript and os.environ.get("OPENAI_API_KEY"):
            tmp = "/tmp/voice.webm"
            with open(tmp, "wb") as f:
                f.write(audio_bytes)
            transcript, err = transcribe_with_openai(tmp)
        if not transcript:
            if not os.environ.get("GROQ_API_KEY") and not gem_key and not os.environ.get("OPENAI_API_KEY"):
                return jsonify({"error": "Voice not set up yet - owner must add GROQ_API_KEY in Render > Environment. For now please TYPE your question."}), 500
            return jsonify({"error": "I couldn't hear that clearly. Speak louder, closer to phone, no background noise, try again."}), 400
        try:
            from brain import get_reply_voice
            reply = get_reply_voice(transcript, phone)
        except:
            reply = get_reply(transcript, phone)
        return jsonify({"reply": reply, "transcript": transcript, "plan": "ZERO", "left": get_left(phone, "ZERO")})
    except Exception as e:
        print("Voice error:", e)
        return jsonify({"error": str(e)}), 500

@app.route('/api/feedback', methods=['POST'])
def feedback():
    try:
        data = request.get_json() or {}
        entry = {"time": datetime.now().isoformat(), "phone": (data.get("phone") or "unknown")[:8] + "****", "question": (data.get("question") or "")[:500], "answer": (data.get("answer") or "")[:2000], "feedback": data.get("feedback")}
        path = "feedback.json"
        existing = []
        if os.path.exists(path):
            try:
                with open(path, "r") as f:
                    existing = json.load(f)
            except:
                existing = []
        existing.append(entry)
        with open(path, "w") as f:
            json.dump(existing, f, indent=2)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500

@app.route('/admin')
def admin():
    key = request.args.get('key', '')
    if key != ADMIN_PASSWORD:
        return """
        <!DOCTYPE html>
        <html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Anorld Admin Login</title></head>
        <body style="font-family:Arial;background:#EEF1FF;padding:20px;color:#1e1b4b;text-align:center">
          <h2>🔒 Anorld AI - Admin</h2>
          <p>Knows The World, Lives In South Africa</p>
          <form method="GET" action="/admin" style="max-width:300px;margin:auto;background:#fff;padding:20px;border-radius:16px">
            <input type="password" name="key" placeholder="Enter Admin Password" style="width:100%;padding:12px;border-radius:10px;border:1px solid #D6DEFF;margin-bottom:10px">
            <button style="width:100%;padding:12px;background:#D6DEFF;border:none;border-radius:12px;font-weight:bold;cursor:pointer">Enter Dashboard</button>
          </form>
          <p style="font-size:12px;color:#94a3b8">© 2026 Anorld AI • Developed in North West, South Africa</p>
        </body></html>
        """
    today_key = datetime.now().strftime("%Y-%m-%d")
    month_key = datetime.now().strftime("%Y-%m")
    questions_today = 0
    questions_month = 0
    users_today = 0
    users_total = 0
    voice_today = 0
    upload_today = 0
    try:
        if os.path.exists("anorld_usage.json"):
            with open("anorld_usage.json", "r") as f:
                usage = json.load(f)
            users_total = len(usage)
            for u in usage.values():
                if u.get("day") == today_key:
                    questions_today += u.get("day_count", 0)
                    users_today += 1
                    if u.get(f"voice_{today_key}"):
                        voice_today += 1
                    if u.get(f"upload_{today_key}"):
                        upload_today += 1
                if u.get("month") == month_key:
                    questions_month += u.get("month_count", 0)
    except Exception as e:
        print("Admin stats error:", e)
    path = "feedback.json"
    items = []
    if os.path.exists(path):
        try:
            with open(path, "r") as f:
                items = json.load(f)
        except:
            items = []
    items = list(reversed(items))
    good = sum(1 for x in items if x.get("feedback") == "good")
    bad = sum(1 for x in items if x.get("feedback") == "bad")
    total = len(items)
    rows = ""
    for it in items:
        color = "#D6DEFF" if it.get("feedback") == "good" else "#FECACA" if it.get("feedback") == "bad" else "#fff"
        icon = "👍" if it.get("feedback") == "good" else "👎" if it.get("feedback") == "bad" else "❓"
        q = (it.get("question") or "").replace("<", "&lt;").replace(">", "&gt;")
        a = (it.get("answer") or "").replace("<", "&lt;").replace(">", "&gt;")
        rows += f"""
        <div style="background:{color};padding:12px;border-radius:12px;margin-bottom:10px">
          <b>{icon} {it.get('feedback','').upper()} • {it.get('time','')[:16].replace('T',' ')} • {it.get('phone','')}</b><br>
          <b>Q:</b> {q}<br>
          <b>A:</b> {a[:800]}
        </div>
        """
    html = f"""
    <!DOCTYPE html>
    <html><head><meta name="viewport" content="width=device-width, initial-scale=1"><title>Anorld Admin - Feedback</title></head>
    <body style="font-family:Arial;background:#EEF1FF;padding:16px;color:#1e1b4b">
      <h2>🧠 Anorld AI - Insights Dashboard</h2>
      <p><b>Knows The World, Lives In South Africa</b> • Today: {today_key}</p>
      <h3>📊 TODAY - {today_key}</h3>
      <div style="display:flex;gap:10px;flex-wrap:wrap">
        <div style="background:#fff;padding:12px;border-radius:12px;flex:1;text-align:center;min-width:110px"><b>❓ QUESTIONS TODAY</b><br><span style="font-size:24px">{questions_today}</span><br><small>/ 10 per person</small></div>
        <div style="background:#fff;padding:12px;border-radius:12px;flex:1;text-align:center;min-width:110px"><b>👥 USERS TODAY</b><br><span style="font-size:24px">{users_today}</span></div>
        <div style="background:#fff;padding:12px;border-radius:12px;flex:1;text-align:center;min-width:110px"><b>🎤 VOICE TODAY</b><br><span style="font-size:24px">{voice_today}</span></div>
        <div style="background:#fff;padding:12px;border-radius:12px;flex:1;text-align:center;min-width:110px"><b>📎 UPLOADS TODAY</b><br><span style="font-size:24px">{upload_today}</span></div>
      </div>
      <div style="display:flex;gap:10px;margin-top:10px;flex-wrap:wrap">
        <div style="background:#EEF1FF;padding:12px;border-radius:12px;flex:1;text-align:center;border:1px solid #D6DEFF"><b>📅 THIS MONTH</b><br><span style="font-size:20px">{questions_month} questions</span></div>
        <div style="background:#EEF1FF;padding:12px;border-radius:12px;flex:1;text-align:center;border:1px solid #D6DEFF"><b>👥 TOTAL USERS EVER</b><br><span style="font-size:20px">{users_total}</span></div>
      </div>
      <h3 style="margin-top:20px">👍 / 👎 FEEDBACK</h3>
      <div style="display:flex;gap:10px">
        <div style="background:#D6DEFF;padding:12px;border-radius:12px;flex:1;text-align:center"><b>👍 GOOD</b><br><span style="font-size:24px">{good}</span></div>
        <div style="background:#FECACA;padding:12px;border-radius:12px;flex:1;text-align:center"><b>👎 BAD</b><br><span style="font-size:24px">{bad}</span></div>
        <div style="background:#fff;padding:12px;border-radius:12px;flex:1;text-align:center"><b>TOTAL</b><br><span style="font-size:24px">{total}</span></div>
      </div>
      <p><small>👍 = Keep this style • 👎 = Fix this in brain.py</small></p>
      <hr>
      {rows if rows else "<p>No feedback yet. Ask people to tap 👍 / 👎 under answers.</p>"}
      <p style="text-align:center;font-size:12px;color:#94a3b8">© 2026 Anorld AI • Developed in North West, South Africa</p>
    </body></html>
    """
    return html

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
