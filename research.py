# research.py - Anorld Research v3.0 - Real Links Only, Never Invent
import os
import requests

CONTACT = os.environ.get("RESEARCH_CONTACT_EMAIL", "")

def _format_authors(authors):
    try:
        names = []
        for a in authors[:3]:
            if isinstance(a, dict):
                names.append(a.get("name", ""))
            else:
                names.append(str(a))
        return ", ".join([n for n in names if n])
    except Exception:
        return ""

def needs_research(query):
    low = (query or "").lower()
    if len(low.split()) < 3:
        return False
    academic = [
        "research", "study", "studies", "paper", "journal", "thesis",
        "dissertation", "literature", "evidence", "clinical", "trial",
        "disease", "treatment", "medicine", "vaccine", "diabetes",
        "hypertension", "hiv", "tuberculosis", "cancer", "psychology",
        "climate change", "physics", "chemistry", "biology", "economics theory",
        "cite", "citation", "reference", "doi", "pubmed",
    ]
    return any(w in low for w in academic)

def _search_semantic_scholar(query):
    try:
        r = requests.get(
            "https://api.semanticscholar.org/graph/v1/paper/search",
            params={"query": query, "limit": 3, "fields": "title,abstract,year,authors,url"},
            timeout=8,
        )
        if r.status_code != 200:
            return ""
        out = ""
        for p in r.json().get("data", []):
            if not p.get("title") or not p.get("url"):
                continue
            out += "- " + str(p.get("title")) + " (" + str(p.get("year") or "") + ") by " + _format_authors(p.get("authors", [])) + "\n"
            out += "Source: " + str(p.get("url")) + "\n"
            if p.get("abstract"):
                out += str(p.get("abstract"))[:600] + "\n"
            out += "\n"
        return out
    except Exception as e:
        print("semantic scholar fail: " + str(e), flush=True)
        return ""

def _search_openalex(query):
    try:
        params = {"search": query, "per-page": 3}
        if CONTACT:
            params["mailto"] = CONTACT
        r = requests.get("https://api.openalex.org/works", params=params, timeout=8)
        if r.status_code != 200:
            return ""
        out = ""
        for w in r.json().get("results", []):
            title = w.get("title") or ""
            doi = w.get("doi") or ""
            url = doi or w.get("id") or ""
            if not title or not url:
                continue
            out += "- " + str(title) + " (" + str(w.get("publication_year") or "") + ")\nSource: " + str(url) + "\n\n"
        return out
    except Exception as e:
        print("openalex fail: " + str(e), flush=True)
        return ""

def _search_crossref(query):
    try:
        params = {"query": query, "rows": 3, "select": "title,DOI,author,published"}
        if CONTACT:
            params["mailto"] = CONTACT
        r = requests.get("https://api.crossref.org/works", params=params, timeout=8)
        if r.status_code != 200:
            return ""
        out = ""
        for it in r.json().get("message", {}).get("items", []):
            title = (it.get("title") or [""])[0]
            doi = it.get("DOI") or ""
            if not title or not doi:
                continue
            authors = _format_authors(it.get("author", []))
            out += "- " + str(title) + (" by " + authors if authors else "") + "\nSource: https://doi.org/" + str(doi) + "\n\n"
        return out
    except Exception as e:
        print("crossref fail: " + str(e), flush=True)
        return ""

def _search_pubmed(query):
    try:
        r = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi",
            params={"db": "pubmed", "term": query, "retmax": 3, "retmode": "json"},
            timeout=8,
        )
        if r.status_code != 200:
            return ""
        ids = r.json().get("esearchresult", {}).get("idlist", [])
        if not ids:
            return ""
        r2 = requests.get(
            "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi",
            params={"db": "pubmed", "id": ",".join(ids), "retmode": "json"},
            timeout=8,
        )
        if r2.status_code != 200:
            return ""
        result = r2.json().get("result", {})
        out = ""
        for pid in ids:
            info = result.get(pid, {})
            if not info.get("title"):
                continue
            out += "- " + str(info.get("title")) + "\nSource: https://pubmed.ncbi.nlm.nih.gov/" + str(pid) + "/\n\n"
        return out
    except Exception as e:
        print("pubmed fail: " + str(e), flush=True)
        return ""

def search_research(query):
    if not needs_research(query):
        return ""
    parts = []
    for name, fn in [
        ("Semantic Scholar", _search_semantic_scholar),
        ("OpenAlex", _search_openalex),
        ("Crossref", _search_crossref),
        ("PubMed", _search_pubmed),
    ]:
        result = fn(query)
        if result:
            parts.append("Sources: " + name + "\n" + result)
        if len(parts) >= 2:
            break
    if not parts:
        return ""
    return "RESEARCH SOURCES - real links only, cite them, do not invent findings beyond abstracts shown:\n\n" + "\n".join(parts)
