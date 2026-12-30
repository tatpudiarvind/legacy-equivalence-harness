"""Golden-master capture, differential replay, classification, minimisation."""
import copy, hashlib, json, sqlite3
from .service import LegacyService, ModernService, ALL_BRANCHES

INTENDED_CHANGES = [
    "fault_code: numeric (legacy) -> string 'E<code>' (modern)",
    "delivery_date: dd/MM/yyyy (legacy) -> ISO yyyy-mm-dd (modern)",
    "sync tie-break: unstable legacy order -> stable device order (modern)",
]


def _normalise(out):
    """Strip declared intended differences so only behaviour remains."""
    o = copy.deepcopy(out)
    if "fault_code" in o:
        o["fault_code"] = int(str(o["fault_code"]).lstrip("E"))
    d = o.get("delivery_date")
    if d and "/" in d:
        dd, mm, yy = d.split("/")
        o["delivery_date"] = f"{yy}-{mm}-{dd}"
    return o


def outputs_equivalent(a, b):
    return _normalise(a) == _normalise(b)


class GoldenStore:
    def __init__(self, path=":memory:"):
        self.db = sqlite3.connect(path, check_same_thread=False)
        self.db.execute("CREATE TABLE IF NOT EXISTS golden "
                        "(id INTEGER PRIMARY KEY, req TEXT, out TEXT, branches TEXT, hash TEXT)")

    def capture(self, cases, legacy=None):
        legacy = legacy or LegacyService()
        rows = []
        for req in cases:
            out, branches = legacy.call(copy.deepcopy(req))
            h = hashlib.sha256(json.dumps([req, out], sort_keys=True).encode()).hexdigest()
            self.db.execute("INSERT INTO golden(req,out,branches,hash) VALUES(?,?,?,?)",
                            (json.dumps(req), json.dumps(out), json.dumps(branches), h))
            rows.append({"req": req, "out": out, "branches": branches, "hash": h})
        self.db.commit()
        return rows

    def all(self):
        return [{"req": json.loads(r), "out": json.loads(o),
                 "branches": json.loads(b), "hash": h}
                for r, o, b, h in self.db.execute(
                    "SELECT req,out,branches,hash FROM golden ORDER BY id")]

    def coverage(self):
        hit = set()
        for row in self.all():
            hit.update(row["branches"])
        return {"covered": sorted(hit), "untested": [b for b in ALL_BRANCHES if b not in hit],
                "covered_count": len(hit), "total": len(ALL_BRANCHES),
                "rate": round(len(hit) / len(ALL_BRANCHES), 4)}


def _content(out):
    o = _normalise(out)
    if "applied" in o:
        o["applied"] = sorted(o["applied"])
    if "retry_order" in o:
        o["retry_order"] = sorted(o["retry_order"])
    return o


def classify(req, golden_out, modern_out, legacy_reruns=3):
    """intended | nondeterminism | regression | equivalent"""
    if golden_out == modern_out:
        return "equivalent"
    # Legacy unstable on this input? Order-only differences are then
    # nondeterminism — but a difference in *content* (which events applied,
    # which retries queued, any quote field) is still a regression.
    reruns = [LegacyService(salt=s).call(copy.deepcopy(req))[0]
              for s in range(1, legacy_reruns + 1)]
    if any(not outputs_equivalent(r, golden_out) for r in reruns):
        if _content(golden_out) != _content(modern_out):
            return "regression"
        return "nondeterminism"
    if outputs_equivalent(golden_out, modern_out):
        return "intended"
    return "regression"


def replay(golden_rows, modern):
    results = []
    for row in golden_rows:
        out, _ = modern.call(copy.deepcopy(row["req"]))
        label = classify(row["req"], row["out"], out)
        results.append({"req": row["req"], "golden": row["out"],
                        "modern": out, "label": label,
                        "branches": row["branches"]})
    return results


def _diverges(req, modern):
    golden, _ = LegacyService().call(copy.deepcopy(req))
    out, _ = modern.call(copy.deepcopy(req))
    return classify(req, golden, out) == "regression"


def minimise(req, modern):
    """Greedily shrink a diverging case while the regression persists."""
    if not _diverges(req, modern):
        return req, 0
    cur, steps = copy.deepcopy(req), 0
    changed = True
    while changed:
        changed = False
        for key in list(cur.keys()):
            if key == "op":
                continue
            for candidate in _shrink_values(cur[key]):
                trial = copy.deepcopy(cur); trial[key] = candidate
                if (_size(trial) < _size(cur) and _diverges(trial, modern)):
                    cur, changed, steps = trial, True, steps + 1
                    break
        # shrink event lists element-wise
        if isinstance(cur.get("events"), list) and len(cur["events"]) > 1:
            for i in range(len(cur["events"])):
                trial = copy.deepcopy(cur)
                trial["events"] = cur["events"][:i] + cur["events"][i + 1:]
                if _diverges(trial, modern):
                    cur, changed, steps = trial, True, steps + 1
                    break
    return cur, steps


def _size(req):
    total = 0
    for v in req.values():
        if isinstance(v, list):
            total += len(v) * 10
        elif isinstance(v, int):
            total += min(abs(v), 1000) / 100.0
        elif v is not None:
            total += len(str(v))
    return total


def _shrink_values(v):
    if isinstance(v, bool):
        return []
    if isinstance(v, int):
        return [x for x in (0, 1, v // 2) if x != v]
    if isinstance(v, str):
        out = ["", "1", "0.01"]
        if "/" in v:
            out.append("01/01/2026")
        return [x for x in out if x != v]
    if v is None:
        return []
    return []


def risk_report(coverage, replay_results, traffic_weights=None):
    """Rank untested branches and diverging branches by migration risk."""
    weights = traffic_weights or {}
    div_by_branch = {}
    for r in replay_results:
        if r["label"] == "regression":
            for b in r["branches"]:
                div_by_branch[b] = div_by_branch.get(b, 0) + 1
    untested = [{"branch": b, "traffic_weight": weights.get(b, 1.0),
                 "risk": round(weights.get(b, 1.0) * 10, 2),
                 "reason": "never characterised — behaviour unknown after port"}
                for b in coverage["untested"]]
    diverging = [{"branch": b, "regressions": n, "risk": round(n * 1.0, 2),
                  "reason": "seeded/observed divergence on characterised cases"}
                 for b, n in sorted(div_by_branch.items(), key=lambda kv: -kv[1])]
    labels = {}
    for r in replay_results:
        labels[r["label"]] = labels.get(r["label"], 0) + 1
    return {"labels": labels, "coverage": coverage,
            "untested_ranked": sorted(untested, key=lambda x: -x["risk"]),
            "diverging_ranked": diverging,
            "intended_changes": INTENDED_CHANGES,
            "verdict": ("BLOCKED: regressions present" if labels.get("regression")
                        else "CLEAR: no regressions on characterised cases")}
