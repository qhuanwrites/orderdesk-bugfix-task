#!/usr/bin/env python3
"""
OrderDesk verifier — black-box acceptance checks for the "Vue 3 + Spring Boot 3 订单管理台 缺陷修复" task.

What it does
------------
1. Builds the Spring Boot backend (mvn package) and starts it on a free port.
2. Runs read-only HTTP checks against the seeded data (25 orders).
3. Builds the Vue 3 frontend and runs a headless-Chrome E2E script (playwright-core).
4. Runs mutation checks (optimistic locking / version conflict, create order).
5. Prints PASS/FAIL for every check and exits 0 only if everything passed.

Requirements
------------
- JDK 17+ and Maven 3.9+ on PATH (or JAVA_HOME set).
- Node.js 18+ with npm on PATH.
- Google Chrome installed (or CHROME_PATH env var pointing to chrome.exe).
- `npm install` inside verifier/ (installs playwright-core) — done automatically if missing.

Usage
-----
    python verify.py                       # verify ../workspace
    python verify.py --workspace ../solution_workspace
    python verify.py --skip-frontend
    python verify.py --json-out result.json
"""

import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEFAULT_WORKSPACE = HERE.parent / "workspace"

SEED_TOTAL = 25
SEED_TOTAL_PAGES = 3
SEED_PAID = 9
SEED_SHIPPED = 7
SEED_CANCELLED = 4
SEED_PENDING = 5

# Expected id order (createdAt DESC, id DESC) for the seeded data: ids 1..25, id 25 is the newest.
ALL_IDS = list(range(25, 0, -1))
PAID_IDS = [24, 21, 18, 15, 13, 10, 8, 5, 2]
SHIPPED_IDS = [25, 22, 19, 16, 12, 7, 3]
CANCELLED_IDS = [20, 14, 9, 4]
PENDING_IDS = [23, 17, 11, 6, 1]


class CheckFailed(AssertionError):
    pass


def expect(cond, msg):
    if not cond:
        raise CheckFailed(msg)


def free_port():
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    return port


class Api:
    def __init__(self, base):
        self.base = base.rstrip("/")

    def call(self, method, path, body=None, timeout=20):
        data = json.dumps(body).encode("utf-8") if body is not None else None
        req = urllib.request.Request(
            self.base + path,
            data=data,
            method=method,
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read().decode("utf-8", "replace")
                return resp.status, (json.loads(raw) if raw else None)
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            try:
                parsed = json.loads(raw)
            except Exception:
                parsed = raw
            return exc.code, parsed

    def get(self, path):
        return self.call("GET", path)

    def put(self, path, body):
        return self.call("PUT", path, body)

    def post(self, path, body):
        return self.call("POST", path, body)


# --------------------------------------------------------------------------
# Read-only checks (seed data must be untouched)
# --------------------------------------------------------------------------

def check_page_1(api):
    status, body = api.get("/api/orders?page=1&size=10")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("page") == 1 and body.get("size") == 10, f"page/size echo wrong: {body}")
    expect(body.get("total") == SEED_TOTAL, f"total={body.get('total')} expected {SEED_TOTAL}")
    expect(body.get("totalPages") == SEED_TOTAL_PAGES, f"totalPages={body.get('totalPages')} expected {SEED_TOTAL_PAGES}")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == ALL_IDS[:10], f"page 1 ids={ids} expected {ALL_IDS[:10]}")


def check_page_2(api):
    status, body = api.get("/api/orders?page=2&size=10")
    expect(status == 200, f"HTTP {status}: {body}")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == ALL_IDS[10:20], f"page 2 ids={ids} expected {ALL_IDS[10:20]}")


def check_page_3(api):
    status, body = api.get("/api/orders?page=3&size=10")
    expect(status == 200, f"HTTP {status}: {body}")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == ALL_IDS[20:], f"page 3 ids={ids} expected {ALL_IDS[20:]}")
    expect(body.get("total") == SEED_TOTAL, f"total={body.get('total')}")


