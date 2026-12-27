# Changelog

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
