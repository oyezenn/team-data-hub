import uuid
from datetime import datetime, timezone

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings


def normalize_database_url(url: str) -> str:
    """Ensure PostgreSQL URLs use the installed psycopg v3 SQLAlchemy driver."""
    if url.startswith("postgres://"):
        return "postgresql+psycopg://" + url[len("postgres://") :]
    if url.startswith("postgresql://"):
        return "postgresql+psycopg://" + url[len("postgresql://") :]
    return url


engine = create_engine(
    normalize_database_url(settings.database_url),
    poolclass=NullPool,
    echo=False,
    future=True,
)

SessionLocal = sessionmaker(
    bind=engine,
    autocommit=False,
    autoflush=False,
    future=True,
)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def init_db():
    from app import models  # noqa: F401

    Base.metadata.create_all(bind=engine)


def seed_demo_data() -> bool:
    """Seed demo organisations, teams, and users once if the database is empty."""
    from app.models import Organisation, Team, User

    with SessionLocal() as db:
        if db.query(Organisation).first() is not None:
            return False

        acme_id = uuid.UUID("11111111-1111-1111-1111-111111111111")
        globex_id = uuid.UUID("22222222-2222-2222-2222-222222222222")
        backend_team_id = uuid.UUID("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa")
        frontend_team_id = uuid.UUID("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb")
        data_team_id = uuid.UUID("cccccccc-cccc-cccc-cccc-cccccccccccc")

        db.add_all(
            [
                Organisation(
                    id=acme_id,
                    name="Acme Corp",
                    created_at=datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
                ),
                Organisation(
                    id=globex_id,
                    name="Globex Inc",
                    created_at=datetime(2024, 2, 20, 10, 0, 0, tzinfo=timezone.utc),
                ),
            ]
        )
        db.flush()

        db.add_all(
            [
                Team(
                    id=backend_team_id,
                    org_id=acme_id,
                    name="Backend Team",
                    tracked_repo="fastapi/fastapi",
                    tracked_package="fastapi",
                    tracked_keyword="FastAPI",
                ),
                Team(
                    id=frontend_team_id,
                    org_id=acme_id,
                    name="Frontend Team",
                    tracked_repo="vercel/next.js",
                    tracked_package="next",
                    tracked_keyword="Next.js",
                ),
                Team(
                    id=data_team_id,
                    org_id=globex_id,
                    name="Data Team",
                    tracked_repo="pydantic/pydantic",
                    tracked_package="pydantic",
                    tracked_keyword="Pydantic",
                ),
            ]
        )
        db.flush()

        db.add_all(
            [
                User(
                    id=uuid.UUID("ffffffff-ffff-ffff-ffff-ffffffffffff"),
                    email="admin@demo.local",
                    full_name="Admin User",
                    role="Admin",
                    org_id=acme_id,
                    team_id=backend_team_id,
                    created_at=datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
                ),
                User(
                    id=uuid.UUID("eeeeeeee-eeee-eeee-eeee-eeeeeeeeeeee"),
                    email="manager@demo.local",
                    full_name="Manager User",
                    role="Manager",
                    org_id=acme_id,
                    team_id=frontend_team_id,
                    created_at=datetime(2024, 1, 15, 10, 0, 0, tzinfo=timezone.utc),
                ),
                User(
                    id=uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd"),
                    email="member@demo.local",
                    full_name="Member User",
                    role="Member",
                    org_id=globex_id,
                    team_id=data_team_id,
                    created_at=datetime(2024, 2, 20, 10, 0, 0, tzinfo=timezone.utc),
                ),
            ]
        )
        db.commit()
        return True