def check_page_out_of_range(api):
    status, body = api.get("/api/orders?page=4&size=10")
    expect(status == 200, f"page beyond last must return 200 with empty items, got HTTP {status}: {body}")
    expect(body.get("items") == [], f"items={body.get('items')} expected []")
    expect(body.get("total") == SEED_TOTAL, f"total={body.get('total')} expected {SEED_TOTAL}")
    expect(body.get("totalPages") == SEED_TOTAL_PAGES, f"totalPages={body.get('totalPages')} expected {SEED_TOTAL_PAGES}")


def check_page_zero(api):
    status, body = api.get("/api/orders?page=0&size=10")
    expect(status == 400, f"page=0 must return 400, got HTTP {status}: {body}")


def check_page_negative(api):
    status, body = api.get("/api/orders?page=-2&size=10")
    expect(status == 400, f"page=-2 must return 400, got HTTP {status}: {body}")


def check_size_bounds(api):
    status, body = api.get("/api/orders?page=1&size=0")
    expect(status == 400, f"size=0 must return 400, got HTTP {status}: {body}")
    status, body = api.get("/api/orders?page=1&size=101")
    expect(status == 400, f"size=101 must return 400, got HTTP {status}: {body}")
    status, body = api.get("/api/orders?page=1&size=100")
    expect(status == 200, f"size=100 must be accepted, got HTTP {status}: {body}")
    expect(len(body.get("items", [])) == SEED_TOTAL, f"size=100 returned {len(body.get('items', []))} items")


def check_default_size(api):
    status, body = api.get("/api/orders")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("page") == 1 and body.get("size") == 10, f"defaults wrong: page={body.get('page')} size={body.get('size')}")
    expect(len(body.get("items", [])) == 10, f"default page size should be 10, got {len(body.get('items', []))}")


def check_status_filter(api):
    status, body = api.get("/api/orders?page=1&size=10&status=PAID")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("total") == SEED_PAID, f"total={body.get('total')} expected {SEED_PAID}")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == PAID_IDS, f"PAID ids={ids} expected {PAID_IDS}")
    expect(all(x["status"] == "PAID" for x in body.get("items", [])), "non-PAID item returned by PAID filter")


def check_status_filter_pagination(api):
    status, body = api.get("/api/orders?page=1&size=5&status=PAID")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("total") == SEED_PAID, f"total={body.get('total')} expected {SEED_PAID}")
    expect(body.get("totalPages") == 2, f"totalPages={body.get('totalPages')} expected 2")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == PAID_IDS[:5], f"PAID page 1 ids={ids} expected {PAID_IDS[:5]}")
    status, body = api.get("/api/orders?page=2&size=5&status=PAID")
    expect(status == 200, f"HTTP {status}: {body}")
    ids = [x["id"] for x in body.get("items", [])]
    expect(ids == PAID_IDS[5:], f"PAID page 2 ids={ids} expected {PAID_IDS[5:]}")


def check_status_filter_case_insensitive(api):
    status, body = api.get("/api/orders?page=1&size=10&status=paid")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("total") == SEED_PAID, f"lowercase status total={body.get('total')} expected {SEED_PAID}")


def check_status_filter_invalid(api):
    status, body = api.get("/api/orders?page=1&size=10&status=NOT_A_STATUS")
    expect(status == 400, f"unknown status must return 400, got HTTP {status}: {body}")


def check_status_filter_out_of_range(api):
    status, body = api.get("/api/orders?page=5&size=10&status=PAID")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("items") == [], f"items={body.get('items')} expected []")
    expect(body.get("total") == SEED_PAID, f"total={body.get('total')} expected {SEED_PAID}")


def check_status_filter_other_values(api):
    for name, expected in (("SHIPPED", SHIPPED_IDS), ("CANCELLED", CANCELLED_IDS), ("PENDING", PENDING_IDS)):
        status, body = api.get(f"/api/orders?page=1&size=10&status={name}")
        expect(status == 200, f"{name}: HTTP {status}: {body}")
        ids = [x["id"] for x in body.get("items", [])]
        expect(ids == expected, f"{name} ids={ids} expected {expected}")
        expect(body.get("total") == len(expected), f"{name} total={body.get('total')} expected {len(expected)}")


