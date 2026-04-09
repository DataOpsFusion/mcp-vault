from __future__ import annotations

from dataclasses import dataclass
import os


@dataclass(frozen=True)
class Settings:
    addr: str
    namespace: str | None
    token: str
    token_file: str
    kv_mount: str
    port: int
    timeout_seconds: int
    verify: bool
    ca_cert: str | None


def _env_bool(name: str) -> bool | None:
    raw = (os.environ.get(name) or "").strip().lower()
    if not raw:
        return None
    if raw in ("1", "true", "yes", "y", "on"):
        return True
    if raw in ("0", "false", "no", "n", "off"):
        return False
    return None


def _env_int(name: str, default: int, minimum: int, maximum: int) -> int:
    raw = (os.environ.get(name) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
    except ValueError:
        return default
    return max(minimum, min(maximum, value))


def load_settings(environ: dict[str, str] | None = None) -> Settings:
    env = environ if environ is not None else os.environ

    addr = (env.get("VAULT_ADDR") or "http://127.0.0.1:8200").strip()
    namespace = (env.get("VAULT_NAMESPACE") or "").strip() or None
    token = (env.get("VAULT_TOKEN") or "").strip()
    token_file = (env.get("VAULT_TOKEN_FILE") or "/run/secrets/vault-token").strip()
    kv_mount = (env.get("VAULT_KV_MOUNT") or "secret").strip() or "secret"
    port = _env_int("PORT", default=8893, minimum=1, maximum=65535)
    timeout_seconds = _env_int("VAULT_TIMEOUT_SECONDS", default=5, minimum=1, maximum=60)

    # Verify TLS only when using https, unless explicitly overridden.
    default_verify = addr.lower().startswith("https://")
    verify_override = _env_bool("VAULT_VERIFY")
    verify = default_verify if verify_override is None else verify_override
    ca_cert = (env.get("VAULT_CA_CERT") or "").strip() or None

    return Settings(
        addr=addr,
        namespace=namespace,
        token=token,
        token_file=token_file,
        kv_mount=kv_mount,
        port=port,
        timeout_seconds=timeout_seconds,
        verify=verify,
        ca_cert=ca_cert,
    )

