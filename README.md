# ![Dev Skills — Workflows for coding agents](docs/dev-skills.svg)

[![CI](https://github.com/wdm0006/dev-skills/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wdm0006/dev-skills/actions/workflows/ci.yml)
[![Example contracts](https://github.com/wdm0006/dev-skills/actions/workflows/examples.yml/badge.svg?branch=main)](https://github.com/wdm0006/dev-skills/actions/workflows/examples.yml)

**Give your coding agent a workflow you can inspect.** Build a Python wheel and verify what users install. Trace a suspicious chart back to its source rows. Check where keyboard focus goes when a menu closes.

<!-- overview -->
**[Browse 53 skills](CATALOG.md#available-skills)** · [Compare 39 Claude Code bundles](CATALOG.md#plugin-bundles) · [Quick start](#quick-start) · [MIT license](LICENSE)
<!-- /overview -->

Each skill is a Markdown guide you can read before installing. Install a bundle for **Claude Code, Codex, Cursor or GitHub Copilot**. You can also pick individual skills with the skills CLI.

[Workflow recipes](RECIPES.md) · [Install a bundle for Codex, Cursor or Copilot](BUNDLES.md) · [Choose a bundle](CATALOG.md#choose-a-bundle)

## Quick start

Start a Python library with a `src/` layout, pytest, Ruff and GitHub Actions.
Choose the command for your agent, then try the prompt below in a fresh session.

**Codex, Cursor or GitHub Copilot** · Run from your project root with Node.js.
Replace `codex` with `cursor` or `github-copilot` as needed.

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill setting-up-python-libraries
```

**Claude Code** · Add the marketplace once, then install the Python foundations bundle.

```bash
claude plugin marketplace add wdm0006/dev-skills
claude plugin install python-library-foundations@dev-skills
```

> Set up a Python library called `acme-parser` in a new directory. Build its wheel and install it in a clean environment. From outside the checkout, show me the imported module path and confirm the wheel includes `py.typed`.

[Read the setup skill](skills/python/project-setup/SKILL.md) · [See the wheel check](tests/smoke_scaffold.sh) · [Installation help](CATALOG.md#installation)

## See a skill at work

### Cinematic UI · The overnight train

> Make the opening of our rail app cinematic and art-direct the arrival reveal.

<a href="docs/showcase/arrival-desktop.png"><img width="75%" src="docs/showcase/arrival-desktop.png" alt="Desktop view of the Westhaven to Eastport night train, with Saturday 06:30 beside a sunrise and a Check seats button."></a>
<a href="docs/showcase/arrival-reduced.png"><img width="21.65%" src="docs/showcase/arrival-reduced.png" alt="Reduced-motion phone view with the arrival time above the finished illustration and a full-width booking button."></a>

When will I arrive? The [opening frame](docs/showcase/arrival-opening.png) answers **Saturday at 06:30**. The time and booking button stay visible as the train crosses the screen. On phones, the time sits above the landscape. With reduced motion, the sun is already up.

Claude Code produced this example from a [fictional booking brief](evals/fixtures/overnight-arrival/files/brief.md) and the [Cinematic UI guide](skills/common/cinematic-ui/SKILL.md). We captured the result in Chromium with Playwright.

<details>
<summary>Install Cinematic UI, Playwright and Riff together</summary>

For Codex, Cursor or GitHub Copilot, use your agent name in place of `codex`.

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff
```

For Claude Code, add the marketplace in [Quick start](#quick-start) once, then run this command.

```bash
claude plugin install cinematic-ui@dev-skills
```

</details>

### Data review · The extra delivery

**Would you publish an 80% on-time delivery rate?** In this [five-order example](evals/fixtures/duplicate-region/files), the North region appears twice in the lookup table. The join counts an on-time delivery twice.

![North order 001 appears twice after the join. Removing the duplicate brings the on-time rate from 80% to 75%.](docs/showcase/delivery.svg)

| What you count | On time | Completed | Rate |
|---|---:|---:|---:|
| Rows after the join | 4 | 5 | 80% |
| Distinct orders with a known outcome | 3 | 4 | **75%** |

One order is still pending. The [data review guide](skills/common/derived-metrics/DATA_REVIEW.md) shows how to find duplicate matches, separate missing outcomes and rebuild the denominator.

<details>
<summary>Try the chart review on the sample files</summary>

Install the skill in your project with the [skills CLI](https://github.com/vercel-labs/skills).

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill reporting-derived-metrics
```

Or use `claude plugin install reporting-derived-metrics@dev-skills` after adding the marketplace.
Give your agent [orders.csv](evals/fixtures/duplicate-region/files/orders.csv), [regions.csv](evals/fixtures/duplicate-region/files/regions.csv) and [chart.md](evals/fixtures/duplicate-region/files/chart.md).

> Review this chart before I publish it. Show which orders contribute to the numerator and denominator, flag any duplicate matches, and propose a label a reader can verify.

</details>

## Choose a workflow

| I want to… | Claude Code bundle | Open the guide |
|---|---|---|
| Check a suspicious model score | `python-ml` | [Prevent validation leakage](skills/python/building-sklearn-pipelines/SKILL.md) |
| Migrate a database | `postgresql` | [Rehearse a backfill](skills/common/migrating-postgresql/SKILL.md) |
| Investigate an outage | `production-debugging` | [Compare failures before and after a rollout](RECIPES.md#check-whether-a-release-caused-an-incident) |
| Ship a Python release | `python-library-distribution` | [Build a wheel and publish to PyPI](skills/python/packaging/SKILL.md) |
| Deploy a web app | `python-web-app` | [Review a Terraform database change](skills/python/web-app-architecture/TERRAFORM.md) |
| Build an MCP server | `python-mcp-servers` | [Wrap a CLI and handle tool failures](skills/python/mcp-servers/SKILL.md) |
| Design a product launch | `cinematic-ui` | [Direct the opening scene](skills/common/cinematic-ui/SKILL.md), [edit with Riff](skills/common/riff/SKILL.md) and [verify with Playwright](skills/common/playwright/SKILL.md) |
| Check an Apple app | `swift-apps` | [Verify deep links after state restoration](skills/swift/apps/SIMULATOR.md) |
| Resolve overlapping PRs | `merging-concurrent-branches` | [Confirm which commit passed CI](skills/common/concurrent-branches/DELIVERY.md) |

## Available Skills

Browse [Python](CATALOG.md#python), [Go](CATALOG.md#go), [Swift](CATALOG.md#swift--apple-platforms), [Rust](CATALOG.md#rust), [Scala](CATALOG.md#scala), [browser extensions](CATALOG.md#javascript--browser-extensions) and [shared workflows](CATALOG.md#common-language-agnostic).
Use the linked skill names in the [full catalog](CATALOG.md#available-skills) with `--skill`.

## Plugin Bundles

For Codex, Cursor and Copilot, [copy a single install command](BUNDLES.md).
For Claude Code, use the marketplace commands below.

[Compare Claude Code bundles](CATALOG.md#plugin-bundles) before installing several.
For example, `cinematic-ui` already includes Playwright and Riff guidance.
Browser binaries and lint tools are separate prerequisites.

<details>
<summary>All install commands for the Claude Code prompt (choose one line)</summary>

After adding the marketplace, pick a command to run in Claude Code.

<!-- install -->
```
/plugin install python-library-foundations@dev-skills
/plugin install agent-qa-testing@dev-skills
/plugin install browser-extensions@dev-skills
/plugin install calibrating-thresholds-and-baselines@dev-skills
/plugin install cinematic-ui@dev-skills
/plugin install codebase-archaeology@dev-skills
/plugin install data-visualization@dev-skills
/plugin install deferring-heavy-dependencies@dev-skills
/plugin install enforcing-branch-protection@dev-skills
/plugin install go-projects@dev-skills
/plugin install guarding-destructive-operations@dev-skills
/plugin install merging-concurrent-branches@dev-skills
/plugin install normalizing-text-for-measurement@dev-skills
/plugin install permissioning-ci-workflows@dev-skills
/plugin install playwright@dev-skills
/plugin install postgresql@dev-skills
/plugin install production-debugging@dev-skills
/plugin install python-library-complete@dev-skills
/plugin install python-library-distribution@dev-skills
/plugin install python-library-quality@dev-skills
/plugin install python-llm-features@dev-skills
/plugin install python-mcp-servers@dev-skills
/plugin install python-ml@dev-skills
/plugin install python-web-app@dev-skills
/plugin install reporting-derived-metrics@dev-skills
/plugin install reproducing-ci-locally@dev-skills
/plugin install resumable-sync-jobs@dev-skills
/plugin install riff@dev-skills
/plugin install rust-crates@dev-skills
/plugin install scala-projects@dev-skills
/plugin install shipping-across-surfaces@dev-skills
/plugin install shipping-build-artifacts@dev-skills
/plugin install shipping-swift-apps@dev-skills
/plugin install swift-apps@dev-skills
/plugin install technical-writing@dev-skills
/plugin install ui-design@dev-skills
/plugin install verifying-external-behavior@dev-skills
/plugin install wiring-application-config@dev-skills
/plugin install writing-defect-reports@dev-skills
```
<!-- /install -->

</details>

## Contributing

[Changelog](CHANGELOG.md) · [GitHub releases](https://github.com/wdm0006/dev-skills/releases) · [Report a security issue privately](SECURITY.md)

Found a case a skill misses? [Open an issue](https://github.com/wdm0006/dev-skills/issues/new/choose) with a small, anonymized example or [contribute a fix](CONTRIBUTING.md).

Dev Skills grew out of Will McGinnis’s [Python library development guide](https://mcginniscommawill.com/guides/python-library-development/). Released under the [MIT License](LICENSE).
