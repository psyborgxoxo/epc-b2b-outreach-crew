import json
from pathlib import Path
import httpx
from src.config import MAX_ENRICHMENT_CHARS, TAVILY_API_KEY

CACHE_FILE = Path("enrichment_cache.json")


def _load_cache() -> dict[str, str]:
    if CACHE_FILE.exists():
        try:
            return json.loads(CACHE_FILE.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def _save_cache(cache: dict[str, str]) -> None:
    CACHE_FILE.write_text(json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")


def truncate_text(text: str, max_chars: int = MAX_ENRICHMENT_CHARS) -> str:
    cleaned = "\n".join(line.strip() for line in text.splitlines() if line.strip())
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

    cache = _load_cache()
    cache_key = f"{company.lower().strip()}::{region.lower().strip()}"
    if cache_key in cache:
        return cache[cache_key]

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
            parts.append(f"Summary:\n{data['answer'].strip()}")

        sources = [
            f"- {item.get('title', '').strip()} ({item.get('url', '').strip()})"
            for item in data.get("results", [])
            if item.get("title")
        ]
        if sources:
            parts.append("Sources:\n" + "\n".join(sources))

        enriched = truncate_text("\n\n".join(parts)) if parts else truncate_text(fallback_signal)
        cache[cache_key] = enriched
        _save_cache(cache)
        return enriched
    except Exception as exc:
        print(f"  -> Live web enrichment skipped ({exc}); using CSV signal.")
        return truncate_text(fallback_signal)