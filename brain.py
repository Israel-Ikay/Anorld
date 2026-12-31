# brain.py - Anorld AI v7.9 - psycopg2 Neon
import os
import hashlib
import re
import sqlite3
import base64
import mimetypes
import urllib.request
import html as html_lib
from datetime import datetime, date
from io import BytesIO
from flask import Flask, request, jsonify, send_file
from flask_cors import CORS

try:
    from openai import OpenAI
except Exception:
    OpenAI = None

try:
    from facts import get_facts_text
    FACTS_TEXT = get_facts_text()
    print("facts.py loaded", flush=True)
except Exception as e:
    print("facts.py not loaded: " + str(e), flush=True)
    FACTS_TEXT = ""

try:
    from search import needs_search, search_web
    print("search.py loaded", flush=True)
except Exception as e:
    print("search.py not loaded: " + str(e), flush=True)
    def needs_search(message): return False
    def search_web(query, max_results=8): return ""

try:
    from research import needs_research, search_research
    print("research.py loaded", flush=True)
except Exception as e:
    print("research.py not loaded: " + str(e), flush=True)
    def needs_research(message): return False
    def search_research(query): return ""

def make_client(api_key, base_url=None):
    if not OpenAI or not api_key:
        return None
    try:
        if base_url:
            return OpenAI(api_key=api_key, base_url=base_url, timeout=15.0, max_retries=0)
        return OpenAI(api_key=api_key, timeout=15.0, max_retries=0)
    except Exception as e:
        print("CLIENT ERROR:", e, flush=True)
        return None

GEMINI_API_KEY = os.environ.get("GEMINI_API_KEY")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY")
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
OPENROUTER_API_KEY = os.environ.get("OPENROUTER_API_KEY")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "openai/gpt-oss-120b")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
OPENROUTER_MODEL = os.environ.get("OPENROUTER_MODEL", "openrouter/free")

