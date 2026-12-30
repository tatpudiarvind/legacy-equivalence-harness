# Legacy Equivalence Harness — golden master before you touch it

**The rewrite is not the hard part. Proving the new system behaves like the
old one is.** Migration tools (and agents) rewrite legacy .NET/WPF/WCF code
fast; verification stays on the team, and that fear blocks modernisation —
Pega/OnePulse (late Nov 2026, n=500 US IT decision-makers, vendor survey)
found 89% still depend on legacy tech for critical work and 39% knowingly
left vulnerabilities unfixed because the system was too risky to change.

This harness captures characterisation cases from a legacy service into a
golden master, replays them against the modern port, and classifies every
divergence as **intended change**, **legacy nondeterminism**, or
**regression** — with a minimised failing case, a branch-coverage heatmap of
what was never characterised, and a migration risk report.

## Verified results

- **22/22** unit+integration tests, **12/12** system checks against the real
  HTTP server.
- Large-scale differential run, **n=10,000 cases × 2 seeds** (edge-heavy
  generated cases):
  - Faithful port: **0 false regressions / 10,000** on both seeds
    (intended-change and nondeterminism divergences classified, not flagged).
  - Port with 7 seeded silent faults: **8,723 and 8,679 regressions detected**
    per 10,000; every fault type detected individually (per-fault counts in
    [LARGE-SCALE-REPORT.md](LARGE-SCALE-REPORT.md)).
  - Classification accuracy **9,990/10,000 and 9,982/10,000** vs
    construction labels; the 28 mismatches are harvested in
    `regression-cases.json`.
  - Characterisation branch coverage **21/24 branches**; the 3 untested
    branches (XXX-currency fault, leap day, empty sync batch) are named in
    the risk report instead of hidden.

## Honest limits

- The legacy WCF-style service is **synthetic and modelled in Python** — no
  real WCF/.NET execution. The harness pattern (capture → replay → classify
  → minimise → coverage) is language-agnostic and applies to WCF →
  ASP.NET Core/gRPC ports; the modelled quirks (banker's rounding,
  server-local timezone cutoff, dd/MM culture dates, null-vs-empty,
  per-line decimal truncation, LIFO retries, last-wins dedupe) are real
  .NET Framework behaviours.
- Faults are **seeded**, cases are **generated edge-heavy**, not production
  traffic. Retry-order faults are only partially detectable where legacy
  tie-ordering is itself nondeterministic (81 and 114 detections per 10,000)
  — the harness says so rather than over-claiming.
- Classifier and ground-truth labels share the intended-change
  normalisation rules.

## Run it

```bash
python3 -m legacy_harness demo       # inject 3 silent divergences, watch them caught
python3 -m legacy_harness evaluate   # n=10,000 x 2 seeds differential run
python3 -m legacy_harness serve --port 8765   # dashboard + API
python3 -m unittest discover -s tests
python3 system_test.py
docker compose up
```

API: `GET /` dashboard · `/api/demo` · `/api/coverage?n=` · `/api/replay?n=&faults=all|none`
· `/api/report?n=` · `POST /api/capture` · `POST /api/minimise`

## Why this exists in the series

Eval proves an agent before ship, MCP/identity control it at runtime,
FinOps prices it, workflow survives failure, observability explains after,
governed memory controls what it may still believe. This one governs
**changing the system underneath** — the senior enterprise-engineering proof
(WPF/WCF device development at Siemens Healthineers and Happiest Minds)
behind the agent platforms.

CI workflow lives in `docs/ci-workflow.yml`, not enabled (push token lacks
workflow scope).
