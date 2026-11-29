---
title: About these records
order: 0
description: What a decision record is, when to write one, and the template to use.
---

A decision record captures one significant choice: the situation, what was decided, what follows from it, and what else was considered. Code shows *what* a system does; these say *why*, so a team adopting this template can change a decision knowing what it was for, instead of rediscovering it.

## When to write one

Write a record when a change:

- sets a pattern other changes will follow, such as where a kind of setting lives;
- is hard to reverse, such as how state is stored;
- rules out an obvious alternative, which someone will otherwise propose again.

A bug fix or a routine update doesn't need one.

## How

1. Copy the template below to `webpage/src/content/docs/decisions/NNNN-short-title.md`, with the next number. Set `order` to that number.
2. Open it in the same pull request as the change it explains.
3. Never rewrite an accepted record's decision. To change one, write a new record, and set the old one's status to *Superseded by NNNN*.

```markdown
---
title: "NNNN: The decision, as a short sentence"
order: NNNN
description: One line on what was decided.
---

**Status:** Proposed | Accepted | Superseded by NNNN

## Context

The situation and the forces at play: what had to be decided, and why then.

## Decision

What was decided, stated plainly.

## Consequences

What follows, good and bad: what gets easier, what gets harder, and what now has to be done differently.

## Alternatives considered

Each option not taken, and why.
```
