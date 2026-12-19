import os

import pytest

os.environ.setdefault("DATABASE_URL", "sqlite:///./test.db")
os.environ.setdefault("SESSION_SECRET", "test-secret-key-for-ci-testing-only-32chars")
os.environ.setdefault("ENABLE_DEMO_AUTH", "true")
os.environ.setdefault("GITHUB_TOKEN", "")
os.environ.setdefault("LLM_API_KEY", "")
os.environ.setdefault("SYNC_CRON_SECRET", "test-sync-secret")


@pytest.fixture(scope="session", autouse=True)
def setup_test_env():
    pass
