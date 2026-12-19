from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import RedirectResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.auth import (
    SessionData,
    clear_session_cookie,
    demo_login,
    get_current_user,
    get_google_oauth_client,
    parse_session_cookie,
    set_session_cookie,
    settings,
)
from app.database import get_db
from app.models import User

router = APIRouter(prefix="/api/auth", tags=["auth"])


class DemoLoginRequest(BaseModel):
    email: str


@router.post("/demo-login")
async def demo_login_endpoint(
    request: DemoLoginRequest,
    response: Response,
    db: Session = Depends(get_db),
):
    if not settings.enable_demo_auth:
        raise HTTPException(status_code=403, detail="Demo auth disabled")

    user = await demo_login(request.email, db)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid demo account")

    session = SessionData(
        user_id=str(user.id),
        email=user.email,
        role=user.role,
        org_id=str(user.org_id),
        team_id=str(user.team_id) if user.team_id else None,
    )
    set_session_cookie(response, session)
    return {
        "user": {
            "id": str(user.id),
            "email": user.email,
            "role": user.role,
            "full_name": user.full_name,
        }
    }


@router.get("/me")
async def get_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    org_name = None
    team_name = None

    if user.org_id:
        from sqlalchemy import select
        from app.models import Organisation

        org = db.scalar(select(Organisation.name).where(Organisation.id == user.org_id))
        org_name = org

    if user.team_id:
        from app.models import Team

        team = db.scalar(select(Team.name).where(Team.id == user.team_id))
        team_name = team
    elif user.role == "Admin" and user.org_id:
        # Admin without team: fall back to first team in org
        from app.models import Team

        team = db.scalar(select(Team.name).where(Team.org_id == user.org_id).order_by(Team.name))
        team_name = team

    return {
        "id": str(user.id),
        "email": user.email,
        "full_name": user.full_name,
        "role": user.role,
        "org_id": str(user.org_id),
        "team_id": str(user.team_id) if user.team_id else None,
        "org_name": org_name,
        "team_name": team_name,
    }


@router.post("/logout")
async def logout(response: Response):
    clear_session_cookie(response)
    return {"message": "Logged out"}


@router.get("/google/login")
async def google_login(request: Request):
    client = await get_google_oauth_client()
    if not client:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    redirect_uri = f"{request.base_url}api/auth/google/callback"
    auth_url = client.create_authorization_url(
        "https://accounts.google.com/o/oauth2/v2/auth",
        redirect_uri=redirect_uri,
        scope="openid email profile",
    )[0]
    return RedirectResponse(auth_url)


@router.get("/google/callback")
async def google_callback(request: Request, response: Response, db: Session = Depends(get_db)):
    client = await get_google_oauth_client()
    if not client:
        raise HTTPException(status_code=503, detail="Google OAuth not configured")

    try:
        token = await client.fetch_token(
            "https://oauth2.googleapis.com/token",
            authorization_response=str(request.url),
        )
        user_info = await client.get("https://www.googleapis.com/oauth2/v3/userinfo")
        user_data = user_info.json()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"OAuth failed: {e!s}")

    email = user_data.get("email")
    if not email:
        raise HTTPException(status_code=400, detail="Email not provided by Google")

    user = db.query(User).filter(User.email == email).first()
    if not user:
        raise HTTPException(status_code=403, detail="User not registered. Contact admin.")

    session = SessionData(
        user_id=str(user.id),
        email=user.email,
        role=user.role,
        org_id=str(user.org_id),
        team_id=str(user.team_id) if user.team_id else None,
    )
    set_session_cookie(response, session)

    frontend_url = request.base_url._url.replace("api/auth/google/callback", "")
    return RedirectResponse(f"{frontend_url}dashboard")


@router.get("/session")
async def check_session(request: Request):
    cookie = request.cookies.get("tdh_session")
    if not cookie:
        return {"authenticated": False}

    session = parse_session_cookie(cookie)
    if not session:
        return {"authenticated": False}

    return {"authenticated": True, "user": session.to_dict()}
