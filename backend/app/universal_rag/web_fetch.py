import http.client
import ipaddress
import socket
import ssl
import time

from datetime import datetime, timezone
from urllib.parse import urlsplit, urljoin

import trafilatura

from .research_dates import extract_publication_metadata


MAX_BYTES = 2_000_000
MAX_CHARACTERS = 30_000
MAX_REDIRECTS = 3
TIMEOUT = 10
TOTAL_TIMEOUT = 25


def validate_url(url):
    if not isinstance(url, str) or len(url) > 4096:
        raise ValueError("Invalid URL")

    if any(ord(char) <= 32 or ord(char) == 127 for char in url):
        raise ValueError("Invalid URL characters")

    parsed = urlsplit(url)

    if parsed.scheme != "https":
        raise ValueError("HTTPS required")

    if not parsed.hostname:
        raise ValueError("Missing hostname")

    if parsed.username or parsed.password:
        raise ValueError("Credentials forbidden")

    if parsed.port not in (None, 443):
        raise ValueError("Port forbidden")

    host = parsed.hostname.rstrip(".").lower()

    if host == "localhost" or host.endswith((
        ".localhost", ".local", ".internal", ".lan"
    )):
        raise ValueError("Local hostname forbidden")

    addresses = socket.getaddrinfo(
        host, 443,
        type=socket.SOCK_STREAM
    )

    ips = list(dict.fromkeys(
        entry[4][0] for entry in addresses
    ))

    if not ips:
        raise ValueError("DNS resolution failed")

    for value in ips:
        address = ipaddress.ip_address(value)

        if (
            not address.is_global
            or address.is_multicast
            or address.is_reserved
            or address.is_loopback
            or address.is_link_local
            or address.is_private
        ):
            raise ValueError("Non-public IP forbidden")

    return parsed, host, ips[0]


class PinnedHTTPSConnection(http.client.HTTPSConnection):

    def __init__(self, host, ip, timeout):
        super().__init__(
            host,
            port=443,
            timeout=timeout,
            context=ssl.create_default_context(),
        )
        self.pinned_ip = ip

    def connect(self):
        raw = socket.create_connection(
            (self.pinned_ip, 443),
            timeout=self.timeout,
        )

        try:
            self.sock = self._context.wrap_socket(
                raw,
                server_hostname=self.host,
            )
        except Exception:
            raw.close()
            raise


def fetch_webpage(url):
    started = time.monotonic()
    current = url

    try:
        for redirect in range(MAX_REDIRECTS + 1):
            remaining = TOTAL_TIMEOUT - (
                time.monotonic() - started
            )

            if remaining <= 0:
                raise TimeoutError("Request deadline exceeded")

            parsed, host, ip = validate_url(current)

            connection = PinnedHTTPSConnection(
                host, ip, min(TIMEOUT, remaining)
            )

            path = parsed.path or "/"

            if parsed.query:
                path += "?" + parsed.query

            try:
                connection.request(
                    "GET",
                    path,
                    headers={
                        "User-Agent": "UNICRON Research/1.0",
                        "Accept": "text/html,text/plain",
                        "Accept-Encoding": "identity",
                        "Connection": "close",
                    },
                )

                response = connection.getresponse()

                if response.status in (
                    301, 302, 303, 307, 308
                ):
                    location = response.getheader("Location")

                    if not location:
                        raise ValueError("Missing redirect URL")

                    current = urljoin(current, location)
                    continue

                if response.status != 200:
                    raise ValueError(
                        f"HTTP status {response.status}"
                    )

                content_type = (
                    response.getheader("Content-Type") or ""
                ).lower()

                if not content_type.startswith((
                    "text/html",
                    "application/xhtml+xml",
                    "text/plain",
                )):
                    raise ValueError("Unsupported content type")

                encoding = (
                    response.getheader("Content-Encoding")
                    or "identity"
                ).lower()

                if encoding != "identity":
                    raise ValueError("Compressed response rejected")

                length = response.getheader("Content-Length")

                if length and int(length) > MAX_BYTES:
                    raise ValueError("Download limit exceeded")

                chunks = []
                size = 0

                while True:
                    if time.monotonic() - started > TOTAL_TIMEOUT:
                        raise TimeoutError("Download deadline exceeded")

                    chunk = response.read1(65536)

                    if not chunk:
                        break

                    size += len(chunk)

                    if size > MAX_BYTES:
                        raise ValueError("Download limit exceeded")

                    chunks.append(chunk)

                body = b"".join(chunks)

            finally:
                connection.close()

            publication = {
                "publication_date": None,
                "modified_date": None,
                "publication_date_verified": False,
            }

            if not content_type.startswith("text/plain"):
                try:
                    publication = extract_publication_metadata(
                        body.decode("utf-8", errors="replace")
                    )
                except (ValueError, TypeError, RecursionError):
                    pass

            if content_type.startswith("text/plain"):
                text = body.decode("utf-8", errors="replace")
            else:
                text = trafilatura.extract(
                    body,
                    include_comments=False,
                    include_tables=True,
                )

            if not text or len(text.strip()) < 100:
                raise ValueError("Insufficient extracted text")

            return {
                **publication,
                "status": "fetched",
                "url": current,
                "text": text[:MAX_CHARACTERS],
                "original_characters": len(text),
                "downloaded_bytes": size,
                "truncated": len(text) > MAX_CHARACTERS,
                "evidence_type": "webpage",
                "independently_verified": False,
                "retrieved_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "elapsed_seconds": round(
                    time.monotonic() - started, 3
                ),
            }

        raise ValueError("Redirect limit exceeded")

    except Exception as error:
        return {
            "status": "fetch_failed",
            "url": url,
            "error_type": type(error).__name__,
            "error_reason": str(error)[:200],
            "text": "",
        }
