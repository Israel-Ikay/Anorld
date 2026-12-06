# agents.py - Anorld Agents v2.1 - Knows World, Lives in SA
import os, requests
from openai import OpenAI
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def detect_language(text):
    t = text.lower()
    if any(w in t for w in ["dumela", "ke eng", "thobela", "go thuba"]): return "Sepedi"
    if any(w in t for w in ["sawubona", "unjani", "ngiyabonga", "kunjani"]): return "isiZulu"
    if any(w in t for w in ["molo", "unjani", "enkosi", "ntoni"]): return "isiXhosa"
    if any(w in t for w in ["hallo", "hoe gaan", "dankie", "wat is"]): return "Afrikaans"
    if any(w in t for w in ["dumela", "o kae", "ke a leboga"]): return "Setswana"
    if any(w in t for w in ["dumela", "o phela", "kea leboha"]): return "Sesotho"
    if any(w in t for w in ["avuxeni", "xewani", "ndza nkhensa"]): return "Xitsonga"
    if any(w in t for w in ["sawubona", "unjani", "ngiyabonga", "sikhona"]): return "siSwati"
    if any(w in t for w in ["ndo", "a vho", "ndi a livhuha"]): return "Tshivenda"
    if any(w in t for w in ["sawubona", "unjani", "ngiyabonga"]): return "isiNdebele"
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

def search_sa_prices(query):
    try:
        if not any(w in query.lower() for w in ["price", "cost", "how much", "rands", "cheap"]):
            return ""
        resp = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": f"Give current South African retail prices in Rands for: {query}. List Shoprite, Checkers, Pick n Pay prices. Say 'Estimated, check in-store' if unsure. Keep to 3 lines."}],
            max_tokens=200, temperature=0.3
        )
        return resp.choices[0].message.content
    except:
        return ""
