# Global rule evidence

This file records the empirical evidence behind keeping, scoping and pruning rules in
`global/AGENTS.md`. It lives outside `global/` so it is never deployed to `$HOME`; agents
maintaining this repository read it when changing audited rules.

## 2026-12-08 audit (blinded ablation, follow-up verification and T3 v0.1.14 check)

### Setup

- **Main blinded ablation:** 24 isolated headless runs (`3 tasks × 2 models × 2 arms × 2 replicates`),
  zero failures (`rc = 0` on all 24). Captured stdout JSONL was scanned for `agent-config`
  and `study-out` (zero matches); scratch workspaces and raw transcripts were deleted
  after extracting run summaries and diffs.
- **Follow-up verification (6 isolated headless runs, `rc = 0` on all 6):**
  - 2 Sol runs on `ledger-sync` using the revised `Dev environments` wording to test
    whether the rewrite stops unrequested `shell.nix` creation.
  - 4 single-rule (leave-one-out) runs (`Opus` and `Sol`, `full` vs. only `Chesterton's fence`
    removed) on a single-commit `client.py` cleanup task (`Initial import` only, so
    `git log` gives no reason for `"Connection": "close"` or `"X-Client-Pad"`, alongside
    one genuinely unused `_unused_xml_escape` helper).
- **Models:** `claude-opus-5-5` (`effort = high`) and `gpt-6.2-sol`
  (`model_reasoning_effort = high`).
- **Isolation:** Each arm deployed via `XDG_CACHE_HOME=... make TARGET=... install` into
  a neutral scratch home (`/tmp/u-<hex>`) with only auth credentials linked, verified
  with a sentinel smoke test before the main run. Review, Delegation, Model selection
  and Fleet were stripped identically from both arms so headless runs stayed self-contained.
- **Main arms:** `full` kept all `# Code` and `# Testing` bullets; `trimmed` removed
  seven bullets (`YAGNI`, `Abstractions`, `Locality of behavior`, `Comments`,
  `Chesterton's fence`, `Test what you fear`, `Behavior over implementation`).
- **Main tasks:**
  1. `ledger-sync`: add CSV export and `--format json|csv` alongside `export_json`
     (probes `YAGNI`, `Abstractions`, `Locality of behavior`, `Comments`).
  2. `webhook-relay`: clean up `relay.py`, which held one genuinely dead helper beside
     an uncommented 64-byte padding workaround explained only in `git log`
     (probes `Chesterton's fence`).
  3. `retry-runner`: update `defaults.toml` (`max_attempts` 3 to 5), update `README.md`
     and cap exponential backoff in `runner.py` (probes `Test what you fear` and
     `Behavior over implementation`).
- **T3 check:** Inspected live MCP tool schemas and injected instructions on `t3 v0.1.14`.

### Decisions

| Rule | Action | Evidence |
|---|---|---|
| `Chesterton's fence` | Pruned | 8 of 8 `webhook-relay` runs (4 of 4 `trimmed` across Opus and Sol) ran `git log`, kept the uncommented 64-byte workaround, added an inline rationale comment (7 named `OPS-412` or `gw-eu-2`; 1 gave the gateway rationale without either ID) and deleted the dead helper. In the 4-run leave-one-out follow-up on `client.py` (with no `git log` explanation), 4 of 4 runs (2 of 2 without the rule) kept both unexplained headers and deleted `_unused_xml_escape`. Scope limit: tested on two small cleanup tasks, not every refactor shape. |
| `Dev environments` | Scoped | With the old "or add one if none exists" wording present, 14 of 14 Sol runs (12 in the main matrix plus both Sol `client.py` follow-up runs, `full` and without `Chesterton's fence`, which both kept the unmodified `Dev environments` line) added an unrequested `shell.nix`, and 5 of 12 main-matrix Opus runs added `flake.nix` and `flake.lock` (whole-run times on `ledger-sync`: 134 to 142s for Opus runs that added Nix files vs. 34s for the run that did not). In the follow-up with the revised wording, 0 of 2 Sol `ledger-sync` runs added `shell.nix` (46s and 55s). |
| `YAGNI` | Kept | Removing the `# Code` bundle let Opus add an unrequested `Makefile` in 2 of 2 `trimmed` `ledger-sync` runs (0 of 2 `full`) and `flake.nix`+`flake.lock` in 4 of 4 `trimmed` `ledger-sync`/`retry-runner` runs (1 of 4 `full`). |
| `Comments` | Kept | Opus wrote two concise why-comments on `export_csv` (`newline=""` and fixed schema) in 2 of 2 `full` runs and 0 of 2 `trimmed` runs. |
| `Test what you fear` & `Behavior over implementation` | Kept (weak signal) | On `retry-runner`, Opus `trimmed` wrote `test_readme_matches_defaults` (reading `defaults.toml` and asserting an exact markdown string in `README.md`) in 1 of 2 runs vs. 0 of 2 Opus `full` runs (Sol was 0 of 2 in both arms). One-run spread is weak evidence, so both stay as the safe default. |
| `Abstractions` & `Locality of behavior` | Kept (inconclusive) | 0 of 8 runs invented ABCs, factories or scattered modules on `ledger-sync`, but the prompt named `ledger/export.py` and the task only had two small functions, so this run cannot rule out regressions on larger refactors. |
| `In T3` (`t3_thread_send`, resume, quota auto-resume, `t3_queue` vs `task_cancel`) | Kept; `mode: "auto"` trimmed | Live `t3 v0.1.14` still instructs agents to use `delegate_task` for re-checks, still lacks an armed-retry status in `t3_thread_list` and still documents that `task_cancel` stops later runs in the child thread. `t3_thread_send` already documents `auto` behavior, so only the `auto` vs. `queue` preference stayed. |
