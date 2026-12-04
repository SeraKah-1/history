# Historical Lives — roadmap (draft)
 
Saved 2026-12-04. v1.7.0 is the deployed script-free baseline. This document is a design record, not shipped functionality. Preserve Indonesian narrative, historical context, independent human characters, non-moralistic causal choices, adjustable intensity, and existing saves. Do not reintroduce Python.
 
## Agreed backlog
- v1.8 Living World & Imperfect Information: independent developments, knowledge vs objective facts, delayed/false reports.
- v1.9 Character Memory & Social Network: subjective memories, NPC-to-NPC ties, continuity and changing relationships.
- v1.10 Path Dependency & Opportunity Windows: access, history, deadlines and opportunities that actually expire.
- v1.11 Rare Encounters & Uncertain Fate: rare good/bad events without pity systems or balancing toward averages.
- v1.12 Dynamic Narrative Director: adaptive time scale, stop at undelegated material decisions.
- v1.13 Diegetic Intelligent UI: letters, records, family tree, period-appropriate information; public knowledge only.
- v1.14 Prehistory & World Continuity: credible pregame biography, preserve player agency.
- v1.15 Legacy & Generational Continuity: epilogues, optional new lives in same world.
- v2.0 integration, simplify instructions, test extended campaigns. Five domains: World, Character, Fate, Narrative, Continuity.
 
## Proposed priority change: authoritative Fate & Canon core (discussion, not approved implementation)
Before expanding the narrative backlog, prototype an independent authoritative service. JS/TypeScript + persistent transactional storage via MCP is a candidate, not a chosen deployment. A standalone dice script only solves RNG, not canon persistence. Use a single authoritative append-only event ledger with derived snapshots, revision checks, immutable roll receipts, hidden/public views, recovery, and export/import. Existing campaigns retain identity and facts; migrate only available data, no invented secret history. Provide script-free fallback explicitly labeled non-authoritative.
 
### Fate proposal
- Uniform integer 0..20 (21 faces); raw 0 and 20 are extreme candidates. Not D&D's standard d20. Normal success threshold T determined before roll from relevant capabilities, assets/access, context, resistance, and exposure. Use a documented rubric, bounded modifiers and reason codes; avoid double counting. No universal personality or morality score.
- Deterministic or physically impossible actions do not roll for their impossible goal. Extreme outcomes are plausible within established canon, not magic or arbitrary death; unusual collateral opportunities can arise if supported.
- Example provisional margins m = roll - T: <= -8 severe failure; -7..-3 failure; -2..-1 near miss/partial progress with cost; 0..3 ordinary success; 4..7 enhanced success; >=8 exceptional success. Raw 0/20 open bounded extreme effects defined before draw. The exact scale and effect of extremes remain design decisions. Higher result must not worsen comparable objective outcomes; consequential mixed effects require predeclared conditions.
- Gate true once-in-a-lifetime events separately. Raw 0/20 alone each occur 1/21, too common for historic jackpots; e.g. conditional second draw of 20 yields 1/441 under independent uniform draws, before exposure gating. No extra draw because GM dislikes the result.
- Lock action intent, exposure key, revision, ruleset version, threshold factors, outcome bands, stakes, prerequisites, allowed state patches and extreme-event gating before random draw. Server draws with unbiased integer CSPRNG, records receipt, applies predetermined mechanical constraints, then AI narrates. Retry same action returns same receipt. No reroll unless material new exposure/time/actions; no changing threshold, constraints or stakes after result. If resolution invalid, recover same receipt, do not redraw.
- Public receipt exposes safe facts and roll per preference; secret checks never reveal hidden NPC plans, thresholds, or future events. Do not silently ignore failed service or pretend a roll happened.
- Ordinary routine, certain events and trivial actions don't need rolls. Use meaningful actions and independent world exposures, not number of messages. A high roll can benefit even a low-stat character within feasibility; expertise improves thresholds. Calibration is a game design choice, not empirical historical odds.
 
### Validation before shipping
Unit tests on all 21 faces, monotonic margins, boundary thresholds, no modulo bias, replay/idempotency, stale revision rejection, recovery after interruption, no secret leakage, old checkpoint migration. Statistical smoke tests for uniformity and extreme rates (not proof of RNG security). Adversarial scripted tests for flattery, moral bias, reroll attempts, contradictory state patches, threshold inflation and average reversion. Multiple long campaigns; monitor actual distribution and world continuity. AI still supplies semantic interpretations; external randomness alone cannot eliminate bias. No deployment until implementation and access model are agreed.
 
### Design references
- D&D 2024 Basic Rules, Playing the Game: https://www.dndbeyond.com/sources/dnd/br-2024/playing-the-game
- Pathfinder 2e, Degrees of Success: https://app.demiplane.com/nexus/pathfinder2e/rules/degrees-of-success
- Blades in the Dark, Action Roll and Effect: https://bladesinthedark.com/action-roll and https://bladesinthedark.com/effect
- Web Crypto randomness: https://developer.mozilla.org/en-US/docs/Web/API/Crypto/getRandomValues
