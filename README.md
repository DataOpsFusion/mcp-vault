# mcp-vault

HashiCorp Vault KV v2 secrets management for the homelab. Read, write, list, and delete secrets via MCP.

## Tools

| Tool | Description |
|------|-------------|
| `vault_health` | Verify Vault connectivity and seal status |
| `vault_list` | Browse keys at a given path (folders end with `/`) |
| `vault_read` | Read a single secret by path |
| `vault_read_many` | Batch-read multiple secrets in one call |
| `vault_write` | Create or update a secret |
| `vault_delete` | Delete all versions of a secret permanently |

## Usage

Always call `vault_health()` first. Use `vault_list(path="")` to browse, then `vault_read(path="myapp/db")` to fetch. Paths are relative to the KV mount — e.g. `services/nginx/tls`, `bots/agent-bot`.

> `vault_delete()` removes **all versions** permanently. There is no undo.

## Environment Variables

| Variable | Description |
|----------|-------------|
| `VAULT_ADDR` | Vault server URL (e.g. `http://192.168.0.40:8200`) |
| `VAULT_TOKEN` | Vault root or scoped token |
| `PORT` | HTTP port to bind (default: `8100`) |

## MCP Connection

```json
{
  "type": "http",
  "url": "http://<host>:<PORT>/mcp"
}
```

## CI/CD

Images are built on every push to `main` and pushed to:
- Harbor: `harbor.homeserverlocal.com/mcp/mcp-vault:latest`
- Docker Hub: `dataopsfusion/mcp-vault:latest`

