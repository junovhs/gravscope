#!/usr/bin/env python3
"""Stand-alone, opt-in observational astrophotography queue."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import tempfile
from urllib.parse import urlencode, urlsplit
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parent
GIB = 1 << 30


def now():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_text())


def save(path, value):
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False, mode="w") as f:
        temp = Path(f.name)
        try:
            json.dump(value, f, indent=2, allow_nan=False)
            f.write("\n")
            f.close()
            temp.replace(path)
        finally:
            temp.unlink(missing_ok=True)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def trusted_https(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("Expected a public HTTPS URL without credentials")
    return url


def key(raw):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", raw):
        raise ValueError(f"Invalid Sidequest ID: {raw!r}")
    return raw


def coords(o):
    ra, dec = (float(o[k]) for k in ("ra_deg", "dec_deg"))
    if not (0 <= ra < 360 and -90 <= dec <= 90):
        raise ValueError("Invalid ICRS coordinates")
    return ra, dec


def photo_score(o):
    """Bounded photography heuristic; no lens evidence, redshift or novelty in score."""
    p = o.get("photography") or {}
    vals = [p.get(k) for k in ("angular_size_arcsec", "psf_fwhm_arcsec",
                              "feature_snr", "usable_bands", "structure_grade")]
    if any(v is None for v in vals):
        return None
    size, fwhm, snr, bands, structure = map(float, vals)
    if not (all(math.isfinite(v) for v in (size, fwhm, snr, bands, structure))
            and size > 0 and fwhm > 0 and snr >= 0 and bands >= 1
            and bands.is_integer() and structure in (0, 1, 2, 3)
            and p.get("evidence")):
        raise ValueError("Invalid or unreferenced photographic measurements")
    return round(30 * min(size / fwhm / 20, 1) + 30 * min(snr / 15, 1)
                 + 20 * min(bands / 6, 1) + 20 * structure / 3, 1)


def candidate(o):
    key(o["id"])
    coords(o)
    if not all(o.get(k) for k in ("title", "subject", "origin", "evidence")):
        raise ValueError("Candidate requires title, subject, origin and evidence")
    photo_score(o)
    return o


@contextmanager
def state(home):
    home.mkdir(parents=True, exist_ok=True)
    with (home / "lock").open("a") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise ValueError("Another Sidequest command is using this workspace") from None
        path = home / "state.json"
        s = read(path) if path.exists() else {"enabled": False, "candidates": {}, "jobs": {}}
        yield path, s


def fetch_product(spec, cache):
    """Only caller-selected, byte- and hash-pinned products; no implicit search downloads."""
    sha, size = spec["sha256"], spec["bytes"]
    url = trusted_https(spec["url"])
    if not re.fullmatch("[0-9a-f]{64}", sha) or type(size) is not int or not 0 < size <= GIB:
        raise ValueError("Each input needs a SHA-256 and byte count up to 1 GiB")
    cache.mkdir(exist_ok=True)
    f = cache / (sha + ".fits")
    if f.exists():
        if f.stat().st_size != size or digest(f) != sha:
            raise ValueError(f"Cached product does not match {sha}")
        return f
    if "local" in spec:
        path = Path(spec["local"])
        if path.stat().st_size != size or digest(path) != sha:
            raise ValueError(f"Local product does not match {sha}")
        # Copy and verify again so processing cannot see later external file changes.
        with tempfile.NamedTemporaryFile(dir=cache, delete=False) as out:
            temp = Path(out.name)
            try:
                with path.open("rb") as infile:
                    shutil.copyfileobj(infile, out)
                out.close()
                if temp.stat().st_size != size or digest(temp) != sha:
                    raise ValueError("Local product changed while copying")
                temp.replace(f)
            finally:
                temp.unlink(missing_ok=True)
        return f
    with tempfile.NamedTemporaryFile(dir=cache, delete=False) as out:
        temp = Path(out.name)
        try:
            with urlopen(url, timeout=20) as response:
                trusted_https(response.url)
                total = 0
                while block := response.read(1 << 20):
                    total += len(block)
                    if total > size:
                        raise ValueError(f"Archive exceeded pinned size: {url}")
                    out.write(block)
            out.close()
            if temp.stat().st_size != size or digest(temp) != sha:
                raise ValueError(f"Archive does not match pinned file: {url}")
            temp.replace(f)
        finally:
            temp.unlink(missing_ok=True)
    return f


def nearby(o, radius):
    """Return a bounded MAST discovery receipt, not confirmed coverage or a download."""
    if not 0 < radius <= 120:
        raise ValueError("Search radius must be in (0, 120] arcseconds")
    ra, dec = coords(o)
    query = {"service": "Mast.Caom.Cone",
             "params": {"ra": ra, "dec": dec, "radius": radius / 3600},
             "format": "json", "pagesize": 100, "page": 1}
    endpoint = "https://mast.stsci.edu/api/v0/invoke"
    request = Request(endpoint + "?" + urlencode({"request": json.dumps(query)}))
    with urlopen(request, timeout=25) as response:
        page = response.read((8 << 20) + 1)
    if len(page) > 8 << 20:
        raise ValueError("MAST response exceeded receipt limit")
    result = json.loads(page)
    if result.get("status") != "COMPLETE" or not isinstance(result.get("data"), list):
        raise ValueError(f"MAST did not complete the cone search: {result.get('status')}")
    return {"checked_at": now(), "endpoint": endpoint, "request": query, "response": result,
            "scope": "First page only; entries are not pixel-verified or product-ranked."}


def run(home, path, s, job_id):
    import render
    job = s["jobs"][job_id]
    if job["state"] != "queued":
        raise ValueError("Job is not queued")
    target = s["candidates"][job["candidate"]]
    dest = home / "results" / job_id
    if dest.exists():
        raise ValueError("Output already exists; preserve it and use a new job ID")
    dest.parent.mkdir(exist_ok=True)
    job.update(state="running", started_at=now())
    save(path, s)
    try:
        with tempfile.TemporaryDirectory(dir=dest.parent) as temp:
            bundle = Path(temp) / "bundle"
            bundle.mkdir()
            render.portrait(target, job["recipe"], bundle, home / "cache", fetch_product)
            bundle.replace(dest)
        job.update(state="complete", finished_at=now(), result=str(dest))
    except (Exception, KeyboardInterrupt) as exc:
        job.update(state="failed", finished_at=now(), error=str(exc) or type(exc).__name__)
        raise
    finally:
        save(path, s)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--home", type=Path, default=ROOT / ".work")
    sub = cli.add_subparsers(dest="command", required=True)
    for cmd in ("enable", "disable", "status", "rank"):
        sub.add_parser(cmd)
    p = sub.add_parser("add")
    p.add_argument("candidate_file", type=Path)
    p = sub.add_parser("note")
    p.add_argument("candidate_id", type=key)
    p.add_argument("receipt", type=Path)
    p = sub.add_parser("queue")
    p.add_argument("candidate_id", type=key)
    p.add_argument("job_id", type=key)
    p.add_argument("recipe", type=Path)
    p = sub.add_parser("run")
    p.add_argument("job_id", type=key, nargs="?")
    for cmd in ("hold", "retry"):
        p = sub.add_parser(cmd)
        p.add_argument("job_id", type=key)
    p = sub.add_parser("nearby")
    p.add_argument("candidate_id", type=key)
    p.add_argument("--radius", type=float, default=30)
    a = cli.parse_args()
    # Runtime mutations can only go to the module workdir or a standalone external directory.
    home = a.home.resolve()
    repo = ROOT.parent
    if home in (repo, ROOT) or (home.is_relative_to(repo) and not home.is_relative_to(ROOT / ".work")):
        cli.error("Use sidequest/.work or a standalone directory outside the checkout")
    try:
        with state(home) as (path, s):
            candidates, jobs = s["candidates"], s["jobs"]
            cmd = a.command
            if cmd in ("enable", "disable"):
                s["enabled"] = cmd == "enable"
            elif cmd == "status":
                print(json.dumps({"enabled": s["enabled"], "candidates": len(candidates),
                                  "jobs": {k: v["state"] for k, v in jobs.items()}}, indent=2))
                return
            elif cmd == "rank":
                ranks = [(k, photo_score(v)) for k, v in candidates.items()]
                print(json.dumps(sorted(ranks, key=lambda x: (x[1] is None, -(x[1] or 0), x[0]))))
                return
            elif cmd == "add":
                o = candidate(read(a.candidate_file))
                if o["id"] in candidates:
                    raise ValueError("Already registered; use note to add evidence")
                candidates[o["id"]] = o
            elif cmd == "note":
                o = candidates[a.candidate_id]
                receipt = read(a.receipt)
                for k in ("checked_at", "source", "query", "outcome"):
                    if not receipt.get(k):
                        raise ValueError(f"Missing receipt field {k}")
                if "photography" in receipt:
                    revised = {**o, "photography": receipt["photography"]}
                    photo_score(revised)
                    o["photography"] = revised["photography"]
                o.setdefault("checks", []).append(receipt)
            elif cmd == "queue":
                if a.candidate_id not in candidates or a.job_id in jobs:
                    raise ValueError("Unknown candidate or duplicate job")
                jobs[a.job_id] = {"candidate": a.candidate_id, "recipe": read(a.recipe),
                                  "state": "queued", "queued_at": now()}
            elif cmd in ("nearby", "run"):
                if not s["enabled"]:
                    raise ValueError("Sidequest is disabled; no research or rendering ran")
                if cmd == "nearby":
                    result = nearby(candidates[a.candidate_id], a.radius)
                    candidates[a.candidate_id].setdefault("archive_checks", []).append(result)
                    print(f'Archived first-page receipt: {len(result["response"]["data"])} entries')
                else:
                    def order(pair):
                        k, job = pair
                        score = photo_score(candidates[job["candidate"]])
                        return (score is None, -(score or 0), job["queued_at"], k)
                    available = sorted(((k, j) for k, j in jobs.items() if j["state"] == "queued"),
                                       key=order)
                    job_id = a.job_id or (available[0][0] if available else None)
                    if job_id is None:
                        print("No jobs queued")
                        return
                    run(home, path, s, job_id)
                    print(jobs[job_id]["result"])
                    return
            elif cmd in ("hold", "retry"):
                job = jobs[a.job_id]
                allowed = ("queued",) if cmd == "hold" else ("failed", "held", "running")
                if job["state"] not in allowed:
                    raise ValueError("Job cannot make that transition")
                # Holding the exclusive lock proves no Sidequest run is still active here.
                job.update(state="held" if cmd == "hold" else "queued", changed_at=now())
            save(path, s)
    except (ValueError, KeyError, OSError, ImportError) as e:
        cli.exit(1, f"Sidequest: {e}\n")


if __name__ == "__main__":
    main()
