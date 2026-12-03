---
name: request-review
description: Brief a reviewer and act on its findings. Load before you ask for a review, act on review findings, or run a swarm of cheap models.
---

# Request a review

Tell the reviewer to load `review`, and give it:

* **Revision.** Commit first and name the commit, so the reviewer reads a fixed revision,
  not half-applied fixes.
* **Spec.** Task requirements, project rules and the work's claims, so the work can't
  narrow its own spec. For rules or structure, ask where each line belongs as well as what
  it means.
* **Correct alternatives.** The project's own solutions that the task still supports.
* **Scope.** Ask it to flag deleted comments and edits beyond the task.
* **Settled findings.** Findings rejected in earlier gates, with reasons.
* **Re-checks.** Name the earlier findings. Send it to the same reviewer, in its existing
  thread, unless that reviewer's family wrote the fix or it has no quota. Then use the
  next eligible gate.

## Act on gate findings

* Judge severity yourself, because reviewers rate high. A blocker causes serious harm or
  makes the central claim false. A major gives a user who follows the work a wrong
  outcome, breaks a stated behavior or rejects a correct alternative.
* Fix a finding by correcting or cutting what it flagged. Every sentence a fix adds is a
  new claim: check its evidence before the re-check, or the next round finds it.
* Fix every real blocker and major. Accepted suggestions join the spec. Get a re-check
  after fixing a blocker, a major or an accepted suggestion. Fixes to minors alone need
  none.

## Cheap models

Don't use cheap models to judge whether a change is correct: in a trial and in gated PRs
they caught none of the majors the gate later found. Use them for swarms: many narrow
checks run in parallel over a fixed revision, such as every claim, quote or link, and
blind-reader probes, including blind comparisons of two versions. They catch house-rule
slips, broken links and misquotes. They miss overstated claims, such as tables, labels or
summaries that go beyond their sources, and subtle bugs in code or tooling. Treat each
finding as a lead to verify, and never let a clean swarm replace a gate.
