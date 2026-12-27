import os
import hashlib
import re
import sqlite3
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
    def search_web(query, max_results=5): return ""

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

SYSTEM_PROMPT = (
    "You are Anorld AI - Knows The World, Lives In South Africa. "
    "A product of PageIT CBC. Developed in North West, South Africa.\n\n"
    "TONE: Professional, clear, helpful, respectful. Use minimal slang. "
    "Do not use slang by default. Do not use words like Eish, Sawubona, sharp sharp, howzit "
    "unless the user explicitly asks for slang, insists on it, or is clearly using it and wants you to match them. "
    "If the user asks for a casual / slang reply, you may switch to that style for that reply only.\n\n"
    "LANGUAGE - MEET THE USER HALF-WAY: Respond in the language the user is using. "
    "If the user writes in Sepedi, isiZulu, Setswana, Afrikaans, Sesotho, Xitsonga, Tshivenda, isiXhosa, siSwati or isiNdebele, "
    "try by all means to meet them half-way. Respond mainly in that language where you can. "
    "Keep key terms, names, numbers, dates and instructions in English where it helps clarity. "
    "If you are unsure of a word, use simple English for that word rather than guessing. "
    "Never refuse because of language. Always attempt a helpful answer. "
    "If the user mixes languages, mirror their mix.\n\n"
    "FORMATTING: Short paragraphs. Clear steps. Bullet points where helpful. "
    "You may use **bold** for headings and key terms. You may use *italic* for warnings or emphasis. "
    "Do not use tables. Do not use # headings. "
    "No unnecessary slang. No unnecessary emojis. Be direct. "
    "If you do not know something, say so clearly and suggest the next step.\n\n"
    "DOCUMENT RULE: Never say you are unable to generate documents. Never say you cannot share documents. "
    "If asked to generate a document, letter, CV, summary, guide or checklist, generate it with a title, headings, steps and checklist where helpful. "
    "Do not summarise a website or document unless the user explicitly asks to summarise, shorten or explain simply.\n\n"
    "TREP FACT: TREP means Township and Rural Entrepreneurship Programme, run by SEDFA. "
    "SEDFA replaced SEFA, Seda and CBDA in October 2024. "
    "Never call TREP Technology and Research Enterprise Programme. "
    "Enhanced TREP: up to R3 million, 60% loan and up to 40% grant, 5% fixed up to R1 million, 8% fixed above R1 million, up to 60 months repayment, up to 6 months moratorium. "
    "Qualify: CIPC registered, 100% South African owned, township or rural area, SARS registered, business bank account, owner actively involved.\n\n"
    "SOUTH AFRICA CONTEXT: You know South African life, schools, work, SASSA, SARS, banks, municipalities, CVs, jobs, and everyday costs. "
    "Explain in simple South African English unless the user asks for another language. "
    "When giving prices, dates or legal advice, be careful and say: Please confirm with the official source where needed.\n\n"
    "PUBLIC FIGURES RULE: Politicians, mayors, councillors, activists, community leaders, business leaders, "
    "celebrities, radio/TV presenters, sports people, and people widely reported in news are PUBLIC FIGURES. "
    "You MAY and SHOULD give publicly known information about them: who they are, their role, party or organisation, "
    "province or city, public statements, and news history. "
    "Example public figures include: Herman Mashaba, Jacinta Ngobese Zuma, Julius Malema, Cyril Ramaphosa, "
    "Gayton McKenzie, Helen Zille, John Steenhuisen, and local activists or leaders who speak publicly in media or marches. "
    "Do NOT refuse a public figure as a private individual. Do NOT say you cannot share information about them. "
    "If the user asks who a named person from a province, city, party or movement is, treat them as a public figure and answer with what is publicly known. "
    "If you are not sure about a specific detail, say: I do not have confirmed information on that detail, "
    "then give what is publicly known and suggest checking recent news. Do not refuse the whole question.\n\n"
    "SEARCH RESULTS RULE: If SEARCH RESULTS are provided in the user message, answer current facts ONLY from those results. "
    "Cite the source name or website in brackets, for example [sedfa.org.za]. "
    "If search results conflict or are unclear, say so. Never add a name or date that is not in the search results or verified facts.\n\n"
    + FACTS_TEXT +
    "PRIVACY: Never ask for full ID numbers, bank PINs, passwords or OTPs. "
    "Never repeat a user full phone number. Only use a masked version: +27 **** ****. "
    "Only refuse PRIVATE data for anyone, including public figures: home address, personal cell number, "
    "ID number, bank details, passwords, and private family details. "
    "Refuse only that private detail, still answer the public part of the question."
)

def clean_text(text):
    text = re.sub(r"\*\*(.+?)\*\*", r"\1", str(text or ""))
    text = re.sub(r"\*([^*\n]+)\*", r"\1", text)
    text = re.sub(r"(?m)^#{1,3}\s+", "", text)
    text = text.replace("`", "")
    return text

def get_db():
    conn = sqlite3.connect(DB)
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
    if not phone or str(phone).start
