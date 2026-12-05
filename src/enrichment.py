import httpx
from src.config import MAX_ENRICHMENT_CHARS, TAVILY_API_KEY

_COMPANY_CACHE: dict[str, str] = {}


def truncate_text(text: str, max_chars: int = MAX_ENRICHMENT_CHARS) -> str:
    cleaned = " ".join(text.split())
    if len(cleaned) <= max_chars:
        return cleaned
    return cleaned[:max_chars].rsplit(" ", 1)[0] + "..."


def enrich_company_signal(
    company: str,
    region: str,
    fallback_signal: str,
    api_key: str | None = None,
) -> str:
    key = (api_key if api_key is not None else TAVILY_API_KEY).strip()
    if not key:
        return truncate_text(fallback_signal)

    cache_key = f"{company.lower().strip()}::{region.lower().strip()}"
    if cache_key in _COMPANY_CACHE:
        return _COMPANY_CACHE[cache_key]

    query = f'"{company}" Saudi Arabia EPC OR construction project OR tender OR turnaround 2026'
    try:
        resp = httpx.post(
            "https://api.tavily.com/search",
            json={
                "api_key": key,
                "query": query,
                "search_depth": "basic",
                "max_results": 3,
                "include_answer": True,
            },
            timeout=15.0,
        )
        resp.raise_for_status()
        data = resp.json()

        parts: list[str] = []
        if data.get("answer"):
            parts.append(f"Summary: {data['answer']}")
        for item in data.get("results", []):
            title = item.get("title", "").strip()
            content = item.get("content", "").strip()
            if title or content:
                parts.append(f"- {title}: {content}")

        enriched = truncate_text("\n".join(parts)) if parts else truncate_text(fallback_signal)
        _COMPANY_CACHE[cache_key] = enriched
        return enriched
    except Exception as exc:
        print(f"  -> Live web enrichment skipped ({exc}); using CSV signal.")
        return truncate_text(fallback_signal)