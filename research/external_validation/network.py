"""Bounded public-source retrieval; no credentials, cookies, retries or private inputs."""

import ipaddress
import socket
import time
import urllib.parse
import urllib.request

HOSTS = {
    "api.figshare.com",
    "figshare.com",
    "ndownloader.figshare.com",
    "raw.githubusercontent.com",
    "api.github.com",
    "www.ebi.ac.uk",
    "api.crossref.org",
    "zenodo.org",
    "44c1cec316ec56bca76dfd65d2882b20.r2.cloudflarestorage.com",
}
MAX_BYTES = 32_000_000


def checked_url(url, *, resolve=True):
    parts = urllib.parse.urlsplit(url)
    if (
        parts.scheme != "https"
        or parts.hostname not in HOSTS
        or parts.port not in (None, 443)
        or parts.username
        or parts.password
    ):
        raise ValueError("Only documented HTTPS public-source destinations are supported.")
    if (
        parts.hostname == "44c1cec316ec56bca76dfd65d2882b20.r2.cloudflarestorage.com"
        and parts.path != "/figshare-com-storage/31781996/Bandpgap_database_v2.zip"
    ):
        raise ValueError("Only the observed DOI-bound Figshare artifact redirect is supported.")
    if resolve:
        addresses = socket.getaddrinfo(parts.hostname, 443, type=socket.SOCK_STREAM)
        if not addresses or any(
            not ipaddress.ip_address(address[4][0]).is_global for address in addresses
        ):
            raise ValueError("Non-public destination rejected.")
    return url


class SafeRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self):
        super().__init__()
        self.count = 0

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        self.count += 1
        if self.count > 3:
            raise ValueError("Redirect bound exceeded.")
        checked_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch(url, *, limit=2_000_000, timeout=25, deadline=120):
    if not 1 <= limit <= MAX_BYTES or not 0 < timeout <= 30 or not 0 < deadline <= 180:
        raise ValueError("Unsupported request bound.")
    checked_url(url)
    opener = urllib.request.build_opener(SafeRedirect())
    request = urllib.request.Request(
        url,
        headers={
            "User-Agent": "Anisometric-M8E1A-research-feasibility/0.1",
            "Accept-Encoding": "identity",
        },
    )
    start, blocks, size = time.monotonic(), [], 0
    with opener.open(request, timeout=timeout) as response:
        length = response.headers.get("Content-Length")
        if length and int(length) > limit:
            raise ValueError("Response exceeds byte bound.")
        while True:
            if time.monotonic() - start > deadline:
                raise TimeoutError("Total request deadline exceeded.")
            block = response.read(min(65536, limit - size + 1))
            if not block:
                break
            size += len(block)
            if size > limit:
                raise ValueError("Response exceeds byte bound.")
            blocks.append(block)
    return b"".join(blocks)
