# Private remote connection — Historical Lives 2.1.0

Use a private Secure MCP Tunnel, not an unauthenticated public endpoint. This is a single-user trusted GM service; anyone authorized to call tools can see or modify campaign data. Keep the host and tunnel private. Official guide: https://developers.openai.com/api/docs/guides/secure-mcp-tunnels . Host must stay running and use durable storage. No API secret belongs in GitHub, the skill, or chat.

## Recommended: stdio through Secure MCP Tunnel

1. Install Node >=22.13 on your own computer or always-on VM. Extract this package to an absolute path. Create private persistent data directory; set `HL_DB_PATH` to its absolute `canon.sqlite` path, using the same path across client restarts. Never use `:memory:` or ephemeral filesystem for a real campaign.
2. Verify `printf '%s' '{}' | node /absolute/path/engine/server.mjs --cli hl_status` and `node --test /absolute/path/engine/core.test.mjs /absolute/path/engine/http.test.mjs` (POSIX example). Confirm file-backed storage.
3. In Platform tunnel settings create a private tunnel associated with your personal organization and intended ChatGPT context, if permitted. Obtain a restricted runtime key with Tunnels Read + Use; creation requires Read + Manage. Install official `tunnel-client` from https://github.com/openai/tunnel-client/releases/latest . Run `tunnel-client help quickstart` to verify CLI. Use a securely injected `CONTROL_PLANE_API_KEY` environment variable, never a literal in shell history or config.
4. Example commands (substitute actual ID/path, not a secret):

```sh
export HL_DB_PATH=/absolute/private/data/canon.sqlite
tunnel-client init --sample sample_mcp_stdio_local --profile historical-lives --tunnel-id YOUR_TUNNEL_ID --mcp-command 'node /absolute/path/engine/server.mjs'
tunnel-client doctor --profile historical-lives --explain
tunnel-client run --profile historical-lives
```

Use OS service manager to keep the tunnel-client alive if desired; ensure the runtime environment is inherited and database path is unchanged. Do not start it in an ephemeral ChatGPT sandbox. Check tunnel ready/connected before linking.
5. On ChatGPT web: Plugins > plus > Add custom MCP server > Connection: Tunnel > select the private tunnel > configure access/auth > Create as plugin. Restrict it to your own trusted account; do not share. Install/connect the resulting engine plugin and select both it and Historical Lives in a new chat if supported. Ask `hl_status`, then `hl_list` to confirm the same database from a second chat. No new campaign needed for readiness. Actual account/client capabilities may vary; mobile invocation is not guaranteed.
6. Run a disposable test campaign: create, plan, resolve; retry identical action; restart host; read and audit same ID and revision. Compare receipt/event digest across chats. Do not use real campaign for destructive tests. If unavailable, pause an authoritative campaign; never silently fall back.

## Optional private HTTP transport

`node http.mjs` binds `127.0.0.1:8787` by default. Use `--mcp-server-url http://127.0.0.1:8787/mcp` in the tunnel setup instead of stdio (check CLI help). JSON response mode supports MCP initialize, notifications, ping and tools; no SSE subscriptions or sessions; supported legacy protocol versions through 2025-11-25. It is not a full implementation of newer MCP revisions. `HL_HTTP_HOST`, `PORT`, `HL_DB_PATH`, `HL_ALLOWED_HOSTS` (comma-separated exact hostnames) and optional `HL_HTTP_TOKEN` configure it. Non-loopback requires a 32+ character bearer token; this is for trusted internal clients only, **not ChatGPT OAuth**, and ChatGPT does not provide arbitrary custom API keys. Reject browser origins, unknown Host, unsupported protocol, oversized requests. HTTP health and status expose no campaign data. Do not publish this listener on a public URL. If you need public HTTPS instead, use an OAuth resource server with validated issuer, audience, scopes and expiration, HTTPS, authorization and account isolation before exposure; this package does not implement that flow.

## Persistence and recovery

Use `hl_export` with consent for full spoiler-containing backups. Store backup separately from host and test import to a different empty database. Never copy a live SQLite file without accounting for WAL. Use a single trusted account and durable volume; do not deploy multiple replicas sharing a SQLite file. No account keys or deployment resources are included. Cloud hosting and tunnel activation require a real host and account access; no endpoint has been provisioned by this package.
