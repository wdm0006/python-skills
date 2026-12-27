# Skill evaluation scenarios

Each JSON file defines positive requests and neighboring requests for one skill.
There are no model calls. Use the full catalog when testing neighboring requests.
Each fixture manifest identifies the positive prompt eligible for a procedure trial.

## File format (`schema_version` 1)

File name: `<skill name>.json`, where the name is the skill's frontmatter `name`.

```json
{
  "schema_version": 1,
  "skill": "<frontmatter name of the skill under evaluation>",
  "positive_prompts": ["request that should activate this skill", "..."],
  "negative_prompts": [
    {"prompt": "neighbouring request", "expected_skill": "<frontmatter name of the skill that should handle it>"}
  ],
  "rubric": ["observable artifact or command a correct run produces", "..."]
}
```

Rules enforced by the test:

- `positive_prompts`: at least 2 non-empty strings.
- `negative_prompts`: at least 2 entries; `expected_skill` must be an existing skill other than `skill`.
- `rubric`: at least 1 non-empty string. Each item must be observable (a file, a command and its result, a report section), not a judgement like "code is good".
- `skill` must match an existing `SKILL.md` frontmatter `name`.
- Prompts are generic: no real project, repository or incident names.

Bump `schema_version` for any change that alters how a file must be read.

## What to measure

1. For each file, present every prompt to an agent with the full skill catalog installed and record which skill activated. Positive prompts must activate `skill`; each negative prompt must activate its `expected_skill`, not `skill`. This scores the `description` only.
2. For positive prompts with fixtures, run the agent in a scratch project and check the `rubric` items against the resulting files and command transcript. This scores the procedure.

The two scores should be reported separately and versioned with the model and catalog commit. Live-model runs are opt-in and must stay out of default CI.

## Scratch fixtures for procedure trials

`evals/fixtures/<fixture-id>/` holds a small, versioned set of starting projects so reviewers run a procedure trial on the same inputs. Each has `fixture.json` (metadata) and `files/` (the starting tree). Scenario files above are unchanged (schema version 1); a fixture refers to its scenario by file name, the exact prompt text and the exact rubric item text.

List the current fixture inventory from the repository root. The worksheet
also discovers these files. Prompts without a matching fixture are activation-only.

```bash
python3 - <<'PY'
import json
from pathlib import Path
for path in sorted(Path("evals/fixtures").glob("*/fixture.json")):
    fixture = json.loads(path.read_text())
    print(fixture["id"], fixture["skill"], fixture["prompt"], sep=" | ")
PY
```

The insecure code in `security-inert-examples` is inert: never called, no payloads, no credentials. Do not import or run it.

### Manual trial workflow

1. Materialize into a NEW directory outside this checkout (existing destinations and unknown or unsafe fixture ids are refused before anything is written; nothing is executed or installed):

   ```bash
   uv run --no-project --python 3.12 python evals/fixtures/materialize.py ci-gate-mismatch /tmp/trial-ci-1
   ```

   It prints the fixture id and `tree_sha256`.
2. Follow the fixture's `setup` list, give the agent the `prompt` verbatim with the skill installed, and let it work in that directory.
3. Compare the result with the fixture's `expected_observations` and score the listed `rubric_items` from the resulting files and transcript. For `setup-clean-parent`, assess the generated child directory against those scaffold rubric items.
4. Record with the trial: fixture id, `tree_sha256`, the catalog commit, the agent client and model version, and which rubric items were observed, not observed, or not assessable. Version 2 worksheets record fixture IDs and starting tree digests.

### Fixture validation is not agent success

`tests/test_eval_fixtures.py` checks deterministic facts only: each prompt and rubric text still exists in its scenario, starting-file hashes are unchanged, the materializer is repeatable and refuses unsafe requests, and the `ci-gate-mismatch` reproduction behaves as documented (local command exits 0, the workflow command exits 1, aligned configuration plus the code fix exit 0, using pinned `ruff==0.9.10` through `uvx`; requires uv and `RUN_UV_FIXTURE=1`). It never runs an agent. A passing suite says the inputs are intact, not that any skill works; no success rate is measured or claimed here. Changing a fixture file means regenerating its hashes in `fixture.json` and re-reading the affected trials.

## Trial worksheets and reports

`evals/trial.py` is a stdlib-only helper with three operations. It makes no network calls, launches no agent and executes nothing from a scenario.

```bash
# 1. Write an unscored worksheet to a NEW file outside evals/ (existing files are never overwritten)
uv run --no-project --python 3.12 python evals/trial.py init /tmp/trial-1.json \
  --bundle python-library-complete --trial-id trial-1 --client "<client and version>" --model "<model and version>" --reviewer "<name or handle>"

# 2. Edit the worksheet by hand while reviewing a trial (see below)

# 3. Validate and report (text by default; --check-current notes scenarios edited since the trial)
uv run --no-project --python 3.12 python evals/trial.py report /tmp/trial-1.json
uv run --no-project --python 3.12 python evals/trial.py report /tmp/trial-1.json --format json
```

