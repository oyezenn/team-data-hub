from datetime import datetime
from unittest.mock import MagicMock
from uuid import uuid4

import pytest

from app.models import Organisation, RawIngestion, Team
from app.pipeline.processor import (
    parse_github_repo,
    parse_hn_mentions,
    parse_pypi_downloads,
    process_raw_ingestion,
)


class TestParseGitHubRepo:
    def test_success_full_payload(self):
        raw = {
            "stargazers_count": 123,
            "open_issues_count": 45,
            "html_url": "https://github.com/fastapi/fastapi",
        }
        recorded_at = datetime(2024, 1, 15, 10, 0, 0)

        result = parse_github_repo(raw, recorded_at)

        assert len(result) == 2
        stars = next(r for r in result if r["metric_type"] == "stars")
        issues = next(r for r in result if r["metric_type"] == "open_issues")

        assert stars["numeric_value"] == 123.0
        assert stars["title"] == "GitHub Stars"
        assert stars["source_url"] == "https://github.com/fastapi/fastapi"

        assert issues["numeric_value"] == 45.0
        assert issues["title"] == "Open Issues"

    def test_success_missing_optional_fields(self):
        raw = {"stargazers_count": 10}
        recorded_at = datetime.now()

        result = parse_github_repo(raw, recorded_at)

        assert len(result) == 2
        stars = next(r for r in result if r["metric_type"] == "stars")
        issues = next(r for r in result if r["metric_type"] == "open_issues")

        assert stars["numeric_value"] == 10.0
        assert issues["numeric_value"] == 0.0
        assert stars["source_url"] is None
        assert issues["source_url"] is None

    def test_error_payload_returns_empty(self):
        raw = {"error": "http_404", "url": "https://api.github.com/repos/x/y"}
        recorded_at = datetime.now()

        result = parse_github_repo(raw, recorded_at)

        assert result == []

    def test_timeout_error_returns_empty(self):
        raw = {"error": "timeout", "url": "https://api.github.com/repos/x/y"}
        recorded_at = datetime.now()

        result = parse_github_repo(raw, recorded_at)

        assert result == []

    def test_zero_values(self):
        raw = {"stargazers_count": 0, "open_issues_count": 0}
        recorded_at = datetime.now()

        result = parse_github_repo(raw, recorded_at)

        assert len(result) == 2
        assert all(r["numeric_value"] == 0.0 for r in result)


class TestParsePyPIDownloads:
    def test_success_full_payload(self):
        raw = {
            "package": "fastapi",
            "data": {"last_week": 98765, "last_month": 400000},
        }
        recorded_at = datetime.now()

        result = parse_pypi_downloads(raw, recorded_at)

        assert len(result) == 1
        assert result[0]["metric_type"] == "downloads_last_week"
        assert result[0]["numeric_value"] == 98765.0
        assert result[0]["title"] == "PyPI Downloads (Last Week)"
        assert "fastapi" in result[0]["source_url"]

    def test_success_missing_data(self):
        raw = {"package": "unknown"}
        recorded_at = datetime.now()

        result = parse_pypi_downloads(raw, recorded_at)

        assert len(result) == 1
        assert result[0]["numeric_value"] == 0.0

    def test_error_payload_returns_empty(self):
        raw = {"error": "http_404", "detail": "Package not found"}
        recorded_at = datetime.now()

        result = parse_pypi_downloads(raw, recorded_at)

        assert result == []

    def test_zero_downloads(self):
        raw = {"package": "new-package", "data": {"last_week": 0}}
        recorded_at = datetime.now()

        result = parse_pypi_downloads(raw, recorded_at)

        assert result[0]["numeric_value"] == 0.0


class TestParseHNMentions:
    def test_success_multiple_hits(self):
        raw = {
            "hits": [
                {
                    "title": "FastAPI 0.100 Released",
                    "points": 200,
                    "url": "https://example.com/1",
                    "objectID": "1",
                },
                {"title": "Pydantic v2 Migration", "points": 150, "objectID": "2"},
                {
                    "title": "Third Story",
                    "points": 50,
                    "url": "https://example.com/3",
                    "objectID": "3",
                },
            ]
        }
        recorded_at = datetime.now()

        result = parse_hn_mentions(raw, recorded_at)

        assert len(result) == 3
        assert all(r["metric_type"] == "hn_points" for r in result)
        assert result[0]["numeric_value"] == 200.0
        assert result[1]["numeric_value"] == 150.0
        assert result[2]["numeric_value"] == 50.0
        assert result[1]["source_url"] == "https://news.ycombinator.com/item?id=2"

    def test_truncates_long_titles(self):
        raw = {"hits": [{"title": "A" * 600, "points": 10, "objectID": "1"}]}
        recorded_at = datetime.now()

        result = parse_hn_mentions(raw, recorded_at)

        assert len(result[0]["title"]) == 500

    def test_empty_hits(self):
        raw = {"hits": []}
        recorded_at = datetime.now()

        result = parse_hn_mentions(raw, recorded_at)

        assert result == []

    def test_error_payload_returns_empty(self):
        raw = {"error": "timeout", "url": "https://hn.algolia.com/..."}
        recorded_at = datetime.now()

        result = parse_hn_mentions(raw, recorded_at)

        assert result == []

    def test_missing_fields_in_hit(self):
        raw = {"hits": [{"objectID": "1"}]}
        recorded_at = datetime.now()

        result = parse_hn_mentions(raw, recorded_at)

        assert len(result) == 1
        assert result[0]["title"] == "Untitled"
        assert result[0]["numeric_value"] == 0.0


