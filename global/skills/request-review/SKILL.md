---
name: request-review
description: Brief a reviewer and act on its findings. Load before you ask for a review or act on review findings.
---

# Request a review

## Pick the reviewer

A model from a family other than the author's reviews the work (the Family column in
Model selection):

* **Claude work.** Astra reviews it.
* **Astra's work.** Opus reviews it.
* **Neon's or other work.** Astra or Opus, whichever has quota, reviews it.

Neon doesn't do routine reviews unless the user asks, so if no eligible reviewer has quota,
schedule a wake for the earliest reset. Check YAGNI first.

## Brief the reviewer

Tell the reviewer to load `review`, and give it:

* **Revision.** Commit first when committing, confirm checks ran on that commit and name
  it. When commits aren't authorized, give the uncommitted diff as a patch with its base
  commit, and confirm checks ran on that tree. Either way, the reviewer reads a fixed,
  verified revision rather than half-applied fixes.
* **Spec.** Task requirements, project rules and the work's claims, so the work can't
  narrow its own spec. For rules or structure, ask where each line belongs as well as what
  it means.
* **Correct alternatives.** The project's own solutions that the task still supports.
* **Settled findings.** Findings rejected in earlier gates, with reasons.
* **Re-checks.** Name the earlier findings. Send it to the same reviewer, in its existing
  thread, unless that reviewer's family wrote the fix or it has no quota.

## Act on gate findings

* Judge severity yourself, because reviewers rate high. A blocker causes serious harm or
  makes the central claim false. A major gives a user who follows the work a wrong
  outcome, breaks a stated behavior or rejects a correct alternative.
* Fix a finding by correcting or cutting what it flagged. Every sentence a fix adds is a
  new claim: check its evidence before the re-check, or the next round finds it.
* Fix every real blocker and major. Accepted suggestions join the spec. Get a re-check
  after fixing a blocker, a major or an accepted suggestion. Fixes to minors alone need
  none.
