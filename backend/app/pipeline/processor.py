from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.models import ProcessedItem, RawIngestion


def _safe_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def parse_github_repo(raw: dict[str, Any], recorded_at: datetime) -> list[dict[str, Any]]:
    if "error" in raw:
        return []
    return [
        {
            "metric_type": "stars",
            "title": "GitHub Stars",
            "numeric_value": _safe_float(raw.get("stargazers_count")),
            "source_url": raw.get("html_url"),
        },
        {
            "metric_type": "open_issues",
            "title": "Open Issues",
            "numeric_value": _safe_float(raw.get("open_issues_count")),
            "source_url": raw.get("html_url"),
        },
    ]


def parse_pypi_downloads(raw: dict[str, Any], recorded_at: datetime) -> list[dict[str, Any]]:
    if "error" in raw:
        return []
    data = raw.get("data", {})
    last_week = data.get("last_week", 0)
    return [
        {
            "metric_type": "downloads_last_week",
            "title": "PyPI Downloads (Last Week)",
            "numeric_value": _safe_float(last_week),
            "source_url": f"https://pypistats.org/packages/{raw.get('package', 'unknown')}",
        }
    ]


def parse_hn_mentions(raw: dict[str, Any], recorded_at: datetime) -> list[dict[str, Any]]:
    if "error" in raw:
        return []
    hits = raw.get("hits", [])
    results = []
    for hit in hits[:5]:
        results.append(
            {
                "metric_type": "hn_points",
                "title": hit.get("title", "Untitled")[:500],
                "numeric_value": _safe_float(hit.get("points")),
                "source_url": hit.get("url")
                or f"https://news.ycombinator.com/item?id={hit.get('objectID')}",
            }
        )
    return results


def process_raw_ingestion(db: Session, raw_ingestion: RawIngestion) -> list[ProcessedItem]:
    provider = raw_ingestion.provider
    raw_payload = raw_ingestion.raw_payload
    recorded_at = raw_ingestion.fetched_at
    team = raw_ingestion.team
    org_id = team.org_id

    if provider == "github":
        parsed = parse_github_repo(raw_payload, recorded_at)
    elif provider == "pypi":
        parsed = parse_pypi_downloads(raw_payload, recorded_at)
    elif provider == "hackernews":
        parsed = parse_hn_mentions(raw_payload, recorded_at)
    else:
        return []

    processed_items = []
    for item in parsed:
        pi = ProcessedItem(
            raw_id=raw_ingestion.id,
            org_id=org_id,
            team_id=raw_ingestion.team_id,
            provider=provider,
            metric_type=item["metric_type"],
            title=item["title"],
            numeric_value=item["numeric_value"],
            source_url=item["source_url"],
            recorded_at=recorded_at,
        )
        db.add(pi)
        processed_items.append(pi)

    db.flush()
    return processed_items
