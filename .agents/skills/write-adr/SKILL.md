---
name: write-adr
description: "Writes a short architecture decision record in docs/adr for a design choice, a new dependency, or a deviation from the spec. Use after making a non-obvious technical decision or adding a library."
---

# Write an ADR

1. **Find the next number.** List `docs/adr/` and use the next four-digit number. File name: `NNNN-short-title.md`.
2. **Keep it short.** One page at most. Use this template:

   ```markdown
   # NNNN. Title

   Status: proposed | accepted | superseded by NNNN
   Date: YYYY-MM-DD
   Spec reference: §x (if any)

   ## Context
   What problem or constraint forced a decision.

   ## Decision
   What we chose, in one or two sentences.

   ## Alternatives considered
   Each option with the main reason it was not chosen.

   ## Consequences
   What gets easier, what gets harder, and what to revisit and when.
   ```

3. **New dependency?** Add a short "Dependency" section covering: what it does, why it is needed, alternatives, licence, and maintenance status (last release, activity).
4. **Spec deviation?** State exactly which section changes, and propose the spec edit rather than making it silently.
5. **Link it** from the code comment, README or pull request description that prompted it.
