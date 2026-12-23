"""Read and verify the complete record independently. No production imports."""
import csv
import gzip
import importlib
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path

import numpy as np

from .reference import check


def fingerprint(file):
    return sha256(Path(file).read_bytes()).hexdigest()


def verify_inputs(sid, root):
    source = Path(f"configs/lab/{sid}.lock.json")
    for path, checksum in json.loads(source.read_bytes())["files"].items():
        check(fingerprint(path) == checksum, path)
    cfg = json.loads(Path(f"configs/lab/{sid}.json").read_bytes())
    info = json.loads((root/"seal.json").read_bytes())
    analysis = json.loads((root/"analysis.json").read_bytes())
    check(info["source"] == fingerprint(source) and
          analysis["seal"] == fingerprint(root/"seal.json"), "version")
    check(info["id"] == sid and cfg["blocks"] == info["blocks"] == len(info["hashes"]),
          "sample size")
    for path, checksum in {**info["shards"], **analysis["files"]}.items():
        check(fingerprint(root/path) == checksum, path)
    return cfg, info, analysis


def rows(root, info):
    b = 0
    for filename in sorted(info["shards"]):
        with gzip.open(root/filename) as file:
            for line in file:
                check(sha256(line).hexdigest() == info["hashes"][b], b)
                r = json.loads(line)
                check(r["block"] == b and r["development"] is False, "leakage")
                yield r
                b += 1
    check(info["blocks"] == b, "missing data")


def replay(job):
    sid, r, receipt, token = job
    if receipt.exists():
        check(receipt.read_text() == token, "invalid audit checkpoint")
    else:
        importlib.import_module("lab.check_"+sid).verify(r, True)
        tmp = receipt.with_suffix(f".{os.getpid()}.tmp")
        tmp.write_text(token)
        os.replace(tmp, receipt)
    return r["block"]


def close(a, b):
    return math.isclose(float(a), float(b), rel_tol=2e-10, abs_tol=1e-10)


def audit_samples(cfg, x, d, summary):
    """Use direct indexing for the primary and a separate resampling loop for all series."""
    b = cfg["blocks"]
    rng = np.random.default_rng(cfg["bootstrap"])
    draws = cfg["draws"]
    weights = np.empty((draws, b), dtype=np.uint16)
    p = list(summary).index(cfg["primary"])
    direct = np.empty(draws)
    for j in range(draws):
        ids = rng.integers(b, size=b)
        weights[j] = np.bincount(ids, minlength=b)
        n = d[ids, p].sum()
        direct[j] = x[ids, p].sum()/n if n else np.nan
    for i in range(0, len(summary), 64):
        series = list(summary)[i:i+64]
        matrix = np.hstack([x[:, i:i+64], d[:, i:i+64]])
        samples = np.empty((draws, len(series)))
        for j in range(0, draws, 400):
            totals = weights[j:j+400] @ matrix
            num, den = np.hsplit(totals, 2)
            samples[j:j+400] = np.divide(num, den, out=np.full_like(num, np.nan), where=den > 0)
        for j, name in enumerate(series):
            sample = samples[:, j]
            row = summary[name]
            primary = name == cfg["primary"]
            if primary:
                check(np.allclose(sample, direct, atol=1e-11, rtol=1e-12, equal_nan=True),
                      "direct primary resampling")
            q = 1/120 if primary else 1/40
            empty = int(np.isnan(sample).sum())
            check(empty == int(row["empty_draws"]) and close(row["coverage"], 1-2*q), name)
            decision = "inconclusive" if primary else "descriptive"
            if not empty:
                limits = np.percentile(sample, [100*q, 100*(1-q)])
                check(close(limits[0], row["lo"]) and close(limits[1], row["hi"]), name+" bounds")
                if primary and limits[0] != limits[1] and limits[0]*limits[1] > 0:
                    decision = "support" if limits[0]*cfg["direction"] > 0 else "opposite"
            else:
                check(row["lo"] == row["hi"] == "", "undefined interval")
            check(decision == row["decision"], name+" verdict")


