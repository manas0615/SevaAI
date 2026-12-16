from __future__ import annotations

import ipaddress
import socket
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import get_settings


class UnsafeUrlError(ValueError):
    """Raised when a URL fails SSRF or source-allowlist validation."""


def _is_forbidden_ip(ip_str: str) -> bool:
    ip_obj = ipaddress.ip_address(ip_str)
    return (
        ip_obj.is_private
        or ip_obj.is_loopback
        or ip_obj.is_link_local
        or ip_obj.is_multicast
        or ip_obj.is_reserved
        or ip_obj.is_unspecified
    )


def validate_ingest_url(url: str) -> str:
    settings = get_settings()
    parsed = urlparse(url.strip())
    if parsed.scheme not in {"https", "http"}:
        raise UnsafeUrlError("Only http/https URLs are permitted.")
    if not parsed.hostname:
        raise UnsafeUrlError("URL must include a valid hostname.")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("URLs with embedded credentials are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")
    allowed_domains = settings.allowed_ingest_domains
    if allowed_domains:
        if not any(
            hostname == dom.lstrip(".") or hostname.endswith(dom if dom.startswith(".") else f".{dom}")
            for dom in allowed_domains
        ):
            raise UnsafeUrlError(
                f"Domain '{hostname}' is not in the approved government source allowlist."
            )

    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80))
    except socket.gaierror as exc:
        raise UnsafeUrlError(f"Could not resolve hostname '{hostname}'.") from exc

    if not addr_info:
        raise UnsafeUrlError(f"No DNS records found for '{hostname}'.")

    for entry in addr_info:
        resolved_ip = entry[4][0]
        if _is_forbidden_ip(resolved_ip):
            raise UnsafeUrlError("Target resolves to a forbidden private, loopback, or link-local IP.")

    return parsed.geturl()


def fetch_validated_pdf(url: str, max_bytes: int, timeout_seconds: int = 20, max_redirects: int = 3) -> bytes:
    current_url = validate_ingest_url(url)

    with httpx.Client(timeout=timeout_seconds, follow_redirects=False) as client:
        for _ in range(max_redirects + 1):
            response = client.get(current_url)
            if response.status_code in {301, 302, 303, 307, 308}:
                location = response.headers.get("location")
                if not location:
                    raise UnsafeUrlError("Redirect response missing Location header.")
                current_url = validate_ingest_url(urljoin(current_url, location))
                continue

            response.raise_for_status()
            content = response.content
            if len(content) > max_bytes:
                raise ValueError(f"Downloaded file exceeds maximum allowed size ({max_bytes} bytes).")
            return content

    raise UnsafeUrlError("Exceeded maximum allowed redirects.")