def check_summary(api):
    status, body = api.get("/api/orders/summary")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("TOTAL") == SEED_TOTAL, f"TOTAL={body.get('TOTAL')}")
    expect(body.get("PENDING") == SEED_PENDING, f"PENDING={body.get('PENDING')}")
    expect(body.get("PAID") == SEED_PAID, f"PAID={body.get('PAID')}")
    expect(body.get("SHIPPED") == SEED_SHIPPED, f"SHIPPED={body.get('SHIPPED')}")
    expect(body.get("CANCELLED") == SEED_CANCELLED, f"CANCELLED={body.get('CANCELLED')}")


def check_get_one(api):
    status, body = api.get("/api/orders/1")
    expect(status == 200, f"HTTP {status}: {body}")
    expect(body.get("id") == 1 and body.get("orderNo") == "ORD-1001", f"unexpected order: {body}")
    expect(body.get("status") == "PENDING" and body.get("version") == 1, f"unexpected order: {body}")


def check_get_missing(api):
    status, body = api.get("/api/orders/999999")
    expect(status == 404, f"missing order must return 404, got HTTP {status}: {body}")


# --------------------------------------------------------------------------
# Mutation checks (run last)
# --------------------------------------------------------------------------

def check_version_conflict_sequential(api):
    status, order = api.get("/api/orders/1")
    expect(status == 200, f"GET /api/orders/1 -> HTTP {status}")
    v = order["version"]
    status, body = api.put("/api/orders/1/status", {"status": "SHIPPED", "version": v})
    expect(status == 200, f"first update with current version must be 200, got HTTP {status}: {body}")
    expect(body.get("status") == "SHIPPED" and body.get("version") == v + 1, f"unexpected response: {body}")
    status, body = api.put("/api/orders/1/status", {"status": "PAID", "version": v})
    expect(status == 409, f"stale version update must be 409, got HTTP {status}: {body}")
    expect(body.get("currentVersion") == v + 1, f"409 body should carry currentVersion={v + 1}: {body}")
    status, after = api.get("/api/orders/1")
    expect(after.get("status") == "SHIPPED" and after.get("version") == v + 1,
           f"stale update must not change the order: {after}")


def check_concurrent_update(api):
    status, order = api.get("/api/orders/2")
    expect(status == 200, f"GET /api/orders/2 -> HTTP {status}")
    v = order["version"]
    results = {}

    def worker(key, new_status):
        results[key] = api.put("/api/orders/2/status", {"status": new_status, "version": v})

    t1 = threading.Thread(target=worker, args=(0, "PAID"))
    t2 = threading.Thread(target=worker, args=(1, "SHIPPED"))
    t1.start(); t2.start(); t1.join(); t2.join()

    codes = sorted(r[0] for r in results.values())
    expect(codes == [200, 409], f"two concurrent updates with the same version must give one 200 and one 409, got {codes}: {results}")
    winner = 0 if results[0][0] == 200 else 1
    winner_status = results[winner][1]["status"]
    status, after = api.get("/api/orders/2")
    expect(after.get("version") == v + 1, f"version after concurrent update={after.get('version')} expected {v + 1}")
    expect(after.get("status") == winner_status, f"final status {after.get('status')} != winner {winner_status}")


def check_update_missing_version(api):
    status, body = api.put("/api/orders/3/status", {"status": "PAID"})
    expect(status == 400, f"missing version must be 400, got HTTP {status}: {body}")


def check_update_missing_order(api):
    status, body = api.put("/api/orders/999999/status", {"status": "PAID", "version": 1})
    expect(status == 404, f"unknown order must be 404, got HTTP {status}: {body}")


def check_create_order(api):
    status, body = api.post("/api/orders", {"customerName": "验证脚本客户", "amount": 12.34})
    expect(status == 201, f"create order must return 201, got HTTP {status}: {body}")
    expect(body.get("id") is not None, f"created order has no id: {body}")
    expect(body.get("status") == "PENDING", f"new order status={body.get('status')} expected PENDING")
    expect(body.get("version") == 1, f"new order version={body.get('version')} expected 1")
    new_id = body["id"]
    status, fetched = api.get(f"/api/orders/{new_id}")
    expect(status == 200 and fetched.get("id") == new_id, f"created order not readable: HTTP {status} {fetched}")
    status, summary = api.get("/api/orders/summary")
    expect(summary.get("TOTAL") == SEED_TOTAL + 1, f"summary TOTAL after create={summary.get('TOTAL')} expected {SEED_TOTAL + 1}")