class TestProcessRawIngestion:
    @pytest.fixture
    def mock_db(self):
        return MagicMock()

    @pytest.fixture
    def sample_team(self):
        org = Organisation(id=uuid4(), name="Test Org")
        team = Team(id=uuid4(), org_id=org.id, name="Test Team")
        team.organisation = org
        return team

    @pytest.fixture
    def sample_raw_ingestion(self, sample_team):
        return RawIngestion(
            id=uuid4(),
            provider="github",
            team_id=sample_team.id,
            status="success",
            raw_payload={"stargazers_count": 50, "open_issues_count": 3},
            team=sample_team,
            fetched_at=datetime(2024, 1, 15, 10, 0, 0),
        )

    def test_process_github_creates_two_items(self, mock_db, sample_raw_ingestion):
        mock_db.flush = MagicMock()

        result = process_raw_ingestion(mock_db, sample_raw_ingestion)

        assert len(result) == 2
        assert result[0].metric_type == "stars"
        assert result[0].numeric_value == 50.0
        assert result[1].metric_type == "open_issues"
        assert result[1].numeric_value == 3.0
        assert mock_db.add.call_count == 2
        mock_db.flush.assert_called_once()

    def test_process_pypi_creates_one_item(self, mock_db, sample_team):
        raw_ingestion = RawIngestion(
            id=uuid4(),
            provider="pypi",
            team_id=sample_team.id,
            status="success",
            raw_payload={"package": "fastapi", "data": {"last_week": 10000}},
            team=sample_team,
            fetched_at=datetime.now(),
        )

        result = process_raw_ingestion(mock_db, raw_ingestion)

        assert len(result) == 1
        assert result[0].metric_type == "downloads_last_week"
        assert result[0].numeric_value == 10000.0

    def test_process_hn_creates_up_to_five_items(self, mock_db, sample_team):
        hits = [{"title": f"Story {i}", "points": i * 10, "objectID": str(i)} for i in range(7)]
        raw_ingestion = RawIngestion(
            id=uuid4(),
            provider="hackernews",
            team_id=sample_team.id,
            status="success",
            raw_payload={"hits": hits},
            team=sample_team,
            fetched_at=datetime.now(),
        )

        result = process_raw_ingestion(mock_db, raw_ingestion)

        assert len(result) == 5
        assert all(r.metric_type == "hn_points" for r in result)

    def test_error_payload_creates_no_items(self, mock_db, sample_raw_ingestion):
        sample_raw_ingestion.raw_payload = {"error": "http_404"}

        result = process_raw_ingestion(mock_db, sample_raw_ingestion)

        assert result == []
        mock_db.add.assert_not_called()

    def test_unknown_provider_creates_no_items(self, mock_db, sample_team):
        raw_ingestion = RawIngestion(
            id=uuid4(),
            provider="unknown",
            team_id=sample_team.id,
            status="success",
            raw_payload={},
            team=sample_team,
            fetched_at=datetime.now(),
        )

        result = process_raw_ingestion(mock_db, raw_ingestion)

        assert result == []

    def test_sets_correct_foreign_keys(self, mock_db, sample_raw_ingestion, sample_team):
        result = process_raw_ingestion(mock_db, sample_raw_ingestion)

        item = result[0]
        assert item.raw_id == sample_raw_ingestion.id
        assert item.org_id == sample_team.org_id
        assert item.team_id == sample_team.id
        assert item.provider == "github"
        assert item.recorded_at == sample_raw_ingestion.fetched_at

    def test_corrupted_payload_with_partial_data(self, mock_db, sample_team):
        raw_ingestion = RawIngestion(
            id=uuid4(),
            provider="github",
            team_id=sample_team.id,
            status="success",
            raw_payload={"stargazers_count": "not_a_number", "open_issues_count": 5},
            team=sample_team,
            fetched_at=datetime.now(),
        )

        result = process_raw_ingestion(mock_db, raw_ingestion)

        assert len(result) == 2
        stars = next(r for r in result if r.metric_type == "stars")
        assert stars.numeric_value == 0.0
