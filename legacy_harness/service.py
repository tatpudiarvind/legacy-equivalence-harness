"""Synthetic legacy WCF-style service, modelled in Python (no real WCF execution).

The legacy service encodes behaviours real .NET Framework/WCF estates exhibit:
banker's rounding (Math.Round default), server-local timezone cutoffs,
culture-sensitive date parsing (dd/MM/yyyy), null-vs-empty distinctions,
per-line decimal truncation, LIFO retry queues and last-wins dedupe.
The modern port is a faithful reimplementation with declared *intended*
changes (ISO dates, string fault codes) and optionally injected *seeded
faults* that mimic silent migration regressions.
"""
from decimal import Decimal, ROUND_HALF_EVEN, ROUND_HALF_UP, ROUND_DOWN
import hashlib

ALL_BRANCHES = [
    "quote.tier_gold", "quote.tier_silver", "quote.tier_standard",
    "quote.tier_unknown", "quote.qty_zero", "quote.qty_bulk",
    "quote.qty_negative_fault", "quote.code_empty_default",
    "quote.code_null_fault", "quote.code_present", "quote.half_cent",
    "quote.cutoff_before", "quote.cutoff_after", "quote.date_ambiguous",
    "quote.date_unambiguous", "quote.currency_foreign",
    "quote.currency_xxx_fault", "quote.leap_day",
    "sync.duplicate_last_wins", "sync.tie_timestamps", "sync.retries",
    "sync.no_retries", "sync.empty_batch", "sync.failed_events",
]

FAULTS = ["rounding_half_up", "tz_cutoff_utc", "retry_fifo",
          "null_empty_swap", "culture_us_date", "decimal_round_at_end",
          "dedupe_first_wins"]


def _d(x):
    return Decimal(str(x))


