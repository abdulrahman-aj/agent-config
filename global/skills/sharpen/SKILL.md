---
name: sharpen
disable-model-invocation: true
description: Make a task deeper, not bigger, then rewrite the prompt. Use when the user invokes /sharpen.
---

# Sharpen

Make the user's task deeper, not bigger. Do not execute the task; rewrite the prompt after answering four questions:

1. Say what a top professional in this field would do here that the user is not asking for.
2. Name the rawest material they would start from instead of what has already been digested.
3. Name the specific methods and tools they would use.
4. Say what, other than the agent or the user, would show the result is right.

Then rewrite the prompt to ask for those specifics. Have the rewritten prompt tell the agent to prototype any choice an experiment can settle and recommend an option based on what it observed, leaving product or preference choices that no experiment can settle for the user.