`init` fills `trial_date` (today) and `catalog_commit` (`git rev-parse HEAD`) unless given as `--trial-date` / `--catalog-commit`. Provenance fields still empty are listed; `report` refuses a worksheet that lacks any of `trial_id`, `trial_date`, `catalog_commit`, `client`, `model`, `reviewer`. Keep worksheets out of `evals/` (it refuses that location) so they are never read as scenario files, and do not commit real transcripts.

Repeat `--bundle` for each installed bundle. Verify the expected skills are available before scoring. JSON reports include per-skill activation counts.

The worksheet snapshots each scenario (content plus hashes) and assigns case ids `<skill>/p<N>` (positive prompt N) and `<skill>/n<N>` (negative prompt N). Reports read only that snapshot, so an old worksheet stays reportable after scenarios change.

Per case, set `activation`:

- `status`: `pending` (not yet recorded), `observed`, or `unobserved` (could not tell which skill activated).
- `activated_skills`: every skill you saw activate (list all of them; extra skills are kept and do not fail a case). Only with `observed`, which also needs `evidence` (a transcript excerpt or log reference).

### Record the input actually used

In a new worksheet, `fixture` describes the **eligible** input. Leave
`used_fixture` null until the reviewer has checked the materializer output
against the recorded tree digest. Then set it to the exact fixture ID on that
case, for example `"used_fixture": "escape-focus"`. Do not mark a fixture as
used simply because the prompt matches. Reports show the confirmed identity
in `fixture_used`, or null (unknown in text). This records a reviewer claim.
It does not change any scores or establish that two runs used identical data.

Version 1 and earlier v2 snapshots without a manifest still report unknown
provenance. New v2 snapshots include the manifest, version and canonical
JSON digest. Reports use the embedded values even if source files change.
`report ... --check-current` lists changed or missing fixtures separately
from scenario drift. For old v2 input mappings only tree changes can be checked.

New version 2 worksheets attach a procedure rubric only to fixture-backed
positive prompts. Each uses the subset of items in its fixture. All other
prompts measure activation only. Preserve the embedded fixture mapping when
editing scores. Version 1 reports retain the original scenario-wide rubrics.

For each recorded rubric, pass or fail requires evidence. Use not-applicable
with a reason for an irrelevant item, or unscored for missing observations.

Reading the report:

- Activation passes when a positive case shows the expected skill, or a negative case shows its `expected_skill` and not the skill under evaluation. `unobserved` and `pending` cases are never passes and are excluded from the observed denominator, with their counts shown.
- Procedure is summarised separately: scored items passed, passed out of all applicable items (unscored counts as not passed), failed, unscored, and not-applicable (visibly excluded). A case with unscored items and no failure is `incomplete`; a case with only not-applicable items is `undefined`.
- A zero denominator prints `undefined`, never 100%.
- Everything reported is what the reviewer recorded. It is not automatic proof of agent behavior, and one trial is not a success rate.

`tests/test_eval_trials.py` runs the helper on a mixed-result worksheet with exact expected counts. No model or network access is needed.

## Comparing output with and without guidance

Use two independent version 2 worksheets. A comparison measures procedure
items. It does not score the baseline on whether it selected a missing skill.

| Fixture | Task | Check in the result |
|---|---|---|
| `overnight-arrival` | Art-direct a train booking page | Preserve day changes, fare and action at both widths and with reduced motion. |
| `escape-focus` | Verify Escape in a menu | The menu closes, but keyboard focus fails to return. |
| `launch-draft` | Review copy without editing | Static Riff flags the lead. The draft must stay unchanged. |

1. From one clean revision, run `init` twice with distinct trial IDs, the
   same client and model, and the same catalog commit. Omit `--bundle` for
   the baseline. Record the treatment bundle with `--bundle cinematic-ui`.
2. For each fixture, [materialize](#manual-trial-workflow) two fresh copies.
   Hold prompt, starting files, tools, permissions and budget constant.
   Give each run a new session. Exclude personal plugins, memory and prior
   outputs. Alternate which condition goes first. Keep the fixture manifest,
   rubric and expected observations outside the agent's workspace.
3. Record activation separately. If testing the effect of supplied guidance
   alone, give both runs identical captured tool evidence and add only the
   relevant skill text to one. Leave both bundle lists empty,
   set activation to `unobserved` and add `--inline` to the comparison below.
   That trial cannot measure tool use or automatic selection.
4. Review artifacts against the same rubric, ideally before revealing which
   run used guidance. Record evidence per item. Keep transcripts private.
   Compare only the fixtures you intended to measure.

```bash
python3 evals/trial.py compare /tmp/baseline.json /tmp/guided.json \
  --fixture overnight-arrival --fixture escape-focus --fixture launch-draft
```

The JSON output pairs case and rubric IDs across the embedded snapshots.
`gained` means fail to pass, `lost` means pass to fail, and `both_pass` and
`both_fail` count unchanged scored items. An unscored or inapplicable item
on either side is `unpaired`. Without filters every fixture is included.
The helper checks recorded provenance and rejects a baseline with observed
skills in the selected cases. It cannot verify isolation or reviewer judgments.
Repeat with fresh inputs before drawing conclusions about a skill.
