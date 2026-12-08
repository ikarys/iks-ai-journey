# 0001. Agent config working policies (phase 1 decisions)

- **Status:** Accepted
- **Date:** 2026-12-08
- **Deciders:** Ikarys

## Context and Problem Statement

The single-source config design
([spec](../specs/2026-12-08-single-source-config-design.md)) left six policy
questions open. The scattered configs either contradicted each other on them or
held machine-specific content that does not belong in a generic repo. Phase 2
cannot split the real `CLAUDE.md` into `global/` until each one has one answer.

The design spec asked for a single ADR. These six small, related policy
choices are therefore recorded together rather than one per file.

## Decision Drivers

- Reliability and clarity of agent behaviour first, portability second, token cost third.
- Generic repo: no model names, providers, endpoints or per-machine facts.
- One rule lives in one place; no contradictions between files.

## Decisions

### 1. Tests

- **Options:** (a) always test the backend; (b) propose tests and wait for approval;
  (c) hybrid: critical paths always, the rest on approval.
- **Chosen: (a).** The backend is always tested, without asking. Frontend tests stay
  optional. A project may override this in its own `AGENTS.md`.
- **Consequence:** the project-level "no unit tests unless I validate first" rule in
  this repo's `.claude/CLAUDE.md` is removed in phase 2.

### 2. Prose compression and code minimalism

- **Options:** (a) caveman off, ponytail on; (b) caveman on by default; (c) both off.
- **Chosen: ponytail everywhere, caveman removed.** Caveman is not just off by default:
  it leaves the shared config. Ponytail (minimal code) is enabled in every tool.
- **Consequence:** phase 2 drops the caveman plugin, its intensity setting in
  `PERSONAL.md`, and the "prose-compression" token-economy rule.

### 3. Single source for durable preferences

- **Options:** (a) central memory (mem0) when available, plus tool-local file memory;
  (b) repo only; (c) mem0 only.
- **Chosen: (a).** Stable rules live in the repo (`global/`). Durable facts about the
  user and projects go to the central memory when it is available. Tool-local file
  memory keeps only notes that matter to a single tool.
- **Consequence:** `global/procedures/memory.md` is written conditionally ("if a
  central memory is available…").

### 4. Delegation threshold to a cheaper executor

- **Options:** (a) bulk work only; (b) everything except one-line edits (current rule);
  (c) only on request.
- **Chosen: (a).** Drafts, code, refactors and summaries are delegated. One-line edits
  and small, tightly interlinked changes are done directly. This relaxes the current
  rule, which delegated even small interlinked changes.
- **Consequence:** `global/procedures/delegation.md` states the threshold; it applies
  only when an executor is available.

### 5. Cline Pass section

- **Options:** (a) move it to the machine-local env file until it expires
  (2027-07-17); (b) drop it.
- **Chosen: (b).** Dropped now. The local LLM remains the only cheaper executor. No
  second-executor tier or escalation order is carried over.
- **Consequence:** the Windows `CLAUDE.md` section is not migrated. The backup in
  `~/backups/agent-config-2026-12-08/` keeps it.

### 6. `game-ui-mobile` skill

- **Options:** (a) import it into `global/skills/`; (b) drop it.
- **Chosen: (b).** It is not imported. The backup keeps a copy.

## Consequences

- Good: phase 2 has one answer for every conflict found in the inventory.
- Bad: caveman and Cline go away entirely. Bringing either back takes a superseding ADR.
- Follow-up (phase 2): apply decisions 1–6 when splitting `CLAUDE.md` into
  `global/AGENTS.md`, `TASTE.md` and `procedures/`. Remove `game-ui-mobile` from
  `~/.agents/skills` only in phase 5, with explicit approval.
