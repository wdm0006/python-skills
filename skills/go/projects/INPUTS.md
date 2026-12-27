# Go input and output boundaries

## Deterministic output: never range a map into serialized output

Ranging a Go `map` yields keys in randomized order. Building a slice, JSON file,
or any committed/compared artifact by ranging a map produces a different byte
order every run — churny, unreviewable diffs (especially painful in a repo whose
value *is* clean history). Sort before emitting:

```go
keys := make([]string, 0, len(m))
for k := range m { keys = append(keys, k) }
sort.Strings(keys)
for _, k := range keys { /* emit m[k] in stable order */ }
```

## Dry-run must simulate state transitions, not skip them

A dry-run should suppress external writes, not the in-memory changes used to
decide what would be written. Gating a preparatory state transition on
`!dryRun` makes the preview compute from stale state and under-report the real
operation:

```go
// BAD — dry-run previews incremental work, while the real rebuild clears state
// first and performs the full operation.
if opts.Rebuild && !opts.DryRun {
    state.ClearProcessed()
    rewriteHistory()
}
work := plan(state)
```

Split simulation from side effects. Apply the same in-memory transition in both
modes, and gate only persistence or destructive external operations:

```go
if opts.Rebuild {
    state.ClearProcessed() // changes planning only; safe in memory
    if !opts.DryRun {
        rewriteHistory()
    }
}

work := plan(state)
if !opts.DryRun {
    execute(work)
    save(state)
}
```

Test preview fidelity by starting from identical state and comparing the planned
items from dry-run with the items attempted by a real run using a recording fake.
Also assert that dry-run performed no filesystem, network, or subprocess writes.
Do not settle for testing only that it "didn't write": a quiet dry-run that
reports the wrong plan is still broken.

## Bound text without splitting UTF-8

Go string indexes and slices are byte-based. A limit such as `body[:500]` can
cut through a multi-byte code point, producing invalid UTF-8 that is later
replaced, rejected, or corrupted when sent as JSON. This commonly appears when
bounding API response bodies, changelog excerpts, or LLM context.

If the limit is a byte budget, retreat to the previous rune boundary:

```go
func truncateUTF8(s string, maxBytes int) string {
    if maxBytes <= 0 {
        return ""
    }
    if len(s) <= maxBytes {
        return s
    }

    end := maxBytes
    for end > 0 && !utf8.RuneStart(s[end]) {
        end--
    }
    return s[:end]
}
```

This assumes the input string is valid UTF-8; validate untrusted raw bytes at
the ingestion boundary. If the product requirement is a character limit rather
than a byte limit, truncate by runes instead. Keep one shared limiter for every
path that constructs the same kind of context so one caller cannot remain
unbounded while another truncates.

Test the boundary with multi-byte text, not only ASCII:

```go
func TestTruncateUTF8DoesNotSplitRune(t *testing.T) {
    got := truncateUTF8("abc🙂def", 5) // the emoji occupies bytes 3..6
    if got != "abc" || !utf8.ValidString(got) {
        t.Fatalf("got %q, want valid UTF-8 %q", got, "abc")
    }
}
```

## Numeric input: `ParseFloat` accepts NaN/Inf, and `switch` can't see NaN

`strconv.ParseFloat` happily returns `NaN`, `+Inf` and `-Inf` for the strings
`"NaN"`, `"inf"`, `"-Infinity"`, with a nil error. Finite inputs can also
overflow to `Inf` during arithmetic. Neither value survives `encoding/json`
(`json: unsupported value`), and some web frameworks swallow that error and send
an empty-body 200. Validate at both ends — the parsed value and the computed
result — and return an error rather than a non-finite number:

```go
func finite(x float64) (float64, error) {
    if math.IsNaN(x) || math.IsInf(x, 0) {
        return 0, fmt.Errorf("non-finite result: %v", x)
    }
    return x, nil
}
```

`NaN != NaN`, so `switch p { case 0: … case 1: … }` silently falls through for a
NaN exponent into whatever the default/tail path is. Guard with `math.IsNaN`
*before* any switch or early return (including an empty-input early return, or
an invalid parameter is accepted whenever the data happens to be empty).

Related numeric traps:

- Summing squares overflows long before the true result does; prefer `math.Hypot`
  or scale by the max magnitude, then rescale. General-power accumulation
  underflows to `0` the same way. Assert these with *relative* error — a fixed
  absolute tolerance accepts a wrong zero.
- Validate **every** element of an auxiliary slice (weights, variances), not just
  the prefix a `for i := range vec` loop reaches; otherwise whether the caller
  gets an error depends on the length of an unrelated vector.
- `-0.0` in Go source is *positive* zero (and trips staticcheck SA4026). Build a
  negative zero with `math.Copysign(0, -1)`.
- If `+` must survive a query parameter, remember `url.Query()` decodes it to a
  space; test explicit-sign parsing at the parser level, not through the handler.
