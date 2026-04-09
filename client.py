from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Callable


@dataclass(frozen=True)
class ClientConfig:
    addr: str
    namespace: str | None
    timeout_seconds: int
    verify: bool
    ca_cert: str | None


def build_hvac_client(
    cfg: ClientConfig,
    *,
    token: str,
    hvac_client_factory: Callable[..., Any] | None = None,
    check_auth: bool = True,
) -> Any:
    """
    Build an hvac client with sane defaults and minimal surface area.

    `hvac_client_factory` is injectable for tests.
    """
    if not cfg.addr:
        raise ValueError("Vault addr must not be empty")
    if not token:
        raise ValueError("Vault token must not be empty")

    if hvac_client_factory is None:
        import hvac  # local import keeps tests lightweight

        hvac_client_factory = hvac.Client

    verify: Any = cfg.verify
    if cfg.ca_cert:
        verify = cfg.ca_cert

    client = hvac_client_factory(
        url=cfg.addr,
        token=token,
        namespace=cfg.namespace,
        verify=verify,
        timeout=cfg.timeout_seconds,
    )

    if check_auth:
        try:
            ok = bool(client.is_authenticated())
        except Exception as exc:
            raise RuntimeError("Vault authentication check failed: {0}".format(type(exc).__name__)) from exc
        if not ok:
            raise RuntimeError("Vault authentication failed (token rejected).")

    return client

