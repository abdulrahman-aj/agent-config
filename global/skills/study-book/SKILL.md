---
name: study-book
disable-model-invocation: true
description: Write a personal study book and typeset it as a PDF. Use when someone wants long material they will study and act on, such as a book, a course, or an owner's manual; not for short docs, READMEs or single pages.
---

# Study book

You know how to write, teach and review. Earlier books still went wrong in the ways
below.

## Principles

1. **You own the book.** Workers and reviewers propose; nothing counts until you check
   it. Workers report unverified success, so read changes to checks and tests first,
   then prose line by line. Cheaper writers leave mannered lines, recaps, hedged claims,
   dropped explanations and confident wrong asides. Fix for the reader, not less work.
2. **Nothing is true until verified.** Check every claim against primary sources at the
   named edition or version, and definitions against the original author. Run what the
   book demonstrates in software and print only real run output, trimmed never edited,
   including sentence fragments and illustrative lines; work each derivation; perform
   each procedure. One implementation's behavior is not the standard's. A guarantee
   needs a reproduction or counterexample that fails without the mechanism, in worked
   designs and labs.
3. **Strong models gate, cheaper ones filter.** Cheap fact-checkers missed must-fix
   errors in new prose every round. A strong reviewer checks risky designs before you
   build them and gates every new or condensed section and every guarantee, because
   condensing turns conditional claims into absolute ones. For judgment work such as
   recurring ideas and their names, run a strong pass beside the cheap one so the cheap
   sweep doesn't anchor the answer.
4. **Fix the class, not the instance.** Name each finding's class and search for
   siblings.
5. **The scope decides coverage.** One scope statement lives in the plan and front
   matter, describing the book as it is and never promising unwritten chapters. Reader
   background sets examples and depth, never which needed topics stay. The page budget
   is a ceiling, pagination is fixed in layout not content, and narrower framing such as
   naming one part in a book about the whole is a scope bug.
6. **Content before form.** Tables, lists or headings chosen for rigor get filled to
   fit. Keep a column or item only if deleting it loses an answer to a reader question.

## Scope and plan

- Load `grill-me`. Settle background, what must stick months later after details fade,
  priority-ordered can-do goals, page and hour budget, real cases, where exercises take
  place and must not touch, screen or print, and allowed models per role. Survey the
  field yourself, propose a chapter TOC with can-do takeaways, budgets and exclusions,
  end on approval, and record everything in a plan file every brief cites.
- Give each book a private repository with `book/`, plus `lab/` for runnable labs, and
  ship the PDF as a release asset when hosted. Source material never enters the repo.
- If shared, describe the reader as a group and quote other books briefly inside your
  own explanation.
- Name what this book teaches that existing material doesn't; an outline matching an
  older book has missed the point.
- When replacing a source, audit its ideas section by section as covered, thin or out of
  scope, again after any restructure. Covering it is the floor, not the frame. Open
  chapters on the reader's problem, explain in the book's voice with one citation, and
  quote only where the source's words carry the argument; chapters built on the source's
  names read as commentary on it.
- Transferable lessons state the principle before the exercise or lab and show a second
  context where it behaves differently.
- Admit a tool only for a decision existing material can't show; put losers on a "what
  this book leaves out" page with a checked source.
- Decide teaching devices book-wide before drafting, because per-chapter choices drift.
- Plan return use and unprompted transfer before drafting. Add mixed "which approach
  fits?" review sets across chapters, such as part-end synthesis cases or a capstone
  task, without interleaving explanations themselves. Design job-based entry paths where
  returning readers start with recall questions and reread only what they missed, and
  experienced readers skip to the problems.
- Include a front-matter "how to use this book" note telling readers to predict before
  exercises, answer prompts before looking, expect it to feel hard, and return to the
  questions after a gap.
- If core principles recur across chapters, introduce each unnamed in context, compare
  cases to name it on a later meeting, and record where each is first met, named and
  reused in a back-of-book index, checked mechanically so every reuse comes after its
  naming chapter. Keep a recurring model only if every reuse compares it to the new
  case; past about four reuses per chapter they read as slogans.
- Label every linked heading from the start and point glossary entries at sections.
  A glossary entry that overlaps an entry in a reference section, such as a pattern
  catalogue, keeps a one-sentence definition before its pointer, because a bare pointer
  leaves the reader with nothing at lookup.
- If the book rates options, name labels after their test, never praise words, state
  each label's rule before the first entry, and have every rating say when it holds and
  what evidence would change it.
- Point to one official, free place to learn a tool when printed code needs it, the book
  tells the reader to adopt it, or a position recommends it without teaching it. Put the
  URL in a `#web()` footnote and verify the pointer's claim against that page.
- Build one sample chapter end to end and review it with the user before the rest.

## Write to teach

- Every section, exercise, question and aside serves a stated can-do goal and what must
  stick; cut interesting asides and detail that serve none.
- Open decision sections with a crux question by default, in plain prose or set off
  visually only for a chapter's key pivots, as a short attempt followed by full
  explanation, never discovery left to the reader. Never repeat a labelled opener in
  every section.
