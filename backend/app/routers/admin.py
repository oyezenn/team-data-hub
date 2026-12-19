import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import (
    require_admin,
    require_own_team_or_admin,
)
from app.database import get_db
from app.models import RawIngestion, Team, User

router = APIRouter(prefix="/api", tags=["admin"])


class TeamCreate(BaseModel):
    name: str
    org_id: uuid.UUID
    tracked_repo: str | None = None
    tracked_package: str | None = None
    tracked_keyword: str | None = None


class TeamUpdate(BaseModel):
    name: str | None = None
    tracked_repo: str | None = None
    tracked_package: str | None = None
    tracked_keyword: str | None = None


class UserRoleUpdate(BaseModel):
    role: str


@router.post("/teams", status_code=status.HTTP_201_CREATED)
async def create_team(
    team_data: TeamCreate,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if team_data.org_id != user.org_id:
        raise HTTPException(status_code=403, detail="Cannot create team in another organisation")

    team = Team(
        org_id=team_data.org_id,
        name=team_data.name,
        tracked_repo=team_data.tracked_repo,
        tracked_package=team_data.tracked_package,
        tracked_keyword=team_data.tracked_keyword,
    )
    db.add(team)
    db.flush()
    return {"id": str(team.id), "name": team.name}


@router.put("/teams/{team_id}/sources")
async def update_team_sources(
    team_id: uuid.UUID,
    team_data: TeamUpdate,
    user: User = Depends(require_own_team_or_admin),
    db: Session = Depends(get_db),
):
    team = db.query(Team).filter(Team.id == team_id).first()
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")

    if team_data.name is not None:
        team.name = team_data.name
    if team_data.tracked_repo is not None:
        team.tracked_repo = team_data.tracked_repo
    if team_data.tracked_package is not None:
        team.tracked_package = team_data.tracked_package
    if team_data.tracked_keyword is not None:
        team.tracked_keyword = team_data.tracked_keyword

    db.flush()
    return {
        "id": str(team.id),
        "name": team.name,
        "tracked_repo": team.tracked_repo,
        "tracked_package": team.tracked_package,
        "tracked_keyword": team.tracked_keyword,
    }


@router.patch("/users/{user_id}/role")
async def update_user_role(
    user_id: uuid.UUID,
    role_data: UserRoleUpdate,
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    if role_data.role not in ("Admin", "Manager", "Member"):
        raise HTTPException(status_code=400, detail="Invalid role")

    target_user = db.query(User).filter(User.id == user_id, User.org_id == user.org_id).first()
    if not target_user:
        raise HTTPException(status_code=404, detail="User not found in your organisation")

    target_user.role = role_data.role
    db.flush()
    return {"id": str(target_user.id), "email": target_user.email, "role": target_user.role}


@router.get("/raw-logs")
async def get_raw_logs(
    team_id: uuid.UUID | None = Query(None),
    provider: str | None = Query(None),
    status: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    query = db.query(RawIngestion).join(Team).filter(Team.org_id == user.org_id)

    if team_id:
        team = db.query(Team).filter(Team.id == team_id, Team.org_id == user.org_id).first()
        if not team:
            raise HTTPException(status_code=404, detail="Team not found")
        query = query.filter(RawIngestion.team_id == team_id)

    if provider:
        query = query.filter(RawIngestion.provider == provider)
    if status:
        query = query.filter(RawIngestion.status == status)

    total = query.count()
    logs = query.order_by(RawIngestion.fetched_at.desc()).offset(offset).limit(limit).all()

    return {
        "logs": [
            {
                "id": str(log.id),
                "provider": log.provider,
                "team_id": str(log.team_id),
                "status": log.status,
                "raw_payload": log.raw_payload,
                "fetched_at": log.fetched_at.isoformat(),
            }
            for log in logs
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
    }


@router.get("/teams")
async def get_teams(
    user: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    """Get all teams in the admin's organisation."""
    teams = db.query(Team).filter(Team.org_id == user.org_id).order_by(Team.name).all()
    return {
        "teams": [
            {
                "id": str(team.id),
                "name": team.name,
                "tracked_repo": team.tracked_repo,
                "tracked_package": team.tracked_package,
                "tracked_keyword": team.tracked_keyword,
            }
            for team in teams
        ]
    }
