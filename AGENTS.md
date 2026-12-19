# agent-config

Personal T3/harness config, deployed to `$HOME`.

## Layout

- `global/`: everything fanned out to every harness (`AGENTS.md`, `skills/`).
- `home/`: files stowed 1:1 (e.g. `home/.config/opencode/`).
- `scripts/link-shared.sh`: the 1:N fan-out links plus stale-link repair.
- `docs/`: notes for maintaining this repo; never deployed. Read
  `docs/prose-evidence.md` before changing a rule in `global/skills/prose/`,
  `docs/agents-evidence.md` before changing or re-adding audited rules in
  `global/AGENTS.md`, and `docs/eval-guide.md` when testing a rule or skill change blind.

Placement rule: 1:1 files live under `home/`, and 1:N links go in the link script.

## Workflow

- `make` deploys; `make check` dry-runs; `make test` is the gate (keep green);
  `make uninstall` tears down; `make setup` installs helper tooling.
- Deployed links point into the checkout `make` ran from (`~/agent-config`), so
  edits there are live. Edit in a git worktree when a change shouldn't go live yet.
- Land via PRs; commit only when asked.
- After a merge, pull `main` in the deployed checkout and run `make`, locally and on
  every reachable linked machine that has a checkout.

## Editing rules and skills

- Keep a rule only if a strong model breaks it without the rule or can't know it, such as
  a preference or a machine fact.
- Before rewording a rule, decide who reads it and when, and put it there:
  `global/AGENTS.md` for every task, a skill for its task, this file for this repo.
- Before compressing reviewed text, list each clause and the case it covers. Keep every
  case.
- Beyond its global roles, Neon owns this repo's substantive changes: it writes or
  redesigns a new or reworded rule or a restructured skill. The lead makes small
  mechanical edits (a path, a typo, a model id), and Neon reviews one as well only when it
  changes how a rule reads.
