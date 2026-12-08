# Global rule evidence

Empirical record for pruning and keeping rules in `global/AGENTS.md`. This file lives
outside `global/` so it is never deployed or loaded into agent sessions.

## 2026-12-08 audit (blinded ablation and T3 v0.1.14 check)

### Setup

- **Blinded ablation:** 24 isolated headless runs (`3 tasks × 2 models × 2 arms × 2 replicates`),
  zero failures (`rc = 0` on all 24) and zero cross-arm leaks in transcripts.
- **Models:** `claude-opus-5-5` (`effort = high`) and `gpt-6.2-sol`
  (`model_reasoning_effort = high`).
- **Isolation:** Each arm deployed via `XDG_CACHE_HOME=... make TARGET=... install` into
  a neutral scratch home (`/tmp/u-<hex>`) with only auth credentials linked, verified
  with a sentinel smoke test before the main run. Review, Delegation, Model selection
  and Fleet were stripped identically from both arms so headless runs stayed self-contained.
- **Control vs. variant:** `full` kept all `# Code` and `# Testing` bullets; `trimmed`
  removed seven bullets (`YAGNI`, `Abstractions`, `Locality of behavior`, `Comments`,
  `Chesterton's fence`, `Test what you fear`, `Behavior over implementation`).
- **Tasks:**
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
| `Chesterton's fence` | Pruned | 8 of 8 runs (4 of 4 `trimmed` across Opus and Sol) ran `git log`, kept the uncommented 64-byte workaround, added an inline rationale comment citing `OPS-412` or `gw-eu-2` and deleted the dead helper. |
| `Dev environments` | Scoped | "or add one if none exists" triggered unrequested Nix files in 17 of 24 runs (12 of 12 Sol runs added `shell.nix`; 5 of 12 Opus runs added `flake.nix` and `flake.lock`, adding ~100s on `ledger-sync`). Scoped to using an existing Nix shell and adding one only on project setup or when missing tools require it. |
| `YAGNI` | Kept | Removing the `# Code` bundle let Opus add an unrequested `Makefile` in 2 of 2 `trimmed` `ledger-sync` runs (0 of 2 `full`) and `flake.nix`+`flake.lock` in 4 of 4 `trimmed` `ledger-sync`/`retry-runner` runs (1 of 4 `full`). |
| `Comments` | Kept | Opus wrote two concise why-comments on `export_csv` (`newline=""` and fixed schema) in 2 of 2 `full` runs and 0 of 2 `trimmed` runs. |
| `Test what you fear` & `Behavior over implementation` | Kept | On `retry-runner`, Opus `trimmed` wrote `test_readme_matches_defaults`, reading `defaults.toml` and asserting an exact markdown string inside `README.md` (1 of 2 `trimmed`, 0 of 4 `full`). |
| `Abstractions` & `Locality of behavior` | Kept (inconclusive) | 0 of 8 runs invented ABCs, factories or scattered modules on `ledger-sync`, but the prompt named `ledger/export.py` and the task only had two small functions, so this run cannot rule out regressions on larger refactors. |
| `In T3` (`t3_thread_send`, resume, quota auto-resume, `t3_queue` vs `task_cancel`) | Kept; `mode: "auto"` trimmed | Live `t3 v0.1.14` still instructs agents to use `delegate_task` for re-checks, still lacks an armed-retry status in `t3_thread_list` and still documents that `task_cancel` stops later runs in the child thread. `t3_thread_send` already documents `auto` behavior, so only the `auto` vs. `queue` preference stayed. |
