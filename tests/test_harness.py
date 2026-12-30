import copy, unittest
from legacy_harness.service import LegacyService, ModernService, FAULTS
from legacy_harness.harness import GoldenStore, replay, classify, minimise, risk_report
from legacy_harness.cases import gen_cases
from legacy_harness.evaluate import evaluate
from legacy_harness.server import demo

QUOTE = {"op": "quote", "amount": "10.005", "qty": 1, "tier": "standard",
         "code": "STD", "date": "03/04/2026", "submitted_utc_hour": 16,
         "currency": "GBP"}


def call(svc, req):
    return svc.call(copy.deepcopy(req))[0]


class LegacyQuirks(unittest.TestCase):
    def test_bankers_rounding_half_even(self):
        self.assertEqual(call(LegacyService(), QUOTE)["total"], "10.00")

    def test_half_up_fault_diverges(self):
        out = call(ModernService(faults=["rounding_half_up"]), QUOTE)
        self.assertEqual(out["total"], "10.01")

    def test_timezone_cutoff_server_local(self):
        self.assertFalse(call(LegacyService(), QUOTE)["same_day_dispatch"])  # 16UTC=17 local
        out = call(ModernService(faults=["tz_cutoff_utc"]), QUOTE)
        self.assertTrue(out["same_day_dispatch"])

    def test_culture_date_dd_mm(self):
        self.assertEqual(call(LegacyService(), QUOTE)["delivery_date"], "03/04/2026")
        self.assertEqual(call(ModernService(), QUOTE)["delivery_date"], "2026-04-03")
        out = call(ModernService(faults=["culture_us_date"]), QUOTE)
        self.assertEqual(out["delivery_date"], "2026-03-04")

    def test_null_faults_empty_defaults(self):
        self.assertEqual(call(LegacyService(), {**QUOTE, "code": None})["fault_code"], 100)
        self.assertTrue(call(LegacyService(), {**QUOTE, "code": ""})["ok"])

    def test_null_empty_swap_fault(self):
        svc = ModernService(faults=["null_empty_swap"])
        self.assertTrue(call(svc, {**QUOTE, "code": None})["ok"])
        self.assertFalse(call(svc, {**QUOTE, "code": ""})["ok"])

    def test_tier_case_and_space_insensitive(self):
        out = call(LegacyService(), {**QUOTE, "amount": "100.00", "tier": " GOLD "})
        self.assertEqual(out["total"], "90.00")

    def test_discount_truncated_not_rounded(self):
        out = call(LegacyService(), {**QUOTE, "amount": "33.33", "qty": 3, "tier": "silver"})
        self.assertEqual(out["total"], "95.00")  # 99.99 - trunc(4.9995)=4.99

    def test_qty_zero_and_negative(self):
        self.assertEqual(call(LegacyService(), {**QUOTE, "qty": 0})["total"], "0.00")
        self.assertEqual(call(LegacyService(), {**QUOTE, "qty": -1})["fault_code"], 101)

    def test_retry_lifo_and_fifo_fault(self):
        req = {"op": "sync_batch", "events": [
            {"device": "a", "seq": 1, "ts": 100, "status": "failed"},
            {"device": "b", "seq": 1, "ts": 200, "status": "failed"}]}
        self.assertEqual(call(LegacyService(), req)["retry_order"], ["b", "a"])
        out = call(ModernService(faults=["retry_fifo"]), req)
        self.assertEqual(out["retry_order"], ["a", "b"])

    def test_dedupe_last_wins_and_fault(self):
        req = {"op": "sync_batch", "events": [
            {"device": "a", "seq": 1, "ts": 100, "status": "ok"},
            {"device": "a", "seq": 2, "ts": 100, "status": "ok"}]}
        self.assertEqual(call(LegacyService(), req)["applied"], ["a:2"])
        out = call(ModernService(faults=["dedupe_first_wins"]), req)
        self.assertEqual(out["applied"], ["a:1"])


class Harness(unittest.TestCase):
    def setUp(self):
        self.store = GoldenStore()
        self.golden = self.store.capture(gen_cases(500, 1))

    def test_capture_hashes_and_coverage(self):
        self.assertEqual(len(self.golden), 500)
        cov = self.store.coverage()
        self.assertIn("quote.currency_xxx_fault", cov["untested"])
        self.assertGreater(cov["rate"], 0.8)

    def test_faithful_port_no_false_regressions(self):
        labels = [r["label"] for r in replay(self.golden, ModernService())]
        self.assertNotIn("regression", labels)
        self.assertIn("intended", labels)

    def test_faulty_port_regressions_detected(self):
        labels = [r["label"] for r in replay(self.golden, ModernService(faults=FAULTS))]
        self.assertGreater(labels.count("regression"), 50)

    def test_each_fault_detected_individually(self):
        for fault in FAULTS:
            labels = [r["label"] for r in replay(
                self.golden, ModernService(faults=[fault]))]
            self.assertGreater(labels.count("regression"), 0, fault)

    def test_classify_intended(self):
        golden = call(LegacyService(), QUOTE)
        modern = call(ModernService(), QUOTE)
        self.assertEqual(classify(QUOTE, golden, modern), "intended")

    def test_classify_nondeterminism(self):
        req = {"op": "sync_batch", "events": [
            {"device": f"d{i}", "seq": 1, "ts": 100, "status": "ok"} for i in range(8)]}
        golden = call(LegacyService(), req)
        modern = call(ModernService(), req)
        self.assertEqual(classify(req, golden, modern), "nondeterminism")

    def test_minimise_shrinks_and_preserves(self):
        req = {**QUOTE, "qty": 200, "tier": "gold"}
        small, steps = minimise(req, ModernService(faults=["rounding_half_up"]))
        self.assertGreater(steps, 0)
        golden = call(LegacyService(), small)
        modern = call(ModernService(faults=["rounding_half_up"]), small)
        self.assertEqual(classify(small, golden, modern), "regression")

    def test_risk_report_verdicts(self):
        faulty = replay(self.golden, ModernService(faults=FAULTS))
        self.assertTrue(risk_report(self.store.coverage(), faulty)["verdict"].startswith("BLOCKED"))
        faithful = replay(self.golden, ModernService())
        self.assertTrue(risk_report(self.store.coverage(), faithful)["verdict"].startswith("CLEAR"))

    def test_generator_deterministic(self):
        self.assertEqual(gen_cases(50, 3), gen_cases(50, 3))
        self.assertNotEqual(gen_cases(50, 3), gen_cases(50, 4))

    def test_demo_catches_three_faults(self):
        d = demo()
        self.assertEqual(len(d["caught_examples"]), 3)
        self.assertEqual(d["faithful_port_labels"].get("regression", 0), 0)

    def test_evaluate_small(self):
        r = evaluate(n=300, seeds=(5,))
        s = r["per_seed"][0]
        self.assertEqual(s["faithful_false_regressions"], 0)
        self.assertEqual(s["faults_detected"], len(FAULTS))


if __name__ == "__main__":
    unittest.main()
