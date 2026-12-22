"""Test the v1 API of a running server. Prints PASS/FAIL lines; exit code 1 when something fails.

Run: python -I scripts/test_api.py [http://127.0.0.1:8000]
"""
import json
import sys
import urllib.error
import urllib.request

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
LAPTOPS = [("Intel HD Graphics 520", "Intel Core i5-6200U"),
           ("Intel HD Graphics 5500", "Intel Core i5-5200U"),
           ("NVIDIA GeForce GTX 1070 GDDR5X", "Intel Core i5-6500"),
           ("AMD Radeon Vega 8", "AMD Ryzen 3 2200G"),
           ("NVIDIA GeForce RTX 2080 Ti", "Intel Core i7-8700K")]
RESULT_FIELDS = {"fps_low", "fps_mid", "fps_high", "verdict", "confidence", "sample_count", "flags", "note"}
failed = []


def call(path, body=None, method=None):
    data = None if body is None else body if isinstance(body, bytes) else json.dumps(body).encode()
    request = urllib.request.Request(BASE + path, data, {"Content-Type": "application/json"}, method=method)
    try:
        with urllib.request.urlopen(request, timeout=180) as r:
            status, headers, text = r.status, r.headers, r.read()
    except urllib.error.HTTPError as e:
        status, headers, text = e.code, e.headers, e.read()
    try:
        return status, json.loads(text), headers
    except ValueError:
        return status, None, headers


def check(name, ok, got=""):
    if not ok:
        failed.append(name)
    print("PASS" if ok else "FAIL", name, "" if ok else got)


for path in ("/health", "/options", "/games", "/gpus?q=hd%20520", "/cpus?q=6200u"):
    status, body, _ = call("/api/v1" + path)
    check("GET " + path, status == 200 and bool(body), status)

games = call("/api/v1/games")[1]["games"]
check("15 games", len(games) == 15, len(games))
check("Steam details filled", any(g["steam_release_year"] for g in games) and any(g["age_rating"] for g in games))
check("no release_year field", all("release_year" not in g for g in games))
check("genre marked unreliable", all(g["genre_reliable"] is False for g in games))

for gpu, cpu in LAPTOPS:
    status, body, _ = call("/api/v1/predict", {"gpu": gpu, "cpu": cpu, "resolution": 720, "setting": "low"})
    results = (body or {}).get("results", [])
    check("predict " + gpu, status == 200 and len(results) == 15 and all(
        RESULT_FIELDS <= set(r) and r["fps_low"] <= r["fps_mid"] <= r["fps_high"] for r in results), status)
    machine = {"gpu": gpu, "cpu": cpu, "game": "counterStrikeGlobalOffensive"}
    status, body, _ = call("/api/v1/settings", machine)
    check("settings " + gpu, status == 200 and "fps_low_estimate" in body and "guaranteed_fps" not in json.dumps(body),
          status)
    status, body, _ = call("/api/v1/settings/options", machine)
    check("setting options " + gpu, status == 200 and len(body) == 12, status)

# wrong method on an existing path: 405 with the allowed method
for method, path, allow in [("GET", "/predict", "POST"), ("GET", "/settings", "POST"),
                            ("GET", "/settings/options", "POST"), ("PUT", "/predict", "POST"),
                            ("POST", "/games", "GET"), ("DELETE", "/health", "GET")]:
    status, body, headers = call("/api/v1" + path, method=method)
    check(f"405 {method} {path}", status == 405 and headers.get("Allow") == allow
          and body["error"]["code"] == "method_not_allowed", (status, headers.get("Allow")))
for method, path in [("GET", "/nope"), ("POST", "/nope")]:
    status, body, _ = call("/api/v1" + path, method=method)
    check(f"404 {method} {path}", status == 404 and body["error"]["code"] == "not_found", status)
check("405 GET old /api/predict", call("/api/predict")[0] == 405)

good = {"gpu": LAPTOPS[0][0], "cpu": LAPTOPS[0][1], "resolution": 720, "setting": "low"}
for name, body, code in [("unknown gpu", {**good, "gpu": "x"}, "unknown_value"),
                         ("bad ram", {**good, "ram_gb": 0}, "validation_error"),
                         ("extra field", {**good, "x": 1}, "validation_error"),
                         ("not json", b"{oops", "validation_error")]:
    status, answer, _ = call("/api/v1/predict", body, method="POST")
    check("422 " + name, status == 422 and answer["error"]["code"] == code, (status, answer))

for path in ("/", "/js/main.js", "/style.css"):
    check("page " + path, call(path)[0] == 200)
for path in ("/.env", "/src/api.ts", "/package.json"):
    check("hidden " + path, call(path)[0] == 404)

print(f"\n{len(failed)} failed")
sys.exit(1 if failed else 0)
