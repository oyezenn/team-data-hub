import json
import os
import uuid

from authlib.integrations.httpx_client import AsyncOAuth2Client
from fastapi import Depends, HTTPException, Request, Response, status
from itsdangerous import BadSignature, SignatureExpired, TimestampSigner
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models import Team, User

SESSION_COOKIE_NAME = "tdh_session"
SESSION_MAX_AGE = 60 * 60 * 24 * 7  # 7 days


class SessionData:
    def __init__(
        self, user_id: str, email: str, role: str, org_id: str, team_id: str | None = None
    ):
        self.user_id = user_id
        self.email = email
        self.role = role
        self.org_id = org_id
        self.team_id = team_id

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "email": self.email,
            "role": self.role,
            "org_id": self.org_id,
            "team_id": self.team_id,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "SessionData":
        return cls(
            user_id=data["user_id"],
            email=data["email"],
            role=data["role"],
            org_id=data["org_id"],
            team_id=data.get("team_id"),
        )


signer = TimestampSigner(settings.session_secret)


def create_session_cookie(session_data: SessionData) -> str:
    payload = json.dumps(session_data.to_dict(), separators=(",", ":"))
    return signer.sign(payload.encode()).decode()


def parse_session_cookie(cookie_value: str) -> SessionData | None:
    try:
        payload = signer.unsign(cookie_value.encode(), max_age=SESSION_MAX_AGE)
        data = json.loads(payload.decode())
        return SessionData.from_dict(data)
    except (BadSignature, SignatureExpired, json.JSONDecodeError, KeyError):
        return None


def set_session_cookie(response: Response, session_data: SessionData) -> None:
    cookie = create_session_cookie(session_data)
    response.set_cookie(
        key=SESSION_COOKIE_NAME,
        value=cookie,
        max_age=SESSION_MAX_AGE,
        httponly=True,
        secure=os.getenv("DEV_MODE", "false").lower() != "true",
        samesite="lax",
        path="/",
    )


def clear_session_cookie(response: Response) -> None:
    response.delete_cookie(
        SESSION_COOKIE_NAME,
        path="/",
        httponly=True,
        secure=os.getenv("DEV_MODE", "false").lower() != "true",
        samesite="lax",
    )


async def get_current_user(request: Request, db: Session = Depends(get_db)) -> User:
    cookie = request.cookies.get(SESSION_COOKIE_NAME)
    if not cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    session = parse_session_cookie(cookie)
    if not session:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired session"
        )

    user = db.query(User).filter(User.id == uuid.UUID(session.user_id)).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")

    return user


def require_role(*allowed_roles: str):
    def dependency(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
            )
        return user

    return dependency


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "Admin":
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Admin only")
    return user


def require_manager_or_admin(user: User = Depends(get_current_user)) -> User:
    if user.role not in ("Manager", "Admin"):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Manager or Admin only")
    return user


def require_team_access(
    team_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> User:
    if user.role == "Admin":
        team = db.query(Team).filter(Team.id == team_id).first()
        if team and team.org_id != user.org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Team not in your organisation"
            )
        return user
    elif user.role == "Manager":
        if user.team_id != team_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your team")
        return user
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions"
        )


def require_own_team_or_admin(
    team_id: uuid.UUID, user: User = Depends(get_current_user), db: Session = Depends(get_db)
) -> User:
    if user.role == "Admin":
        team = db.query(Team).filter(Team.id == team_id).first()
        if team and team.org_id != user.org_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN, detail="Team not in your organisation"
            )
        return user
    elif user.role == "Manager":
        if user.team_id != team_id:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Not your team")
        return user
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")


# Google OAuth
async def get_google_oauth_client() -> AsyncOAuth2Client | None:
    if not settings.google_client_id or not settings.google_client_secret:
        return None
    return AsyncOAuth2Client(
        client_id=settings.google_client_id,
        client_secret=settings.google_client_secret,
        redirect_uri=f"{os.getenv('BASE_URL', 'http://localhost:8000')}/api/auth/google/callback",
        scope="openid email profile",
    )


DEMO_USERS = {
    "admin@demo.local": {"role": "Admin", "team": "Backend Team"},
    "manager@demo.local": {"role": "Manager", "team": "Frontend Team"},
    "member@demo.local": {"role": "Member", "team": "Data Team"},
}


async def demo_login(email: str, db: Session) -> User | None:
    if not settings.enable_demo_auth:
        return None
    if email not in DEMO_USERS:
        return None

    user = db.query(User).filter(User.email == email).first()
    if not user:
        return None

    return user
