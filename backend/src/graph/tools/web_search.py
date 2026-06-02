from typing import List, Dict, Any
from langchain.tools import tool
import requests
import json
from src.config import settings


@tool
def web_search(query: str) -> Dict[str, Any]:
    """
    Search the web using BoCha API and return structured search results.
    Returns a dict with keys: 'query', 'results' (list of result objects).
    Each result has: title, snippet, site, url.
    Args:
        query: The query to search the web for.
    Returns:
        A dict with keys: 'query', 'results' (list of result objects).
        Each result has: title, snippet, site, url, siteIcon
    """
    url = "https://api.bocha.cn/v1/web-search"
    headers = {
        'Authorization': f'Bearer {settings.BOCHA_API_KEY}',
        'Content-Type': 'application/json'
    }
    payload = json.dumps({
        "query": query,
        "summary": True,
        "count": 10
    })

    response = requests.post(url, headers=headers, data=payload)
    response.raise_for_status()
    data = response.json()

    web_pages = data.get("data", {}).get("webPages", {}).get("value", [])

    results = []
    for page in web_pages:
        results.append({
            "title": page.get("name", "No title"),
            "snippet": page.get("summary") or page.get("snippet", ""),
            "siteIcon": page.get("siteIcon", ""),
            "site": page.get("siteName", ""),
            "url": page.get("url", "")
        })

    return {
        "query": query,
        "results": results
    }
