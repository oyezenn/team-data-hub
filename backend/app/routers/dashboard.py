import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import get_db
from app.models import ProcessedItem, Team, User

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("/items")
async def get_dashboard_items(
    team_id: uuid.UUID | None = Query(None),
    provider: str | None = Query(None),
    metric_type: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(ProcessedItem).filter(ProcessedItem.org_id == user.org_id)

    if user.role == "Member" or user.role == "Manager":
        if not user.team_id:
            return {"items": [], "total": 0}
        if team_id and team_id != user.team_id:
            raise HTTPException(status_code=403, detail="Cannot access other team's data")
        query = query.filter(ProcessedItem.team_id == user.team_id)
    elif user.role == "Admin":
        if team_id:
            team = db.query(Team).filter(Team.id == team_id, Team.org_id == user.org_id).first()
            if not team:
                raise HTTPException(status_code=404, detail="Team not found in your organisation")
            query = query.filter(ProcessedItem.team_id == team_id)

    if provider:
        query = query.filter(ProcessedItem.provider == provider)
    if metric_type:
        query = query.filter(ProcessedItem.metric_type == metric_type)

    total = query.count()
    items = query.order_by(ProcessedItem.recorded_at.desc()).offset(offset).limit(limit).all()

    return {
        "items": [
            {
                "id": str(item.id),
                "provider": item.provider,
                "metric_type": item.metric_type,
                "title": item.title,
                "numeric_value": item.numeric_value,
                "source_url": item.source_url,
                "recorded_at": item.recorded_at.isoformat(),
                "team_id": str(item.team_id),
            }
            for item in items
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/summary")
async def get_dashboard_summary(
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if user.role == "Member" or user.role == "Manager":
        if not user.team_id:
            return {"teams": []}
        team_ids = [user.team_id]
    else:
        teams = db.query(Team.id).filter(Team.org_id == user.org_id).all()
        team_ids = [t[0] for t in teams]

    if not team_ids:
        return {"teams": []}

    items = (
        db.query(ProcessedItem, Team.name)
        .join(Team, Team.id == ProcessedItem.team_id)
        .filter(ProcessedItem.team_id.in_(team_ids))
        .order_by(Team.name, ProcessedItem.provider, ProcessedItem.recorded_at.asc())
        .all()
    )

    teams_dict = {}
    provider_map: dict[tuple[str, str], dict] = {}
    for item, team_name in items:
        team_id = str(item.team_id)
        if team_id not in teams_dict:
            teams_dict[team_id] = {
                "team_id": team_id,
                "team_name": team_name,
                "providers": [],
            }
        key = (team_id, item.provider)
        if key not in provider_map:
            entry = {
                "provider": item.provider,
                "item_count": 0,
                "latest_recorded_at": None,
                "latest_metrics": {},
            }
            provider_map[key] = entry
            teams_dict[team_id]["providers"].append(entry)
        else:
            entry = provider_map[key]

        entry["item_count"] += 1
        if item.recorded_at and (
            entry["latest_recorded_at"] is None
            or item.recorded_at.isoformat() > entry["latest_recorded_at"]
        ):
            entry["latest_recorded_at"] = item.recorded_at.isoformat()
        if item.numeric_value is not None:
            entry["latest_metrics"][item.metric_type] = item.numeric_value

    return {"teams": list(teams_dict.values())}
