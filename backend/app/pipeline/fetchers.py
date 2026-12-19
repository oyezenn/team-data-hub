from typing import Any
from urllib.parse import quote

import httpx

from app.config import settings

TIMEOUT = httpx.Timeout(10.0, connect=5.0)


async def _safe_get(
    client: httpx.AsyncClient, url: str, headers: dict | None = None
) -> dict[str, Any]:
    try:
        response = await client.get(url, headers=headers)
        response.raise_for_status()
        return response.json()
    except httpx.TimeoutException:
        return {"error": "timeout", "url": url}
    except httpx.HTTPStatusError as e:
        return {
            "error": f"http_{e.response.status_code}",
            "url": url,
            "detail": e.response.text[:500],
        }
    except httpx.RequestError as e:
        return {"error": "request_error", "url": url, "detail": str(e)[:500]}
    except ValueError:
        return {"error": "invalid_json", "url": url}


async def fetch_github_repo(repo: str) -> dict[str, Any]:
    url = f"https://api.github.com/repos/{repo}"
    headers = {"Accept": "application/vnd.github+json"}
    if settings.github_token:
        headers["Authorization"] = f"Bearer {settings.github_token}"
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        return await _safe_get(client, url, headers)


async def fetch_pypi_downloads(package: str) -> dict[str, Any]:
    url = f"https://pypistats.org/api/packages/{quote(package)}/recent"
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        return await _safe_get(client, url)


async def fetch_hn_mentions(keyword: str) -> dict[str, Any]:
    url = f"https://hn.algolia.com/api/v1/search?query={quote(keyword)}&tags=story&hitsPerPage=5"
    async with httpx.AsyncClient(timeout=TIMEOUT) as client:
        return await _safe_get(client, url)
