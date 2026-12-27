---
name: building-sklearn-pipelines
description: Build or review scikit-learn pipelines, estimators and feature engineering for leakage, reproducibility and prediction-time compatibility. Use for suspicious validation scores or train and serve mismatches. For chart denominators use reporting-derived-metrics.
---

# Build a model that survives the split

Start with one real prediction point. For “will this subscriber renew?” write
down the decision time, when the label matures and which fields existed
then. An eventual cancellation reason remains leakage even inside a pipeline.

## Choose the boundary before transforming data

- Reserve an untouched final holdout. Tune preprocessing, hyperparameters
  and decision thresholds inside the training partition. If a holdout has
  already influenced design, label it validation data and obtain fresh evidence.
- For new customers, split by customer rather than invoice. Check disjoint
  group IDs. For forecasting, train on earlier observations and verify each
  training label was available before the first validation prediction. A gap
  measured in rows can represent different durations with irregular events.
- Fit imputers, vocabularies, selectors and scalers inside every training fold.
  Build historical aggregates as of each prediction time. Splitting a table
  after computing full-history averages does not undo leakage.
- For target encoders, distinguish cross-fitted training features from the
  mapping used at inference. Internal random folds may still cross a time
  or group boundary. Construct compatible out-of-fold encodings explicitly
  if the encoder cannot enforce that split.

## Prove the boundary with a held-out category

This small example requires scikit-learn. It checks fitted state and
prediction behavior, without drawing accuracy conclusions from four rows.

```python
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import OneHotEncoder

train = [["north", 2], ["south", 4], ["north", None], ["south", 8]]
future = [["west", None], ["north", 3]]
features = ColumnTransformer([
    ("region", OneHotEncoder(handle_unknown="ignore"), [0]),
    ("age", SimpleImputer(missing_values=None, strategy="most_frequent"), [1]),
])
model = make_pipeline(features, LogisticRegression(max_iter=500))
model.fit(train, [0, 1, 0, 1])
encoder = features.named_transformers_["region"]
assert "west" not in encoder.categories_[0]
assert features.transform(future).shape[1] == features.transform(train).shape[1]
assert model.predict(future).shape == (2,)
assert not hasattr(clone(model)[0], "transformers_")
```

Here an unknown region maps to an all-zero region block. Check whether
that is an acceptable fallback. With a dropped reference category those
zeros can also mean a known category. Track unknown and missing rates
separately. A stable width alone cannot detect reordered columns.

## Check estimator compatibility

- Keep constructor parameters unmodified. Learn fitted attributes with
  trailing underscores in `fit`, return self and reset state on refit unless
  warm starts are part of the contract. Exercise cloning and parameter search.
- Test a fresh instance, a repeated fit on a different schema and prediction
  before fitting. Run `check_estimator` on the supported versions for a custom
  estimator, recording unsupported capabilities and the failing check.
- Save the training column order, dtypes, feature names, class order and
  dependency versions. Validate these at inference. Select the probability
  column by class label. Load only trusted model artifacts.

## Report what generalizes

Compare against a simple baseline on the same saved folds. Record row IDs
or a reproducible split recipe, random states, data revision, class counts
and metric spread. Repeat with multiple seeds when randomness matters.
A gain that disappears after a time-safe join belongs in the leakage report.
If a rollout skews, compare identical inputs through the previous and new
pipelines before attributing the change to the model.

[Common pitfalls](https://scikit-learn.org/stable/common_pitfalls.html) ·
[Estimator conventions](https://scikit-learn.org/stable/developers/develop.html) ·
[Target encoding](https://scikit-learn.org/stable/modules/generated/sklearn.preprocessing.TargetEncoder.html)