def validate(sid, root, work, workers, deep=False):
    cfg, info, analysis = verify_inputs(sid, root)
    checker = importlib.import_module("lab.check_"+sid)
    with (root/"summary.csv").open() as file:
        table = list(csv.DictReader(file))
        summary = {r["endpoint"]: r for r in table}
    check(len(summary) == len(table) and list(summary) == sorted(summary), "series")
    with gzip.open(root/"numerators.csv.gz", "rt") as nums, gzip.open(
            root/"denominators.csv.gz", "rt") as dens:
        x, d = np.empty((cfg["blocks"], len(table))), np.empty((cfg["blocks"], len(table)))
        a, z = csv.reader(nums), csv.reader(dens)
        check(next(a) == next(z) == ["block", *summary], "ledger keys")
        for record, num, den in zip(rows(root, info), a, z, strict=True):
            b = record["block"]
            check(num[0] == den[0] == str(b), "ledger order")
            data = checker.verify(record)
            check(sorted(data) == list(summary), "endpoint names")
            x[b], d[b] = zip(*(data[k] for k in summary))
            for v, text in [(x[b], num), (d[b], den)]:
                check(np.allclose(v, np.array(text[1:], float), rtol=1e-12, atol=1e-11), (b, "ledger"))
    for j, (key, row) in enumerate(summary.items()):
        den, num = sum(d[:, j]), sum(x[:, j])
        check(close(row["numerator"], num) and close(row["denominator"], den)
              and int(row["nonempty"]) == np.count_nonzero(d[:, j]), key)
        if den:
            mean = num/den
            se = math.sqrt(sum((x[:, j]-mean*d[:, j])**2)*len(x)/(len(x)-1))/den
            check(close(row["mean"], mean) and close(row["mcse"], se)
                  and close(row["sd"], se*math.sqrt(len(x))), key+" mcse")
        else:
            check(row["mean"] == row["mcse"] == row["sd"] == "", key+" missing")
    saved = summary[cfg["primary"]]
    for k, v in analysis["primary"].items():
        check(saved[k] == ("" if v is None else str(v)), k)
    check(set(saved) == set(analysis["primary"]), "primary fields")
    audit_samples(cfg, x, d, summary)
    print(f"Reconstructed {len(summary)} estimates, MCSEs and intervals from {len(x)} blocks.", flush=True)
    sources = {path: fingerprint(path) for path in
               ["lab/reference.py", "lab/audit.py", f"lab/check_{sid}.py", *cfg.get("auditors", [])]}
    report = dict(analysis=fingerprint(root/"analysis.json"), sources=sources,
                  blocks=len(x), series=len(summary), resamples=cfg["draws"])
    if deep:
        code = sha256(json.dumps(sources, sort_keys=True).encode()).hexdigest()
        directory = work/("replay-"+code[:16])
        directory.mkdir(parents=True, exist_ok=True)
        start = time.monotonic()
        with ProcessPoolExecutor(workers) as pool:
            def jobs():
                for r in rows(root, info):
                    b = r["block"]
                    yield sid, r, directory/str(b), code+info["hashes"][b]
            # Keep at most 2 jobs per worker in memory, even in Python 3.10.
            pending = []
            for job in jobs():
                pending.append(pool.submit(replay, job))
                if len(pending) == 2*workers:
                    done = pending.pop(0).result()+1
                    if done % 25 == 0:
                        sec = time.monotonic()-start
                        print(f"Replay {done}/{len(x)}, {sec:.0f}s, ETA {sec*(len(x)-done)/done:.0f}s", flush=True)
            for future in pending:
                future.result()
        report["scalar_replay"] = len(x)
        file = root/"audit.json"
        raw = json.dumps(report, sort_keys=True, indent=2)+"\n"
        if file.exists():
            check(file.read_text() == raw, "audit mismatch")
        else:
            tmp = file.with_suffix(".tmp")
            tmp.write_text(raw)
            tmp.replace(file)
        print("All blocks independently replayed.")
    return report
