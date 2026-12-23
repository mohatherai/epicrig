"""Test the v1 API of a running server. Prints PASS/FAIL lines; exit code 1 when something fails.

Run: python -I scripts/test_api.py [http://127.0.0.1:8000]
"""
import json
import re
import sys
import threading
import urllib.error
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000"
LAPTOPS = [("Intel HD Graphics 520", "Intel Core i5-6200U"),
           ("Intel HD Graphics 5500", "Intel Core i5-5200U"),
           ("NVIDIA GeForce GTX 1070 GDDR5X", "Intel Core i5-6500"),
           ("AMD Radeon Vega 8", "AMD Ryzen 3 2200G"),
           ("NVIDIA GeForce RTX 2080 Ti", "Intel Core i7-8700K")]
RESULT_FIELDS = {"fps_low", "fps_mid", "fps_high", "verdict", "confidence", "sample_count", "flags", "note", "likely_low", "likely_high",
                 "game_sample_count"}
failed = []
lines = threading.local()             # each group prints into its own list, so the groups stay readable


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


def say(*words):
    lines.out.append(" ".join(str(w) for w in words))


def check(name, ok, got=""):
    if not ok:
        failed.append(name)
    say("PASS" if ok else "FAIL", name, "" if ok else got)


# requirements check: for games without measured FPS; it must never contain an FPS number
def requirements(**query):
    status, body, _ = call("/api/v1/requirements?" + urllib.parse.urlencode(query))
    return status, body or {}


me = {"gpu": LAPTOPS[0][0], "cpu": LAPTOPS[0][1], "ram_gb": 8}


def lists():
    for path in ("/health", "/options", "/games", "/gpus?q=hd%20520", "/cpus?q=6200u"):
        status, body, _ = call("/api/v1" + path)
        check("GET " + path, status == 200 and bool(body), status)

    games = call("/api/v1/games")[1]["games"]
    check("15 games", len(games) == 15, len(games))
    check("Steam details filled", any(g["steam_release_year"] for g in games) and any(g["age_rating"] for g in games))
    check("no release_year field", all("release_year" not in g for g in games))
    check("genre marked unreliable", all(g["genre_reliable"] is False for g in games))


def laptop(gpu, cpu):
    status, body, _ = call("/api/v1/predict", {"gpu": gpu, "cpu": cpu, "resolution": 720, "setting": "low"})
    results = (body or {}).get("results", [])
    check("predict " + gpu, status == 200 and len(results) == 15 and all(
        RESULT_FIELDS <= set(r) and r["fps_low"] <= r["likely_low"] <= r["fps_mid"] <= r["likely_high"] <= r["fps_high"] for r in results), status)
    machine = {"gpu": gpu, "cpu": cpu, "game": "counterStrikeGlobalOffensive"}
    status, body, _ = call("/api/v1/settings", machine)
    check("settings " + gpu, status == 200 and "fps_low_estimate" in body and "guaranteed_fps" not in json.dumps(body),
          status)
    status, body, _ = call("/api/v1/settings/options", machine)
    check("setting options " + gpu, status == 200 and len(body) == 12, status)


def errors():
    # wrong method on an existing path: 405 with the allowed method
    for method, path, allow in [("GET", "/predict", "POST"), ("GET", "/settings", "POST"),
                                ("GET", "/settings/options", "POST"), ("PUT", "/predict", "POST"),
                                ("POST", "/games", "GET"), ("POST", "/requirements", "GET"), ("DELETE", "/health", "GET")]:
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


def requirements_answers():
    status, body = requirements(**me)
    check("requirements: a page of 24", status == 200 and len(body["items"]) == 24 and body["total"] > 100000, status)
    check("requirements: labelled, no FPS, no scores", body.get("label") == "Requirements check, not an FPS prediction"
          and not any(word in json.dumps(body["items"]).lower() for word in ("fps", "score_", "g3d", "_mark")))
    check("requirements: softened wording", requirements(**me, status="below")[1]["items"][0]["status_label"]
          == "Below the stated minimum, may still run")
    found = {g["name"]: g for q in ("elden ring", "war thunder", "pubg") for g in requirements(q=q)[1]["items"]}
    check("requirements: tier with its label", found["ELDEN RING"]["tier"] == "medium_or_heavier" and found["War Thunder"]["tier"] == "light"
          and found["War Thunder"]["tier_label"] == "Estimated from requirements, not measured")
    check("requirements: no tier on measured games", all(g["tier"] is None for g in found.values() if g["measured_game_key"]))


def requirements_names():
    for word in ("soundtrack", "season pass", "artbook"):
        left = [g["name"] for g in requirements(q=word)[1]["items"]]
        say("     still listed for", word, ":", len(left), left[:3])
    for name, wanted in (("Witcher 3: Wild Hunt - Blood and Wine", 0), ("3DMark", 0), ("Fallout 3: Game of the Year", 1), ("Costume Quest", 1)):
        total = requirements(q=name)[1]["total"]
        check("requirements: " + ("shows " if wanted else "hides ") + name, (total > 0) == bool(wanted), total)


