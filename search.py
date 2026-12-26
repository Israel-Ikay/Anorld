# Anorld AI - Live Web Search
# A product of PageIT CBC
import os
import requests

TAVILY_API_KEY = os.environ.get("TAVILY_API_KEY", "")

SEARCH_TRIGGERS = [
    "who is", "who's", "mayor", "premier", "minister", "councillor",
    "latest", "current", "currently", "today", "news", "elected",
    "price of", "when is", "results", "payment dates", "sassa dates",
    "president of", "leader of", "ceo of", "what happened",
]

def needs_search(message):
    low = (message or "").lower()
    return any(trigger in low for trigger in SEARCH_TRIGGERS)

def search_web(query, max_results=5):
    if not TAVILY_API_KEY:
        print("Search: OFF - no TAVILY_API_KEY, using facts.py fallback", flush=True)
        return ""
    try:
        print("Search: Tavily query: " + query[:120], flush=True)
        r = requests.post(
            "https://api.tavily.com/search",
            json={
                "api_key": TAVILY_API_KEY,
                "query": query + " South Africa",
                "search_depth": "basic",
                "max_results": max_results,
                "include_answer": False,
            },
            timeout=8,
        )
        if r.status_code != 200:
            print("Search FAIL Tavily " + str(r.status_code) + ": " + r.text[:200], flush=True)
            return ""
        data = r.json()
        results = data.get("results", [])
        if not results:
            print("Search: no results", flush=True)
            return ""
        text = "SEARCH RESULTS (use only these for current facts, cite source name):\n"
        for i, item in enumerate(results, 1):
            title = (item.get("title") or "")[:150]
            url = item.get("url") or ""
            content = (item.get("content") or "")[:600]
            text += str(i) + ". " + title + "\nSource: " + url + "\n" + content + "\n\n"
        print("Search OK: " + str(len(results)) + " results", flush=True)
        return text
    except Exception as e:
        print("Search FAIL: " + str(e), flush=True)
        return ""
