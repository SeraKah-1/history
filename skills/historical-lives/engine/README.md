# Fate & Canon Engine 2.1.0

Requires Node >=22.13 (tested 22.16.0; built-in SQLite experimental on that runtime). No npm dependencies or Python. Local process, no outbound network, database path defaults to `~/.historical-lives/canon.sqlite`; set `HL_DB_PATH` to a private persistent path. Back up via `hl_export` or consistent SQLite backup, not copying a live database without WAL. Use one trusted user; GM tools access secrets. Not remote authentication or cloud persistence.

## MCP setup (local desktop/Codex)
The separate desktop package includes root `mcp.json` configured as stdio with `${PLUGIN_ROOT}` and local executor flag. Install using supported local plugin marketplace flow, or register server manually with absolute path. For Codex CLI, e.g. `codex mcp add historical-lives-fate -- node /absolute/path/to/skills/historical-lives/engine/server.mjs` (verify local client supports this command). For a generic stdio client, command `node`, args `["/absolute/path/to/skills/historical-lives/engine/server.mjs"]`, optional `env: {"HL_DB_PATH":"/absolute/private/path/canon.sqlite"}`. Do not expose this service publicly; local file access is trusted. Private Secure MCP Tunnel setup is documented in TUNNEL.md; public OAuth deployment is not included. ChatGPT web/mobile cannot launch a local stdio server; an independently running private tunnel can bridge the host if client supports it.

## CLI fallback for authorized persistent executor
`node /absolute/path/to/server.mjs --cli hl_list` accepts one JSON object on stdin; commands are identical to MCP. On Unix-like shell, `printf '%s' '{}' | node server.mjs --cli hl_list`. For creating a demo campaign, send the object below (do not use demo data in a real campaign):

```json
{"creation_key":"demo-001","mode":"custom","state":{"clock":0,"player":"p","facts":{},"people":{"p":{"status":"alive","identity":"Demo"}},"resources":{},"relations":{},"opportunities":{},"processes":{},"memories":{},"documents":{},"observations":{},"conditions":{}}}
```

Tools: `hl_create`, `hl_list`, `hl_read`, `hl_plan`, `hl_resolve`, `hl_audit`, `hl_export`, `hl_import`, `hl_fork`. Read `../refs/authoritative-core.md` for exact plan shape, thresholds, state schema and precommit workflow. Full backup command input `{"campaign":"<actual-id>","confirm":"EXPORT_FULL_SPOILERS"}`; CLI output may be redirected to private JSON file. Import input is `{"archive":<parsed full export>,"confirm":"IMPORT_FULL"}`. Archive cap 100 MB. Import rejects same campaign/creation key and validates replay. No restore-overwrite or unobserved reroll API. CLI/MCP returns raw GM receipt, not intended for direct player display. Public read paginates journal; GM state only as needed.

## Tests
`node --test core.test.mjs` from this directory. Includes 420 threshold/face combinations, exact patch replay, lock/retry, persistence, backup, 150 mechanically simulated actions, RNG smoke, MCP handshake, and fork. No user campaigns or data are included. The tests are mechanical, not actual LLM gameplay, remote MCP or desktop host integration.

## Known limits
AI decides context, difficulty inputs and candidate patches before roll. Ledger protects locked outcomes, not semantic truth or paraphrase-identical exposure keys. Monotonic progress is a per-action objective label, not proof that every real-world tradeoff improves. Public text is authored by GM; engine does not semantically detect spoilers. State snapshots grow with turns; no compaction yet. SHA chain is integrity checking, not authentication against database owner. The SQLite file survives process restarts, not deletion, ephemeral sandbox resets or cross-device sync. Fork copies latest world to new independent campaign; future events aren't automatically shared between branches. Do not publish personal save data to GitHub.

New-life fork preserves objective world state but clears the former protagonist’s public observations; the old campaign remains intact. Establish the new protagonist’s earned prior knowledge via a separate committed setup, not by granting the old player’s private observations.

## v2.1 private connectivity
Shared MCP dispatcher, `hl_status`, private Streamable HTTP JSON transport, and [secure tunnel instructions](TUNNEL.md). Use the same durable SQLite path. Local HTTP and stdio tested; no live tunnel, public OAuth, or hosted deployment has been verified.

## v2.2 Drive Native (sandbox)
Use `node drive-ledger.mjs` with JSON stdin containing `ledger`, `op`, `args`; read `../refs/project-drive.md` for live Google Docs protocol. The script returns an append-only delta and result; it never connects to Google directly. Rebuild from complete text each call; persistent canonical document is external to sandbox. Same seed and locked plan yield identical outcome after interruption. Requires Node >=22.13, not guaranteed in standard ChatGPT Code Interpreter. Full backup is exact ledger, not only HL-DB/2 archive. Run `node --test core.test.mjs http.test.mjs drive-ledger.test.mjs`. No hosting required for Drive route.
