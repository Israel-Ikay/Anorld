import os
import json
import base64
import requests
from datetime import datetime
from flask import Flask, request, jsonify, send_from_directory

app = Flask(__name__)
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "Anorld2026")

@app.route('/')
def home():
    return send_from_directory('.', 'chat.html')
@app.route('/chat.html')
def chat_page():
    return send_from_directory('.', 'chat.html')

try:
    from brain import get_reply
except:
    def get_reply(message, phone):
        return f"Sawubona! You said: {message}. Anorld is thinking... Type MENU for plans."
try:
    from pricing import check_limit, use_credit
except:
    def check_limit(phone):
        return {"plan": "ZERO", "left": 5, "allowed": True}
    def use_credit(phone, kind="text"):
        return True

def transcribe_with_gemini(audio_bytes, mime="audio/webm"):
    api_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not api_key:
        return None, "NO_GEMINI_KEY"
    try:
        b64 = base64.b64encode(audio_bytes).decode('utf-8')
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={api_key}"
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

def transcribe_with_openai(audio_path):
    try:
        from openai import OpenAI
        client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
        with open(audio_path, "rb") as f:
            tr = client.audio.transcriptions.create(model="whisper-1", file=f)
        return tr.text, None
    except Exception as e:
        return None, str(e)

@app.route('/api/chat', methods=['POST'])
def api_chat():
    try:
        data = request.get_json() or {}
        message = data.get('message', '').strip()
        phone = data.get('phone', 'web-guest')
        if not message:
            return jsonify({"reply": "Type something first 🙂", "plan": "ZERO"}), 400
        limit = check_limit(phone)
        if not limit.get('allowed', True):
            return jsonify({"reply": "Eish, you've used your 5 free questions for today. Type MENU to see PRO plans - from R49.", "plan": limit.get('plan', 'ZERO'), "left": 0})
        reply = get_reply(message, phone)
        use_credit(phone, "text")
        limit2 = check_limit(phone)
        return jsonify({"reply": reply, "plan": limit2.get('plan', 'ZERO'), "left": limit2.get('left', '')})
    except Exception as e:
        return jsonify({"reply": "Eish, connection error. Try again.", "error": str(e)}), 500

@app.route('/api/upload', methods=['POST'])
def api_upload():
    try:
        phone = request.form.get('phone', 'web-guest')
        prompt = request.form.get('prompt', 'Summarize this file for me, explain in simple SA English')
        file = request.files.get('file')
        if not file:
            return jsonify({"error": "No file uploaded"}), 400
        limit = check_limit(phone)
        if not limit.get('allowed', True):
            return jsonify({"error": "You've used your free upload for today. Type MENU for PRO."}), 403
        filename = file.filename or "upload"
        content = ""
        low = filename.lower()
        if low.endswith('.pdf'):
            try:
                import fitz
                doc = fitz.open(stream=file.read(), filetype="pdf")
                for page in doc:
                    content += page.get_text() + "\n"
                content = content[:12000]
            except Exception as e:
                return jsonify({"error": f"Could not read PDF: {e}"}), 500
        elif low.endswith('.docx'):
            try:
                import docx
                d = docx.Document(file)
                content = "\n".join([p.text for p in d.paragraphs])[:12000]
                if not content.strip():
                    content = "[DOCX was empty]"
            except Exception as e:
                return jsonify({"error": f"Could not read DOCX: {e}. Try PDF."}), 500
        elif low.endswith('.pptx'):
            try:
                from pptx import Presentation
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
            content = f"[User uploaded a photo named {filename}. Describe what you see in the photo and answer: {prompt}]"
            gem_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
            if gem_key:
                try:
                    b64 = base64.b64encode(file.read()).decode('utf-8')
                    mime = "image/jpeg" if low.endswith(('.jpg','.jpeg')) else "image/png"
                    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gem_key}"
                    payload = {"contents": [{"parts": [{"text": f"Describe this photo in detail and answer: {prompt}. Explain in simple SA English."}, {"inline_data": {"mime_type": mime, "data": b64}}]}]}
                    r = requests.post(url, json=payload, timeout=30)
                    desc = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    return jsonify({"reply": desc, "plan": check_limit(phone).get('plan','ZERO'), "left": check_limit(phone).get('left','')})
                except Exception as e:
                    print("Gemini vision error:", e)
                    pass
        elif low.endswith(('.txt', '.csv', '.md')):
            try:
                content = file.read().decode('utf-8', errors='ignore')[:12000]
            except:
                content = f"[File: {filename}]"
        else:
            try:
                content = file.read().decode('utf-8', errors='ignore')[:12000]
                if not content.strip():
                    content = f"[File: {filename} - type not fully supported, please send as PDF or photo]"
            except:
                content = f"[File: {filename}]"
        full_prompt = f"{prompt}\n\nFILE CONTENT:\n{content[:10000]}"
        reply = get_reply(full_prompt, phone)
        use_credit(phone, "upload")
        limit2 = check_limit(phone)
        return jsonify({"reply": reply, "plan": limit2.get('plan', 'ZERO'), "left": limit2.get('left', '')})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@app.route('/api/voice', methods=['POST'])
def api_voice():
    try:
        phone = request.form.get('phone', 'web-guest')
        audio = request.files.get('audio')
        if not audio:
            return jsonify({"error": "No audio"}), 400
        limit = check_limit(phone)
        if not limit.get('allowed', True):
            return jsonify({"error": "You've used your free voice for today. Type MENU for PRO."}), 403
        audio_bytes = audio.read()
        if len(audio_bytes) < 1000:
            return jsonify({"error": "Voice too short. Hold 🎤, speak 3+ seconds loud, then tap ⏹️."}), 400
        transcript = None
        err = None
        gem_key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
        if gem_key:
            transcript, err = transcribe_with_gemini(audio_bytes, mime="audio/webm")
            print(f"Gemini transcript: {transcript} err: {err}")
        if not transcript and os.environ.get("OPENAI_API_KEY"):
            tmp = "/tmp/voice.webm"
            with open(tmp, "wb") as f:
                f.write(audio_bytes)
            transcript, err = transcribe_with_openai(tmp)
        if not transcript:
            if not gem_key and not os.environ.get("OPENAI_API_KEY"):
                return jsonify({"error": "Voice not set up yet - owner must add GEMINI_API_KEY in Render > Environment. For now please TYPE your question."}), 500
            return jsonify({"error": "I couldn't hear that clearly. Speak louder, closer to phone, no background noise, try again."}), 400
        reply = get_reply(transcript, phone)
        use_credit(phone, "voice")
        limit2 = check_limit(phone)
        return jsonify({"reply": reply, "transcript": transcript, "plan": limit2.get('plan', 'ZERO'), "left": limit2.get('left', '')})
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
      <h2>🧠 Anorld AI - Learning Dashboard</h2>
      <p><b>Knows The World, Lives In South Africa</b></p>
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
