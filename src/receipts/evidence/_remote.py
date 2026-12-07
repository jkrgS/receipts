"""Cleaning a remote's address: no credentials, and nothing that only exists on this machine."""

import re
from urllib.parse import urlsplit

_SCP_ADDRESS = re.compile(r"(?:[^@/:]+@)?[^@/:]+:.*")


def keep_network_address(url: str) -> str | None:
    """Drop the credentials of a URL, keep an scp-style address, and drop anything local."""
    parts = urlsplit(url)
    if parts.scheme == "file":
        return None
    if parts.scheme and parts.hostname:
        return parts._replace(netloc=parts.netloc.rpartition("@")[2]).geturl()
    return url if _SCP_ADDRESS.fullmatch(url) else None
