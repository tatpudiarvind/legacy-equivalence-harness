# CV pack — Legacy Equivalence Harness (approval-only; not added to any CV yet)

## Project section (2-page CV length)

**Legacy Behaviour-Equivalence Harness** — golden-master differential
testing for .NET/WPF/WCF modernisation: characterisation capture,
replay against the modern port, divergence classification
(intended / nondeterminism / regression), minimised failing cases,
branch-coverage heatmap, migration risk report. Verified n=10,000 × 2
seeds: 0 false regressions on a faithful port, 7/7 seeded silent faults
detected (8,723 regressions per 10,000 faulty-port cases), classification
accuracy 9,990/10,000, coverage 21/24 branches with untested branches
named. 22/22 tests, 12/12 system checks. Synthetic legacy service modelled
in Python (no real WCF execution); pattern transfers to WCF → ASP.NET
Core/gRPC ports. github.com/tatpudiarvind/legacy-equivalence-harness

## One-line cover-note version

Built a legacy behaviour-equivalence harness (golden-master differential
testing for WCF modernisation) verified at n=10,000 × 2 seeds with 0 false
regressions on a faithful port — the proof layer migration rewrites lack.

## Interview pitch (60 seconds)

"Everyone can rewrite legacy code now, agents included. The blocker is
proving equivalence. I modelled the quirks I know from WPF/WCF device work
— banker's rounding, server-local cutoffs, culture dates, null-versus-empty,
LIFO retries — captured a golden master, replayed 10,000 cases per seed
against the port, and classified every divergence. Faithful port: zero
false regressions. Seven seeded silent faults: all caught. The honest
limit is retry-order detection where the legacy itself is nondeterministic,
and I report that instead of hiding it."
