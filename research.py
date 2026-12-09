# research.py - Anorld Research v2.3 - Real Links Only, Never Invent
import requests

def _format_authors(authors):
    try:
        names = []
        for a in authors[:2]:
            if isinstance(a, dict):
                names.append(a.get("name", ""))
            else:
                names.append(str(a))
        return ", ".join([n for n in names if n])
    except:
        return ""

def _search_semantic_scholar(query):
    try:
        r = requests.get(
            "https://api.semanticscholar.org/graph/v1/paper/search",
            params={"query": query, "limit": 2, "fields": "title,abstract,year,authors,url"},
            timeout=8
        )
        data = r.json().get("data", [])
        out = ""
        for p in data:
            title = p.get("title") or ""
            year = p.get("year") or ""
            authors = _format_authors(p.get("authors", []))
            url = p.get("url") or ""
            abstract = (p.get("abstract") or "")[:200]
            out += f"- {title} ({year}) by {authors} - {url} | {abstract}\n"
        return out
    except:
        return ""

def _search_openalex(query):
    try:
        r = requests.get(
            "https://api.openalex.org/works",
            params={"search": query, "per-page": 2},
            timeout=8
        )
        results = r.json().get("results", [])
        out = ""
        for w in results:
            title = w.get("title") or ""
            doi = w.get("doi") or ""
            out += f"- {title} - {doi}\n"
        return out
    except:
        return ""

def _search_crossref(query):
    try:
        r = requests.get(
            "https://api.crossref.org/works",
            params={"query": query, "rows": 2, "select": "title,DOI,author,published"},
            timeout=8
        )
        items = r.json().get("message", {}).get("items", [])
        out = ""
        for it in items:
            title = (it.get("title") or [""])[0]
            doi = it.get("DOI") or ""
            out += f"- {title} - https://doi.org/{doi}\n"
        return out
    except:
        return ""

def _search_pubmed(query):
    try:
        # Step 1: search IDs
        r = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            params={"db": "pubmed", "term": query, "retmax": 2, "retmode": "json"},
            timeout=8
        )
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return ""
        # Step 2: get summaries
        r2 = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
            params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
            timeout=8
        )
        result = r2.json().get("result", {})
        out = ""
        for pid in ids:
            info = result.get(pid, {})
            out += f"- {info.get('title', '')} - https://pubmed.ncbi.nlm.nih.gov/{pid}/\n"
        return out
    except:
        return ""

def search_research(query):
    # Skip research for greetings / tiny chats - saves time + credit
    if not query or len(query.split()) < 3:
        return ""
    if query.lower().strip() in ["hi", "hello", "sawubona", "thobela", "dumela", "hallo"]:
        return ""

    # Try in order: Semantic Scholar -> OpenAlex -> Crossref -> PubMed
    # First one with results wins - we never invent a link
    result = _search_semantic_scholar(query)
    if result:
        return f"Sources: Semantic Scholar\n{result}"

    result = _search_openalex(query)
    if result:
        return f"Sources: OpenAlex\n{result}"

    result = _search_crossref(query)
    if result:
        return f"Sources: Crossref\n{result}"

    result = _search_pubmed(query)
    if result:
        return f"Sources: PubMed\n{result}"

    return ""
