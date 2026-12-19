"""Turn the database URL a host hands out into one SQLAlchemy + asyncpg accept.

Hosts give libpq-style URLs such as Neon's

    postgresql://user:pass@ep-x.eu-central-1.aws.neon.tech/neondb?sslmode=require&channel_binding=require

asyncpg needs the ``postgresql+asyncpg`` driver, spells ``sslmode`` as ``ssl``
and does not know ``channel_binding``, so the URL can be pasted as given.
"""

from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

# libpq options asyncpg rejects as unknown keyword arguments.
_UNSUPPORTED = {"channel_binding", "gssencmode", "target_session_attrs"}


def normalize_database_url(url: str) -> str:
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            url = "postgresql+asyncpg://" + url[len(prefix):]
            break
    if not url.startswith("postgresql+asyncpg://"):
        return url

    parts = urlsplit(url)
    query = []
    for key, value in parse_qsl(parts.query, keep_blank_values=True):
        if key in _UNSUPPORTED:
            continue
        query.append(("ssl" if key == "sslmode" else key, value))
    return urlunsplit(parts._replace(query=urlencode(query)))
