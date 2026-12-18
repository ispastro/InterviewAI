"""Checks for URLs that users ask the server to call.

A user can point the platform at their own OpenAI-compatible endpoint. Without
a check, that turns the server into a proxy into its own network (server-side
request forgery): cloud metadata at 169.254.169.254, the database, Redis.
Every address the host name resolves to must be on the public internet, unless
ALLOW_PRIVATE_AI_ENDPOINTS is set for a self-hosted install.

The check runs when a credential is saved and again before each use. Redirects
are never followed by the provider clients, so a public host cannot bounce a
request inwards. One gap remains: a host whose DNS answer changes between the
check and the request (DNS rebinding). Deployments that care should also block
private ranges at the network edge.
"""

import asyncio
import ipaddress
import socket
from typing import Iterable
from urllib.parse import urlsplit, urlunsplit

from app.core.exceptions import ValidationError


def _is_public(address: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(address, ipaddress.IPv6Address) and address.ipv4_mapped:
        address = address.ipv4_mapped
    return address.is_global and not address.is_multicast


def normalize_base_url(url: str, *, allow_private: bool) -> str:
    """Validate the shape of a base URL and return it without a trailing slash."""
    parts = urlsplit(url.strip())
    allowed_schemes = {"https", "http"} if allow_private else {"https"}
    if parts.scheme not in allowed_schemes:
        raise ValidationError("Base URL must use https", f"Got '{parts.scheme or 'no scheme'}'")
    if not parts.hostname:
        raise ValidationError("Base URL must include a host name")
    if parts.username or parts.password:
        raise ValidationError("Base URL must not contain credentials", "Paste the key in the key field")
    if parts.query or parts.fragment:
        raise ValidationError("Base URL must not contain a query string or fragment")
    return urlunsplit((parts.scheme, parts.netloc, parts.path.rstrip("/"), "", ""))


async def _resolve(host: str, port: int) -> Iterable[str]:
    loop = asyncio.get_running_loop()
    try:
        infos = await loop.getaddrinfo(host, port, type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise ValidationError("Base URL host could not be resolved", host) from exc
    return {info[4][0] for info in infos}


async def ensure_public_url(url: str, *, allow_private: bool) -> str:
    """Normalize ``url`` and refuse it if its host resolves to a non-public address."""
    url = normalize_base_url(url, allow_private=allow_private)
    if allow_private:
        return url
    parts = urlsplit(url)
    port = parts.port or (443 if parts.scheme == "https" else 80)
    for raw in await _resolve(parts.hostname, port):
        address = ipaddress.ip_address(raw.split("%")[0])
        if not _is_public(address):
            raise ValidationError(
                "Base URL must point to a public address",
                f"{parts.hostname} resolves to {address}, which is not on the public internet",
            )
    return url
