import argparse, json
from .evaluate import evaluate
from .server import demo, serve

p = argparse.ArgumentParser(prog="legacy_harness")
p.add_argument("cmd", choices=["demo", "evaluate", "serve"])
p.add_argument("--port", type=int, default=8765)
p.add_argument("--n", type=int, default=10000)
a = p.parse_args()
if a.cmd == "demo":
    print(json.dumps(demo(), indent=2))
elif a.cmd == "evaluate":
    print(json.dumps(evaluate(n=a.n), indent=2))
else:
    print(f"dashboard on http://localhost:{a.port}")
    serve(a.port)
