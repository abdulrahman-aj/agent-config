---
name: t3-insights
description: Mine the user's T3 thread history on every linked machine for friction and unused capabilities, then propose up to five config fixes and land the accepted ones as PRs. Use when the user asks for insights, a retro over their T3 history, or how to improve their agent setup.
---

# T3 insights

Find the few changes to the user's agent config that would most improve their productivity, backed by
evidence from their own T3 history. Fewer, stronger findings beat coverage: a weak proposal costs the user
attention and grows the rules they have to maintain.

You are the judge. Do every judgment yourself: what counts as a pattern, which fix, whether config already
covers it, what it pays. Delegates only gather evidence.

## 1. Window

The marker file `~/.local/share/agent-config/t3-insights/last-run.json` maps each machine's T3
environment id to the end of the last window collected from it. Ask with the picker: **7 days**,
**14 days**, or **since last run** (offer it only when the marker exists). For since last run, each machine
starts from its own entry, or 7 days back if it has none.

Fix the window's end once, as the current UTC time in ISO form, and pass it as `--until` to every
extractor, so all machines cover the same window.

## 2. Collect

Put this run's files in `~/.cache/agent-config/t3-insights/<UTC date>/`. Title every delegate you start
`t3-insights: <purpose>`. The extractor leaves out threads with that prefix, so later runs don't mine
this one.

* **This machine.** Run `python3 <this skill's dir>/extract.py --since <start> --until <end> --out <run
  dir>/local.json`. `--since` takes `7d` or `14d` (counted back from `--until`) or the machine's marker
  timestamp.
* **Linked machines.** Call `t3_environment_links`. For each reachable one, start one child with
  `delegate_task` (`target.environmentId` set, title `t3-insights: gather <label>`) on the first cheap
  worker in the Model selection table. If the machine has no project for this repo, `delegate_task`
  refuses; pass `target.projectId` of any project there (`t3_project_list` with that `environmentId`),
  since the child only runs a command. On a quota failure, retry once on the next cheap row. If none can
  start, skip the machine and say so in the report. Never move up to a scarce or expensive row for
  gathering. A linked machine on a different T3 version can take many minutes to relay the result; wait
  for it, and read the digests you already have meanwhile.
* **Pinned script.** The URL is
  `https://raw.githubusercontent.com/abdulrahman-aj/agent-config/<sha>/global/skills/t3-insights/extract.py`,
  where `<sha>` is `git -C <this skill's dir> rev-parse HEAD`. If `git branch -r --contains <sha>` shows no
  `origin` branch, the script isn't published at that commit: skip the linked machines and tell the user to
  push.
* **Child brief.** Tell the child to run this exact command and reply with its stdout verbatim in one
  fenced `json` block, or with the error, and not to filter, summarize or judge it:
  `script=$(curl -fsSL <url>) && python3 -c "$script" --since <start> --until <end> --max-chars 60000`.
  A failed download stops the command, and nothing is left on disk. `--max-chars` makes the extractor trim its
  own output (oldest records first, counted under `machine.trimmed`) so the child can relay it whole.
  Save each reply to `<run dir>/<label>.json`.
* **Schema errors.** The extractor exits non-zero with `unsupported T3 schema` when T3's database changed.
  Report it for that machine and carry on with the others; fixing `extract.py` is a separate task.

The digest holds: every message the user typed, each with the tail of the assistant turn before it;
failed, cancelled and interrupted runs with their reason; counts of runs by model and effort, tool calls,
skill loads (including Codex's reads of a `SKILL.md`) and delegations by role and model; and the
highest-friction threads. Threads that loaded t3-insights or carry its title prefix, and their children,
are already left out. Each record names its thread; `threads` gives
the title, project and `t3-thread://` link.

## 3. Read the config first

Before reading the digests, read what is already in place, so you never propose what exists: the global
`AGENTS.md` (Model selection and Review included), the list of skills and their descriptions, the
`AGENTS.md` of each project the digests mention most, and the ledger
(`~/.local/share/agent-config/t3-insights/ledger.md`).

## 4. Find candidates

Read the digests in slices (they are one record per line). Look for:

* **Corrections.** The user redirects, repeats, reverts or pushes back. The assistant excerpt shows what
  provoked it. Subtle pushback counts ("hmm", "not quite", restating the ask).
* **Violated rules.** A correction that maps to a rule the config already states means the rule isn't
  working. Find out why before proposing more words.
* **Delegation failures.** Quota failures, interrupted or cancelled children, reviews or research sent to
  expensive models when a low-cost row fits, one family carrying the load when its quota keeps running out.
* **Repeated manual work.** The same multi-step request across threads that a script, Makefile target or
  skill could do.
* **Unused capabilities.** Skills, T3 tools or table rows that never appear in the stats although the
  user's work called for them. Compare `skill_loads` and `tool_calls` with what is installed and available.

For up to five candidates where the quotes aren't enough, read the thread with `t3_thread_read`
(`environmentId` for a linked machine). A long one may go to a low-cost child that returns the relevant
passages verbatim.

## 5. Keep only what earns it

Keep a candidate only if all of these hold:

* It shows up in at least two distinct threads. One sighting goes to the ledger as *watching*.
* Fixing it would change what an agent or the user does next time. Drop no-ops: rules a model follows
  anyway, or restatements of what the environment already enforces.
* Config doesn't already cover it, and it isn't rejected in the ledger. If config covers it and it still
  happens, the finding is that the existing rule fails.
* It will still matter in six months, not just for this week's task.

Pick the fix at the highest level that works:

1. A script or Makefile target, so the work stops being manual.
2. A check, test or hook that catches the mistake mechanically.
3. A skill edit, so the guidance loads only where it applies.
4. An `AGENTS.md` line, last, because it costs context in every session.

Deleting a stale, redundant or no-op rule is a valid proposal and often the best one.

## 6. Report

In chat, at most five proposals, strongest first. Each gets:

* **Friction:** what keeps happening, in one sentence.
* **Evidence:** two or more thread links, each with a short quote.
* **Fix:** the repo, the file and the concrete change (or the script to add).
* **Payoff:** what it saves: turns, corrections, failed runs, minutes.

Then at most three lines of stats worth knowing, the machines skipped and why, and how many candidates went
to *watching*. Then ask one picker question per proposal: **apply**, **watch** or **reject**.

## 7. Apply and record

* **Ledger.** Update `ledger.md`: put rejected proposals under `## Rejected`, and proposals the user chose
  to watch plus single sightings under `## Watching`. Give each entry a one-line summary, thread links and
  the dates it was seen. Propose a watching entry again once it has new evidence and meets step 5. Applied
  findings need no entry, since the PR records them.
* **PRs.** Group applied proposals by repo. For each repo, start from a fresh worktree off its default
  branch on GitHub (clone it if there's no local checkout), make the edits, follow that repo's own test
  gate, get the review that the global `AGENTS.md` asks for, and open one PR. Link each PR.
* **Marker.** In `last-run.json`, set the window's end for each machine whose digest you collected.
  Leave skipped machines' entries alone, so their next run covers the gap.

## Sources

Adapted, not copied, from MIT-licensed work: Matt Pocock's `retro` and `writing-for-agents`
(github.com/mattpocock/skills), and Lauren Tan's `reflect`, `correct` and `automate-me` (pstack in
github.com/cursor/plugins) and `ruminate` (github.com/poteto/brainmaxxing). Claude Code's `/insights`
showed the failure mode to avoid: suggestions that ignore the config already in place.
