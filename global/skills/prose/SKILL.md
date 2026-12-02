---
name: prose
description: The user's prose rules. Use when writing or editing text people read, such as Markdown docs, READMEs, PR descriptions, commit messages and guides; not for code.
---

# Prose

Apply these rules to all text people read. For guides, design docs, tutorials, long
READMEs and other multi-section writing, also load `references/long-form.md`. Commit
subject lines, table cells and checklists may be terse and verb-first. `references/evidence.md` records
what each rule rests on; read it before changing a rule, not while writing.

## Edit lightly

- Leave a sentence that reads clearly alone, even if you would have written it
  differently. Split only a sentence that needs decoding or is overloaded: roughly 35
  words or more that chain cases with a semicolon, hang a list off a colon, or
  interleave options with their caveats.
- When you split, keep the connectors: before, while, then, so, because. Never cut a
  sentence into fragments by deleting them.
- Keep every clause whose removal would make a claim false or wider than what was
  tested, such as a scope, a condition or a failure mode.
- Keep a clause that answers the question its sentence raises, such as what happens past
  a limit. Cut a qualifier only when it answers no reader question and the claim stays
  true without it.

## Order

- Put the main claim or outcome before caveats and details, and the idea before the
  mechanism or flag.
- Keep a framing condition or linking opener ("When...", "With...", "In the code
  below...") at the front of its sentence.

## Words

- Say what something does, with its mechanism, numbers or names, not how it feels:
  "drops duplicate webhook rows", not "improves reliability".
- Prefer the plain word: use, help, many, if. Don't swap an ordinary technical term for
  a longer paraphrase, and name a concept before its configuration flag.
- Use one term per concept; don't cycle synonyms.
- Write whole sentences with their articles and verbs. No arrows, symbol-speak or
  dropped words in body prose.
- Use the active voice where there is an actor. Replace an adverb that props up a weak
  verb with a stronger verb or the number.
- State a position in plain first person ("I'd use..."), never under a label such as
  "My position:".

## Cut these AI tells

- Vocabulary: additionally, crucial, delve, enhance, fostering, intricate, pivotal,
  showcase, tapestry, testament, underscore, vibrant, abstract "landscape"; metaphor
  nouns such as substrate, vector, paradigm, north star and flywheel; "serves as",
  "stands as" or "boasts" where "is" or "has" works.
- Rhetoric: "not just X, but Y"; forced groups of three; "from X to Y" without a real
  scale; trailing "-ing" phrases ("highlighting...", "ensuring..."); vague attributions
  ("experts say"); generic conclusions; aphorisms and flourishes where a literal phrase
  exists. Plain framing phrases such as "a middle ground" stay.
- Filler and hedging: "in order to", "it is important to note", "it's worth noting",
  "could potentially".
- Punctuation and format: no em dashes; use a period, a comma or a brief parenthesis.
  A colon introduces a list, an example or a short gloss ("X is the exception: ..."),
  not a label. Don't bold every term or write bold labels that restate their line. Use
  sentence-case headings and no decorative emoji.
- Chat artifacts: "I hope this helps", "Great question", "Certainly!".
