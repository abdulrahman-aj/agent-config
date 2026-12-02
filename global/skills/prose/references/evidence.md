# Evidence

What each rule rests on, for whoever revises this skill. Agents writing prose don't need
this file.

## Sources

- **Blind pairs.** Between 2026-11-29 and 2026-12-02 the user judged 53 blind pairs of
  long-form technical passages they were reading as a learner. Each pair showed two
  versions in random order with no hint of which was which, plus a "Not studied" option.
  - Rounds 1 to 3 were 30 short passages, current text against a rule-driven style
    rewrite. The original won 17, the rewrite 12, and one was a tie. In round 3 the
    original won 8 of 9 decided pairs.
  - Round 4 was 9 paragraphs, mostly section openings and transitions, against a
    paragraph rewrite. The rewrite won 7 of 8 decided pairs, and predictions sealed
    before the picks got all 8 right.
  - Round 5 was 14 passages with and without words a fact-check gate had added. The user
    marked 10 "Not studied" and kept the gate's words in all 4 they judged, against the
    sealed predictions.
  - A model from another family derived the same main rules from the raw picks without
    seeing anyone's conclusions. Checked after the fact by leaving one of rounds 1 to 4
    out at a time, its rules picked right in 31 of the 32 pairs they covered; 5 pairs
    fell outside every rule, and round 5 tested a separate axis.
- **Corrections.** Things the user said directly while reviewing work.
- **Inherited.** Rules carried over from the retired `unslop` skill. They target habits
  models show unprompted, and no pick contradicted them. The blind pairs never contained
  them, so "untested" here means they never came up, not that they're doubtful.
- **Judgment.** Guardrails and scope limits where blind pairs can't yet tell.

## Rules

| Rule | Evidence |
|---|---|
| Leave clear sentences alone; split only overloaded ones (about 35+ words) | Blind pairs: style rewrites lost 8 of 9 in round 3, and splits of clear linked sentences lost 10 of 11 across rounds 1 to 3; every overloaded sentence of about 35+ words (semicolon chains, colon lists, interleaved options) lost to a split (4 of 4) |
| Keep connectors when splitting | Blind pairs: 7 of 7 where a rewrite deleted when, while, before, because, so or then; a user note on keeping "before" |
| Keep clauses that keep a claim true | Corrections: style passes dropped conditions that correctness gates had to restore |
| Keep a clause that answers the question its sentence raises | Blind pairs: round 5, 4 of 4 judged (small; 10 unstudied); a user note: "I'd ask what happens past that" |
| Main claim before caveats; idea before mechanism | Blind pairs: 9 of 9 across rounds 1 to 4; a user note naming high-to-low order |
| Framing condition or linking opener at the front | Blind pairs: 6 of 7; exception when the sentence continues the previous subject |
| Say what it does; concrete actors and failures | Blind pairs: 8 of 8, including 3 of 3 out of sample |
| Plain word, but keep ordinary technical terms; concept before flag | Blind pairs: compressed and config-flag phrasing lost; originals keeping ordinary terms won, though those rewrites also split sentences |
| Plain first person, no "My position:" | Blind pairs and a user note: "feels a bit robotic"; the user chose plain first person for all uses |
| Short gloss colons and brief parentheses stay | Blind pairs: originals with a colon gloss or a short parenthetical won where rewrites removed them |
| No em dashes | Corrections: a standing rule from the user |
| Other AI tells | Inherited |
| Long-form: section bridges, problem before pattern, end on the next need, keep a question's hard condition | Blind pairs: round 4, 7 of 8, plus the one original that won keeping its question's condition |
| Long-form: bridge once; keep additions short; judge pacing by whole documents | Judgment: one-at-a-time pairs favored the longer, self-contained version (28 of 38 unequal pairs) and can't show drag |
| Terse commit subjects, table cells and checklists | Judgment: no direct evidence; short-form writing hasn't been tested blind |

## Revising

These rules already hold the user's taste, so a new project needs no blind round. Run one
only to change a rule or to cover writing the rules haven't been tested on, such as
READMEs, PR descriptions and commits.

- Show each pair blind and in full: random order, no description of the change, nothing
  summarized in brackets, "can't tell" apart from "tie", and a skip for material the
  user hasn't studied.
- Use the same writer on both sides, so the pair measures the edit, not the writers.
  Vary one thing per pair where you can, and add pairs where two candidate rules
  disagree.
- Pairs that differ in structure, such as order or a linking sentence, work on
  unstudied material. Pairs that differ by one technical clause need material the user
  has studied.
- Seal predicted picks before reading the results, and change a rule only when new picks
  disagree with it.
- Isolated pairs favor the longer, self-contained version, so check pacing by reading
  whole documents.
- A model from another family that derives rules from the raw picks, without your
  conclusions, checks your reading.