class _Base:
    modern = False

    def __init__(self, faults=(), salt=0):
        self.faults = set(faults)
        self.salt = salt
        self.branches = set()

    def _fault(self, code):
        # Intended change: legacy numeric fault codes -> modern string codes.
        return {"ok": False, "fault_code": f"E{code}" if self.modern else code}

    def call(self, req):
        self.branches = set()
        op = req.get("op")
        if op == "quote":
            out = self._quote(req)
        elif op == "sync_batch":
            out = self._sync(req)
        else:
            out = self._fault(400)
        return out, sorted(self.branches)

    # ---- quote ---------------------------------------------------------
    def _quote(self, r):
        b = self.branches
        code = r.get("code", "STD")
        swap = "null_empty_swap" in self.faults
        if code is None:
            if swap:
                b.add("quote.code_empty_default"); code = "STD"
            else:
                b.add("quote.code_null_fault"); return self._fault(100)
        elif code == "":
            if swap:
                b.add("quote.code_null_fault"); return self._fault(100)
            b.add("quote.code_empty_default"); code = "STD"
        else:
            b.add("quote.code_present")

        qty = int(r.get("qty", 1))
        if qty < 0:
            b.add("quote.qty_negative_fault"); return self._fault(101)
        if qty == 0:
            b.add("quote.qty_zero")
        if qty > 100:
            b.add("quote.qty_bulk")

        currency = r.get("currency", "GBP")
        if currency == "XXX":
            b.add("quote.currency_xxx_fault"); return self._fault(999)
        if currency != "GBP":
            b.add("quote.currency_foreign")

        tier_raw = str(r.get("tier", "standard"))
        tier = tier_raw.strip().lower()  # legacy: case/space-insensitive
        discount = {"gold": Decimal("0.10"), "silver": Decimal("0.05"),
                    "standard": Decimal("0")}.get(tier)
        if discount is None:
            b.add("quote.tier_unknown"); discount = Decimal("0")
        else:
            b.add(f"quote.tier_{tier}")
        if qty > 100:
            discount += Decimal("0.02")

        # Culture date parsing: legacy dd/MM/yyyy; fault = US MM/dd/yyyy.
        ds = r.get("date", "01/01/2026")
        try:
            p1, p2, year = (int(x) for x in str(ds).split("/"))
        except Exception:
            return self._fault(102)
        if "culture_us_date" in self.faults:
            month, day = p1, p2
        else:
            day, month = p1, p2
        b.add("quote.date_ambiguous" if day <= 12 and month <= 12
              else "quote.date_unambiguous")
        if day == 29 and month == 2:
            b.add("quote.leap_day")
        if not (1 <= month <= 12 and 1 <= day <= 31):
            return self._fault(102)
        # Intended change: modern emits ISO dates.
        date_out = (f"{year:04d}-{month:02d}-{day:02d}" if self.modern
                    else f"{day:02d}/{month:02d}/{year:04d}")

        # Timezone cutoff: legacy server-local (UTC+1), dispatch same day
        # if submitted before 17:00 local. Fault: compares UTC hour to 17.
        utc_hour = int(r.get("submitted_utc_hour", 10))
        local_hour = utc_hour if "tz_cutoff_utc" in self.faults else utc_hour + 1
        same_day = local_hour < 17
        b.add("quote.cutoff_before" if same_day else "quote.cutoff_after")

        try:
            amount = _d(r.get("amount", "0"))
        except Exception:
            return self._fault(103)
        if (amount * 1000) % 10 == 5:
            b.add("quote.half_cent")
        rounding = (ROUND_HALF_UP if "rounding_half_up" in self.faults
                    else ROUND_HALF_EVEN)  # legacy Math.Round default
        if "decimal_round_at_end" in self.faults:
            total = (amount * qty * (1 - discount)).quantize(
                Decimal("0.01"), rounding=rounding)
        else:
            unit = amount.quantize(Decimal("0.01"), rounding=rounding)
            gross = unit * qty
            # Legacy truncates the discount instead of rounding it.
            disc = (gross * discount).quantize(Decimal("0.01"),
                                                rounding=ROUND_DOWN)
            total = gross - disc
        return {"ok": True, "total": str(total), "code": code,
                "delivery_date": date_out, "same_day_dispatch": same_day,
                "currency": currency}

    # ---- device sync batch ---------------------------------------------
    def _sync(self, r):
        b = self.branches
        events = r.get("events", [])
        if not events:
            b.add("sync.empty_batch")
            return {"ok": True, "applied": [], "retry_order": []}
        seen, order = {}, []
        for ev in events:
            key = ev["device"]
            if key in seen:
                b.add("sync.duplicate_last_wins")
                if "dedupe_first_wins" in self.faults:
                    continue
            else:
                order.append(key)
            seen[key] = ev
        applied_events = [seen[k] for k in order]
        stamps = [e["ts"] for e in applied_events]
        if len(stamps) != len(set(stamps)):
            b.add("sync.tie_timestamps")
        if any(e.get("status") == "failed" for e in applied_events):
            b.add("sync.failed_events")

        def sort_key(e):
            if self.modern:
                return (e["ts"], e["device"])  # intended: stable tie-break
            # Legacy: tied timestamps ordered by an unstable hash — the
            # classic nondeterminism a golden master must not flag.
            h = hashlib.md5(f"{self.salt}:{e['device']}".encode()).hexdigest()
            return (e["ts"], h)

        applied_events.sort(key=sort_key)
        retries = [e["device"] for e in applied_events
                   if e.get("status") == "failed"]
        if retries:
            b.add("sync.retries")
            if "retry_fifo" not in self.faults:
                retries = list(reversed(retries))  # legacy LIFO retry stack
        else:
            b.add("sync.no_retries")
        return {"ok": True,
                "applied": [f"{e['device']}:{e['seq']}" for e in applied_events],
                "retry_order": retries}


class LegacyService(_Base):
    modern = False


class ModernService(_Base):
    modern = True
