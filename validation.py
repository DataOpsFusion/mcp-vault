from __future__ import annotations

import re

_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")
_SEGMENT_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,127}$")


def normalize_mount(mount: str) -> str:
    m = (mount or "").strip().strip("/")
    if not m:
        raise ValueError("mount must not be empty")
    if "/" in m:
        raise ValueError("mount must not contain '/'")
    if not _NAME_RE.match(m):
        raise ValueError("mount has invalid characters")
    return m


def normalize_secret_path(path: str) -> str:
    p = (path or "").strip().strip("/")
    if not p:
        raise ValueError("path must not be empty")
    _validate_secret_path_segments(p)
    return p


def normalize_list_prefix(prefix: str) -> str:
    # Vault list supports "" for root. Keep it explicit rather than forcing "/" semantics.
    p = (prefix or "").strip().strip("/")
    if not p:
        return ""
    _validate_secret_path_segments(p)
    return p


def _validate_secret_path_segments(path: str) -> None:
    for seg in path.split("/"):
        if not seg:
            raise ValueError("path must not contain empty segments")
        if seg in (".", ".."):
            raise ValueError("path must not contain '.' or '..' segments")
        if not _SEGMENT_RE.match(seg):
            raise ValueError("path segment has invalid characters")

