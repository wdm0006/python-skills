# Changelog

## [2.33.0](https://github.com/wdm0006/dev-skills/releases/tag/v2.33.0) · 2026-12-27

Dev Skills now includes **53 skills and 39 bundles**. Existing install IDs
are unchanged. The complete Python bundle also picks up the new Python and
shared skills when you update. See the [upgrade guide](CATALOG.md#update-remove-or-troubleshoot).

### Choose and install a workflow

- [Copy a bundle command](BUNDLES.md) for Codex, Cursor or GitHub Copilot.
  Claude Code users can use the same bundle names in the marketplace.
- Try [six recipes](RECIPES.md), including a dashboard review that catches a
  duplicate order and an incident where the suspected build arrived too late.
- Browse skills by topic with the new skills.sh directory metadata.

### New skills and improvements

- Check scikit-learn pipelines for leakage, plan PostgreSQL migrations and
  investigate production incidents with Sentry, traces and logs.
- Draft technical guides, design data visualizations and trace decisions
  through Git history.
- Inspect agent-qa recordings and verdicts. Thanks to @pranshuchittora for
  [the original contribution](https://github.com/wdm0006/dev-skills/pull/163).
- Review Python changes through the callers they affect. Shorter entry points
  across the catalog link to detailed examples when needed.
- Evaluation records distinguish available fixtures from the inputs used
  in a particular trial. Older scores retain their original provenance.

## [2.32.0](https://github.com/wdm0006/dev-skills/releases/tag/v2.32.0) · 2026-12-27

The first GitHub release of Dev Skills brings together 46 individual skills
and 32 Claude Code bundles. The version follows the existing marketplace
manifest.

### Installing after the rename

Use `wdm0006/dev-skills` in marketplace and skills CLI commands.
The Claude Code marketplace ID remains `dev-skills`. Existing bundle IDs
and individual skill names are unchanged. See the [quick start](README.md#quick-start)
and [catalog](CATALOG.md) for commands and bundle membership.

### New workflows

- **Cinematic UI** guides an agent through art direction, responsive layouts
  and reduced motion. [See the overnight train example](README.md#see-a-skill-at-work).
- **Playwright** covers browser interactions and includes a local screenshot
  helper. **Riff** covers prose editing and checks for changes to factual
  claims. Both are available individually and in the `cinematic-ui` bundle.
- **Data review** traces chart labels back to joins, denominators and
  missing outcomes. **PR delivery** checks that CI covered the intended revision.
- **Terraform** guidance covers plan review and database address changes.
  **iOS Simulator** guidance covers deep links after state restoration and
  Dynamic Type.

### Maintenance

- CI checks a generated Python library by importing its wheel outside the
  source tree. Release guidance separates building from publishing.
- Skill references now work when individual skills are installed separately.
  The marketplace manifest drives catalog counts and bundle membership.
- Contributors can compare matched trial worksheets, report security issues
  privately and propose a workflow with a small reproducible example.
