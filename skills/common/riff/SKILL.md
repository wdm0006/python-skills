---
name: editing-prose-with-riff
description: Use the Riff prose linter to review and edit Markdown, articles, launch copy, documentation or release notes. Reduce filler while preserving the writer’s voice, claims, links, caveats and technical details. Use for Riff findings, AI-sounding prose or a before-and-after copy audit.
---

# Editing prose with Riff

Protect what the writer means. Treat a finding as a reason to reread a
sentence. Keep a deliberate choice when removing it would weaken the text.

## Establish the assignment

- Identify reader, purpose, house style and scope. A lint-only request
  gets findings. A rewrite gets an edited draft and a verification pass.
- Locate the project's Riff config and preferred invocation. Check the
  actual executable with `riff --version` and `riff --help`. The Python
  distribution is **riff-lint**. A command with the same name may be a
  different tool. Use [upstream documentation](https://github.com/scale-venture-partners/riff)
  for version-specific behavior.
- Save the exact input in a private temporary directory before editing,
  including any uncommitted work. Keep a separate candidate. Never replace
  a working draft with the last committed version.
- Use local static rules by default. Model-backed checks can send text to
  a service and incur costs. Run those only when authorized for this draft.
  Respect requests for offline processing. Do not print keys. Avoid logging
  excerpts from confidential documents in CI.

## Establish a baseline

These examples use Riff 0.3.0 on a local Markdown file. If no executable
is installed, an isolated invocation starts with
`uvx --from riff-lint==0.3.0 riff`. Package setup may need network access.

```bash
riff draft.md --no-jev --no-classify --format json
riff --list-rules
riff --explain RIF002
```

Record the exit status immediately. In this version 0 means clean within
the chosen checks, 1 means findings, and 2 means an incomplete or invalid
run. Treat unexpected statuses as failures. A missing tool, a failed
request or empty unreadable output cannot establish a clean baseline.
Report which checks ran. A static pass says nothing about semantic rules.

For long documents, inspect the outline when supported. Verify that the
intended paragraphs were extracted. For web content, review an approved
local export when private pages or authentication are involved. For Office
files, use the original format's editor and verify layout after changes.

## Edit in context

1. Group findings by paragraph and by cause. Read the surrounding
   argument. Start with the sentence hiding the decision or result.
2. Preserve names, numbers, units, time frames, uncertainty, attribution,
   rankings, exceptions, negation, quoted words, destinations and code.
   Note any disputed claim separately for the author.
3. Replace vague summaries with concrete subjects and verbs already
   supported by the draft. Cut announcements when the next sentence does
   the work. Keep the author's cadence, humor and technical vocabulary.
4. Preserve Markdown structure, frontmatter, footnotes, inline code,
   accessible names and literal CLI output. Avoid broad substitutions
   across fenced text or quoted sources.

**Example.** “It is worth pointing out that roughly 12% of trial accounts
exported a report in May” can become “Roughly 12% of trial accounts
exported a report in May.” Changing it to “12% of customers export
reports” loses uncertainty, cohort, time window and tense.

## Verify the edit

```bash
riff edited.md --no-jev --no-classify --format json
riff --compare draft.md edited.md --format json
diff -u draft.md edited.md
```

Run each check even when the previous one reported findings. Inspect
every difference flagged by compare, then read the full diff. A lexical
comparison can miss a reversed relationship or a number moved to the
wrong subject. Verify links and code examples separately. Do not suppress
a rule, waive a term or alter a shared threshold to improve the count.

Return the revised text or a patch, the checks and mode used, notable
remaining findings and any factual change requiring approval. When Riff
is unavailable, label manual editing as manual and explain what remains
unchecked. A low finding count is never a claim about authorship.
