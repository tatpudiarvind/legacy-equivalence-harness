"""HTTP API + dashboard a reviewer can drive (stdlib only)."""
import copy, json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from .cases import gen_cases
from .harness import GoldenStore, replay, minimise, risk_report
from .service import LegacyService, ModernService, FAULTS

DASHBOARD = """<!doctype html><title>Legacy Equivalence Harness</title>
<style>body{font-family:system-ui;margin:2rem;background:#0b1220;color:#e6edf3}
button{padding:.6rem 1rem;margin:.3rem;border-radius:8px;border:0;background:#1f6feb;color:#fff;cursor:pointer}
pre{background:#161b22;padding:1rem;border-radius:8px;overflow:auto;max-height:60vh}
.card{background:#161b22;padding:1rem;border-radius:12px;margin:1rem 0}</style>
<h1>Golden master before you touch it</h1>
<p>Capture characterisation cases from the synthetic legacy WCF-style service,
replay them against the modern port, classify every divergence
(intended / nondeterminism / regression), minimise failures, and see which
branches were never characterised. Synthetic service modelled in Python —
no real WCF execution.</p>
<button onclick="go('/api/demo')">Run demo: inject 3 silent divergences</button>
<button onclick="go('/api/report?n=2000')">Migration risk report (n=2,000)</button>
<button onclick="go('/api/coverage?n=2000')">Branch coverage heatmap</button>
<div class="card"><pre id="out">Press a button.</pre></div>
<script>
async function go(u){document.getElementById('out').textContent='running…';
 const r=await fetch(u);const j=await r.json();
 document.getElementById('out').textContent=JSON.stringify(j,null,2);}
</script>"""

DEMO_FAULTS = ["rounding_half_up", "tz_cutoff_utc", "retry_fifo"]


def demo():
    cases = gen_cases(600, 7)
    store = GoldenStore(); golden = store.capture(cases)
    faithful = replay(golden, ModernService())
    faulty = replay(golden, ModernService(faults=DEMO_FAULTS))
    examples = []
    for fault in DEMO_FAULTS:
        res = replay(golden, ModernService(faults=[fault]))
        reg = next((r for r in res if r["label"] == "regression"), None)
        if reg:
            small, steps = minimise(reg["req"], ModernService(faults=[fault]))
            examples.append({"fault": fault, "golden": reg["golden"],
                             "modern": reg["modern"], "minimised_case": small,
                             "minimise_steps": steps})
    return {"n": len(cases), "injected_faults": DEMO_FAULTS,
            "faithful_port_labels": _count(faithful),
            "faulty_port_labels": _count(faulty),
            "caught_examples": examples,
            "note": "unit tests on the port stay green; only differential replay catches these"}


def _count(results):
    out = {}
    for r in results:
        out[r["label"]] = out.get(r["label"], 0) + 1
    return out


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else body.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers(); self.wfile.write(data)

    def do_GET(self):
        from urllib.parse import urlparse, parse_qs
        u = urlparse(self.path); q = parse_qs(u.query)
        n = min(int(q.get("n", ["2000"])[0]), 20000)
        if u.path == "/":
            return self._send(200, DASHBOARD, "text/html")
        if u.path == "/api/health":
            return self._send(200, json.dumps({"ok": True, "faults": FAULTS}))
        if u.path == "/api/demo":
            return self._send(200, json.dumps(demo(), indent=2))
        if u.path in ("/api/coverage", "/api/report", "/api/replay"):
            store = GoldenStore(); golden = store.capture(gen_cases(n, 42))
            if u.path == "/api/coverage":
                return self._send(200, json.dumps(store.coverage(), indent=2))
            faults = q.get("faults", ["all"])[0]
            modern = ModernService(faults=FAULTS if faults == "all" else [])
            results = replay(golden, modern)
            if u.path == "/api/replay":
                return self._send(200, json.dumps(
                    {"n": n, "labels": _count(results)}, indent=2))
            return self._send(200, json.dumps(
                risk_report(store.coverage(), results), indent=2))
        return self._send(404, json.dumps({"error": "not found"}))

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        payload = json.loads(self.rfile.read(length) or b"{}")
        if self.path == "/api/capture":
            store = GoldenStore()
            rows = store.capture(payload.get("cases", []))
            return self._send(200, json.dumps(
                {"captured": len(rows), "coverage": store.coverage()}, indent=2))
        if self.path == "/api/minimise":
            modern = ModernService(faults=payload.get("faults", FAULTS))
            small, steps = minimise(payload["case"], modern)
            return self._send(200, json.dumps(
                {"minimised": small, "steps": steps}, indent=2))
        return self._send(404, json.dumps({"error": "not found"}))


def serve(port=8765):
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
