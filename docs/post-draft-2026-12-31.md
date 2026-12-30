# LinkedIn post draft — 31 Dec 2026 (Arvind approves exact text first; do not post early)
# One-post-per-day: Artist Pitch Engine occupies 2 Jan 2027.
# Attach: docs/infographic.png · Pinned comment: repo link below.

𝗥𝗲𝘄𝗿𝗶𝘁𝗲, 𝗽𝗼𝗿𝘁 𝗮𝗻𝗱 𝗽𝗿𝗼𝘃𝗲 𝗮𝗿𝗲 𝗻𝗼𝘁 𝘁𝗵𝗲 𝘀𝗮𝗺𝗲 𝘁𝗵𝗶𝗻𝗴.

39% of IT leaders left known vulnerabilities unfixed because the legacy system was too risky to touch (Pega/OnePulse, n=500).
Agents now rewrite legacy code in hours.
Nobody can prove the new system behaves like the old one.

𝗖𝗮𝗽𝘁𝘂𝗿𝗲 — characterise before you change
• Golden-master store of real legacy behaviour
• Input, output and branch tags per case
• Edge cases nobody documented
Best for: knowing what the old system really does

𝗥𝗲𝗽𝗹𝗮𝘆 — run the old truth against the new code
• n=10,000 differential cases × 2 seeds
• 0 false regressions on a faithful port
• 7/7 seeded silent faults caught
Best for: catching rounding and timezone drift

𝗖𝗹𝗮𝘀𝘀𝗶𝗳𝘆 — label every divergence
• Intended change, declared upfront
• Legacy nondeterminism, not your bug
• Regression, with a minimised failing case
Best for: a migration gate, not a debate

Capture → what the legacy really does
Replay → where the port silently differs
Classify → what blocks the migration

I built it: a behaviour-equivalence harness for .NET/WPF/WCF modernisation — banker's rounding, server-local timezone cutoffs, dd/MM culture dates, null-vs-empty, LIFO retries. The quirks I have lived in device development at Siemens Healthineers and Happiest Minds.

Verified: 22/22 tests, 12/12 system checks, 8,723 regressions detected per 10,000 faulty-port cases, classification accuracy 9,990/10,000, branch coverage 21/24 with the 3 untested branches named.
Honest limits: synthetic legacy service modelled in Python, no real WCF execution; seeded faults, generated cases. The pattern is what transfers to a real WCF → ASP.NET Core/gRPC port.

𝗧𝗵𝗲 𝗿𝗲𝘄𝗿𝗶𝘁𝗲 𝗶𝘀 𝗻𝗼𝘁 𝘁𝗵𝗲 𝗵𝗮𝗿𝗱 𝗽𝗮𝗿𝘁. 𝗣𝗿𝗼𝘃𝗶𝗻𝗴 𝗲𝗾𝘂𝗶𝘃𝗮𝗹𝗲𝗻𝗰𝗲 𝗶𝘀.

Faster rewrites. Same old fear. Proof removes it.

What blocks your modernisation: writing the new code, or proving it behaves like the old?

♻️ Repost if your team is staring at a legacy system nobody dares touch
👉 Follow for the next build in the series
🔗 Repo: https://github.com/tatpudiarvind/legacy-equivalence-harness

#LegacyModernisation #DotNet #SoftwareEngineering #AIEngineering #SeniorSoftwareEngineer