READ_ONLY_CHECKS = [
    ("pagination: page 1 returns the first 10 orders (newest first)", check_page_1),
    ("pagination: page 2 returns the next 10 orders", check_page_2),
    ("pagination: page 3 returns the last 5 orders", check_page_3),
    ("pagination: page beyond the last page returns 200 + empty items", check_page_out_of_range),
    ("pagination: page=0 returns 400", check_page_zero),
    ("pagination: page=-2 returns 400", check_page_negative),
    ("pagination: size bounds (0 / 101 -> 400, 100 -> 200)", check_size_bounds),
    ("pagination: default page=1 size=10", check_default_size),
    ("filter: status=PAID returns only PAID orders with correct total", check_status_filter),
    ("filter: status=PAID paginates over the filtered set", check_status_filter_pagination),
    ("filter: status is case-insensitive (paid)", check_status_filter_case_insensitive),
    ("filter: unknown status returns 400", check_status_filter_invalid),
    ("filter: filtered page beyond the last page returns 200 + empty items", check_status_filter_out_of_range),
    ("filter: SHIPPED / CANCELLED / PENDING return the right sets", check_status_filter_other_values),
    ("regression: /api/orders/summary counts", check_summary),
    ("regression: GET /api/orders/1", check_get_one),
    ("regression: GET /api/orders/999999 -> 404", check_get_missing),
]

MUTATION_CHECKS = [
    ("locking: stale version update returns 409 and does not overwrite", check_version_conflict_sequential),
    ("locking: two concurrent updates with the same version -> one 200, one 409", check_concurrent_update),
    ("locking: missing version -> 400", check_update_missing_version),
    ("locking: update unknown order -> 404", check_update_missing_order),
    ("regression: create order -> 201 and readable", check_create_order),
]


# --------------------------------------------------------------------------
# Process helpers
# --------------------------------------------------------------------------

def run(cmd, cwd=None, env=None, timeout=600):
    print("  $", " ".join(str(c) for c in cmd), flush=True)
    proc = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=timeout)
    out = proc.stdout.decode("utf-8", "replace")
    if proc.returncode != 0:
        print(out[-4000:], flush=True)
    return proc.returncode, out


def find_jar(backend_dir):
    target = backend_dir / "target"
    jars = [p for p in target.glob("*.jar") if not p.name.endswith(".original")]
    if not jars:
        raise RuntimeError(f"no jar found in {target}")
    jars.sort(key=lambda p: p.stat().st_mtime, reverse=True)
    return jars[0]


def wait_http(url, timeout=90):
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=3) as r:
                if r.status == 200:
                    return True
        except Exception as exc:  # noqa: BLE001
            last = exc
        time.sleep(1)
    raise RuntimeError(f"server did not become ready at {url}: {last}")


