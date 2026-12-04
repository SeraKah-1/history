# Historical Lives 2.1.0 — Canon & Fate

Novel sejarah alternatif interaktif berbahasa Indonesia. Seluruh roadmap naratif v1.8–v1.15 diintegrasikan sebagai lima domain: World, Character, Fate, Narrative, Continuity. Tidak memakai Python. V2 preserves v1.7 context, choices, diverse lives, adjustable intensity, and legacy checkpoint migration.

## Playing
- **Authoritative**: Node.js 22.13+ local engine (`skills/historical-lives/engine/`) with SQLite. Start with connected MCP tools `hl_*` or authorized local CLI on persistent storage. Canon is an append-only event ledger. Outcome bands, optional exact face outcomes, patches, and extreme tiers are committed before an independent random draw. Retry returns same receipt. No silent rerolls or changing a resolved result. A local desktop package/config is available; not a remotely hosted service.
- **Manual**: on web/mobile or other hosts without engine access, explicit external dice and text checkpoint mode; or explicitly narrative-only. No fake RNG or cloud persistence. A live authoritative game pauses if service unavailable.

Use Quick Start, Custom, Continue. `/journal`, `/people`, `/world`, `/documents`, `/family`, `/assets`, `/settings`, `/audit`, `/save`, `/continue`, `/new-life`. Text freeform always available. Full backup contains spoilers; retain your own copy. Existing text checkpoints import known facts only; no fabricated legacy dice history.

## Engine installation
Node.js >=22.13 (tested on 22.16.0). No npm install required; uses built-in `node:sqlite` and `node:crypto`. See [engine README](skills/historical-lives/engine/README.md) for desktop MCP configuration, CLI, data, recovery, and limitations. Run `node --test skills/historical-lives/engine/core.test.mjs`.

## Architecture
`hl_create` / `hl_read` → `hl_plan` (durable immutable precommit) → `hl_resolve` (atomic roll/patch/receipt) → narrative constrained to public knowledge. `hl_fork` starts a different living person from same world with parent provenance. `hl_export` and `hl_import` verify archives, do not overwrite. Local SQLite at `~/.historical-lives/canon.sqlite` unless `HL_DB_PATH` is set. Not a cloud or multiuser security system; a trusted GM tool with structural validation, not semantic validation.

## Roadmap and validation
Living world, imperfect information, memory/social network, path dependency/deadlines, rare nested fate, adaptive time director, diegetic UI, prehistory, legacy and generational continuity are included in the skill. Engine supports factual records and review/expiry mechanics; AI still constructs causal plans and narrates. Mechanical tests are automated; narrative tests and ChatGPT end-to-end integration are separate and not claimed passed. See `refs/authoritative-core.md`, `refs/living-world.md`, `refs/director-and-legacy.md`, and `refs/behavior-tests.md`.

## v2.1 private connectivity
Shared MCP dispatcher, `hl_status`, private Streamable HTTP JSON transport, and [secure tunnel instructions](skills/historical-lives/engine/TUNNEL.md). Use the same durable SQLite path. Local HTTP and stdio tested; no live tunnel, public OAuth, or hosted deployment has been verified.
