# Install a Dev Skills bundle

From your project root, choose a bundle and copy one command for your agent.
Each command installs individual skills using Node.js and the [skills CLI](https://github.com/vercel-labs/skills).
For Claude Code use the [marketplace commands](README.md#plugin-bundles).
See [choosing, updating and removing skills](CATALOG.md#choose-a-bundle).

- [agent-qa-testing](#agent-qa-testing) (1)
- [browser-extensions](#browser-extensions) (10)
- [calibrating-thresholds-and-baselines](#calibrating-thresholds-and-baselines) (2)
- [cinematic-ui](#cinematic-ui) (3)
- [codebase-archaeology](#codebase-archaeology) (1)
- [data-visualization](#data-visualization) (1)
- [deferring-heavy-dependencies](#deferring-heavy-dependencies) (1)
- [enforcing-branch-protection](#enforcing-branch-protection) (1)
- [go-projects](#go-projects) (3)
- [guarding-destructive-operations](#guarding-destructive-operations) (1)
- [merging-concurrent-branches](#merging-concurrent-branches) (4)
- [normalizing-text-for-measurement](#normalizing-text-for-measurement) (1)
- [permissioning-ci-workflows](#permissioning-ci-workflows) (1)
- [playwright](#playwright) (1)
- [postgresql](#postgresql) (1)
- [production-debugging](#production-debugging) (1)
- [python-library-complete](#python-library-complete) (47)
- [python-library-distribution](#python-library-distribution) (4)
- [python-library-foundations](#python-library-foundations) (3)
- [python-library-quality](#python-library-quality) (9)
- [python-llm-features](#python-llm-features) (2)
- [python-mcp-servers](#python-mcp-servers) (3)
- [python-ml](#python-ml) (1)
- [python-web-app](#python-web-app) (7)
- [reporting-derived-metrics](#reporting-derived-metrics) (1)
- [reproducing-ci-locally](#reproducing-ci-locally) (1)
- [resumable-sync-jobs](#resumable-sync-jobs) (1)
- [riff](#riff) (1)
- [rust-crates](#rust-crates) (3)
- [scala-projects](#scala-projects) (3)
- [shipping-across-surfaces](#shipping-across-surfaces) (1)
- [shipping-build-artifacts](#shipping-build-artifacts) (1)
- [shipping-swift-apps](#shipping-swift-apps) (1)
- [swift-apps](#swift-apps) (6)
- [technical-writing](#technical-writing) (1)
- [ui-design](#ui-design) (4)
- [verifying-external-behavior](#verifying-external-behavior) (1)
- [wiring-application-config](#wiring-application-config) (1)
- [writing-defect-reports](#writing-defect-reports) (1)

## agent-qa-testing

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill agent-qa-testing
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill agent-qa-testing
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill agent-qa-testing
```

</details>


## browser-extensions

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-browser-extensions wiring-application-config shipping-build-artifacts rendering-untrusted-content keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-browser-extensions wiring-application-config shipping-build-artifacts rendering-untrusted-content keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-browser-extensions wiring-application-config shipping-build-artifacts rendering-untrusted-content keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>


## calibrating-thresholds-and-baselines

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill calibrating-thresholds-and-baselines reporting-derived-metrics
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill calibrating-thresholds-and-baselines reporting-derived-metrics
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill calibrating-thresholds-and-baselines reporting-derived-metrics
```

</details>


## cinematic-ui

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff
```

</details>


## codebase-archaeology

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill tracing-codebase-history
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill tracing-codebase-history
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill tracing-codebase-history
```

</details>


## data-visualization

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill designing-data-visualizations
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill designing-data-visualizations
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill designing-data-visualizations
```

</details>


## deferring-heavy-dependencies

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill deferring-heavy-dependencies
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill deferring-heavy-dependencies
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill deferring-heavy-dependencies
```

</details>


## enforcing-branch-protection

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill enforcing-branch-protection
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill enforcing-branch-protection
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill enforcing-branch-protection
```

</details>


## go-projects

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-go-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-go-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-go-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>


## guarding-destructive-operations

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill guarding-destructive-operations
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill guarding-destructive-operations
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill guarding-destructive-operations
```

</details>


## merging-concurrent-branches

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill concurrent-branches shipping-build-artifacts reproducing-ci-locally keeping-git-repos-clean
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill concurrent-branches shipping-build-artifacts reproducing-ci-locally keeping-git-repos-clean
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill concurrent-branches shipping-build-artifacts reproducing-ci-locally keeping-git-repos-clean
```

</details>


## normalizing-text-for-measurement

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill normalizing-text-for-measurement
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill normalizing-text-for-measurement
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill normalizing-text-for-measurement
```

</details>


## permissioning-ci-workflows

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill permissioning-ci-workflows
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill permissioning-ci-workflows
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill permissioning-ci-workflows
```

</details>


## playwright

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill verifying-ui-with-playwright
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill verifying-ui-with-playwright
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill verifying-ui-with-playwright
```

</details>


## postgresql

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill migrating-postgresql
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill migrating-postgresql
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill migrating-postgresql
```

</details>


## production-debugging

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill diagnosing-production-incidents
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill diagnosing-production-incidents
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill diagnosing-production-incidents
```

</details>


## python-library-complete

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries auditing-python-security designing-python-apis documenting-python-libraries packaging-python-libraries managing-python-releases optimizing-python-performance deferring-heavy-dependencies building-python-clis building-python-communities reviewing-python-libraries keeping-git-repos-clean running-github-actions-efficiently permissioning-ci-workflows building-python-web-apps building-python-mcp-servers building-llm-backed-features rendering-untrusted-content running-resumable-sync-jobs shipping-build-artifacts reproducing-ci-locally shipping-across-surfaces reporting-derived-metrics normalizing-text-for-measurement verifying-external-behavior wiring-application-config concurrent-branches guarding-destructive-operations writing-defect-reports calibrating-thresholds-and-baselines designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages enforcing-branch-protection directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff building-sklearn-pipelines migrating-postgresql diagnosing-production-incidents writing-technical-guides designing-data-visualizations tracing-codebase-history agent-qa-testing
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries auditing-python-security designing-python-apis documenting-python-libraries packaging-python-libraries managing-python-releases optimizing-python-performance deferring-heavy-dependencies building-python-clis building-python-communities reviewing-python-libraries keeping-git-repos-clean running-github-actions-efficiently permissioning-ci-workflows building-python-web-apps building-python-mcp-servers building-llm-backed-features rendering-untrusted-content running-resumable-sync-jobs shipping-build-artifacts reproducing-ci-locally shipping-across-surfaces reporting-derived-metrics normalizing-text-for-measurement verifying-external-behavior wiring-application-config concurrent-branches guarding-destructive-operations writing-defect-reports calibrating-thresholds-and-baselines designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages enforcing-branch-protection directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff building-sklearn-pipelines migrating-postgresql diagnosing-production-incidents writing-technical-guides designing-data-visualizations tracing-codebase-history agent-qa-testing
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries auditing-python-security designing-python-apis documenting-python-libraries packaging-python-libraries managing-python-releases optimizing-python-performance deferring-heavy-dependencies building-python-clis building-python-communities reviewing-python-libraries keeping-git-repos-clean running-github-actions-efficiently permissioning-ci-workflows building-python-web-apps building-python-mcp-servers building-llm-backed-features rendering-untrusted-content running-resumable-sync-jobs shipping-build-artifacts reproducing-ci-locally shipping-across-surfaces reporting-derived-metrics normalizing-text-for-measurement verifying-external-behavior wiring-application-config concurrent-branches guarding-destructive-operations writing-defect-reports calibrating-thresholds-and-baselines designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages enforcing-branch-protection directing-cinematic-ui verifying-ui-with-playwright editing-prose-with-riff building-sklearn-pipelines migrating-postgresql diagnosing-production-incidents writing-technical-guides designing-data-visualizations tracing-codebase-history agent-qa-testing
```

</details>


## python-library-distribution

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill packaging-python-libraries managing-python-releases building-python-clis shipping-build-artifacts
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill packaging-python-libraries managing-python-releases building-python-clis shipping-build-artifacts
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill packaging-python-libraries managing-python-releases building-python-clis shipping-build-artifacts
```

</details>


## python-library-foundations

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill setting-up-python-libraries improving-python-code-quality testing-python-libraries
```

</details>


## python-library-quality

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill auditing-python-security optimizing-python-performance deferring-heavy-dependencies designing-python-apis rendering-untrusted-content verifying-external-behavior guarding-destructive-operations keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill auditing-python-security optimizing-python-performance deferring-heavy-dependencies designing-python-apis rendering-untrusted-content verifying-external-behavior guarding-destructive-operations keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill auditing-python-security optimizing-python-performance deferring-heavy-dependencies designing-python-apis rendering-untrusted-content verifying-external-behavior guarding-destructive-operations keeping-git-repos-clean running-github-actions-efficiently
```

</details>


## python-llm-features

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-llm-backed-features reporting-derived-metrics
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-llm-backed-features reporting-derived-metrics
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-llm-backed-features reporting-derived-metrics
```

</details>


## python-mcp-servers

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-python-mcp-servers shipping-across-surfaces wiring-application-config
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-python-mcp-servers shipping-across-surfaces wiring-application-config
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-python-mcp-servers shipping-across-surfaces wiring-application-config
```

</details>


## python-ml

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-sklearn-pipelines
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-sklearn-pipelines
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-sklearn-pipelines
```

</details>


## python-web-app

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-python-web-apps rendering-untrusted-content wiring-application-config designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-python-web-apps rendering-untrusted-content wiring-application-config designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-python-web-apps rendering-untrusted-content wiring-application-config designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>


## reporting-derived-metrics

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill reporting-derived-metrics
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill reporting-derived-metrics
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill reporting-derived-metrics
```

</details>


## reproducing-ci-locally

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill reproducing-ci-locally
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill reproducing-ci-locally
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill reproducing-ci-locally
```

</details>


## resumable-sync-jobs

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill running-resumable-sync-jobs
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill running-resumable-sync-jobs
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill running-resumable-sync-jobs
```

</details>


## riff

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill editing-prose-with-riff
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill editing-prose-with-riff
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill editing-prose-with-riff
```

</details>


## rust-crates

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-rust-crates keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-rust-crates keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-rust-crates keeping-git-repos-clean running-github-actions-efficiently
```

</details>


## scala-projects

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-scala-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-scala-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-scala-projects keeping-git-repos-clean running-github-actions-efficiently
```

</details>


## shipping-across-surfaces

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill shipping-across-surfaces
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill shipping-across-surfaces
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill shipping-across-surfaces
```

</details>


## shipping-build-artifacts

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill shipping-build-artifacts
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill shipping-build-artifacts
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill shipping-build-artifacts
```

</details>


## shipping-swift-apps

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill shipping-swift-apps
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill shipping-swift-apps
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill shipping-swift-apps
```

</details>


## swift-apps

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill building-swift-apps shipping-swift-apps keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill building-swift-apps shipping-swift-apps keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill building-swift-apps shipping-swift-apps keeping-git-repos-clean running-github-actions-efficiently designing-interfaces building-accessible-interfaces
```

</details>


## technical-writing

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill writing-technical-guides
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill writing-technical-guides
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill writing-technical-guides
```

</details>


## ui-design

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill designing-interfaces building-accessible-interfaces designing-interaction-states designing-marketing-pages
```

</details>


## verifying-external-behavior

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill verifying-external-behavior
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill verifying-external-behavior
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill verifying-external-behavior
```

</details>


## wiring-application-config

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill wiring-application-config
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill wiring-application-config
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill wiring-application-config
```

</details>


## writing-defect-reports

<details><summary>Codex</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a codex --skill writing-defect-reports
```

</details>

<details><summary>Cursor</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a cursor --skill writing-defect-reports
```

</details>

<details><summary>GitHub Copilot</summary>

```bash
npx skills@1.12.2 add wdm0006/dev-skills -a github-copilot --skill writing-defect-reports
```

</details>