- Build the mechanism until the reader can predict the outcome. Target predictions at
  the section's central mechanism, have the reader write the prediction down, resolve it
  right away with the result or trace explaining why a plausible wrong prediction fails,
  and put your position after its reasons with its cost and flip threshold.
- Work a mechanism in full the first time, fade to a partial walkthrough later, then
  pose it as a problem for the reader. Compare two cases side by side and ask what they
  share before stating a principle.
- Nothing before an exercise's or question's answer may give it away, code comments and
  labels included; blind readers flagged prompts whose answer was already in view.
- Questions and cases ask the reader to produce a work-shaped answer in an unseen
  scenario, such as explaining, diagnosing or deciding with its cost, never picking an
  option or defining a term, and later chapters re-ask earlier chapters' must-stick
  ideas. Answers explain why the right answer holds and why the plausible wrong one
  fails, rather than restating the chapter body.
- Fix dense or stumbling passages with a worked example, a compact table or an annotated
  example or output line, not more prose caveats.
- Draw a small SVG diagram when prose tracks a timeline, state transitions, an
  interleaving or a multi-step flow; put labels inside the diagram and place explanation
  next to the diagram, equation or code it explains.
- Gloss specialist terms and forward references in one clause on first use so the reader
  can keep reading without flipping ahead.
- Apply the `prose` skill and its long-form reference to every new passage before
  committing, then reread every new table cell, caption, diagram label and shortened sentence against the prose it stands for,
  checking for every, any, only or always, a single outcome where the real one depends
  on conditions such as timing, order or input, one tool's or case's behavior stated as a
  general rule, and summaries that drop the conditions making a claim true.
- When editing prose that reads well, leave a sentence alone unless it needs decoding or
  is overloaded: roughly 35 words or more that chain cases with a semicolon, hang a list
  off a colon, or interleave options with their caveats. When you split one, put
  the main claim before caveats and details, keep framing conditions and linking
  openers at the front, and keep sequence and cause words such as before, while, then,
  so and because. Prefer plain words to compressed terms, but don't swap ordinary technical
  terms for longer paraphrases. State positions in plain first person, never under a
  label such as "My position:".
- Spend editing effort on joins between paragraphs and sections, not on polishing
  sentences. A sentence that ties a section's opening to what came before, restates a
  term defined far back, opens on a concrete actor and what breaks, names the idea
  before the machinery, or ends a section on the need the next one answers earns its
  length, so tightening passes must keep it. Bridge a section break on one side, not
  both, keep each such addition to a sentence or two, and judge pacing by reading whole
  chapters.

## Review and finish

- A different family fact-checks each chapter and fix diff, with a reproduction or a
  source for every finding.
- Besides fact-checks and principle 3's strong gate, a blind reader from another family
  reads the frozen PDF after each major revision to catch unannounced example switches
  and exercises before their rules. Add one fresh-context strong reader for book-wide
  defects.
- Reviews check accuracy, not teaching. Run a per-chapter reader probe in book order on
  rendered pages or extracted text up to the prompts, never source files or a full PDF
  where answers sit in reach. Have a cold reader write a short summary of what stuck
  without looking back, answer recall questions before you reveal the answers, and quote
  where they stumbled. Revise where recall or the model misses, measure improvement with
  a fresh reader, and test the top can-do goal with a checkable task.
- Correctness rounds pull a book toward a spec. Tell gates that a finding names what a
  reader would do or believe wrongly, or they flag claims that are incomplete but mislead
  no one. Cut a wrong claim the point doesn't need, and limit other fixes to the words
  that stop the mistake. A clause that answers the question its sentence raises, such as
  what happens past a limit, stays even when a gate added it. Cut a qualifier only if it
  answers no reader question and the claim stays true without it. Narrow a
  claim before extending a worked example; when each round's findings land in prior
  additions, re-cut the scope.
- After every batch, build and read changed sections with neighbors; before each blind
  read, read the whole book. Check running-example names, one home per case and idea,
  scope framings, exercise rules, and that readers can do each chapter's can-do goals.
  Where a block moved or was cut, read the paragraphs on both sides in built order for a
  prediction whose answer now sits above it, a definite reference such as "this table"
  before its setup, and a callback, "above" or label that now points the wrong way.
- Before release, run a cross-chapter contradiction sweep over thresholds, ratings,
  glossary definitions, cross-reference targets and universal claims.
- When the book prints commands or code, replay every printed command mechanically
  against its printed output and exit status.
- Before release, follow every printed setup procedure from the reader's starting state,
  with nothing installed or configured, and from a fresh clone where a repository is part
  of the setup. Then have a fresh reader do every exercise in a scratch checkout and
  compare with the answers; replay misses questions without answers and printed
  messages that a code change made stale.
- The book is done when every range is reviewed, no supported blocker or major finding
  remains, and the blind read has no "must fix".

## References

- Load `references/labs.md` when the book has runnable labs or code extracted from them.
- Load `references/delegation.md` when briefing workers, running parallel batches, or
  running book-wide sweeps and blind comparisons.
- Load `references/typeset.md` when setting up `book.typ`, checking layout, or packaging
  a release build.
