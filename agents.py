# agents.py - Anorld Agents v2.4 - Knows World, Lives in SA - Fixed models + Groq fallback
import os, requests

ANORLD_API_KEY = os.getenv("GEMINI_API_KEY", "") or os.getenv("GOOGLE_API_KEY", "")
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")

# FIXED: 3.8 first, removed fake gemini-4-hydrogen
ANORLD_MODELS = ["gemini-3.8-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite", "gemini-2.5-flash"]

def _get_openai_client():
    # Lazy - only created when actually needed, won't crash import if no key
    from openai import OpenAI
    key = os.getenv("OPENAI_API_KEY", "")
    if not key:
        raise Exception("No OPENAI_API_KEY")
    return OpenAI(api_key=key)

def detect_language(text):
    t = text.lower()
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
            if not ANORLD_API_KEY:
                raise Exception("No Gemini key")
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={ANORLD_API_KEY}"
            r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=10)
            if r.status_code == 200:
                return r.json()["candidates"][0]["content"]["parts"][0]["text"]
            last_err = f"Anorld engine {model} {r.status_code}"
        except Exception as e:
            last_err = str(e)
            continue
    raise Exception(last_err or "All Anorld price engines failed")

def _groq_price(prompt):
    if not GROQ_API_KEY:
        raise Exception("No GROQ_API_KEY")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {GROQ_API_KEY}", "Content-Type": "application/json"}
    payload = {"model": "llama-3.3-70b-versatile", "messages": [{"role": "user", "content": prompt}], "max_tokens": 250, "temperature": 0.3}
    r = requests.post(url, json=payload, headers=headers, timeout=10)
    if r.status_code != 200:
        raise Exception(f"Groq {r.status_code}")
    return r.json()["choices"][0]["message"]["content"]

def search_sa_prices(query):
    try:
        if not any(w in query.lower() for w in ["price", "cost", "how much", "rands", "cheap"]):
            return ""
        prompt = f"Give current South African retail prices in Rands for: {query}. List Shoprite, Checkers, Pick n Pay prices. Say 'Estimated, check in-store' if unsure. Keep to 3 lines."
        try:
            if ANORLD_API_KEY:
                return _anorld_price(prompt)
        except Exception as e:
            print(f"Anorld price Gemini failed, trying Groq: {e}")
        try:
            if GROQ_API_KEY:
                return _groq_price(prompt)
        except Exception as e:
            print(f"Groq price failed, trying OpenAI: {e}")
        client = _get_openai_client()
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=200, temperature=0.3
        )
        return resp.choices[0].message.content
    except:
        return ""
