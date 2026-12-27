---
name: designing-data-visualizations
description: Design or critique a chart, dashboard or explanatory graphic for accurate visual comparisons, annotation, accessible color, responsive layout and text alternatives. Route data reconciliation and statistical validity to reporting-derived-metrics.
---

# Design a chart around a comparison

Ask what question the reader should be able to answer, what action it
informs and what could change their interpretation. Sketch the comparison
as one sentence before choosing a chart. Retain the data source and as-of
date. When counts disagree, use the
[data review guide](https://github.com/wdm0006/dev-skills/blob/main/skills/common/derived-metrics/DATA_REVIEW.md)
before endorsing the result.

## Choose a scale and mark

| Reader question | Start with | Look for |
|---|---|---|
| Which group is larger? | Sorted horizontal bars | Zero baseline and readable category labels |
| How did this change? | Line over proportional time | Missing periods, partial last interval and changed definitions |
| How far from target? | Dots with a marked reference | Common scale, sign and units |
| Where do outcomes vary? | Distribution or small multiples | Equal bins, sample counts and comparable axes |
| What makes up the total? | Stacked bars for a few exhaustive parts | Consistent order and explicit totals |

For bars, length carries the value. A truncated baseline exaggerates a
difference. For a narrow range of point estimates, consider a labeled dot
plot and indicate the axis extent. Use aligned panels for unrelated units.
Never interpolate a period with no measurement unless the estimation method
and uncertainty are visible.

## Make an honest comparison

A service improved from 90 of 100 to 95 of 100 completed jobs. A bar
starting at 89 makes the second bar six times as long. Show 0–100% bars
or labeled points with the actual rates. Label the difference as **5
percentage points**. Do not imply the deployment caused it from timing
alone. A small cohort or uncertain estimate may need intervals or raw counts.

## Design for more than the tooltip

- Use a headline with the comparison, then the period, population and units.
  Give the main series stronger contrast and directly label it. Use distinct
  line patterns or symbols alongside color. Test the actual background.
- Give static graphics a text summary with the direction, size and important
  exception. Provide an accessible table or data download for exact values.
  Keep keyboard focus visible and expose interactive detail without hover.
- On narrow screens, simplify ticks, wrap labels or use small multiples.
  Keep the scale, units, source and any exclusions. For reduced motion show
  a complete state without waiting for a transition.

Inspect the rendered chart at the smallest target width and in its export
format. Compare the largest, smallest, zero and missing values against the
source. Check that the annotation still points at its datum after filtering.
A blank filter result needs an explicit empty state. Report which views and
interaction modes you could verify.
