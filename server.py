#!/usr/bin/env python3
"""Vault MCP Server - read and write KV v2 secrets (source-only)."""

from __future__ import annotations

from typing import Any, Dict, List, Optional, Union

from fastmcp import FastMCP
from pydantic import BaseModel, Field

from settings import load_settings
from services.vault_service import VaultService

_SERVICE = VaultService(load_settings())

mcp = FastMCP(
    "vault-mcp",
    stateless_http=True,
    instructions=(
        "HashiCorp Vault KV v2 secrets management for the homelab. "
        "Workflow: "
        "1. Call vault_health() to verify connectivity before any operation. "
        "2. Call vault_list(path='') to browse available keys (returns key names and subfolders ending in '/'). "
        "3. Call vault_read(path='myapp/db') to read a specific secret. "
        "4. Call vault_write() only when explicitly asked to create or update a secret. "
        "5. Call vault_delete() only when explicitly asked — it deletes ALL versions permanently. "
        "Paths are relative to the KV mount: 'myapp/database', 'services/nginx/tls'. "
        "vault_read_many() reads multiple secrets in one call to avoid round-trips. "
        "Prefer vault_list() before vault_read() when the exact path is unknown."
    ),
)


class VaultHealthResponse(BaseModel):
    """Response model for Vault health check."""
    authenticated: bool = Field(description="Whether the client is authenticated with Vault")
    address: str = Field(description="Vault server address")
    mount: str = Field(description="Default KV mount point")
    namespace: Optional[str] = Field(description="Vault namespace if configured")
    timeout_seconds: int = Field(description="Client timeout in seconds")
    verify: bool = Field(description="Whether TLS verification is enabled")
    ca_cert: Optional[str] = Field(description="Path to CA certificate if configured")

class VaultReadResponse(BaseModel):
    """Response model for Vault read operation."""
    data: Dict[str, Any] = Field(description="The secret data")

class VaultWriteResponse(BaseModel):
    """Response model for Vault write operation."""
    written: bool = Field(description="Whether the secret was successfully written")
    path: str = Field(description="Path where the secret was written")
    mount: str = Field(description="Mount point where the secret was written")

class VaultDeleteResponse(BaseModel):
    """Response model for Vault delete operation."""
    deleted: bool = Field(description="Whether the secret was successfully deleted")
    path: str = Field(description="Path of the deleted secret")
    mount: str = Field(description="Mount point of the deleted secret")

class VaultListResponse(BaseModel):
    """Response model for Vault list operation."""
    keys: List[str] = Field(description="List of keys found at the path")
    mount: str = Field(description="Mount point used for listing")
    path: str = Field(description="Path used for listing")


@mcp.tool(
    description="Check Vault connectivity and authentication. Call this first to verify the token is valid before reading secrets.",
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def vault_health() -> VaultHealthResponse:
    return VaultHealthResponse(**_SERVICE.health())


@mcp.tool(
    description="Read a KV v2 secret by path. Use vault_list() first if you don't know the exact path.",
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def vault_read(
    path: str = Field(description="Secret path relative to the KV mount, e.g. 'myapp/database' or 'services/nginx/tls'."),
    mount: Optional[str] = Field(default=None, description="KV mount name. Omit to use the default configured mount (usually 'secret')."),
) -> VaultReadResponse:
    return VaultReadResponse(data=_SERVICE.read(path=path, mount=mount))


@mcp.tool(
    description="Read multiple KV v2 secrets in one call. More efficient than calling vault_read() in a loop.",
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def vault_read_many(
    paths: List[str] = Field(description="List of secret paths to read, e.g. ['myapp/db', 'myapp/redis']. Max 20."),
    mount: Optional[str] = Field(default=None, description="KV mount name. Applied to all paths. Omit for default mount."),
) -> Dict[str, Any]:
    """Read multiple secrets in one call."""
    if len(paths) > 20:
        raise ValueError("vault_read_many accepts at most 20 paths per call.")
    results: Dict[str, Any] = {}
    errors: Dict[str, str] = {}
    for path in paths:
        try:
            results[path] = _SERVICE.read(path=path, mount=mount)
        except FileNotFoundError:
            errors[path] = "not_found"
        except Exception as exc:
            errors[path] = str(exc)
    return {"secrets": results, "errors": errors, "count": len(results)}


@mcp.tool(
    description="Write or update a KV v2 secret. Creates the secret if it doesn't exist. Use only when explicitly asked to store data.",
    annotations={"readOnlyHint": False, "destructiveHint": False, "idempotentHint": True},
)
def vault_write(
    path: str = Field(description="Secret path relative to the KV mount, e.g. 'myapp/database'."),
    data: dict = Field(description="Key-value pairs to store, e.g. {'password': 'secret', 'host': 'db.local'}."),
    mount: Optional[str] = Field(default=None, description="KV mount name. Omit for default mount."),
) -> VaultWriteResponse:
    return VaultWriteResponse(**_SERVICE.write(path=path, data=data, mount=mount))


@mcp.tool(
    description="DESTRUCTIVE: Permanently delete a KV v2 secret AND all its versions. This cannot be undone. Only use when explicitly asked.",
    annotations={"readOnlyHint": False, "destructiveHint": True, "idempotentHint": False},
)
def vault_delete(
    path: str = Field(description="Secret path to delete, e.g. 'myapp/old-credentials'. All versions are removed."),
    mount: Optional[str] = Field(default=None, description="KV mount name. Omit for default mount."),
) -> VaultDeleteResponse:
    return VaultDeleteResponse(**_SERVICE.delete(path=path, mount=mount))


@mcp.tool(
    description="List keys at a path in the KV store. Keys ending in '/' are subfolders — call vault_list() on them to explore further. Start with path='' to browse from root.",
    annotations={"readOnlyHint": True, "idempotentHint": True},
)
def vault_list(
    path: str = Field(default="", description="Path prefix to list, e.g. '' for root, 'myapp/' for app secrets, 'services/nginx/'."),
    mount: Optional[str] = Field(default=None, description="KV mount name. Omit for default mount."),
) -> VaultListResponse:
    return VaultListResponse(**_SERVICE.list(path=path, mount=mount))


@mcp.resource("vault://keys/{path}")
def vault_browse(path: str = "") -> str:
    """Browse Vault KV keys as a resource — use path='' for root, 'myapp/' for a subfolder."""
    result = _SERVICE.list(path=path)
    keys = result.get("keys", [])
    lines = [f"Keys at '{path or '/'}':", ""]
    for k in keys:
        lines.append(f"  {'📁' if k.endswith('/') else '🔑'} {k}")
    return "\n".join(lines)


if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="0.0.0.0", port=_SERVICE.settings.port)
