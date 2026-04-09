from __future__ import annotations

import threading
from dataclasses import dataclass, field
from typing import Any

from auth import TokenSources, resolve_token
from client import ClientConfig, build_hvac_client
from settings import Settings
from validation import normalize_list_prefix, normalize_mount, normalize_secret_path

try:
    from hvac.exceptions import Forbidden, InvalidPath, VaultError
    _HVAC_EXCEPTIONS = True
except ImportError:
    _HVAC_EXCEPTIONS = False


@dataclass
class VaultService:
    """Service class for interacting with HashiCorp Vault KV v2 engine."""
    settings: Settings
    _cached_client: Any = field(default=None, repr=False, compare=False)
    _client_lock: threading.Lock = field(default_factory=threading.Lock, repr=False, compare=False)

    def _client(self) -> Any:
        """Return a cached hvac client, creating it on first call."""
        with self._client_lock:
            if self._cached_client is not None:
                return self._cached_client
            try:
                token = resolve_token(TokenSources(token=self.settings.token, token_file=self.settings.token_file))
                cfg = ClientConfig(
                    addr=self.settings.addr,
                    namespace=self.settings.namespace,
                    timeout_seconds=self.settings.timeout_seconds,
                    verify=self.settings.verify,
                    ca_cert=self.settings.ca_cert,
                )
                self._cached_client = build_hvac_client(cfg, token=token)
                return self._cached_client
            except Exception as e:
                raise RuntimeError("Failed to initialize Vault client") from e

    def _invalidate_client(self) -> None:
        """Discard the cached client so the next call reconnects (e.g. after auth error)."""
        with self._client_lock:
            self._cached_client = None

    def _kv(self) -> Any:
        """Return the KV v2 secrets engine interface."""
        return self._client().secrets.kv.v2

    def health(self) -> dict:
        """Check Vault health and connectivity."""
        try:
            client = self._client()
            return {
                "authenticated": bool(client.is_authenticated()),
                "address": self.settings.addr,
                "mount": self.settings.kv_mount,
                "namespace": self.settings.namespace,
                "timeout_seconds": self.settings.timeout_seconds,
                "verify": self.settings.verify,
                "ca_cert": self.settings.ca_cert,
            }
        except Exception as e:
            raise RuntimeError(f"Vault health check failed: {e}") from e

    def read(self, path: str, mount: str | None = None) -> dict:
        """Read a secret from Vault."""
        mount_name = normalize_mount(mount or self.settings.kv_mount)
        secret_path = normalize_secret_path(path)
        try:
            resp = self._kv().read_secret_version(path=secret_path, mount_point=mount_name)
            if not resp or "data" not in resp or "data" not in resp["data"]:
                raise FileNotFoundError(f"Secret not found at path: {secret_path}")
            return resp["data"]["data"]
        except FileNotFoundError:
            raise
        except Exception as e:
            if _HVAC_EXCEPTIONS and isinstance(e, Forbidden):
                self._invalidate_client()
                raise RuntimeError("Vault access denied — token may be expired or lack permissions") from e
            if (_HVAC_EXCEPTIONS and isinstance(e, InvalidPath)) or "InvalidPath" in type(e).__name__ or "404" in str(e):
                raise FileNotFoundError(f"Secret not found at path: {secret_path}") from e
            raise RuntimeError("Failed to read secret from Vault") from e

    def write(self, path: str, data: dict, mount: str | None = None) -> dict:
        """Write a secret to Vault."""
        if not isinstance(data, dict):
            raise ValueError("Secret data must be a dictionary")
        
        mount_name = normalize_mount(mount or self.settings.kv_mount)
        secret_path = normalize_secret_path(path)
        try:
            self._kv().create_or_update_secret(path=secret_path, secret=data, mount_point=mount_name)
            return {"written": True, "path": secret_path, "mount": mount_name}
        except Exception as e:
            raise RuntimeError(f"Failed to write secret to Vault: {e}") from e

    def delete(self, path: str, mount: str | None = None) -> dict:
        """Delete a secret and all its versions from Vault."""
        mount_name = normalize_mount(mount or self.settings.kv_mount)
        secret_path = normalize_secret_path(path)
        try:
            self._kv().delete_metadata_and_all_versions(path=secret_path, mount_point=mount_name)
            return {"deleted": True, "path": secret_path, "mount": mount_name}
        except Exception as e:
            if "InvalidPath" in type(e).__name__ or "404" in str(e):
                raise FileNotFoundError(f"Secret not found at path: {secret_path}") from e
            raise RuntimeError(f"Failed to delete secret from Vault: {e}") from e

    def list(self, path: str = "", mount: str | None = None) -> dict:
        """List secrets at a given path in Vault."""
        mount_name = normalize_mount(mount or self.settings.kv_mount)
        clean_path = normalize_list_prefix(path)
        try:
            resp = self._kv().list_secrets(path=clean_path, mount_point=mount_name)
            if not resp or "data" not in resp or "keys" not in resp["data"]:
                return {"keys": [], "mount": mount_name, "path": clean_path}
            return {"keys": resp["data"]["keys"], "mount": mount_name, "path": clean_path}
        except Exception as e:
            if _HVAC_EXCEPTIONS and isinstance(e, Forbidden):
                self._invalidate_client()
                raise RuntimeError("Vault access denied — token may be expired or lack permissions") from e
            if (_HVAC_EXCEPTIONS and isinstance(e, InvalidPath)) or "InvalidPath" in type(e).__name__ or "404" in str(e):
                raise FileNotFoundError(f"Path not found: {clean_path}") from e
            raise RuntimeError("Failed to list secrets from Vault") from e
