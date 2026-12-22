"""Keep tests independent while preserving rate-limit behaviour within each test."""
import pytest

from app.core import ratelimit


@pytest.fixture(autouse=True)
def reset_rate_limit_buckets():
    # TestClient requests share one loopback IP across modules. Without clearing the
    # in-memory buckets, unrelated test cases consume the production signup quota.
    ratelimit._hits.clear()
    yield
    ratelimit._hits.clear()
