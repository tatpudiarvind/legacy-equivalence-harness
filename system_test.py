"""System test: drives the real HTTP server end to end."""
import json, subprocess, sys, time, urllib.request

PORT = 8877
proc = subprocess.Popen([sys.executable, "-m", "legacy_harness", "serve",
                         "--port", str(PORT)])
checks = []
def check(name, cond):
    checks.append((name, bool(cond))); print(("PASS" if cond else "FAIL"), name)

def get(path):
    with urllib.request.urlopen(f"http://localhost:{PORT}{path}", timeout=30) as r:
        return r.status, r.read().decode()

def post(path, payload):
    req = urllib.request.Request(f"http://localhost:{PORT}{path}",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.loads(r.read())

try:
    for _ in range(50):
        try:
            get("/api/health"); break
        except Exception:
            time.sleep(0.2)
    status, html = get("/")
    check("dashboard serves", status == 200 and "Golden master" in html)
    _, health = get("/api/health")
    check("health lists faults", len(json.loads(health)["faults"]) == 7)
    _, demo = get("/api/demo")
    demo = json.loads(demo)
    check("demo catches 3 injected faults", len(demo["caught_examples"]) == 3)
    check("demo faithful port zero regressions",
          demo["faithful_port_labels"].get("regression", 0) == 0)
    check("demo faulty port regressions found",
          demo["faulty_port_labels"].get("regression", 0) > 0)
    _, cov = get("/api/coverage?n=1000")
    cov = json.loads(cov)
    check("coverage reports untested branches", len(cov["untested"]) >= 2)
    check("coverage rate sane", 0.8 < cov["rate"] <= 1.0)
    _, rep = get("/api/report?n=1000")
    rep = json.loads(rep)
    check("risk report blocks faulty port", rep["verdict"].startswith("BLOCKED"))
    _, rep2 = get("/api/replay?n=1000&faults=none")
    check("faithful replay zero regressions",
          json.loads(rep2)["labels"].get("regression", 0) == 0)
    cap = post("/api/capture", {"cases": [
        {"op": "quote", "amount": "10.005", "qty": 1, "tier": "gold",
         "code": "STD", "date": "03/04/2026", "submitted_utc_hour": 16,
         "currency": "GBP"}]})
    check("capture endpoint", cap["captured"] == 1)
    mini = post("/api/minimise", {"faults": ["rounding_half_up"], "case": {
        "op": "quote", "amount": "10.005", "qty": 200, "tier": "gold",
        "code": "STD", "date": "03/04/2026", "submitted_utc_hour": 16,
        "currency": "GBP"}})
    check("minimise endpoint shrinks", mini["steps"] > 0)
    try:
        get("/api/nope"); check("404 on unknown", False)
    except urllib.error.HTTPError as e:
        check("404 on unknown", e.code == 404)
finally:
    proc.terminate(); proc.wait(timeout=10)

passed = sum(1 for _, ok in checks if ok)
print(f"{passed}/{len(checks)} system checks passed")
json.dump({"passed": passed, "total": len(checks),
           "checks": [{"name": n, "ok": ok} for n, ok in checks]},
          open("system-test-report.json", "w"), indent=2)
sys.exit(0 if passed == len(checks) else 1)
