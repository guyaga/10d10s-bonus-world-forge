"""
fal_queue.py - a tiny fal.ai client (no packages): upload a local file, submit to the queue, wait, download.
Used by make_world.py (Gaussian-splat worlds) and make_model.py (GLB models).

Key: FAL_KEY in the environment or the skill's .env. Never printed.
Every job is written to <out>/fal_jobs.json before waiting, so a stopped wait is collected with --resume, never resent.
"""
import json, mimetypes, os, sys, time, urllib.error, urllib.request
from pathlib import Path
import _env  # noqa: F401

QUEUE = "https://queue.fal.run/"
STORAGE = "https://rest.alpha.fal.ai/storage/upload/initiate?storage_type=fal-cdn-v3"


def key():
    k = os.environ.get("FAL_KEY")
    if not k:
        import shutil
        cli = shutil.which("genmedia")
        sys.exit("No FAL_KEY. Make one at https://fal.ai/dashboard/keys and put FAL_KEY=... in the skill's .env, "
                 "or in your environment. Run: python scripts/doctor.py for the steps."
                 + ("\nYou have the fal CLI: the same job runs with  genmedia run <endpoint> --<field> <value> --download  "
                    "(endpoints are listed at the top of make_world.py and make_model.py)." if cli else ""))
    return k


def _req(url, data=None, method=None, headers=None, raw=False, timeout=120):
    h = {"Authorization": f"Key {key()}"}
    h.update(headers or {})
    body = None
    if data is not None and not raw:
        body = json.dumps(data).encode()
        h["Content-Type"] = "application/json"
    elif raw:
        body = data
    r = urllib.request.Request(url, data=body, method=method or ("POST" if body is not None else "GET"), headers=h)
    try:
        with urllib.request.urlopen(r, timeout=timeout) as resp:
            txt = resp.read()
            return json.loads(txt) if txt[:1] in (b"{", b"[") else txt
    except urllib.error.HTTPError as e:
        msg = e.read().decode("utf-8", "replace")[:600]
        sys.exit(f"fal said {e.code}: {msg}")


def upload(path):
    """Upload a local file to fal's CDN and return its public URL."""
    p = Path(path)
    if str(path).startswith("http"):
        return str(path)
    ct = mimetypes.guess_type(p.name)[0] or "application/octet-stream"
    init = _req(STORAGE, {"content_type": ct, "file_name": p.name})
    put = urllib.request.Request(init["upload_url"], data=p.read_bytes(), method="PUT", headers={"Content-Type": ct})
    with urllib.request.urlopen(put, timeout=300):
        pass
    return init["file_url"]


def submit(endpoint, payload, out, name):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    jobs_f = out / "fal_jobs.json"
    jobs = json.loads(jobs_f.read_text()) if jobs_f.exists() else {}
    if name in jobs:
        print(f"'{name}' was already sent (request {jobs[name]['request_id']}). Collecting it instead of paying again.")
        return jobs[name]
    j = _req(QUEUE + endpoint, payload)
    jobs[name] = {"endpoint": endpoint, "request_id": j["request_id"], "status_url": j["status_url"],
                  "response_url": j["response_url"], "sent": time.strftime("%Y-%m-%d %H:%M")}
    jobs_f.write_text(json.dumps(jobs, indent=2))
    print(f"Sent '{name}' to {endpoint} (request {j['request_id']}).")
    return jobs[name]


def wait(job, minutes=25):
    t0 = time.time()
    last = ""
    while time.time() - t0 < minutes * 60:
        s = _req(job["status_url"])
        st = s.get("status", "?")
        if st != last:
            print(f"  {st}", flush=True)
            last = st
        if st == "COMPLETED":
            return _req(job["response_url"])
        if st in ("FAILED", "ERROR"):
            sys.exit(f"fal job failed: {json.dumps(s)[:400]}")
        time.sleep(6)
    sys.exit("Still running. Run the same command again with --resume to collect it (nothing is sent twice).")


def download(url, dest):
    dest = Path(dest)
    dest.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(url, timeout=600) as r, open(dest, "wb") as f:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            f.write(b)
    return dest


def find_urls(obj):
    """Every file URL inside a fal result, with the key path it sits under."""
    found = []
    def walk(o, path):
        if isinstance(o, dict):
            if isinstance(o.get("url"), str):
                found.append((path, o["url"], o.get("file_name") or ""))
            for k, v in o.items():
                walk(v, f"{path}.{k}" if path else k)
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}[{i}]")
    walk(obj, "")
    return found
