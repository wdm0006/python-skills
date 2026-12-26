# Developer skills for coding agents

Install individual skills for Codex, Cursor or GitHub Copilot, or choose a Claude Code bundle.
The collection grew from the [Python library development guide](https://mcginniscommawill.com/guides/python-library-development/)
and now covers Go, Swift, Rust, Scala, browser extensions, UI design, data analysis and delivery.

[Quick start](#quick-start) · [Choose a workflow](#choose-a-workflow) · [All skills](#available-skills) · [Claude Code bundles](#plugin-bundles) · [Contributing](CONTRIBUTING.md)

## Quick start

### Codex, Cursor and GitHub Copilot

From your project root, use Node.js and the [skills CLI](https://github.com/vercel-labs/skills).
List the available skills, then install the ones you want. This example installs
cinematic UI, browser verification and prose editing for Codex.

```bash
npx skills@1.12.2 add wdm0006/python-skills --list
npx skills@1.12.2 add wdm0006/python-skills -a codex --skill directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff
```

Replace `codex` with `cursor` or `github-copilot` as needed. Use the **skill names**
from the [catalog](#available-skills) after `--skill`. For example, use
`--skill verifying-ui-with-playwright` for browser checks alone.

Inspect the installed `.agents/skills/<name>/SKILL.md` files and review any scripts
before running them. Start a fresh session and try a request from the table below.
The [Codex skill guide](https://learn.chatgpt.com/docs/build-skills) covers discovery and scope.

### Claude Code

Run these commands in your shell to start with Python project setup, code quality and testing.
For a different workflow, replace `python-library-foundations` with a **bundle ID** from the table.

```bash
claude plugin marketplace add wdm0006/python-skills
claude plugin install python-library-foundations@dev-skills
```

Check `/plugin list` or run `claude plugin details python-library-foundations@dev-skills`
in your shell. Bundles overlap. Check [bundle membership](#plugin-bundles) before
installing several. The `python-library-complete` bundle includes every Python and common skill.

## Choose a workflow

| Task | Claude Code bundle | Try asking |
|---|---|---|
| Start a Python library | `python-library-foundations` | Set up acme-parser with tests, linting and CI. |
| Review a library | `python-library-quality` | Review this public API for compatibility, security and performance risks. |
| Plan a web deployment | `python-web-app` | Check this [Terraform plan](skills/python/web-app-architecture/TERRAFORM.md) for a database replacement before we deploy. |
| Expose tools over MCP | `python-mcp-servers` | Wrap this CLI as an MCP server and test its error responses. |
| Test an Apple app | `swift-apps` | Verify a cold deep link after [Simulator state restoration](skills/swift/apps/SIMULATOR.md). |
| Review a browser extension | `browser-extensions` | Check the service worker for lost storage updates. |
| Design an interface | `ui-design` | Review the form’s keyboard navigation, loading state and error messages. |
| Build a product story | `cinematic-ui` | Show how overnight routes work, edit the copy and capture phone and reduced-motion views. |
| Check a browser flow | `playwright` | Confirm focus returns to the trigger after closing this dialog. |
| Edit prose | `riff` | Tighten these release notes while preserving dates, numbers and caveats. |
| Review a chart | `reporting-derived-metrics` | Check [join cardinality and denominators](skills/common/derived-metrics/DATA_REVIEW.md) before publishing this rate. |
| Verify a fix | `merging-concurrent-branches` | Verify [which revision passed CI](skills/common/concurrent-branches/DELIVERY.md) and whether the fix reached main. |

The `cinematic-ui` bundle includes Playwright and Riff guidance. Installing the
skills leaves browser binaries and lint tools to you. See the [Playwright](skills/common/playwright/SKILL.md)
and [Riff](skills/common/riff/SKILL.md) guides for prerequisites.

<details>
<summary>All install commands for the Claude Code prompt (choose one line)</summary>

<!-- install -->
```
/plugin install python-library-foundations@dev-skills
/plugin install browser-extensions@dev-skills
/plugin install calibrating-thresholds-and-baselines@dev-skills
/plugin install cinematic-ui@dev-skills
/plugin install deferring-heavy-dependencies@dev-skills
/plugin install enforcing-branch-protection@dev-skills
/plugin install go-projects@dev-skills
/plugin install guarding-destructive-operations@dev-skills
/plugin install merging-concurrent-branches@dev-skills
/plugin install normalizing-text-for-measurement@dev-skills
/plugin install permissioning-ci-workflows@dev-skills
/plugin install playwright@dev-skills
/plugin install python-library-complete@dev-skills
/plugin install python-library-distribution@dev-skills
/plugin install python-library-quality@dev-skills
/plugin install python-llm-features@dev-skills
/plugin install python-mcp-servers@dev-skills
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
/plugin install ui-design@dev-skills
/plugin install verifying-external-behavior@dev-skills
/plugin install wiring-application-config@dev-skills
/plugin install writing-defect-reports@dev-skills
```
<!-- /install -->

</details>

<details>
<summary>Local development and helper scripts</summary>

For a local Claude Code marketplace, run
`claude plugin marketplace add /absolute/path/to/python-skills` and install
a bundle. Keep the source tree intact. Some languages share folder names.

Commands like `python scripts/...` refer to files inside the installed skill.
Run the script by absolute path from your target project (or its parent for
scaffolding). Use Python 3.11 or newer.

</details>

## Available Skills

[Python](#python) · [Go](#go) · [Swift](#swift--apple-platforms) · [Rust](#rust) · [Scala](#scala) · [Extensions](#javascript--browser-extensions) · [Common](#common-language-agnostic)

### Python

| Skill | Description | Based On |
|-------|-------------|----------|
| [setting-up-python-libraries](skills/python/project-setup/SKILL.md) | Project setup with pyproject.toml, uv, ruff, pytest, pre-commit, GitHub Actions | [Defining Library Scope](https://mcginniscommawill.com/posts/2025-01-17-defining-library-scope/), [Dependency Management](https://mcginniscommawill.com/posts/2025-01-21-dependency-management/), [Licensing](https://mcginniscommawill.com/posts/2025-01-24-licensing-your-project/), [pyproject.toml Explained](https://mcginniscommawill.com/posts/2025-01-26-pyproject-toml-explained/) |
| [improving-python-code-quality](skills/python/code-quality/SKILL.md) | Ruff linting, mypy type checking, Pythonic idioms, refactoring | [Linting & Formatting with Ruff](https://mcginniscommawill.com/posts/2025-01-30-linting-formatting-ruff/), [Understanding McCabe Complexity](https://mcginniscommawill.com/posts/2025-04-24-understanding-mccabe-complexity/), [Adding Type Hints](https://mcginniscommawill.com/posts/2025-04-03-pygeohash-type-hints/) |
| [testing-python-libraries](skills/python/testing-strategy/SKILL.md) | Pytest test suites, fixtures, parametrization, Hypothesis property-based testing | [Testing with Pytest](https://mcginniscommawill.com/posts/2025-02-04-testing-pytest-intro/), [Testing Coverage](https://mcginniscommawill.com/posts/2025-02-09-testing-coverage/), [Testing with Tox](https://mcginniscommawill.com/posts/2025-02-13-testing-tox/), [Testing with Mocking](https://mcginniscommawill.com/posts/2025-02-16-testing-mocking/) |
| [auditing-python-security](skills/python/security-audit/SKILL.md) | Security audits with Bandit, pip-audit, Semgrep, detect-secrets | [Avoiding Injection Flaws](https://mcginniscommawill.com/posts/2025-01-18-avoiding-injection-flaws/), [Intro to Bandit](https://mcginniscommawill.com/posts/2025-01-25-intro-to-bandit/), [Dependency Security](https://mcginniscommawill.com/posts/2025-01-27-dependency-security-pip-audit/), [Handling Sensitive Data](https://mcginniscommawill.com/posts/2025-01-29-handling-sensitive-data/), [Secure Coding Practices](https://mcginniscommawill.com/posts/2025-02-02-secure-coding-practices/) |
| [designing-python-apis](skills/python/api-design/SKILL.md) | API design principles, deprecation, breaking changes, error handling | [The Art of API Design](https://mcginniscommawill.com/posts/2025-02-03-art-of-api-design/), [Designing for Developer Joy](https://mcginniscommawill.com/posts/2025-02-06-designing-for-developer-joy/) |
| [documenting-python-libraries](skills/python/documentation/SKILL.md) | Google-style docstrings, Sphinx setup, ReadTheDocs configuration | [Writing Effective Docstrings](https://mcginniscommawill.com/posts/2025-03-06-writing-effective-docstrings/), [Getting Started with Sphinx](https://mcginniscommawill.com/posts/2025-03-15-getting-started-sphinx/), [Automating Docs Deployment](https://mcginniscommawill.com/posts/2025-03-23-automating-docs-deployment/), [Documenting Your Library's API](https://mcginniscommawill.com/posts/2025-03-30-documenting-library-api/) |
| [packaging-python-libraries](skills/python/packaging/SKILL.md) | pyproject.toml, PyPI publishing, trusted publishing, wheel building | [pyproject.toml Explained](https://mcginniscommawill.com/posts/2025-01-26-pyproject-toml-explained/), [Publishing PyGeohash](https://mcginniscommawill.com/posts/2025-04-06-pygeohash-publishing/) |
| [managing-python-releases](skills/python/release-management/SKILL.md) | Semantic versioning, changelogs, release automation, deprecation workflows | [Semantic Versioning](https://mcginniscommawill.com/posts/2025-01-28-semantic-versioning/) |
| [optimizing-python-performance](skills/python/performance/SKILL.md) | Profiling, memory analysis, benchmarking, optimization strategies | [Performance Benchmarking](https://mcginniscommawill.com/posts/2025-02-22-testing-benchmark/), [Profiling with PyInstrument](https://mcginniscommawill.com/posts/2025-02-25-testing-profiling-pyinstrument/), [Memory Profiling with Memray](https://mcginniscommawill.com/posts/2025-03-01-testing-profiling-memray/) |
| [deferring-heavy-dependencies](skills/python/lazy-dependencies/SKILL.md) | Defer costly imports and model loads, then measure startup and repeat calls. | — |
| [building-python-clis](skills/python/cli-development/SKILL.md) | Click/Typer CLIs, command groups, shell completion, CLI testing | [Guide to Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) |
| [building-python-communities](skills/python/community/SKILL.md) | CONTRIBUTING.md, issue templates, PR templates, GitHub automation | [Building Engaging Community](https://mcginniscommawill.com/posts/2025-01-22-building-engaging-community/), [Inner Source Introduction](https://mcginniscommawill.com/posts/2025-02-11-inner-source-introduction/), [From Silos to Shared Libraries](https://mcginniscommawill.com/posts/2025-02-18-silos-to-shared-libraries/) |
| [reviewing-python-libraries](skills/python/library-review/SKILL.md) | Comprehensive library reviews across all quality dimensions | [Guide to Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) |
| [building-python-web-apps](skills/python/web-app-architecture/SKILL.md) | Build FastAPI apps with Postgres, authentication, Stripe and Docker. Review Terraform plans. | Production web app patterns |
| [building-python-mcp-servers](skills/python/mcp-servers/SKILL.md) | Design and test FastMCP tools, error contracts and asynchronous wrappers for blocking calls. | [Guide to Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) |
| [building-llm-backed-features](skills/python/llm-features/SKILL.md) | Keep prompts and configuration consistent, validate structured output and measure accuracy. | [Guide to Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) |

### Go

| Skill | Description |
|-------|-------------|
| [building-go-projects](skills/go/projects/SKILL.md) | Set up Go modules, linting and CI checks that run the intended tests. |

### Swift / Apple Platforms

| Skill | Description |
|-------|-------------|
| [building-swift-apps](skills/swift/apps/SKILL.md) | Build SwiftUI apps in Xcode, diagnose target issues and verify deep links and Dynamic Type in Simulator. |
| [shipping-swift-apps](skills/swift/releases/SKILL.md) | Sign, archive and upload releases to TestFlight and the App Store with fastlane and Xcode. |

### Rust

| Skill | Description |
|-------|-------------|
| [building-rust-crates](skills/rust/crates/SKILL.md) | Configure Cargo, check features and minimum Rust versions, and publish to crates.io. |

### Scala

| Skill | Description |
|-------|-------------|
| [building-scala-projects](skills/scala/projects/SKILL.md) | Build with sbt, cross-test Scala versions and publish to Maven Central. |

### JavaScript / Browser Extensions

| Skill | Description |
|-------|-------------|
| [building-browser-extensions](skills/javascript/browser-extensions/SKILL.md) | Handle Manifest V3 worker restarts, storage updates and browser API mocks. |

### Common (language-agnostic)

| Skill | Description | Based On |
|-------|-------------|----------|
| [rendering-untrusted-content](skills/common/rendering-untrusted-content/SKILL.md) | Sanitize Markdown and test escaping in rendered HTML and DOM updates. | — |
| [keeping-git-repos-clean](skills/common/git-hygiene/SKILL.md) | Prevent and clean up committed secrets and build artifacts. | [Guide to Python Libraries](https://mcginniscommawill.com/guides/python-library-development/) |
| [running-github-actions-efficiently](skills/common/github-actions/SKILL.md) | Choose workflow triggers, pin tools and run the right CI jobs. | — |
| [enforcing-branch-protection](skills/common/branch-protection/SKILL.md) | Audit GitHub branch protections and preview policy changes with Rampart. | — |
| [verifying-external-behavior](skills/common/verifying-external-behavior/SKILL.md) | Probe a real dependency or API and check that test doubles reproduce its behavior. | — |
| [shipping-build-artifacts](skills/common/build-artifacts/SKILL.md) | Detect missing or stale files and verify the package users receive. | — |
| [running-resumable-sync-jobs](skills/common/sync-jobs/SKILL.md) | Handle partial failures, retries, checkpoints and quota limits in batch jobs. | — |
| [reproducing-ci-locally](skills/common/reproducing-ci-locally/SKILL.md) | Reproduce a failing CI job with matching commands, tool versions and environment. | — |
| [permissioning-ci-workflows](skills/common/ci-permissions/SKILL.md) | Scope GitHub Actions permissions and diagnose missing credentials on forked PRs. | — |
| [reporting-derived-metrics](skills/common/derived-metrics/SKILL.md) | Check joins, denominators and chart labels. Distinguish missing measurements from zero. | — |
| [normalizing-text-for-measurement](skills/common/text-normalization/SKILL.md) | Preserve document boundaries when extracting text for counts and readability scores. | — |
| [shipping-across-surfaces](skills/common/cross-surface-changes/SKILL.md) | Keep code, docs, metadata and downstream consumers in sync. | — |
| [wiring-application-config](skills/common/app-config/SKILL.md) | Merge defaults and overrides, validate types and preserve valid zero and false values. | — |
| [concurrent-branches](skills/common/concurrent-branches/SKILL.md) | Resolve overlapping changes and verify issue fixes against the tested PR revision and merged code. | — |
| [guarding-destructive-operations](skills/common/destructive-operations/SKILL.md) | Check scope and preconditions before bulk deletes, history rewrites and other irreversible changes. | — |
| [calibrating-thresholds-and-baselines](skills/common/threshold-calibration/SKILL.md) | Test whether a score separates cases before choosing a threshold. | — |
| [writing-defect-reports](skills/common/defect-reports/SKILL.md) | Reproduce a finding, establish its impact and correct the report as evidence changes. | — |
| [designing-interfaces](skills/common/ui-design/SKILL.md) | Review visual hierarchy, typography, spacing and consistency using screenshots. | — |
| [building-accessible-interfaces](skills/common/accessible-interfaces/SKILL.md) | Check semantics, keyboard access, screen readers, contrast and reduced motion. | — |
| [designing-interaction-states](skills/common/interaction-states/SKILL.md) | Design loading, empty, error and recovery states. | — |
| [designing-marketing-pages](skills/common/marketing-pages/SKILL.md) | Explain the product, pricing and tradeoffs on landing and comparison pages. | — |
| [directing-cinematic-ui](skills/common/cinematic-ui/SKILL.md) | Compose a product story, choreograph transitions and verify the rendered result. | [Cinematic UI](https://github.com/akseolabs-seo/cinematic-ui) |
| [verifying-ui-with-playwright](skills/common/playwright/SKILL.md) | Verify browser behavior and capture responsive, motion and reduced-motion frames. | [Playwright](https://playwright.dev/) |
| [editing-prose-with-riff](skills/common/riff/SKILL.md) | Review prose, preserve facts and compare revisions. | [Riff](https://github.com/scale-venture-partners/riff) |

## Plugin Bundles

<!-- bundles -->
- **python-library-foundations** — `setting-up-python-libraries` + `improving-python-code-quality` + `testing-python-libraries`.
- **browser-extensions** — `building-browser-extensions` + `wiring-application-config` + `shipping-build-artifacts` + `rendering-untrusted-content` + `keeping-git-repos-clean` + `running-github-actions-efficiently` + `designing-interfaces` + `building-accessible-interfaces` + `designing-interaction-states` + `designing-marketing-pages`.
- **calibrating-thresholds-and-baselines** — `calibrating-thresholds-and-baselines` + `reporting-derived-metrics`.
- **cinematic-ui** — `directing-cinematic-ui` + `verifying-ui-with-playwright` + `editing-prose-with-riff`.
- **deferring-heavy-dependencies** — `deferring-heavy-dependencies`.
- **enforcing-branch-protection** — `enforcing-branch-protection`.
- **go-projects** — `building-go-projects` + `keeping-git-repos-clean` + `running-github-actions-efficiently`.
- **guarding-destructive-operations** — `guarding-destructive-operations`.
- **merging-concurrent-branches** — `concurrent-branches` + `shipping-build-artifacts` + `reproducing-ci-locally` + `keeping-git-repos-clean`.
- **normalizing-text-for-measurement** — `normalizing-text-for-measurement`.
- **permissioning-ci-workflows** — `permissioning-ci-workflows`.
- **playwright** — `verifying-ui-with-playwright`.
- **python-library-complete** — `setting-up-python-libraries` + `improving-python-code-quality` + `testing-python-libraries` + `auditing-python-security` + `designing-python-apis` + `documenting-python-libraries` + `packaging-python-libraries` + `managing-python-releases` + `optimizing-python-performance` + `deferring-heavy-dependencies` + `building-python-clis` + `building-python-communities` + `reviewing-python-libraries` + `keeping-git-repos-clean` + `running-github-actions-efficiently` + `permissioning-ci-workflows` + `building-python-web-apps` + `building-python-mcp-servers` + `building-llm-backed-features` + `rendering-untrusted-content` + `running-resumable-sync-jobs` + `shipping-build-artifacts` + `reproducing-ci-locally` + `shipping-across-surfaces` + `reporting-derived-metrics` + `normalizing-text-for-measurement` + `verifying-external-behavior` + `wiring-application-config` + `concurrent-branches` + `guarding-destructive-operations` + `writing-defect-reports` + `calibrating-thresholds-and-baselines` + `designing-interfaces` + `building-accessible-interfaces` + `designing-interaction-states` + `designing-marketing-pages` + `enforcing-branch-protection` + `directing-cinematic-ui` + `verifying-ui-with-playwright` + `editing-prose-with-riff`.
- **python-library-distribution** — `packaging-python-libraries` + `managing-python-releases` + `building-python-clis` + `shipping-build-artifacts`.
- **python-library-quality** — `auditing-python-security` + `optimizing-python-performance` + `deferring-heavy-dependencies` + `designing-python-apis` + `rendering-untrusted-content` + `verifying-external-behavior` + `guarding-destructive-operations` + `keeping-git-repos-clean` + `running-github-actions-efficiently`.
- **python-llm-features** — `building-llm-backed-features` + `reporting-derived-metrics`.
- **python-mcp-servers** — `building-python-mcp-servers` + `shipping-across-surfaces` + `wiring-application-config`.
- **python-web-app** — `building-python-web-apps` + `rendering-untrusted-content` + `wiring-application-config` + `designing-interfaces` + `building-accessible-interfaces` + `designing-interaction-states` + `designing-marketing-pages`.
- **reporting-derived-metrics** — `reporting-derived-metrics`.
- **reproducing-ci-locally** — `reproducing-ci-locally`.
- **resumable-sync-jobs** — `running-resumable-sync-jobs`.
- **riff** — `editing-prose-with-riff`.
- **rust-crates** — `building-rust-crates` + `keeping-git-repos-clean` + `running-github-actions-efficiently`.
- **scala-projects** — `building-scala-projects` + `keeping-git-repos-clean` + `running-github-actions-efficiently`.
- **shipping-across-surfaces** — `shipping-across-surfaces`.
- **shipping-build-artifacts** — `shipping-build-artifacts`.
- **shipping-swift-apps** — `shipping-swift-apps`.
- **swift-apps** — `building-swift-apps` + `shipping-swift-apps` + `keeping-git-repos-clean` + `running-github-actions-efficiently` + `designing-interfaces` + `building-accessible-interfaces`.
- **ui-design** — `designing-interfaces` + `building-accessible-interfaces` + `designing-interaction-states` + `designing-marketing-pages`.
- **verifying-external-behavior** — `verifying-external-behavior`.
- **wiring-application-config** — `wiring-application-config`.
- **writing-defect-reports** — `writing-defect-reports`.
<!-- /bundles -->

## Contributing

See the [contributor guide](CONTRIBUTING.md) and [evaluation instructions](evals/README.md). Please open an issue or PR on [GitHub](https://github.com/wdm0006/python-skills).

## License

MIT License - see [LICENSE](LICENSE) for details.
