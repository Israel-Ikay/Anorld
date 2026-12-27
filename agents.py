# agents.py - Anorld Agents v3.0 - Accuracy safe
# Prices/news/papers from search only. Never invent prices.
import os
import requests

def detect_language(text):
    t = (text or "").lower()
    if any(w in t for w in ["ndo", "a vho", "ndi a livhuha"]): return "Tshivenda"
    if any(w in t for w in ["avuxeni", "xewani"]): return "Xitsonga"
    if any(w in t for w in ["molo", "enkosi"]): return "isiXhosa"
    if any(w in t for w in ["hallo", "hoe gaan", "dankie"]): return "Afrikaans"
    if any(w in t for w in ["ke a leboga"]): return "Sesotho/Setswana"
    if any(w in t for w in ["o kae", "dumela mma"]): return "Setswana"
    if any(w in t for w in ["sikhona"]): return "siSwati"
    if any(w in t for w in ["ngiyabonga", "unjani"]): return "isiZulu"
    if any(w in t for w in ["thobela", "dumela"]): return "Sepedi"
    if any(w in t for w in ["sawubona"]): return "isiNdebele/isiZulu"
    return "English"

def search_papers(query):
    try:
        r = requests.get(
            "https://api.semanticscholar.org/graph/v1/paper/search",
            params={"query": query, "limit": 3, "fields": "title,abstract,year,authors,url"},
            timeout=8,
        )
        if r.status_code != 200:
            return ""
        data = r.json().get("data", [])
        if not data:
            return ""
        out = "RESEARCH PAPERS:\n"
        for p in data:
            out += "- " + str(p.get("title")) + " (" + str(p.get("year")) + ")\n"
            if p.get("url"):
                out += "Source: " + str(p.get("url")) + "\n"
            if p.get("abstract"):
                out += str(p.get("abstract"))[:500] + "\n"
            out += "\n"
        return out
    except Exception as e:
        print("search_papers fail: " + str(e), flush=True)
        return ""

def search_sa_news(query):
    try:
        key = os.getenv("NEWS_API_KEY", "")
        if not key:
            # Fall back to Tavily search.py
            from search import search_web
            return search_web(query + " South Africa news latest")
        r = requests.get(
            "https://newsapi.org/v2/everything",
            params={"q": query + " South Africa", "sortBy": "publishedAt", "pageSize": 5, "apiKey": key},
            timeout=8,
        )
        if r.status_code != 200:
            return ""
        arts = r.json().get("articles", [])
        out = "SA NEWS:\n"
        for a in arts:
            out += "- " + str(a.get("title")) + " - " + str((a.get("source") or {}).get("name")) + " (" + str(a.get("publishedAt", ""))[:10] + ")\n"
            if a.get("url"):
                out += "Source: " + str(a.get("url")) + "\n"
        return out
    except Exception as e:
        print("search_sa_news fail: " + str(e), flush=True)
        return ""

def search_sa_prices(query):
    # Accuracy rule: prices ONLY from web search, never from AI memory.
    try:
        if not any(w in query.lower() for w in ["price", "cost", "how much", "rands", "cheap"]):
            return ""
        from search import search_web
        results = search_web(query + " price South Africa Shoprite Checkers Pick n Pay")
        if not results:
            return "PRICE SEARCH: No verified price found. Tell user: I could not verify current price, please check in-store or official shop website. Do not invent a price."
        return "PRICE SEARCH RESULTS - use only these prices, cite source, say prices can differ by store and date:\n" + results
    except Exception as e:
        print("search_sa_prices fail: " + str(e), flush=True)
        return ""
