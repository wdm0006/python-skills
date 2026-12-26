# Can we defend the chart?

Start with one sentence a reader could test. For example, “Of the orders
with a recorded delivery outcome in May, 75% arrived on time.” Work back
from the rendered label to the counted entity and its source.

## Define the population

- State what one row means in **each** input. Identify a unique key,
  reporting window, time zone, units and revision date. Keep the originals
  unchanged. Record parse failures and dropped rows.
- Write the numerator, denominator and exclusions in words. Distinguish
  an event from an entity and a missing observation from a measured zero.
  Count unknowns separately. Check whether the latest period is complete.
- Look at source tokens before coercion. A postal code can have leading
  zeros. A blank can mean “pending,” and a dash can mean “suppressed.”
  Resolve units and sentinels from the source contract.

## Prove the join

For an order-to-region lookup, each order should match exactly one region
row. Check both unmatched and multiple matches. An inner join can drop one
order while duplicating another and leave the row count unchanged.

```sql
-- Require non-null, unique order_id in orders first.
SELECT o.order_id, COUNT(r.region_id) AS matches
FROM orders AS o
LEFT JOIN regions AS r ON o.region_id = r.region_id
GROUP BY o.order_id
HAVING COUNT(r.region_id) <> 1;
```

Check uniqueness on the lookup itself too, including currently unused
keys. If names are historical, select the row whose validity window
contains the event time and check for overlaps. With legitimate one-to-many
detail, aggregate to the intended grain first or document an allocation
rule. Avoid silently keeping the first row or applying DISTINCT to amounts.

Reconcile source, matched and excluded populations by key and cohort.
Compare an additive control such as cents alongside the counts. A clean
global total can conceal opposing regional errors.

## Check the aggregation

| Region | On time | Known | Pending | Rate among known |
|---|---:|---:|---:|---:|
| North | 1 | 1 | 1 | 100% |
| South | 2 | 3 | 0 | 66.7% |
| Total | 3 | 4 | 1 | 75% |

The unweighted mean of the displayed rates would be about 83.3%. Counting
the pending order as late would yield 60%. Neither answers the stated
question. Recompute the overall rate from counts. With no known outcomes,
show “No measured deliveries” and keep that cohort visible.

## Inspect the output

1. Compare plotted values, tooltips, exported data and alt text against the
   same reconciled table. Pick a small group, a large group and a missing
   group. Show the underlying counts for percentages.
2. Label units, date range, denominator, exclusions and any provisional
   data. Use zero-based bars for magnitude. Distinguish missing intervals
   from interpolated values. Check time spacing and sorting.
3. View the rendered chart at the narrowest supported width and without
   relying on color. Check tooltip and keyboard access. Provide a table
   or text equivalent.
4. Test a duplicate key, an unmatched key and an all-missing cohort. An
   unexplained mismatch blocks publication of the affected claim. Report
   the offending keys safely, the size of the discrepancy and what data
   would resolve it.

Return a small reconciliation table, a supported sentence for the reader
and any caveats. Separate a corrected calculation from an unverified
source assumption.