def wait_backend_ready(base, timeout=90):
    """Wait until the app is up AND the seed data (25 orders) has been inserted."""
    deadline = time.time() + timeout
    last = None
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(base + "/api/orders?page=1&size=1", timeout=3) as r:
                data = json.loads(r.read().decode("utf-8", "replace"))
                if data.get("total") == SEED_TOTAL:
                    return True
        except Exception as exc:  # noqa: BLE001
            last = exc
        time.sleep(1)
    raise RuntimeError(f"backend did not become ready (seed total={SEED_TOTAL}) at {base}: {last}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--workspace", default=str(DEFAULT_WORKSPACE))
    ap.add_argument("--port", type=int, default=0)
    ap.add_argument("--skip-frontend", action="store_true")
    ap.add_argument("--skip-build", action="store_true")
    ap.add_argument("--json-out", default="")
    args = ap.parse_args()

    workspace = Path(args.workspace).resolve()
    backend = workspace / "backend"
    frontend = workspace / "frontend"
    port = args.port or free_port()
    base = f"http://127.0.0.1:{port}"

    results = []

    def record(name, ok, detail=""):
        results.append({"name": name, "ok": bool(ok), "detail": detail})
        print(("PASS  " if ok else "FAIL  ") + name + ((" — " + detail) if detail and not ok else ""), flush=True)

    def run_check(name, fn, api):
        try:
            fn(api)
            record(name, True)
        except Exception as exc:  # noqa: BLE001
            record(name, False, f"{type(exc).__name__}: {exc}")

    # ---- 1. build backend -------------------------------------------------
    if not args.skip_build:
        print("== building backend (mvn -DskipTests package)", flush=True)
        mvn = shutil.which("mvn") or shutil.which("mvn.cmd") or "mvn"
        code, out = run([mvn, "-B", "-q", "-DskipTests", "package"], cwd=backend)
        if code != 0:
            record("build: backend compiles", False, "mvn package failed")
            finish(results, args.json_out)
            return 1
    record("build: backend compiles", True)

    jar = find_jar(backend)
    print(f"== starting backend: {jar.name} on port {port}", flush=True)
    log_path = Path(os.environ.get("TEMP", "/tmp")) / f"orderdesk-verifier-{port}.log"
    log_file = open(log_path, "wb")
    java = shutil.which("java") or "java"
    server = subprocess.Popen([java, "-jar", str(jar), f"--server.port={port}"],
                              cwd=str(backend), stdout=log_file, stderr=subprocess.STDOUT)
    try:
        wait_backend_ready(base)
        api = Api(base)

        # ---- 2. read-only checks -----------------------------------------
        print("== read-only checks", flush=True)
        for name, fn in READ_ONLY_CHECKS:
            run_check(name, fn, api)

        # ---- 3. frontend E2E ---------------------------------------------
        if not args.skip_frontend:
            print("== frontend build + E2E", flush=True)
            fe_ok, fe_detail = run_frontend(frontend, port)
            record("frontend: Vue build + headless Chrome E2E", fe_ok, fe_detail)

        # ---- 4. mutation checks ------------------------------------------
        print("== mutation checks", flush=True)
        for name, fn in MUTATION_CHECKS:
            run_check(name, fn, api)
    finally:
        try:
            server.terminate()
            server.wait(timeout=10)
        except Exception:  # noqa: BLE001
            server.kill()
        log_file.close()

    return finish(results, args.json_out)


def run_frontend(frontend, port):
    """Build the Vue app, serve the dist via `vite preview`, run the Playwright checks."""
    npm = shutil.which("npm") or shutil.which("npm.cmd")
    node = shutil.which("node")
    if not npm or not node:
        return False, "npm/node not found on PATH"

    if not (frontend / "node_modules").exists():
        code, out = run([npm, "ci"], cwd=frontend, timeout=600)
        if code != 0:
            code, out = run([npm, "install"], cwd=frontend, timeout=600)
        if code != 0:
            return False, "npm install failed"

    code, out = run([npm, "run", "build"], cwd=frontend, timeout=600)
    if code != 0:
        return False, "npm run build failed"

    if not (HERE / "node_modules" / "playwright-core").exists():
        code, out = run([npm, "install", "--no-audit", "--no-fund"], cwd=HERE, timeout=600)
        if code != 0:
            return False, "npm install playwright-core failed"

    env = os.environ.copy()
    env["VITE_API_TARGET"] = f"http://127.0.0.1:{port}"
    env["BASE_URL"] = "http://localhost:4173"
    preview = subprocess.Popen([npm, "run", "preview"], cwd=str(frontend), env=env,
                               stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
    try:
        wait_http("http://localhost:4173/", timeout=60)
        code, out = run([node, str(HERE / "frontend_checks.mjs")], cwd=HERE, env=env, timeout=300)
        if code == 0:
            print(out.strip(), flush=True)
        return code == 0, ("" if code == 0 else "frontend E2E failed (details above)")
    except Exception as exc:  # noqa: BLE001
        return False, f"{type(exc).__name__}: {exc}"
    finally:
        try:
            if os.name == "nt":
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(preview.pid)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                preview.terminate()
            preview.wait(timeout=10)
        except Exception:  # noqa: BLE001
            preview.kill()


def finish(results, json_out):
    passed = sum(1 for r in results if r["ok"])
    total = len(results)
    print(f"\n== {passed}/{total} checks passed", flush=True)
    if json_out:
        Path(json_out).write_text(json.dumps({"passed": passed, "total": total, "results": results},
                                              ensure_ascii=False, indent=2), encoding="utf-8")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())
