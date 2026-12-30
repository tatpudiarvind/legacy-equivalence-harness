# Large-scale differential report

Run: `python3 -m legacy_harness evaluate` (n=10,000 edge-heavy generated
cases per seed, seeds 42 and 1337). Raw output: `large-scale-report.json`.
Classifier mismatches harvested: `regression-cases.json` (28 cases).

## Faithful modern port (intended changes only)

| seed | intended | equivalent | nondeterminism | false regressions |
|---|---|---|---|---|
| 42 | 7,044 | 976 | 1,980 | **0 / 10,000** |
| 1337 | 6,995 | 1,012 | 1,993 | **0 / 10,000** |

## Port with all 7 seeded faults injected

| seed | regression | nondeterminism | intended | equivalent | classification accuracy |
|---|---|---|---|---|---|
| 42 | 8,723 | 360 | 449 | 468 | **9,990 / 10,000** |
| 1337 | 8,679 | 388 | 453 | 480 | **9,982 / 10,000** |

## Per-fault detection (single fault injected, regressions found / 10,000)

| fault | seed 42 | seed 1337 |
|---|---|---|
| culture_us_date | 4,848 | 4,775 |
| decimal_round_at_end | 3,694 | 3,519 |
| null_empty_swap | 2,800 | 2,716 |
| dedupe_first_wins | 2,110 | 2,101 |
| rounding_half_up | 1,190 | 1,117 |
| tz_cutoff_utc | 859 | 816 |
| retry_fifo | 81 | 114 |

Retry-order faults are the weakest detection: where legacy tie-ordering is
itself nondeterministic, order-only divergence cannot be distinguished from
legacy instability, and the harness labels it nondeterminism instead of
guessing. That is a stated limit, not a hidden miss.

## Coverage and minimisation

- Characterisation branch coverage: **21/24** on both seeds. Untested,
  named in the risk report: `quote.currency_xxx_fault`, `quote.leap_day`,
  `sync.empty_batch` (generator deliberately excludes them).
- Minimisation sample: 25 regressions per seed shrunk greedily while the
  regression persists (typical 5–8 shrink steps; full before/after cases in
  the JSON report).
- Improvement during the build: content-aware nondeterminism handling
  lifted classification accuracy on seed 42 from 9,863/10,000 to
  9,990/10,000; remaining 28 mismatches across both seeds are harvested in
  `regression-cases.json`.

## Limits

Synthetic legacy service modelled in Python (no real WCF execution);
seeded faults, not naturally occurring migration bugs; edge-heavy generated
cases, not production traffic; classifier and ground-truth labels share the
intended-change normalisation rules. Perfect-looking rates reflect
generated-case regularity.