def requirements_status():
    for wanted in ("recommended", "minimum", "below", "cannot_tell"):
        status, body = requirements(**me, status=wanted)
        parts = [[p["minimum_ok"] for p in g["parts"]] for g in body["items"]]
        rule = {"below": lambda m: False in m, "cannot_tell": lambda m: None in m and False not in m}.get(wanted, all)
        check("requirements: status " + wanted, status == 200 and parts and all(g["status"] == wanted for g in body["items"])
              and all(map(rule, parts)), status)


def requirements_filters():
    pages = [requirements(q="simulator", page=n, page_size=10)[1] for n in (1, 2)]
    ids = [g["steam_appid"] for p in pages for g in p["items"]]
    check("requirements: search and pages", len(set(ids)) == 20 and all("simulator" in g["name"].lower() for g in pages[0]["items"]))
    check("requirements: no computer, no status", pages[0]["items"][0]["status"] is None)
    check("requirements: wildcards are plain text", requirements(q="%_[")[1]["total"] == 0)
    check("requirements: past the end", requirements(q="simulator", page=9999)[1]["items"] == [])
    check("requirements: measured filter", requirements(measured="true")[1]["total"] == 7)
    body = requirements(**me, q="1", year_from=2020, year_to=2021)[1]
    check("requirements: years", body["items"] and all(2020 <= g["steam_release_year"] <= 2021 for g in body["items"]))
    no_ram = requirements(gpu=LAPTOPS[4][0], cpu=LAPTOPS[4][1], q="elden ring")[1]["items"][0]
    check("requirements: missing RAM is never guessed", no_ram["status"] == "cannot_tell", no_ram["status"])
    for name, query in [("unknown gpu", {**me, "gpu": "x"}), ("gpu alone", {"gpu": me["gpu"]}), ("status alone", {"status": "below"}),
                        ("page 0", {"page": 0}), ("page size", {"page_size": 51}), ("bad status", {**me, "status": "x"})]:
        check("requirements: 422 " + name, requirements(**query)[0] == 422)


def pages():
    for path in ("/", "/compare.html", "/games.html", "/about.html", "/protocol.html", "/assets/measurement-template.csv"):
        check("page " + path, call(path)[0] == 200)
    # the scripts and styles that each page names itself, whichever site is being served
    assets = set()
    for path in ("/", "/compare.html", "/games.html", "/about.html", "/protocol.html"):
        with urllib.request.urlopen(BASE + path, timeout=30) as r:
            assets |= set(re.findall(r'(?:src|href)="(?:\./)?([\w./-]+\.(?:js|css)(?:\?[\w=.-]+)?)"', r.read().decode()))
    check("pages name their scripts and styles", len(assets) >= 2, assets)
    for asset in sorted(assets):
        check("asset " + asset, call("/" + asset)[0] == 200)
    for path in ("/.env", "/src/api.ts", "/package.json"):
        check("hidden " + path, call(path)[0] == 404)


def protection():
    status, _, headers = call("/")
    policy = headers.get("Content-Security-Policy", "")
    check("security headers on the page", "script-src 'self' 'sha256-" in policy and "unsafe-inline" not in policy
          and headers.get("X-Content-Type-Options") == "nosniff" and headers.get("X-Frame-Options") == "DENY", policy)
    check("security headers on the API", "nosniff" in str(call("/api/v1/options")[2].get("X-Content-Type-Options")))
    status, answer, _ = call("/api/v1/predict", b"x" * 20_000)
    check("413 body too large", status == 413 and answer["error"]["code"] == "payload_too_large", status)
    for origin, allowed in (("http://localhost:3000", True), ("https://evil.example", False), ("http://192.168.1.5", False)):
        request = urllib.request.Request(BASE + "/api/v1/options", headers={"Origin": origin})
        with urllib.request.urlopen(request, timeout=30) as r:
            check(f"CORS {origin} {'allowed' if allowed else 'refused'}", (r.headers.get("Access-Control-Allow-Origin") == origin) == allowed)
    for path in ("/js/..%2f..%2f.env", "/assets/..%2f..%2fbackend%2fmain.py", "/partials/header.html", "/styles/tokens.css", "/data/raw"):
        check("hidden " + path, call(path)[0] == 404)


def run(group):
    lines.out = []
    try:
        group()
    except Exception as e:                       # one broken answer must not hide the other groups
        check(f"{getattr(group, '__name__', 'laptop')} finished", False, f"{type(e).__name__}: {e}")
    return lines.out


GROUPS = [lists, errors, requirements_answers, requirements_names, requirements_status, requirements_filters, pages, protection,
          *(lambda g=gpu, c=cpu: laptop(g, c) for gpu, cpu in LAPTOPS)]
with ThreadPoolExecutor(4) as pool:              # 4 at a time: the database gives up on a query after 10 seconds
    for out in pool.map(run, GROUPS):
        print("\n".join(out))
print(f"\n{len(failed)} failed")
sys.exit(1 if failed else 0)
