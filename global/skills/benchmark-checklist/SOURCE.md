# Source

Lauren Tan's `benchmark-checklist` skill from `pstack`, MIT licensed:

- Repository: https://github.com/cursor/plugins
- Revision: `ecaecf2a4bcdf75d2e0ebfcd3a20dcdbcb2320a8`
- Path: `pstack/skills/benchmark-checklist/SKILL.md`
- License copied from `pstack/LICENSE` at the same revision.

Local changes to `SKILL.md`:

- Removed `disable-model-invocation: true` so agents can load the checklist automatically before reporting a measured speedup or regression (without relying on a `/poteto-mode` router).
- Dropped the `Other perf material` section referencing `pstack`'s `Perf issue` and `Hillclimb` playbooks, which are not installed.
- Replaced the arrow in the report example with plain wording to match `global/skills/prose/`.
