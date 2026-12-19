from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

from app.pipeline.fetchers import (
    _safe_get,
    fetch_github_repo,
    fetch_hn_mentions,
    fetch_pypi_downloads,
)


class TestSafeGet:
    @pytest.mark.asyncio
    async def test_success(self):
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.return_value = {"key": "value"}
        mock_response.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_response

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result == {"key": "value"}

    @pytest.mark.asyncio
    async def test_timeout(self):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.TimeoutException("Timeout")

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result == {"error": "timeout", "url": "https://api.example.com"}

    @pytest.mark.asyncio
    async def test_http_429_rate_limit(self):
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_response.text = "Rate limit exceeded"
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "429 Too Many Requests", request=MagicMock(), response=mock_response
        )

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result["error"] == "http_429"
        assert "Rate limit exceeded" in result["detail"]

    @pytest.mark.asyncio
    async def test_http_404(self):
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.text = "Not Found"
        mock_client.get.side_effect = httpx.HTTPStatusError(
            "404 Not Found", request=MagicMock(), response=mock_response
        )

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result["error"] == "http_404"

    @pytest.mark.asyncio
    async def test_request_error(self):
        mock_client = AsyncMock()
        mock_client.get.side_effect = httpx.RequestError("Connection failed")

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result["error"] == "request_error"
        assert "Connection failed" in result["detail"]

    @pytest.mark.asyncio
    async def test_invalid_json(self):
        mock_client = AsyncMock()
        mock_response = MagicMock()
        mock_response.json.side_effect = ValueError("Invalid JSON")
        mock_response.raise_for_status = MagicMock()
        mock_client.get.return_value = mock_response

        result = await _safe_get(mock_client, "https://api.example.com")
        assert result["error"] == "invalid_json"


class TestFetchGitHubRepo:
    @pytest.mark.asyncio
    async def test_success(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "stargazers_count": 42,
                "open_issues_count": 7,
                "html_url": "https://github.com/owner/repo",
            }
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_github_repo("owner/repo")

            assert result["stargazers_count"] == 42
            assert result["open_issues_count"] == 7
            mock_client.get.assert_called_once()
            call_args = mock_client.get.call_args
            assert call_args[0][0] == "https://api.github.com/repos/owner/repo"
            assert call_args[1]["headers"]["Accept"] == "application/vnd.github+json"

    @pytest.mark.asyncio
    async def test_success_with_token(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            with patch("app.pipeline.fetchers.settings") as mock_settings:
                mock_settings.github_token = "ghp_test_token"
                mock_client = AsyncMock()
                mock_client_class.return_value.__aenter__.return_value = mock_client
                mock_response = MagicMock()
                mock_response.json.return_value = {"stargazers_count": 100}
                mock_response.raise_for_status = MagicMock()
                mock_client.get.return_value = mock_response

                result = await fetch_github_repo("owner/repo")

                call_args = mock_client.get.call_args
                assert call_args[1]["headers"]["Authorization"] == "Bearer ghp_test_token"

    @pytest.mark.asyncio
    async def test_timeout(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.side_effect = httpx.TimeoutException("Timeout")

            result = await fetch_github_repo("owner/repo")

            assert result == {"error": "timeout", "url": "https://api.github.com/repos/owner/repo"}

    @pytest.mark.asyncio
    async def test_rate_limit_429(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.status_code = 429
            mock_response.text = "API rate limit exceeded"
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "429", request=MagicMock(), response=mock_response
            )

            result = await fetch_github_repo("owner/repo")

            assert result["error"] == "http_429"
            assert "rate limit" in result["detail"].lower()

    @pytest.mark.asyncio
    async def test_not_found_404(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_response.text = "Not Found"
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "404", request=MagicMock(), response=mock_response
            )

            result = await fetch_github_repo("owner/nonexistent")

            assert result["error"] == "http_404"


class TestFetchPyPIDownloads:
    @pytest.mark.asyncio
    async def test_success(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "package": "fastapi",
                "data": {"last_week": 123456, "last_month": 500000},
            }
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_pypi_downloads("fastapi")

            assert result["data"]["last_week"] == 123456
            call_args = mock_client.get.call_args
            assert "pypistats.org/api/packages/fastapi/recent" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_special_characters_in_package_name(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.return_value = {"data": {"last_week": 100}}
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_pypi_downloads("my-package")

            call_args = mock_client.get.call_args
            assert "my-package" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_timeout(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.side_effect = httpx.TimeoutException("Timeout")

            result = await fetch_pypi_downloads("nonexistent")

            assert result["error"] == "timeout"

    @pytest.mark.asyncio
    async def test_package_not_found_404(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.status_code = 404
            mock_response.text = "Package not found"
            mock_client.get.side_effect = httpx.HTTPStatusError(
                "404", request=MagicMock(), response=mock_response
            )

            result = await fetch_pypi_downloads("nonexistent-package-xyz")

            assert result["error"] == "http_404"


class TestFetchHNMentions:
    @pytest.mark.asyncio
    async def test_success(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.return_value = {
                "hits": [
                    {
                        "title": "FastAPI Release",
                        "points": 150,
                        "url": "https://example.com",
                        "objectID": "123",
                    },
                    {"title": "Another Story", "points": 75, "objectID": "456"},
                ]
            }
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_hn_mentions("FastAPI")

            assert len(result["hits"]) == 2
            assert result["hits"][0]["points"] == 150
            call_args = mock_client.get.call_args
            assert "hn.algolia.com/api/v1/search" in call_args[0][0]
            assert "query=FastAPI" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_special_characters_in_keyword(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.return_value = {"hits": []}
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_hn_mentions("C++")

            call_args = mock_client.get.call_args
            assert "C%2B%2B" in call_args[0][0] or "C++" in call_args[0][0]

    @pytest.mark.asyncio
    async def test_timeout(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_client.get.side_effect = httpx.TimeoutException("Timeout")

            result = await fetch_hn_mentions("test")

            assert result["error"] == "timeout"

    @pytest.mark.asyncio
    async def test_malformed_json(self):
        with patch("app.pipeline.fetchers.httpx.AsyncClient") as mock_client_class:
            mock_client = AsyncMock()
            mock_client_class.return_value.__aenter__.return_value = mock_client
            mock_response = MagicMock()
            mock_response.json.side_effect = ValueError("Invalid JSON")
            mock_response.raise_for_status = MagicMock()
            mock_client.get.return_value = mock_response

            result = await fetch_hn_mentions("test")

            assert result["error"] == "invalid_json"
