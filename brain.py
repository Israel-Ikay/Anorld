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
        CREATE
