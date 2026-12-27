# Anorld AI - Live Web Search
# A product of PageIT CBC
import os
import re
from datetime import date
import requests

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")

SEARCH_TRIGGERS = [
    "who is", "who's", "who are", "mayor", "premier", "minister", "councillor",
    "latest", "current", "currently", "today", "news", "elected",
    "price", "cost", "when is", "when does", "results", "payment dates",
    "sassa", "president", "leader", "ceo", "what happened", "where is",
    "how much", "how many", "deadline", "apply", "requirements", "qualify",
    "funding", "grant", "loan", "weather", "score", "population", "capital",
    "phone number", "address", "open", "closed", "law", "legal",
]

TOWN_TO_MUNICIPALITY = {
    "zeerust": "Ramotshere Moiloa Local Municipality Zeerust",
    "rustenburg": "Rustenburg Local Municipality",
    "mahikeng": "Mahikeng Local Municipality",
    "mafikeng": "Mahikeng Local Municipality",
    "klerksdorp": "City of Matlosana Local Municipality Klerksdorp",
    "potchefstroom": "JB Marks Local Municipality Potchefstroom",
    "brits": "Madibeng Local Municipality Brits",
    "lichtenburg": "Ditsobotla Local Municipality Lichtenburg",
    "vryburg": "Naledi Local Municipality Vryburg",
    "taung": "Greater Taung Local Municipality",
    "ganyesa": "Kagisano-Molopo Local Municipality Ganyesa",
}

def needs_search(message):
    low = (message or "").lower()
    return any(trigger in low for trigger in SEARCH_TRIGGERS)

def rewrite_query(query):
    q = (query or "").strip()
    low = q.lower()
    year = str(date.today().year)
    for town, municipality in TOWN_TO_MUNICIPALITY.items():
        if town in low:
            q = re.sub(town, municipality, q, flags=re.I)
            low = q.lower()
            break
    if "mayor" in low:
        if year not in q:
            q += " executive mayor elected " + year + " current"
    elif any(w in low for w in ["latest", "current", "today", "news", "elected", "deadline", "price", "payment"]):
        if year not in q:
            q += " " + year
    sa_words = ["south africa", "sassa", "sars", "sedfa", "sefa", "trep", "rustenburg", "zeerust", "ramotshere", "north west", "gauteng", "anc", "rand"]
    if any(w in low for w in sa_words) and "south africa" not in low:
        q += " South Africa"
    return q

def search_web(query, max_results=8):
    if not TAVILY_API_KEY:
        print("Search: OFF - no TAVILY_API_KEY, using facts.py fallback", flush=True)
        return ""
    search_query = rewrite_query(query)
    low = search_query.lower()
    is_news = any(w in low for w in ["latest", "today", "news", "elected", "mayor", "current", "results", "score"])
    payload = {
        "api_key": TAVILY_API_KEY,
        "query": search_query,
        "search_depth": "advanced",
        "max_results": max_results,
        "include_answer": False,
        "include_raw_content": False,
        "chunks_per_source": 3,
    }
    if is_news:
        payload["topic"] = "news"
        payload["time_range"] = "year"
    try:
        print("Search: Tavily query: " + search_query[:160], flush=True)
        r = requests.post("https://api.tavily.com/search", json=payload, timeout=15)
        if r.status_code != 200:
            print("Search FAIL Tavily " + str(r.status_code) + ": " + r.text[:300], flush=True)
            # Fallback without news topic, some queries fail on news
            payload.pop("topic", None)
            payload.pop("time_range", None)
            r = requests.post("https://api.tavily.com/search", json=payload, timeout=15)
            if r.status_code != 200:
                print("Search FAIL Tavily retry " + str(r.status_code) + ": " + r.text[:300], flush=True)
                return ""
        data = r.json()
        results = data.get("results", [])
        if not results:
            print("Search: no results", flush=True)
            return ""
        # Prefer official and recent-looking sources first
        def score(item):
            url = (item.get("url") or "").lower()
            s = item.get("score") or 0
            if ".gov.za" in url or "gov.za" in url:
                s += 0.5
            if "sedfa.org.za" in url or "sassa.gov.za" in url or "sars.gov.za" in url:
                s += 0.5
            if "wikipedia.org" in url:
                s -= 0.2
            return s
        results = sorted(results, key=score, reverse=True)
        text = "SEARCH RESULTS (use only these for current facts, cite source name, prefer newest and official):\n"
        for i, item in enumerate(results, 1):
            title = (item.get("title") or "")[:180]
            url = item.get("url") or ""
            content = (item.get("content") or "")[:1200]
            published = item.get("published_date") or ""
            text += str(i) + ". " + title + "\nSource: " + url + "\n"
            if published:
                text += "Published: " + str(published) + "\n"
            text += content + "\n\n"
        print("Search OK: " + str(len(results)) + " results", flush=True)
        return text
    except Exception as e:
        print("Search FAIL: " + str(e), flush=True)
        return ""
