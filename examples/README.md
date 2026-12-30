# Examples
`python3 -m legacy_harness demo` injects banker's-rounding, timezone-cutoff
and retry-ordering faults into the modern port and shows each caught with a
minimised case, while the faithful port reports zero regressions (n=600).
