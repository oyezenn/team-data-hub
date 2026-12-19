from datetime import datetime
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

TEST_DATABASE_URL = "sqlite:///:memory:"

test_engine = create_engine(
    TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(bind=test_engine, autocommit=False, autoflush=False)


@pytest.fixture(scope="function")
def db_session():
    from app.models import Base as AppBase

    AppBase.metadata.create_all(bind=test_engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        AppBase.metadata.drop_all(bind=test_engine)


@pytest.fixture(scope="function")
def app_with_db(db_session):
    from app.database import get_db
    from app.main import app

    def override_get_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = override_get_db
    yield app
    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def test_client(app_with_db):
    return TestClient(app_with_db)


def create_user(db, email, role, org_id, team_id=None):
    from app.models import User

    user = User(
        id=uuid4(),
        email=email,
        full_name=f"{role} User",
        role=role,
        org_id=org_id,
        team_id=team_id,
    )
    db.add(user)
    db.flush()
    return user


def create_org_team_user(db, role, team_name="Test Team"):
    from app.auth import SessionData, create_session_cookie
    from app.models import Organisation, Team

    org = Organisation(id=uuid4(), name="Test Org")
    team = Team(id=uuid4(), org_id=org.id, name=team_name, tracked_repo="test/repo")
    db.add_all([org, team])
    db.flush()

    user = create_user(db, f"{role.lower()}@test.com", role, org.id, team.id)
    db.commit()

    session_data = SessionData(
        user_id=str(user.id),
        email=user.email,
        role=user.role,
        org_id=str(org.id),
        team_id=str(team.id),
    )
    cookie = create_session_cookie(session_data)

    return cookie, user, org, team


def create_another_team(db, org_id, name="Another Team"):
    from app.models import Team

    team = Team(id=uuid4(), org_id=org_id, name=name, tracked_repo="other/repo")
    db.add(team)
    db.flush()
    return team


class TestMemberRBAC:
    def test_member_can_access_own_team_dashboard_items(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Member")
        test_client.cookies.set("tdh_session", cookie)

        from app.models import ProcessedItem

        item = ProcessedItem(
            id=uuid4(),
            raw_id=uuid4(),
            org_id=org.id,
            team_id=team.id,
            provider="github",
            metric_type="stars",
            title="Test",
            numeric_value=10.0,
            recorded_at=datetime.now(),
        )
        db_session.add(item)
        db_session.commit()

        response = test_client.get("/api/dashboard/items")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1

    def test_member_cannot_access_other_team_dashboard_items(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Member")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)
        db_session.commit()

        response = test_client.get(f"/api/dashboard/items?team_id={other_team.id}")
        assert response.status_code == 403

    def test_member_cannot_access_admin_endpoints(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Member")
        test_client.cookies.set("tdh_session", cookie)

        response = test_client.get("/api/raw-logs")
        assert response.status_code == 403

        response = test_client.post("/api/teams", json={"name": "New Team", "org_id": str(org.id)})
        assert response.status_code == 403

        response = test_client.put(
            f"/api/teams/{team.id}/sources", json={"tracked_repo": "new/repo"}
        )
        assert response.status_code == 403

    def test_member_cannot_sync_other_team(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Member")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)
        db_session.commit()

        response = test_client.post(f"/api/sync/team/{other_team.id}")
        assert response.status_code == 403


class TestManagerRBAC:
    def test_manager_can_access_own_team_dashboard(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Manager")
        test_client.cookies.set("tdh_session", cookie)

        from app.models import ProcessedItem

        item = ProcessedItem(
            id=uuid4(),
            raw_id=uuid4(),
            org_id=org.id,
            team_id=team.id,
            provider="github",
            metric_type="stars",
            title="Test",
            numeric_value=10.0,
            recorded_at=datetime.now(),
        )
        db_session.add(item)
        db_session.commit()

        response = test_client.get("/api/dashboard/items")
        assert response.status_code == 200

    def test_manager_can_update_own_team_sources(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Manager")
        test_client.cookies.set("tdh_session", cookie)

        response = test_client.put(
            f"/api/teams/{team.id}/sources",
            json={
                "tracked_repo": "updated/repo",
                "tracked_package": "updated-package",
                "tracked_keyword": "Updated Keyword",
            },
        )
        assert response.status_code == 200
        data = response.json()
        assert data["tracked_repo"] == "updated/repo"

    def test_manager_cannot_update_other_team_sources(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Manager")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)
        db_session.commit()

        response = test_client.put(
            f"/api/teams/{other_team.id}/sources", json={"tracked_repo": "hack/repo"}
        )
        assert response.status_code == 403

    def test_manager_can_sync_own_team(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Manager")
        test_client.cookies.set("tdh_session", cookie)

        from unittest.mock import patch

        with patch("app.routers.sync.run_sync_for_team") as mock_sync:
            mock_sync.return_value = {"github": {"status": "success"}}
            response = test_client.post(f"/api/sync/team/{team.id}")
            assert response.status_code == 200

    def test_manager_cannot_access_admin_endpoints(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Manager")
        test_client.cookies.set("tdh_session", cookie)

        response = test_client.get("/api/raw-logs")
        assert response.status_code == 403

        response = test_client.post("/api/teams", json={"name": "New Team", "org_id": str(org.id)})
        assert response.status_code == 403

        response = test_client.patch(f"/api/users/{user.id}/role", json={"role": "Admin"})
        assert response.status_code == 403


class TestAdminRBAC:
    def test_admin_can_access_all_teams_in_org(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)

        from app.models import ProcessedItem

        item1 = ProcessedItem(
            id=uuid4(),
            raw_id=uuid4(),
            org_id=org.id,
            team_id=team.id,
            provider="github",
            metric_type="stars",
            title="T1",
            numeric_value=1.0,
            recorded_at=datetime.now(),
        )
        item2 = ProcessedItem(
            id=uuid4(),
            raw_id=uuid4(),
            org_id=org.id,
            team_id=other_team.id,
            provider="pypi",
            metric_type="downloads",
            title="T2",
            numeric_value=2.0,
            recorded_at=datetime.now(),
        )
        db_session.add_all([item1, item2])
        db_session.commit()

        response = test_client.get("/api/dashboard/items")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 2

    def test_admin_can_filter_by_team(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)
        db_session.commit()

        response = test_client.get(f"/api/dashboard/items?team_id={other_team.id}")
        assert response.status_code == 200

    def test_admin_can_access_raw_logs(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        from app.models import RawIngestion

        log = RawIngestion(
            id=uuid4(),
            provider="github",
            team_id=team.id,
            status="success",
            raw_payload={},
            fetched_at=datetime.now(),
        )
        db_session.add(log)
        db_session.commit()

        response = test_client.get("/api/raw-logs")
        assert response.status_code == 200
        data = response.json()
        assert data["total"] == 1

    def test_admin_can_create_team(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)

        response = test_client.post(
            "/api/teams",
            json={
                "name": "New Team",
                "org_id": str(org.id),
            },
        )
        assert response.status_code == 201
        data = response.json()
        assert data["name"] == "New Team"

    def test_admin_cannot_create_team_in_other_org(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        other_org_id = uuid4()

        response = test_client.post(
            "/api/teams",
            json={
                "name": "Hack Team",
                "org_id": str(other_org_id),
            },
        )
        assert response.status_code == 403

    def test_admin_can_update_any_team_sources(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        other_team = create_another_team(db_session, org.id)
        db_session.commit()

        response = test_client.put(
            f"/api/teams/{other_team.id}/sources", json={"tracked_repo": "admin/repo"}
        )
        assert response.status_code == 200

    def test_admin_can_update_user_role(self, test_client, db_session):
        cookie, user, org, team = create_org_team_user(db_session, "Admin")
        test_client.cookies.set("tdh_session", cookie)
        target_user = create_user(db_session, "target@test.com", "Member", org.id, team.id)
        db_session.commit()

        response = test_client.patch(f"/api/users/{target_user.id}/role", json={"role": "Manager"})
        assert response.status_code == 200
        data = response.json()
        assert data["role"] == "Manager"


class TestAuthentication:
    def test_unauthenticated_requests_rejected(self, test_client):
        from app.main import app
        from fastapi.testclient import TestClient

        client = TestClient(app)

        response = test_client.get("/api/dashboard/items")
        assert response.status_code == 401

        response = test_client.get("/api/auth/me")
        assert response.status_code == 401

    def test_invalid_session_rejected(self, test_client):
        from app.main import app
        from fastapi.testclient import TestClient

        client = TestClient(app)
        client.cookies.set("tdh_session", "invalid.cookie.value")

        response = test_client.get("/api/auth/me")
        assert response.status_code == 401
