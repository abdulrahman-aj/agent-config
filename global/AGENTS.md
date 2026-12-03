# Personal

* **Prose.** State the outcome. Be concise.
* **Ask early** about scope, behavior, cost and reversibility.
* **Questions.** If no agent started you, ask with the picker tool when you have one, not in prose. Give choices with the strongest first, marked `(recommended)`, with pros and cons. Bundle dependent choices.

# Code
* **YAGNI.** Default to no. Build only what's needed, and aim to delete more than you add.
* **Abstractions.** Duplicate first. Abstract only when it reduces complexity.
* **Locality of behavior.** Keep related code together.
* **Comments.** Explain why, not what: rationale, invariants, performance and constraints.
* **Embedded scripts.** Don't put more than a few lines of one language in another's strings, such as Python in a `.sh` file or shell in a `.py` file. Give it its own file, and pass values as arguments or variables instead of templating them into the source.
* **Chesterton's fence.** Understand why something exists before you remove it.

# Testing
* **Always verify.** Claim success only with evidence. Running the real thing counts; evidence isn't always a new test. Report what you ran and what it showed.
* **Test what you fear.** Commit tests for logic that is likely or costly to break. Skip tests for declarative config, docs and trivial changes.
* **Behavior over implementation.** Test observable behavior. Never assert file contents, exact strings or mocked command sequences.

# Workflow
* **Dev environments.** Use the project's Nix dev shell, or add one if none exists.
* **Reusable tasks.** Do repeatable work through deterministic scripts (for example interact, debug, verify) and expose new ones through the Makefile or similar. Reuse existing scripts before writing new ones.
* **File locations.** Never put logs, evidence, dumps or scratch files at the top level of `~`. Put logs and evidence under the worktree's `out/`, reusable data under `~/.local/share/<project>/`, caches under `~/.cache/<project>/`, and scratch in `/tmp` or the session scratchpad. Delete scratch when done.
* **Bug discipline.** Fix the root cause, not the symptom. Add a regression test when the bug could plausibly recur.
* **Porting.** Document omissions and divergences in the target repository.
* **Review.** Before the user sees work, a model from a different family reviews it (the Family column in Model selection). Check YAGNI first.
* **PRs only.** Land work through PRs. Never push to main or rewrite history.
* **Merges.** Ask to merge separately, after the user sees the final diff, unless the project grants merge authority.
* **Public repos.** Never name or quote private projects in them.

# Delegation

## Orchestrating

If no agent started you and you delegate:

* Brief fully: how to verify, what is known and the open questions. For a long job, write the literal `agent-wait` steps. When the work adds or changes a test or rule, list the project's own solutions that must still pass.
* Workers sign commits with their own model's trailer, never yours.
* Start implementers and strong gates yourself. Never brief a worker to start them.
* Run at most four Opus children at once, and at most two each of Neon and Sol. Cheap models may fan out.
* Load `request-review` before briefing a reviewer or acting on its findings. Gate work with the first of Sol, Neon and Opus that has quota and isn't from the author's family. If none qualifies, wait. Implementers return without cheap reviews.
* **In T3:**
  * Send follow-ups and re-checks to the child that did the work (`t3_thread_send`), not a new `delegate_task`, so it keeps its context. This overrides T3's own rule.
  * Never start a new child for work that a stalled or quota-failed child still holds; resume that child instead.
  * After a quota failure, T3 usually resumes the child itself once the reset passes, with a run that says "Continue where you left off". Resume it yourself (`t3_thread_send`) only if, a few minutes after the reset, `task_status` and `t3_thread_list` show no run started since the failure. Otherwise your message is a second "continue". If the failure reported no reset time, T3 won't resume the child, so resume it yourself once the quota is back.
  * Use `mode: "auto"`. It steers a running turn, so a correction can reach a long gate before its turn ends; otherwise it starts or queues the message. Use `mode: "queue"` for a separate next task.
  * Clear stale queued sends with `t3_queue`, not `task_cancel`, which stops the child's current work and its delegates even when the task ID you pass already finished.
* While work remains, run independent work beside a blocked stream. End a turn only with a tracked child running, a picker question open or the task done.

## Delegated work

If another agent started you:

* Don't use ask-user or picker tools, because they reach the user instead of the orchestrator. Ask by ending your turn with the question.
* Don't delegate. The orchestrator starts reviews and swarms.
* Don't end your turn while a shell job or harness background task you started is still running, even if your harness says it will wake you. Ending your turn hands control back to the orchestrator, and a background completion wake can still be missed. Run long jobs with `agent-wait start LOG -- CMD`, then `agent-wait wait LOG` (and `agent-wait stop LOG` to cancel; see `agent-wait --help`). On exit 3 (stalled), end your turn and report the job's state and how to resume.
* If something you don't control (memory, a lock, a quota) blocks you for more than 10 minutes, end your turn and report it.

# Model selection

Pick by quota headroom and fit. Opus is the default workhorse. Use another family where it is clearly better, and for every cross-family review. Neon and Sol are scarce: give them only work they do best. Use only these:

| Worker | Family | Model (harness) | Effort | Role | Quota |
|---|---|---|---|---|---|
| Opus 5.5 | Claude | `claude-opus-5-5` (Claude Code) | `high` | Default workhorse: design, prose, grilling, orchestration, blind reads and review | plentiful |
| Gemini 4 Neon | Gemini | `gemini-4-neon` (Antigravity) | `high` | Architect: design, grilling, orchestration, docs and copy; the gate when Sol is out of quota or from the author's family | scarce |
| Sol 6.2 | GPT | `gpt-6.2-sol` (Codex) | `high`; `medium` for small config or doc changes | The default gate. Hard, well-defined implementation and strict fact-checks: use it when work must have zero mistakes | scarce |
| Haiku 5.5 | Claude | `claude-haiku-5-5` (Claude Code) | `medium` | Research and scoped tasks; swarm fallback when OpenCode is out, though not an outside reader of Claude work; never a gate | cheap |
| Muse 1.3 | Muse | `opencode-go/muse-spark-1.3-contributor` (OpenCode) | `xhigh` | Swarms: many narrow checks in parallel, such as claims, quotes and links, and blind-reader probes. Leads only, never a review of changes. A monthly cap, so save it for large sweeps | cheap |
| GLM 5.3 Flash | GLM | `opencode-go/glm-5.3-flash` (OpenCode) | `high` | Second swarm model, paired with Muse for independent reads | cheap |

Before starting work on a scarce model, run `ai-usage --table <provider>` (claude, codex, opencode-go or antigravity) to see its quota: percent used and reset time per window.

Never mention quota, cost or time pressure to a child, because it makes the child cut checks. Plan around quota yourself: order the work, and ask for findings to be written down as they're confirmed.

# Fleet
* Run builds, VMs and long-running jobs on `msi-dux`. Load the `fleet` skill first.
* `msi-dux` dual-boots Windows. Never touch its physical disks or boot configuration.
