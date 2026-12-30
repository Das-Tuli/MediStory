"""Medical reference lookup for doctors (PubMed E-utilities + MedlinePlus health topics).

Runs on the server only, so the optional NCBI API key never reaches the browser.
Set NCBI_API_KEY (and NCBI_EMAIL) in the environment to raise NCBI's rate limit; it works without them.
"""
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from html import unescape

EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
MEDLINEPLUS = "https://wsearch.nlm.nih.gov/ws/query"
TIMEOUT_SECONDS = 8
MAX_RESPONSE_BYTES = 1_000_000
MIN_QUERY, MAX_QUERY = 3, 200


class AssistError(Exception):
    """A problem we can show to the doctor (bad query, upstream down)."""


def clean_query(raw):
    query = re.sub(r"\s+", " ", (raw or "")).strip()
    if len(query) < MIN_QUERY:
        raise AssistError("Type at least 3 characters to search.")
    if len(query) > MAX_QUERY:
        raise AssistError("Search text is too long (200 characters maximum).")
    return query


def _fetch(url):
    request = urllib.request.Request(url, headers={"User-Agent": "MediStory/1.0 (educational project)"})
    try:
        with urllib.request.urlopen(request, timeout=TIMEOUT_SECONDS) as response:  # noqa: S310 (fixed https hosts)
            data = response.read(MAX_RESPONSE_BYTES + 1)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        raise AssistError("The medical reference service could not be reached. Please try again later.") from exc
    if len(data) > MAX_RESPONSE_BYTES:
        raise AssistError("The reference service returned too much data.")
    return data


def _ncbi_params(extra):
    params = {"tool": "medistory", "retmode": "json", **extra}
    if os.environ.get("NCBI_EMAIL"):
        params["email"] = os.environ["NCBI_EMAIL"]
    if os.environ.get("NCBI_API_KEY"):
        params["api_key"] = os.environ["NCBI_API_KEY"]
    return urllib.parse.urlencode(params)


# --------------------------------------------------------------------------
# PubMed
# --------------------------------------------------------------------------
def parse_pubmed_summary(payload):
    """Turn an esummary JSON document into a list of source dicts."""
    result = payload.get("result", {})
    sources = []
    for uid in result.get("uids", []):
        item = result.get(uid) or {}
        title = (item.get("title") or "").strip().rstrip(".")
        if not title:
            continue
        authors = [a.get("name", "") for a in item.get("authors", []) if a.get("name")]
        author_text = ", ".join(authors[:3]) + (" et al" if len(authors) > 3 else "")
        journal = item.get("source", "")
        year = (item.get("pubdate") or "")[:4]
        doi = next((i.get("value") for i in item.get("articleids", []) if i.get("idtype") == "doi"), "")
        pieces = [p for p in (author_text, title, journal, year) if p]
        citation = ". ".join(pieces) + f". PMID: {uid}." + (f" doi:{doi}" if doi else "")
        sources.append({
            "type": "PubMed",
            "title": title,
            "authors": author_text,
            "journal": journal,
            "year": year,
            "url": f"https://pubmed.ncbi.nlm.nih.gov/{uid}/",
            "citation": citation,
        })
    return sources


def search_pubmed(query, limit=5):
    search_url = f"{EUTILS}/esearch.fcgi?" + _ncbi_params({
        "db": "pubmed", "term": query + " AND hasabstract", "retmax": limit, "sort": "relevance",
    })
    ids = json.loads(_fetch(search_url)).get("esearchresult", {}).get("idlist", [])
    ids = [i for i in ids if i.isdigit()]
    if not ids:
        return []
    summary_url = f"{EUTILS}/esummary.fcgi?" + _ncbi_params({"db": "pubmed", "id": ",".join(ids)})
    return parse_pubmed_summary(json.loads(_fetch(summary_url)))


# --------------------------------------------------------------------------
# MedlinePlus (patient-friendly health topics)
# --------------------------------------------------------------------------
def _plain(text):
    return re.sub(r"\s+", " ", unescape(re.sub(r"<[^>]+>", "", text or ""))).strip()


def parse_medlineplus(xml_bytes, limit=3):
    try:
        root = ET.fromstring(xml_bytes)
    except ET.ParseError as exc:
        raise AssistError("The medical reference service sent an unreadable answer.") from exc
    sources = []
    for doc in root.iter("document"):
        url = doc.get("url", "")
        if not url.startswith("https://medlineplus.gov/"):
            continue
        fields = {c.get("name"): _plain("".join(c.itertext())) for c in doc.findall("content")}
        title = fields.get("title")
        if not title:
            continue
        summary = fields.get("FullSummary") or fields.get("snippet") or ""
        sources.append({
            "type": "MedlinePlus",
            "title": title,
            "authors": "National Library of Medicine",
            "journal": "MedlinePlus",
            "year": "",
            "url": url,
            "summary": summary[:400],
            "citation": f"{title}. MedlinePlus, National Library of Medicine. {url}",
        })
        if len(sources) >= limit:
            break
    return sources


def search_medlineplus(query, limit=3):
    url = MEDLINEPLUS + "?" + urllib.parse.urlencode({"db": "healthTopics", "term": query, "retmax": limit})
    return parse_medlineplus(_fetch(url), limit)


def find_sources(raw_query):
    query = clean_query(raw_query)
    results, failures = [], 0
    for search in (search_medlineplus, search_pubmed):
        try:
            results.extend(search(query))
        except AssistError:
            failures += 1
        except (ValueError, KeyError):
            failures += 1
    if failures == 2:
        raise AssistError("The medical reference services could not be reached. Please try again later.")
    return {"query": query, "sources": results}
