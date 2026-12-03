# Documentation index

Start with the repository `README.md`. This folder holds everything else.

## Using it

- `RELEASE_PLAN.md` — audit, phased plan, and current release status.
- `HARNESS.md` — the weft coding harness: tools, permissions, sessions.
- `ENVIRONMENT.md` — what `weft env` reports.
- `TRAINING.md` — dataset store and QLoRA workflow.
- `SI_CONTEXT.md` — per-workspace context the dashboard keeps.

## Background and history

Moved here from the repository root; these describe earlier designs and
naming, and may lag the code.

- `CLOTHOS_USER_MANUAL.md`, `CLOTHOS_PLAIN_ENGLISH_GUIDE.md` — user-facing guides.
- `ClothOS-Streamlined.md`, `ClothOS_Documentation.md`, `ClothOS_structure.md`,
  `ClothOS_Gaps_Report.md` — architecture notes and known gaps.
- `DEVELOPER.md`, `NEXT_STEPS.md` — contributor notes.
- `CHANGELOG_REFACTOR.md` — the module move that produced `loom/`.
- `WORKSPACE_MASTER_DIGEST_AND_TRAJECTORIES.md` — workspace digest.
- `AGIT_AUTOMATED_GENERAL_INTELLIGENCE_OF_THINGS.md` — concept note.

## Layout

- `loom/` — the installed package. Everything importable lives here.
- `scripts/windows/`, `scripts/unix/` — launchers, grouped by platform.
- `apps/`, `guis/` — desktop, React Native and web front ends.
- `servers/` — MCP servers.
- `tools/` — maintenance and release helpers.
- `tests/` — pytest suite.
