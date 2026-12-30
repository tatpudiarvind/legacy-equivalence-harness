"""Edge-heavy synthetic case generation (seeded, reproducible)."""
import random

TIERS = ["gold", "silver", "standard", "GOLD", " Silver ", "platinum"]
CODES = ["STD", "PROMO", "", None, "VIP"]
CURRENCIES = ["GBP", "GBP", "EUR", "USD"]  # XXX deliberately uncharacterised


def _amount(rng):
    if rng.random() < 0.45:  # half-cent edge: x.xx5
        return f"{rng.randint(1, 500)}.{rng.randint(0, 99):02d}5"
    return f"{rng.randint(1, 500)}.{rng.randint(0, 999):03d}"


def _date(rng):
    if rng.random() < 0.6:  # ambiguous day<=12
        return f"{rng.randint(1, 12):02d}/{rng.randint(1, 12):02d}/2026"
    return f"{rng.randint(13, 28):02d}/{rng.randint(1, 12):02d}/2026"  # no 29/02


def gen_cases(n, seed):
    rng = random.Random(seed)
    cases = []
    for _ in range(n):
        if rng.random() < 0.7:
            cases.append({
                "op": "quote", "amount": _amount(rng),
                "qty": rng.choice([0, 1, 2, 3, 5, 10, 50, 101, 200, -1]),
                "tier": rng.choice(TIERS), "code": rng.choice(CODES),
                "date": _date(rng),
                "submitted_utc_hour": rng.choice([9, 12, 15, 16, 17, 18]),
                "currency": rng.choice(CURRENCIES)})
        else:
            devices = [f"dev-{i}" for i in range(rng.randint(1, 6))]
            events = []
            for d in devices:
                events.append({"device": d, "seq": rng.randint(1, 9),
                               "ts": rng.choice([100, 100, 200, 300]),
                               "status": rng.choice(["ok", "ok", "failed"])})
                if rng.random() < 0.35:  # duplicate device, later seq
                    events.append({"device": d, "seq": rng.randint(10, 19),
                                   "ts": rng.choice([100, 200, 400]),
                                   "status": rng.choice(["ok", "failed"])})
            rng.shuffle(events)
            cases.append({"op": "sync_batch", "events": events})
    return cases
