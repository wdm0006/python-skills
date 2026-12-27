# Replay and threshold sweeps

## Re-render reports without re-scoring the sample

A reporting-only change should consume the persisted scores and their original
run metadata. Re-running the full benchmark can change feature values because
the scoring code, dependency versions, or model runtime have moved since the
recorded run — even when no final classification changes. That mixes a new
measurement with a presentation change and makes the report diff hard to assess.

Use the report renderer directly, then verify that its inputs stayed byte-for-byte
unchanged. For example, around the project's report-rendering command:

```python
from pathlib import Path

inputs = [Path("results/scores.jsonl"), Path("results/run_metadata.json")]
before = {path: path.read_bytes() for path in inputs}
render_report(scores_path=inputs[0], metadata_path=inputs[1], output="report.md")
assert all(path.read_bytes() == contents for path, contents in before.items())
```

If a full run already overwrote those files, restore only its generated scores
and run metadata to the intended recorded version, then re-render. Keep intentional
re-scoring in a separate change with its own runtime and dependency provenance;
do not demand that today's full benchmark reproduce old scores unchanged.

## Score composition: count each family once

A confidence score assembled by addition quietly weights whichever feature family
has the most members:

```python
# Bad — one anomalous category adds 0.1, but the *reason* is appended once,
# so eight anomalous categories silently contribute 0.8 under one label.
for category in categories:
    if is_anomalous(category):
        confidence += 0.1
if any(is_anomalous(c) for c in categories):
    indicators.append("category_anomalies")
```

The report then shows a single indicator next to a near-maximum score, and the
contribution is invisible to anyone reading it. Cap each family's contribution,
or emit one reason per increment so the arithmetic in the score matches the
narrative beside it. Log the per-indicator contributions when the score is built;
a score you cannot decompose cannot be tuned.

## Verify saved scores before replaying a flag-layer change

Saved features and z-scores let you compare score-composition changes without
re-running expensive feature extraction. But saved flags may come from an older
implementation than the base you are comparing against. **First replay the base
flag function and compare it with the saved output**, including reasons and
confidence, not just the final boolean:

```python
mismatches = []
for row in scored_rows:
    replayed = base_generate_flags(row["features"], row["z_scores"])
    if replayed != row["flags"]:
        mismatches.append(row["id"])
assert not mismatches, f"saved flags differ from base replay: {mismatches}"
```

If this check passes, replay the changed function on the same inputs. If it
fails, do not compare stored confidence values against newly computed ones and
attribute the entire delta to your change. Generate fresh base and changed
results with the same corpus, feature extractor, dependencies, and configuration,
varying only the flag implementation; keep both outputs in scratch directories.
For a score-layer-only change, run only the affected analysis rather than loading
unrelated expensive models. Report the comparison's actual provenance, and leave
committed benchmark results alone unless refreshing them is part of the change.

## Sweep every statistic a threshold reads, in both directions

A threshold sweep that hardcodes its comparison cannot evaluate half your
thresholds:

```python
# Bad — only expresses "high is anomalous".
def sweep(scores, labels, thresholds):
    return [(t, confusion(scores, labels, lambda s: s >= t)) for t in thresholds]

# Good — direction is an input, because some statistics are low-is-anomalous.
def sweep(scores, labels, thresholds, direction="high"):
    cmp = (operator.ge if direction == "high" else operator.le)
    return [(t, confusion(scores, labels, lambda s: cmp(s, t))) for t in thresholds]
```

And sweep **every statistic a threshold reads**, not only the headline score. A
maximum-value cutoff that fires on 0 of 1000 items is usually reported as "the
threshold is too loose" — but with no sweep over that statistic there is no
evidence about whether *any* cutoff separates the classes on it. Those are very
different findings, and only one of them justifies changing the number.

## Check the combined rule, not only its cutoffs

A rule can be inactive even when one of its inputs separates the classes:

```python
flag = score <= score_max and variation < variation_min
```

If `variation_min` is below every observed variation, the second predicate is
false for every item. No change to `score_max` can make this rule fire. A zero
fire rate does not establish that the score is useless; it may identify a
blocking predicate in the conjunction.

On the same labeled rows, report each predicate's fire rate and the combined
rule's fire rate, separately for each class. Include the observed range and the
configured cutoff for each input. Then sweep each statistic alone in its actual
comparison direction before evaluating candidate cutoffs together:

```python
for label in ("normal", "anomalous"):
    rows = [r for r in scored_rows if r["label"] == label]
    assert rows, f"no scored rows for {label}"
    score_hits = [r["score"] <= score_max for r in rows]
    variation_hits = [r["variation"] < variation_min for r in rows]
    joint_hits = [a and b for a, b in zip(score_hits, variation_hits)]
    print(label, len(rows), sum(score_hits), sum(variation_hits), sum(joint_hits))
```

Use the same rows with both measurements available for this comparison, and
report excluded rows rather than treating missing measurements as zero. A useful
single-statistic cutoff is evidence to investigate the compound rule, not a
reason to silently remove its other condition. Report TPR and FPR for the final
rule; label cutoffs selected on the evaluation sample as exploratory rather than
claiming validated performance on that same sample.

## Know whether the feature carries the decision or only the warning list

Before fixing a miscalibrated feature, find out what consumes it. Pipelines
usually have two tiers: a set of named indicators that move the score and the
final verdict, and a larger set of warnings/errors that are displayed but feed
nothing. A units fix on a feature in the second tier is worth making — the
warning list is what a reader uses to judge the result — but it **cannot** change
a single classification.

That means the confusion matrix before and after is byte-identical, and that is
the correct outcome. Say it in the change description, explicitly:

> `rate_per_word` populates the warning list only; no indicator reads it, so the
> confusion matrix is unchanged by design. The measurable effect is its warning
> rate dropping from 95% of all items to 7%.

Omit that sentence and a reviewer compares the matrices, sees no movement, and
reads a correct fix as a failed one. The inverse mistake is just as costly:
proposing a threshold change to a decision-carrying feature while only having
measured warning rates.
