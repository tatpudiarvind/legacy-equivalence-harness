"""Large-scale differential evaluation: n cases x seeds, per-fault detection."""
import copy, json
from .cases import gen_cases
from .harness import GoldenStore, replay, minimise, risk_report, classify
from .service import LegacyService, ModernService, FAULTS


def _ground_truth(req, golden, modern_out):
    """Label by construction, independent of classifier code path order."""
    from .harness import outputs_equivalent, _content
    reruns = [LegacyService(salt=s).call(copy.deepcopy(req))[0] for s in (7, 8, 9)]
    if any(not outputs_equivalent(r, golden) for r in reruns):
        return "regression" if _content(golden) != _content(modern_out) else "nondeterminism"
    if golden == modern_out:
        return "equivalent"
    if outputs_equivalent(golden, modern_out):
        return "intended"
    return "regression"


def evaluate(n=10000, seeds=(42, 1337)):
    per_seed, failures = [], []
    for seed in seeds:
        cases = gen_cases(n, seed)
        store = GoldenStore()
        golden = store.capture(cases)
        coverage = store.coverage()

        faithful = replay(golden, ModernService())
        false_regressions = sum(1 for r in faithful if r["label"] == "regression")

        faulty = replay(golden, ModernService(faults=FAULTS))
        labels = {}
        correct = 0
        for r in faulty:
            labels[r["label"]] = labels.get(r["label"], 0) + 1
            truth = _ground_truth(r["req"], r["golden"], r["modern"])
            if truth == r["label"]:
                correct += 1
            elif len(failures) < 500:
                failures.append({"seed": seed, "req": r["req"],
                                 "classifier": r["label"], "truth": truth})

        per_fault = {}
        for fault in FAULTS:
            res = replay(golden, ModernService(faults=[fault]))
            per_fault[fault] = sum(1 for r in res if r["label"] == "regression")

        regressions = [r for r in faulty if r["label"] == "regression"][:25]
        minimised = []
        for r in regressions:
            small, steps = minimise(r["req"], ModernService(faults=FAULTS))
            minimised.append({"original": r["req"], "minimised": small, "steps": steps})

        report = risk_report(coverage, faulty)
        per_seed.append({
            "seed": seed, "n": n, "coverage": coverage,
            "faithful_false_regressions": false_regressions,
            "faithful_labels": _count(faithful),
            "faulty_labels": labels,
            "classification_accuracy": round(correct / n, 4),
            "classification_correct": correct,
            "per_fault_detected_regressions": per_fault,
            "faults_detected": sum(1 for v in per_fault.values() if v > 0),
            "minimised_sample": minimised,
            "verdict_faulty": report["verdict"]})
    return {"n_per_seed": n, "seeds": list(seeds), "per_seed": per_seed,
            "harvested_failures": failures,
            "limits": ["synthetic legacy service modelled in Python; no real WCF execution",
                       "seeded faults, not naturally occurring migration bugs",
                       "edge-heavy generated cases, not production traffic",
                       "classifier and ground truth share intended-change normalisation"]}


def _count(results):
    out = {}
    for r in results:
        out[r["label"]] = out.get(r["label"], 0) + 1
    return out


if __name__ == "__main__":
    print(json.dumps(evaluate(), indent=2)[:4000])
