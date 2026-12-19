import uuid
from typing import Any

from sqlalchemy.orm import Session

from app.models import RawIngestion


def save_raw_ingestion(
    db: Session,
    provider: str,
    team_id: uuid.UUID,
    status: str,
    raw_payload: dict[str, Any],
) -> RawIngestion:
    ingestion = RawIngestion(
        provider=provider,
        team_id=team_id,
        status=status,
        raw_payload=raw_payload,
    )
    db.add(ingestion)
    db.flush()
    return ingestion
