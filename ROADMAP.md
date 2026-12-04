# Historical Lives roadmap — status v2.0.1

The previous agreed roadmap and design discussion remain in Git history (commit 74171379e558a58156385d13a6e6620b90be0836). This version implements the local Node.js/SQLite Canon & Fate core and consolidates narrative work into five domains.

| Feature | Implementation |
| --- | --- |
| Authoritative SSOT and event sourcing | SQLite local append-only ledger, replay audit, durable precommit and exact patches |
| Fate 0–20 | Node crypto.randomInt, 21 faces, threshold modifiers, margin bands, optional per-face outcomes |
| Anti-reroll | Immutable plan, exposure tuple uniqueness, idempotent receipt, revision guards |
| Nested Fate | Optional prelocked 0/20 cascades up to four levels |
| Living World & Imperfect Information | World records, due process validation, public observations, narrative protocol |
| Character Memory & Social Network | Immutable memory events, relations, NPC context, narrative protocol |
| Path Dependency & Opportunity Windows | State facts, automatic expiry, deadline guards, narrative protocol |
| Dynamic Director & Diegetic UI | Adaptive time, interruption, period-appropriate public artifacts (native UI when available) |
| Prehistory & Legacy | Initialization protocol, fork into different living person, same world provenance |
| Migration | Legacy known facts only; full archive import verifies replay and refuses overwrite |

## Tested
Local Node 22.16.0, 18 automated tests including 420 roll/threshold combinations, 150 mechanical turns, RNG smoke 21,000 draws, MCP stdio handshake, restart, import/export fork, isolated new-life observations, deterministic actions, and origin draw replay. These are not actual AI gameplay tests. Semantic campaign testing, desktop client testing and remote authenticated MCP deployment remain outstanding.

## Deployment model
Portable ChatGPT plugin updated with engine and instructions; requires a connected local MCP or persistent local executor for authoritative mode. On web/mobile without service, explicit manual external dice or narrative fallback only. Desktop config in engine folder; no Python, no hosted cloud. Do not claim remote service exists. The engine is a local trusted single-user process, not security against the database owner or AI semantic bias. Next: verify desktop tool binding and run three long LLM campaigns, compare transcript with receipts; evaluate authenticated hosted service if cross-device persistence is desired.

## v2.1.0 connectivity
Shared MCP dispatcher and hl_status, private Streamable HTTP JSON transport, secure tunnel setup guide. 21/21 local tests passed on Node 22.16.0. No tunnel or cloud host provisioned; account permissions and a persistent host required. Public OAuth and multi-user account isolation not implemented. Private tunnel recommended; do not expose the private HTTP listener publicly. Live ChatGPT and narrative gameplay evaluations remain outstanding.

## v2.2.0 Project Native
Google Docs append-only logical ledger, requiredRevisionId guard, seeded deterministic sandbox resolution, verified backup/restore protocol, legacy HL-DB/2 migration, explicit fallback without server. Node >=22.13 and actual live Drive connector required. 28/28 local tests pass; live Google Docs append/readback and stale-revision refusal verified separately. Full ChatGPT client campaign and Node capability on user's client not yet verified. Document/connector size bounds; no automatic compaction. No secret campaign data or personal Drive IDs in repository. MCP backend retained.
