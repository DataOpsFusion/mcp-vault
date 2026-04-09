from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class TokenSources:
    token: str
    token_file: str


def _default_exists(path: str) -> bool:
    return Path(path).exists()


def _default_read_text(path: str) -> str:
    return Path(path).read_text(encoding="utf-8", errors="ignore")


def resolve_token(
    sources: TokenSources,
    *,
    read_text=_default_read_text,
    exists=_default_exists,
) -> str:
    direct = (sources.token or "").strip()
    if direct:
        return direct

    token_file = (sources.token_file or "").strip()
    if token_file and exists(token_file):
        value = (read_text(token_file) or "").strip()
        if value:
            return value

    raise RuntimeError("Vault token not configured. Set VAULT_TOKEN or provide VAULT_TOKEN_FILE.")