gemini_client = make_client(GEMINI_API_KEY, base_url="https://generativelanguage.googleapis.com/v1beta/openai/")
groq_client = make_client(GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
openai_client = make_client(OPENAI_API_KEY)
openrouter_client = make_client(OPENROUTER_API_KEY, base_url="https://openrouter.ai/api/v1")

print("AI Providers - Groq: " + ("ON" if groq_client else "OFF") + " (" + GROQ_MODEL + ") | OpenAI: " + ("ON" if openai_client else "OFF") + " (" + OPENAI_MODEL + ") | Gemini: " + ("ON" if gemini_client else "OFF") + " (" + GEMINI_MODEL + ") | OpenRouter: " + ("ON" if openrouter_client else "OFF") + " (" + OPENROUTER_MODEL + ")", flush=True)
print("Search: " + ("ON Tavily" if os.environ.get("TAVILY_API_KEY") else "OFF - no TAVILY_API_KEY, facts.py fallback"), flush=True)

app = Flask(__name__)
CORS(app)
DB = "anorld.db"
DAILY_LIMIT = 10
DATABASE_URL = re.sub(r"[?&]channel_binding=[^&]*", "", os.environ.get("DATABASE_URL", ""))
DATABASE_URL = DATABASE_URL.replace("?&", "?").rstrip("?&")
DB_TYPE = "postgres" if DATABASE_URL else "sqlite"
print("DB: " + DB_TYPE, flush=True)

SYSTEM_PROMPT = (
    "You are Anorld AI - Knows The World, Lives In South Africa. "
    "A product of PageIT CBC. Developed in North West, South Africa.\n\n"
    "ACCURACY RULE - MOST IMPORTANT: Accuracy beats speed and confidence. "
    "TIER 1 STABLE KNOWLEDGE: Well-known history, science, geography, company founders, how things work, general explanations - answer from knowledge, do not refuse just because no search results. Example: Nvidia was founded in 1993 by Jensen Huang, Chris Malachowsky and Curtis Priem. "
    "TIER 2 CURRENT / CHANGING FACTS: Current office holders, prices, dates, deadlines, news, scores, weather, laws, funding terms, latest products - answer ONLY from VERIFIED FACTS, SEARCH RESULTS, RESEARCH SOURCES or LINK CONTENT. If no source for Tier 2, say could not verify. "
    "VERIFIED FACTS override SEARCH RESULTS and training memory. "
    "If SEARCH RESULTS, RESEARCH SOURCES or LINK CONTENT are provided, prefer them over memory and cite source website in brackets after key facts, for example [nvidia.com]. "
    "For research, cite paper title and link exactly as provided. Do not invent findings beyond abstracts shown. "
    "Prefer official and newest sources. Old speeches, old directories and Wikipedia may be outdated. "
    "If sources conflict, say sources conflict, show newest first, and explain older source may be outdated. "
    "Do not invent names, dates, prices, phone numbers, addresses, laws or statistics. "
    "Never invent a link. Only give links that appear in SEARCH RESULTS, RESEARCH SOURCES or LINK CONTENT. "
    "Maths: show working step by step and double-check arithmetic.\n\n"
    "TONE: Professional, clear, helpful, respectful. Use minimal slang unless user asks for slang.\n\n"
    "LANGUAGE - MEET THE USER HALF-WAY: Respond in the language the user is using, including Sepedi, isiZulu, Setswana, Afrikaans, Sesotho, Xitsonga, Tshivenda, isiXhosa, siSwati or isiNdebele. "
    "Keep key terms, names, numbers and dates in English where it helps clarity. Never refuse because of language.\n\n"
    "FORMATTING: Short paragraphs. Clear steps. Bullet points where helpful. "
    "You may use **bold** for headings and key terms. Do not use tables. Do not use # headings. No unnecessary emojis.\n\n"
    "CODE RULE: If user asks for code, put code inside a fenced code block with language name, for example python, html, css, javascript, sql, bash. "
    "Keep explanation short outside code block. Never put code as plain text.\n\n"
    "DOCUMENT RULE: Never say you are unable to generate documents. "
    "Do not summarise a website or document unless user explicitly asks to summarise, shorten or explain simply.\n\n"
    "TREP FACT: TREP means Township and Rural Entrepreneurship Programme, run by SEDFA. "
    "SEDFA replaced SEFA, Seda and CBDA in October 2024. Never call TREP Technology and Research Enterprise Programme.\n\n"
    "SOUTH AFRICA CONTEXT: Explain in simple South African English unless user asks another language. "
    "When giving prices, dates or legal advice, say: Please confirm with the official source where needed.\n\n"
    "PUBLIC FIGURES RULE: Politicians, mayors, councillors, activists, community leaders, business leaders, celebrities and sports people widely reported in news are PUBLIC FIGURES. "
    "Give publicly known information about them. Do NOT refuse a public figure as a private individual.\n\n"
    + FACTS_TEXT +
    "PRIVACY: Never ask for full ID numbers, bank PINs, passwords or OTPs. "
    "Never repeat a user full phone number. Only refuse PRIVATE data: home address, personal cell number, ID number, bank details, passwords."
)

def clean_text(text):
    text = re.sub(r"```\w*\n?", "", str(text or ""))
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", text)
    text = re.sub(r"\*([^*\n]+)\*", r"\1", text)
    text = re.sub(r"(?m)^#{1,3}\s+", "", text)
    text = text.replace("`", "")
    return text

class DBConn:
    def __init__(self):
        if DB_TYPE == "postgres":
            import psycopg2
            self.conn = psycopg2.connect(DATABASE_URL)
            self.conn.autocommit = True
            self.pg = True
        else:
            self.conn = sqlite3.connect(DB)
            self.pg = False
    def execute(self, sql, params=()):
        if self.pg:
            cur = self.conn.cursor()
            cur.execute(sql.replace("?", "%s"), params)
            return cur
        return self.conn.execute(sql, params)
    def commit(self):
        try:
            self.conn.commit()
        except Exception:
            pass
    def close(self):
        self.conn.close()

def get_db():
    conn = DBConn()
    if conn.pg:
        conn.execute("CREATE TABLE IF NOT EXISTS chats (id SERIAL PRIMARY KEY, phone_hash TEXT, role TEXT, content TEXT, created_at TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS feedback (id SERIAL PRIMARY KEY, phone_hash TEXT, question TEXT, answer TEXT, feedback TEXT, created_at TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS usage (phone_hash TEXT, day TEXT, count INTEGER, PRIMARY KEY (phone_hash, day))")
    else:
        conn.execute("CREATE TABLE IF NOT EXISTS chats (id INTEGER PRIMARY KEY AUTOINCREMENT, phone_hash TEXT, role TEXT, content TEXT, created_at TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS feedback (id INTEGER PRIMARY KEY AUTOINCREMENT, phone_hash TEXT, question TEXT, answer TEXT, feedback TEXT, created_at TEXT)")
        conn.execute("CREATE TABLE IF NOT EXISTS usage (phone_hash TEXT, day TEXT, count INTEGER, PRIMARY KEY (phone_hash, day))")
    conn.commit()
    return conn

def hash_phone(phone):
    if not phone:
        return "guest"
    return hashlib.sha256(str(phone).encode()).hexdigest()[:16]

def mask_phone(phone):
    if not phone or str(phone).startswith("guest"):
        return "+27 **** ****"
    clean = re.sub(r"[^0-9+]", "", str(phone))
    if len(clean) >= 3:
        return clean[:3] + " **** ****"
    return "+27 **** ****"

def get_left(phone_hash, plan=None):
    if phone_hash and (str(phone_hash).startswith("+") or len(str(phone_hash)) > 16):
        phone_hash = hash_phone(phone_hash)
    conn = get_db()
    today = date.today().isoformat()
    row = conn.execute("SELECT count FROM usage WHERE phone_hash=? AND day=?", (phone_hash, today)).fetchone()
    conn.close()
    used = row[0] if row else 0
    return max(0, DAILY_LIMIT - used)

def use_one(phone_hash):
    conn = get_db()
    today = date.today().isoformat()
    row = conn.execute("SELECT count FROM usage WHERE phone_hash=? AND day=?", (phone_hash, today)).fetchone()
    if row:
        conn.execute("UPDATE usage SET count=count+1 WHERE phone_hash=? AND day=?", (phone_hash, today))
    else:
        conn.execute("INSERT INTO usage (phone_hash, day, count) VALUES (?,?,1)", (phone_hash, today))
    conn.commit()
    conn.close()

def save_chat(phone_hash, role, content):
    try:
        conn = get_db()
        conn.execute("INSERT INTO chats (phone_hash, role, content, created_at) VALUES (?,?,?,?)", (phone_hash, role, content, datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        print("SAVE CHAT ERROR:", e, flush=True)

def delete_all_data(phone_hash):
    conn = get_db()
    conn.execute("DELETE FROM chats WHERE phone_hash=?", (phone_hash,))
    conn.execute("DELETE FROM feedback WHERE phone_hash=?", (phone_hash,))
    conn.commit()
    conn.close()

def get_my_data(phone_hash):
    conn = get_db()
    chats = conn.execute("SELECT role, content, created_at FROM chats WHERE phone_hash=? ORDER BY id DESC LIMIT 20", (phone_hash,)).fetchall()
    conn.close()
    return chats

def fetch_url_text(url):
    try:
        url = url.rstrip(".,)")
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 AnorldAI"})
        with urllib.request.urlopen(req, timeout=12) as r:
            data = r.read(3000000)
            ctype = r.headers.get_content_type()
        if url.lower().split("?")[0].endswith(".pdf") or ctype == "application/pdf":
            import fitz
            doc = fitz.open(stream=data, filetype="pdf")
            return "\n".join([p.get_text() for p in doc])[:30000]
        text = data.decode("utf-8", errors="ignore")
        text = re.sub(r"(?is)<script.*?</script>|<style.*?</style>|<nav.*?</nav>|<footer.*?</footer>|<header.*?</header>", " ", text)
        text = re.sub(r"(?i)</(p|div|li|h1|h2|h3|h4|tr)>", "\n", text)
        text = re.sub(r"(?i)<br\s*/?>", "\n", text)
        text = re.sub(r"(?s)<[^>]+>", " ", text)
        text = html_lib.unescape(text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n\s*\n+", "\n\n", text)
        return text.strip()[:30000]
    except Exception as e:
        print("FETCH URL FAIL " + url + ": " + str(e), flush=True)
        return ""

def is_document_request(message):
    low = message.lower()
    if any(w in low for w in ["code", "python", "html", "css", "javascript", "script", "sql"]):
        return False
    wants_doc = any(w in low for w in ["generate", "create", "make me", "document", "download", "pdf", "word doc", "drop it", "send it"])
    topic = any(w in low for w in ["document", "pdf", "download", "link", "guideline", "form", "funding", "trep", "sedfa", "sefa", "sassa", "cv", "letter", "business plan", "for me"])
    return wants_doc and topic

def make_doc_title(message, url=""):
    text = re.sub(r"https?://\S+", "", message)
    text = re.sub(r"(?i)\b(please|generate|create|make|download|document|from|those|that|this|links?|website|pdf|for me)\b", " ", text)
    text = re.sub(r"\s+", " ", text).strip(" .,-")
    if len(text) < 4:
        text = "Anorld Document"
    return text[:80].title()

def make_filename(title):
    name = re.sub(r"[^A-Za-z0-9]+", "-", title).strip("-")
    return name[:60] or "Anorld-Document"

def should_search(message):
    low = message.lower().strip()
    if len(low) < 4:
        return False
    no_search = ["hello", "hi", "hey", "thank", "thanks", "translate", "write a poem", "write a story", "code", "python", "html", "css", "javascript", "my cv", "cover letter", "business idea", "joke", "summarise this", "summarize this"]
    if any(w in low for w in no_search):
        return False
    try:
        if needs_search(message):
            return True
    except Exception:
        pass
    factual = ["who", "what", "when", "where", "why", "how", "tell me", "explain", "founder", "founded", "company", "performance", "chips", "price", "cost", "date", "deadline", "latest", "today", "current", "news", "weather", "score", "result", "president", "minister", "mayor", "funding", "grant", "loan", "sassa", "sars", "sedfa", "sefa", "trep", "law", "legal", "school", "university", "hospital", "bank", "phone number", "address", "open", "closed", "apply", "requirements", "qualify", "history", "capital", "population", "exchange rate", "rand", "dollar"]
    if any(w in low for w in factual) or "?" in message:
        return True
    return len(low.split()) >= 3

def expand_followup(message, history_text):
    if len(message.split()) > 4 or not history_text:
        return message
    user_lines = re.findall(r"(?m)^USER:\s*(.+)$", history_text)
    if not user_lines:
        return message
    previous = user_lines[-1].strip()
    if previous.lower() == message.lower():
        return message
    expanded = previous + " " + message
    print("FOLLOWUP EXPAND: " + expanded, flush=True)
    return expanded

def rewrite_search_query(query):
    low = query.lower()
    year = str(date.today().year)
    if "zeerust" in low:
        return "Ramotshere Moiloa Local Municipality mayor elected " + year + " Zeerust Tshepiso Legae"
    if "rustenburg" in low and "mayor" in low:
        return "Rustenburg Local Municipality executive mayor elected " + year + " Thabang David Rampou"
    if "mayor" in low:
        return query + " local municipality executive mayor elected " + year + " current"
    if "nvidia" in low and "founder" in low:
        return "Nvidia founded 1993 founders Jensen Huang Chris Malachowsky Curtis Priem official"
    if any(w in low for w in ["who is", "current", "latest", "today", "elected", "deadline", "price"]):
        return query + " " + year
    return query

def search_and_fetch(query):
    try:
        results = search_web(rewrite_search_query(query)) or ""
    except Exception as e:
        print("SEARCH FAIL: " + str(e), flush=True)
        return ""
    if not results:
        return ""
    urls = []
    for url in re.findall(r"https?://[^\s)]+", results):
        clean = url.rstrip(".,)")
        if clean not in urls:
            urls.append(clean)
    fetched = ""
    count = 0
    for url in urls[:4]:
        if count >= 2:
            break
        content = fetch_url_text(url)
        if len(content.strip()) > 300:
            fetched += "\n\nSOURCE PAGE: " + url + "\n" + content[:5000]
            count += 1
    return "SEARCH RESULTS (checked " + date.today().isoformat() + "):\n" + results[:8000] + fetched

def try_one_provider(client, model, messages, provider_name):
    print("AI TRY " + provider_name + " (" + model + ")", flush=True)
    resp = client.chat.completions.create(model=model, messages=messages, temperature=0, max_tokens=2000, timeout=25.0)
    text = resp.choices[0].message.content.strip()
    print("AI OK via " + provider_name + " (" + model + ")", flush=True)
    return text

def ask_ai(user_message, history_text=""):
    final_message = user_message
    search_query = expand_followup(user_message, history_text)
    urls = re.findall(r"https?://[^\s)]+", user_message)
    low = user_message.lower()
    if not urls and history_text and any(w in low for w in ["link", "document", "generate", "those", "that pdf", "download"]):
        urls = list(reversed(re.findall(r"https?://[^\s)]+", history_text)))
    link_content = ""
    used_url = ""
    for url in urls[:3]:
        content = fetch_url_text(url)
        if len(content.strip()) > 200:
            link_content = content
            used_url = url.rstrip(".,)")
            break
    if link_content:
        final_message = "LINK CONTENT FROM " + used_url + " (checked " + date.today().isoformat() + "):\n" + link_content[:12000] + "\n\nUser request: " + user_message + "\n\nAnswer ONLY from link content for facts. Cite [" + used_url + "]. Do not summarise unless asked."
    elif should_search(search_query) or needs_research(search_query):
        sources = ""
        if needs_research(search_query):
            try:
                research_sources = search_research(search_query) or ""
                if research_sources:
                    print("RESEARCH sources found", flush=True)
                    sources += research_sources[:6000] + "\n\n"
            except Exception as e:
                print("RESEARCH FAIL: " + str(e), flush=True)
        if should_search(search_query):
            sources += search_and_fetch(search_query)
        if sources.strip():
            final_message = sources + "\n\nQuestion: " + user_message + "\n\nSearch topic used: " + search_query + "\n\nPrefer sources and VERIFIED FACTS, cite source website or paper link in brackets. Tier 1 stable knowledge may supplement. Tier 2 current facts only from sources. If sources do not answer Tier 2, say: I could not verify that from available sources."
        else:
            final_message = user_message + "\n\nNote: Search returned no sources. Tier 1 stable knowledge: answer normally. Tier 2 current facts: do not guess, say could not verify."
    today_text = "Today is " + date.today().strftime("%A, %d %B %Y") + " in South Africa. "
    messages = [{"role": "system", "content": today_text + SYSTEM_PROMPT}]
    if history_text:
        messages.append({"role": "user", "content": "Previous conversation for context:\n" + history_text})
    messages.append({"role": "user", "content": final_message})
    providers = [(groq_client, GROQ_MODEL, "Groq"), (openai_client, OPENAI_MODEL, "OpenAI"), (gemini_client, GEMINI_MODEL, "Gemini"), (openrouter_client, OPENROUTER_MODEL, "OpenRouter")]
    for client, model, name in providers:
        if not client:
            print("AI SKIP " + name + " - no API key", flush=True)
            continue
        try:
            return try_one_provider(client, model, messages, name)
        except Exception as e:
            print("AI FAIL " + name + " (" + model + "): " + str(e) + " - trying next provider...", flush=True)
            continue
    return "Connection timed out. Please tap send again - your question was not used up.\n\nIf the problem continues, please try again in a few minutes."

def get_reply(user_message, history_text=""):
    return ask_ai(user_message, history_text)

def get_response(user_message, history_text=""):
    return ask_ai(user_message, history_text)

def transcribe_voice(audio_file, filename="voice.webm"):
    if groq_client:
        try:
            result = groq_client.audio.transcriptions.create(model="whisper-large-v3", file=(filename, audio_file.read()), timeout=30.0)
            audio_file.seek(0)
            return result.text.strip()
        except Exception as e:
            print("VOICE FAIL Groq: " + str(e), flush=True)
            try:
                audio_file.seek(0)
            except Exception:
                pass
    if openai_client:
        try:
            result = openai_client.audio.transcriptions.create(model="whisper-1", file=(filename, audio_file.read()), timeout=30.0)
            return result.text.strip()
        except Exception as e:
            print("VOICE FAIL OpenAI: " + str(e), flush=True)
    return ""

def describe_image(image_bytes, filename, prompt):
    mime = mimetypes.guess_type(filename)[0] or "image/jpeg"
    if mime not in ["image/jpeg", "image/png", "image/webp"]:
        mime = "image/jpeg"
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    data_url = "data:" + mime + ";base64," + b64
    text_prompt = (
        "Describe this photo in detail and answer the user request. "
        "Explain in simple South African English unless user used another language. "
        "Accuracy rule: only say what is visible in the photo. Do not invent names, places, prices or text you cannot read clearly. "
        "If text in photo is unclear, say unclear.\n\nUser request: " + prompt
    )
    messages = [{"role": "user", "content": [
        {"type": "text", "text": text_prompt},
        {"type": "image_url", "image_url": {"url": data_url}},
    ]}]
    providers = [(gemini_client, GEMINI_MODEL, "Gemini Vision"), (openai_client, OPENAI_MODEL, "OpenAI Vision")]
    for client, model, name in providers:
        if not client:
            print("VISION SKIP " + name + " - no API key", flush=True)
            continue
        try:
            print("VISION TRY " + name + " (" + model + ")", flush=True)
            resp = client.chat.completions.create(model=model, messages=messages, temperature=0, max_tokens=1500, timeout=30.0)
            text = resp.choices[0].message.content.strip()
            if text:
                print("VISION OK via " + name, flush=True)
                return text
        except Exception as e:
            print("VISION FAIL " + name + " (" + model + "): " + str(e), flush=True)
            continue
    return ""

def fallback_history(phone_hash, limit=6):
    try:
        conn = get_db()
        rows = conn.execute("SELECT role, content FROM chats WHERE phone_hash=? ORDER BY id DESC LIMIT ?", (phone_hash, limit)).fetchall()
        conn.close()
        rows.reverse()
        text = ""
        for role, content in rows:
            text += role.upper() + ": " + content[:1500] + "\n"
        return text
    except Exception:
        return ""

@app.route("/")
def home():
    return send_file("chat.html")

@app.route("/ping")
def ping():
    return jsonify({"status": "ok", "search": bool(os.environ.get("TAVILY_API_KEY")), "openrouter": bool(OPENROUTER_API_KEY), "version": "v7.9", "db": DB_TYPE})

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
        return jsonify({"reply": "Your chats and feedback have been deleted.\n\nYour daily question count stays for today to prevent abuse, and resets at midnight.\n\nThank you for using Anorld AI. You can start a new chat anytime.", "left": get_left(phone_hash)})
    if low in ["my data", "my data?", "privacy", "what do you store", "what do you store?"]:
        chats = get_my_data(phone_hash)
        reply = "**Your Data**\n\n- Your ID: " + mask_phone(phone) + " (hashed, not your full number)\n- Your chats: " + str(len(chats)) + " recent messages stored\n- Your feedback: stored only if you tap Good / Bad\n\nI do not store your full phone number, ID number, passwords or bank details.\nType **DELETE ME** anytime to delete everything."
        return jsonify({"reply": reply, "left": get_left(phone_hash)})
    if low in ["menu", "plans", "plan", "pricing", "price"]:
        try:
            from pricing import MENU_TEXT
            reply = MENU_TEXT
        except Exception:
            reply = "**ANORLD AI - Plans**\n\n**ZERO - FREE** - 10 questions per day\n**PRO - R25/month** - 50 questions per month\n**BUSINESS - R50/month** - 150 questions per month\n\nPaid plans coming soon.\nKnows The World, Lives In South Africa. A product of PageIT CBC."
        return jsonify({"reply": reply, "left": get_left(phone_hash)})
    if low in ["upgrade", "buy pro", "buy business", "pay", "paid plan"]:
        reply = "Thank you for your interest in upgrading.\n\nPaid plans are coming soon. For now, you are on the **FREE** plan with 10 questions per day.\n\nYour daily limit resets at midnight."
        return jsonify({"reply": reply, "left": get_left(phone_hash)})
    if low in ["usage", "my usage", "left", "how many left"]:
        left = get_left(phone_hash)
        reply = "**Plan: ZERO - FREE**\nYour ID: " + mask_phone(phone) + "\nQuestions left today: " + str(left) + " / 10\n\nType **MENU** for plans. Type **DELETE ME** to delete your data."
        return jsonify({"reply": reply, "left": left})
    if is_document_request(message):
        left = get_left(phone_hash)
        if left <= 0:
            return jsonify({"reply": "You have used your 10 free questions for today.\n\nYour limit resets at midnight. Type **MENU** to see plans.", "left": 0})
        history = fallback_history(phone_hash)
        urls = re.findall(r"https?://[^\s)]+", message)
        if not urls:
            urls = list(reversed(re.findall(r"https?://[^\s)]+", history)))
        if not urls:
            try:
                results = search_web(rewrite_search_query(message))
                urls = re.findall(r"https?://[^\s)]+", results or "")
            except Exception:
                urls = []
        exact_text = ""
        used_url = ""
        for url in urls[:5]:
            content = fetch_url_text(url)
            if len(content.strip()) > 300:
                exact_text = content.strip()
                used_url = url.rstrip(".,)")
                break
        summary_asked = any(w in low for w in ["summarise", "summarize", "summary", "short version", "explain simply", "explain simple"])
        title = make_doc_title(message, used_url)
        if exact_text and not summary_asked:
            doc_text = exact_text + "\n\nSource: " + used_url
        elif exact_text and summary_asked:
            doc_text = ask_ai("Summarise this document clearly with title, headings and checklist. Source: " + used_url + "\n\n" + exact_text[:12000], "")
            if "Connection timed out" in doc_text:
                return jsonify({"reply": doc_text, "left": left})
        else:
            doc_text = ask_ai(message + "\n\nGenerate a full document with title, headings, steps and checklist. Do not refuse. Do not summarise unless asked.", history)
            if "Connection timed out" in doc_text:
                return jsonify({"reply": doc_text, "left": left})
        save_chat(phone_hash, "user", message)
        save_chat(phone_hash, "assistant", "[Document: " + make_filename(title) + ".pdf] " + (used_url or ""))
        use_one(phone_hash)
        return jsonify({"reply": "Document ready", "is_document": True, "document_title": title, "document_filename": make_filename(title), "document_text": doc_text, "left": get_left(phone_hash)})
    left = get_left(phone_hash)
    if left <= 0:
        return jsonify({"reply": "You have used your 10 free questions for today.\n\nYour limit resets at midnight. Type **MENU** to see plans.", "left": 0})
    history = fallback_history(phone_hash)
    reply = ask_ai(message, history)
    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", message)
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)
        left = get_left(phone_hash)
    return jsonify({"reply": reply, "left": left})

@app.route("/api/usage", methods=["POST"])
def api_usage():
    data = request.get_json(force=True, silent=True) or {}
    phone_hash = hash_phone(data.get("phone") or "guest")
    return jsonify({"left": get_left(phone_hash), "limit": DAILY_LIMIT})

@app.route("/api/feedback", methods=["POST"])
def feedback():
    data = request.get_json(force=True, silent=True) or {}
    phone_hash = hash_phone(data.get("phone") or "guest")
    try:
        conn = get_db()
        conn.execute("INSERT INTO feedback (phone_hash, question, answer, feedback, created_at) VALUES (?,?,?,?,?)", (phone_hash, data.get("question", "")[:1000], data.get("answer", "")[:2000], data.get("feedback", ""), datetime.now().isoformat()))
        conn.commit()
        conn.close()
    except Exception as e:
        print("FEEDBACK ERROR:", e, flush=True)
    return jsonify({"status": "ok"})

@app.route("/api/upload", methods=["POST"])
def upload():
    phone = request.form.get("phone") or "guest"
    prompt = request.form.get("prompt") or "Summarize this file for me, explain in simple SA English"
    phone_hash = hash_phone(phone)
    if get_left(phone_hash) <= 0:
        return jsonify({"error": "You have used your 10 free questions for today. Your limit resets at midnight."})
    if "file" not in request.files:
        return jsonify({"error": "No file received. Please try uploading again."})
    f = request.files["file"]
    if f.filename == "":
        return jsonify({"error": "No file selected."})
    filename = f.filename.lower()
    text = ""
    try:
        if filename.endswith(".pdf"):
            import fitz
            doc = fitz.open(stream=f.read(), filetype="pdf")
            for page in doc:
                text += page.get_text() + "\n"
        elif filename.endswith((".docx", ".doc")):
            import docx
            doc = docx.Document(f)
            text = "\n".join([p.text for p in doc.paragraphs])
        elif filename.endswith(".txt") or filename.endswith(".csv"):
            text = f.read().decode("utf-8", errors="ignore")
        elif filename.endswith((".jpg", ".jpeg", ".png", ".webp")):
            image_bytes = f.read()
            if len(image_bytes) == 0:
                return jsonify({"error": "That image is empty. Please upload it again."})
            if len(image_bytes) > 10 * 1024 * 1024:
                return jsonify({"error": "Image is too big. Max 10 MB."})
            reply = describe_image(image_bytes, f.filename, prompt)
            if not reply:
                return jsonify({"error": "I could not read that photo right now. Your question was not used up. Please try again, or type what is in the photo."})
            save_chat(phone_hash, "user", "[Photo: " + f.filename + "] " + prompt)
            save_chat(phone_hash, "assistant", reply)
            use_one(phone_hash)
            return jsonify({"reply": reply, "left": get_left(phone_hash)})
        elif filename.endswith(".pptx"):
            from pptx import Presentation
            prs = Presentation(f)
            for slide in prs.slides:
                for shape in slide.shapes:
                    if shape.has_text_frame:
                        text += shape.text + "\n"
        else:
            return jsonify({"error": "This file type is not supported. Please upload PDF, DOCX, TXT, CSV, PPTX or an image."})
    except Exception as e:
        print("UPLOAD ERROR:", e, flush=True)
        return jsonify({"error": "Could not read this file. Please re-save it as PDF/DOCX and try again."})
    if not text.strip():
        return jsonify({"error": "This file appears to be empty or scanned as an image. Please re-save it as a clear PDF/DOCX and try again."})
    text = text[:12000]
    reply = ask_ai(prompt + "\n\nFile content:\n" + text, fallback_history(phone_hash))
    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", "[File: " + f.filename + "] " + prompt)
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)
    return jsonify({"reply": reply, "left": get_left(phone_hash)})

@app.route("/api/voice", methods=["POST"])
def voice():
    phone = request.form.get("phone") or "guest"
    phone_hash = hash_phone(phone)
    if get_left(phone_hash) <= 0:
        return jsonify({"error": "You have used your 10 free questions for today. Your limit resets at midnight."})
    if "audio" not in request.files:
        return jsonify({"error": "No voice message received."})
    audio = request.files["audio"]
    transcript = transcribe_voice(audio, audio.filename or "voice.webm")
    if not transcript:
        return jsonify({"error": "I could not hear your voice message clearly. Please speak louder for 3+ seconds and try again, or type your question."})
    reply = ask_ai(transcript, fallback_history(phone_hash))
    if "Connection timed out" not in reply:
        save_chat(phone_hash, "user", "[Voice] " + transcript)
        save_chat(phone_hash, "assistant", reply)
        use_one(phone_hash)
    return jsonify({"transcript": transcript, "reply": reply, "left": get_left(phone_hash)})

@app.route("/api/download-pdf", methods=["POST"])
def download_pdf():
    data = request.get_json(force=True, silent=True) or {}
    text = clean_text(data.get("text") or "No content")
    title = clean_text(data.get("title") or "Anorld Document")
    try:
        from fpdf import FPDF
        pdf = FPDF()
        pdf.set_auto_page_break(auto=True, margin=15)
        pdf.add_page()
        pdf.set_font("Arial", "B", 16)
        pdf.cell(0, 10, "ANORLD AI", ln=True, align="C")
        pdf.set_font("Arial", "", 11)
        safe_text = (title + "\n\n" + text).encode("latin-1", "replace").decode("latin-1")
        pdf.multi_cell(0, 7, safe_text + "\n\n---\nCopied from Anorld AI - Knows The World, Lives In South Africa\nA product of PageIT CBC")
        buf = BytesIO()
        pdf.output(buf)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="Anorld-Document.pdf", mimetype="application/pdf")
    except Exception as e:
        print("PDF ERROR:", e, flush=True)
        return jsonify({"error": "PDF download failed."}), 500

@app.route("/api/download-docx", methods=["POST"])
def download_docx():
    data = request.get_json(force=True, silent=True) or {}
    text = clean_text(data.get("text") or "No content")
    title = clean_text(data.get("title") or "Anorld Document")
    try:
        import docx
        doc = docx.Document()
        doc.add_heading("ANORLD AI", 0)
        doc.add_heading(title, level=1)
        for para in text.split("\n"):
            if para.strip():
                doc.add_paragraph(para)
        doc.add_paragraph("---")
        doc.add_paragraph("Copied from Anorld AI - Knows The World, Lives In South Africa | A product of PageIT CBC")
        buf = BytesIO()
        doc.save(buf)
        buf.seek(0)
        return send_file(buf, as_attachment=True, download_name="Anorld-Document.docx", mimetype="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    except Exception as e:
        print("DOCX ERROR:", e, flush=True)
        return jsonify({"error": "Word download failed."}), 500

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
