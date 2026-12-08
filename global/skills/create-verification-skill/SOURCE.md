# Source

Lauren Tan's `create-verification-skill` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/create-verification-skill/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Replaced hardcoded `.cursor/skills/verify-<app>/` with multi-harness skill discovery (`.agents/skills/verify-<app>/` symlinked from `.claude/skills/verify-<app>`, or reusing an existing project skills directory) so Claude Code and other harnesses all discover one source.
- Aligned proof-artifact paths with `global/AGENTS.md` `File locations` (`out/verify-<app>/` in the worktree, scratch in `/tmp`).
- Inlined the feature-map structure and every-entry-point proof rules instead of copying the 3-file `references/feature-map-example/` directory (leaving out the sample Notes app recipes).
- Replaced the Step 5 pointer to `/maintain-verification-skill` (not installed) with a handoff note to update the skill and feature map when user flows change.
- Removed em dashes to match `global/skills/prose/`.
