# Architecture

```
legacy service ──capture──▶ golden master (SQLite: req, out, branches, hash)
                                  │
modern port ──────replay──────────┤
                                  ▼
                        divergence classifier
                  intended │ nondeterminism │ regression
                                  │
              minimised case ◀────┤────▶ branch-coverage heatmap
                                  ▼
                        migration risk report
```

## Components (`legacy_harness/`, Python stdlib only)

- `service.py` — synthetic legacy WCF-style service modelled in Python (no
  real WCF execution) plus its modern port. Legacy quirks: banker's
  rounding (Math.Round default), server-local (UTC+1) dispatch cutoff,
  dd/MM/yyyy culture dates, null-faults/empty-defaults, discount
  truncation, case-insensitive tiers, LIFO retry stack, last-wins dedupe,
  unstable tie ordering. Modern port declares intended changes (ISO dates,
  string fault codes, stable tie-break) and accepts 7 seeded faults
  (`rounding_half_up`, `tz_cutoff_utc`, `retry_fifo`, `null_empty_swap`,
  `culture_us_date`, `decimal_round_at_end`, `dedupe_first_wins`).
- `harness.py` — `GoldenStore` (SQLite capture with per-case branch tags and
  SHA-256), differential `replay`, `classify`, greedy `minimise` (strict
  size decrease, divergence-preserving), `risk_report`.
- `cases.py` — seeded edge-heavy generator: half-cent amounts, ambiguous
  dates, cutoff-boundary hours, null/empty codes, duplicate/tied sync
  events. Deliberately never generates XXX currency, 29/02, or empty
  batches, so untested-branch reporting is exercised honestly.
- `evaluate.py` — n=10,000 × 2 seeds: faithful-port false regressions,
  faulty-port detections, per-fault single-injection detection,
  classification accuracy vs construction labels, minimisation sample,
  harvested mismatches.
- `server.py` — stdlib HTTP API + dashboard a reviewer can drive.
- `__main__.py` — CLI: `demo | evaluate | serve`.

## Classification rules

1. Identical output → equivalent.
2. Legacy reruns disagree with the golden output → nondeterminism, **unless**
   order-insensitive content differs (which events applied, which retries
   queued, any quote field) → regression. This content check lifted
   accuracy from 9,863/10,000 to 9,990/10,000 on seed 42.
3. Outputs equal after stripping declared intended changes → intended.
4. Otherwise → regression.

## Applying it to a real WCF → ASP.NET Core/gRPC port

Capture from the real legacy endpoint (recorded traffic or generated
probes), store the same golden rows, replay against the new endpoint,
declare intended contract changes in the normaliser, and gate the migration
on zero regressions plus an explicit untested-branch list. The Python model
here stands in for both endpoints so the pattern is runnable anywhere.
