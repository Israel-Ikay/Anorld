# agents.py - Anorld Agents v2.3 - Knows World, Lives in SA
import os, requests
from openai import OpenAI
anorld_client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
ANORLD_API_KEY = os.getenv("GEMINI_API_KEY", "")

ANORLD_MODELS = ["gemini-2.5-flash-lite", "gemini-3.5-flash-lite", "gemini-3.8-flash", "gemini-4-hydrogen"]

def detect_language(text):
    t = text.lower()
    # Check most unique words FIRST, shared words LAST - fixes Zulu always winning
    if any(w in t for w in ["ndo", "a vho", "ndi a livhuha", "ndivhuwo"]): return "Tshivenda"
    if any(w in t for w in ["avuxeni", "xewani", "ndza nkhensa", "kunjani"]): return "Xitsonga"
    if any(w in t for w in ["molo", "enkosi", "ntoni", "molweni"]): return "isiXhosa"
    if any(w in t for w in ["hallo", "hoe gaan", "dankie", "wat is"]): return "Afrikaans"
    if any(w in t for w in ["ke a leboga", "kea leboha", "o phela"]): return "Sesotho"
    if any(w in t for w in ["o kae", "ke a leboga", "dumela mma"]): return "Setswana"
    if any(w in t for w in ["sikhona", "ngiyabonga kakhulu"]): return "siSwati"
    if any(w in t for w in ["ngiyabonga", "unjani", "kunjani"]): return "isiZulu"
    if any(w in t for w in ["thobela", "go thuba", "ke eng"]): return "Sepedi"
    if any(w in t for w in ["sawubona", "unjani"]): return "isiNdebele"
    if any(w in t for w in ["dumela"]): return "Sepedi"
    return "English"

def search_papers(query):
    try:
        r = requests.get("https://api.semanticscholar.org/graph/v1/paper/search", params={"query": query, "limit": 2, "fields": "title,abstract,year,authors"}, timeout=8)
        data = r.json().get("data", [])
        if not data: return ""
        out = ""
        for p in data:
            out += f"- {p.get('title')} ({p.get('year')}) - {p.get('abstract','')[:200]}\n"
        return out
    except:
        return ""

def search_sa_news(query):
    try:
        key = os.getenv("NEWS_API_KEY", "")
        if not key: return ""
        r = requests.get("https://newsapi.org/v2/everything", params={"q": query + " South Africa", "sortBy": "publishedAt", "pageSize": 3, "apiKey": key}, timeout=8)
        arts = r.json().get("articles", [])
        out = ""
        for a in arts:
            out += f"- {a.get('title')} - {a.get('source',{}).get('name')} ({a.get('publishedAt','')[:10]})\n"
        return out
    except:
        return ""

def _anorld_price(prompt):
    last_err = None
    for model in ANORLD_MODELS:
        try:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={ANORLD_API_KEY}"
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=10)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            last_err = f"Anorld engine {model} {r.status_code}"
        except Exception as e:
            last_err = str(e)
            continue
    raise Exception(last_err or "All Anorld price engines failed")

def search_sa_prices(query):
    try:
        if not any(w in query.lower() for w in ["price", "cost", "how much", "rands", "cheap"]):
            return ""
        prompt = f"Give current South African retail prices in Rands for: {query}. List Shoprite, Checkers, Pick n Pay prices. Say 'Estimated, check in-store' if unsure. Keep to 3 lines."
        try:
            if ANORLD_API_KEY:
                return _anorld_price(prompt)
        except Exception as e:
            print(f"Anorld engine 1 price failed, trying engine 2: {e}")
        resp = anorld_client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200, temperature=0.3
        )
        return resp.choices[0].message.content
    except:
        return ""
