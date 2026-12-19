"""Database URLs from hosts are accepted exactly as they are handed out."""

import pytest

from app.core.db_url import normalize_database_url


@pytest.mark.parametrize(
    "given, expected",
    [
        (
            "postgresql://owner:pw@ep-cool-1.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require",
            "postgresql+asyncpg://owner:pw@ep-cool-1.eu-central-1.aws.neon.tech/neondb?ssl=require",
        ),
        ("postgres://u:p@host:5432/db", "postgresql+asyncpg://u:p@host:5432/db"),
        ("postgresql+asyncpg://u:p@host/db", "postgresql+asyncpg://u:p@host/db"),
        ("sqlite+aiosqlite:///./test.db", "sqlite+aiosqlite:///./test.db"),
    ],
)
def test_host_database_urls_become_asyncpg_urls(given, expected):
    assert normalize_database_url(given) == expected


def test_password_characters_survive():
    url = "postgresql://u:p%40ss%2Fword@host/db?sslmode=require"
    assert normalize_database_url(url) == "postgresql+asyncpg://u:p%40ss%2Fword@host/db?ssl=require"
