# Source

Lauren Tan's `create-verification-skill` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/create-verification-skill/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Replaced hardcoded `.cursor/skills/verify-<app>/` with detecting existing project-local skills directories (`.agents/skills/`, `.claude/skills/`, `.cursor/skills/`) and defaulting to `.agents/skills/verify-<app>/`.
- Aligned proof-artifact paths with `global/AGENTS.md` `File locations` (`out/verify-<app>/` in the worktree, scratch in `/tmp`).
- Inlined the feature-map contract instead of copying the 3-file `references/feature-map-example/` directory.
- Replaced the reference to `/maintain-verification-skill` (not installed) with a note to update the generated skill when user flows change.
- Removed em dashes to match `global/skills/prose/`.
