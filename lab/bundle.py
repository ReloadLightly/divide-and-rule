"""Study-level release manifest. Never update an existing inventory silently."""
import argparse
import json
from pathlib import Path

from .archive import config, lockfile, require, sha, source, write
from .audit import verify_inputs


def inventory(sid):
    c = config(sid)
    root = Path("results/lab")/sid
    source(c)
    _, seal, scoring = verify_inputs(sid, root)
    audit = json.loads((root/"audit.json").read_bytes())
    require(audit["analysis"] == sha((root/"analysis.json").read_bytes()) and
            audit["scalar_replay"] == c["blocks"], "incomplete audit")
    paths = {Path(name) for name in json.loads(lockfile(c).read_bytes())["files"]}
    paths |= {lockfile(c), Path(f"docs/lab/{sid}_report.md"),
              Path(f"docs/lab/{sid}_estimates.md"), Path(f"lab/plot_{sid}.py"),
              Path(f"lab/text_{sid}.py"), Path(f"lab/view_{sid}.js")}
    if sid == "m4":
        paths.update([Path("docs/lab/experience.md"), Path("tests/test_lab_integrity.py")])
    paths.update(Path("figures/lab").glob(sid+"_*.*"))
    paths |= {root/p for p in [*seal["shards"], *scoring["files"], "audit.json",
                              "analysis.json", "seal.json", "explorer.html",
                              "logs/run.txt", "logs/analyze.txt", "logs/validate.txt"]}
    paths |= {p for p in root.rglob("*") if p.is_file() and p.name != "SHA256SUMS"}
    paths.update(Path("lab").glob(sid+"_*.py"))
    paths.update(Path("scripts").glob("check_"+sid+"_*.py"))
    require(any(p.suffix == ".svg" for p in paths), "no figures")
    return "".join(sha(p.read_bytes())+"  "+str(p)+"\n" for p in sorted(paths)).encode()


def bundle(sid, create=False):
    content = inventory(sid)
    path = Path(f"results/lab/{sid}/SHA256SUMS")
    if create:
        write(path, content)
    require(content == path.read_bytes(), "inventory drift")
    print(sid, "verified", len(content.splitlines()), "files,", sha(content))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study")
    parser.add_argument("--create", action="store_true")
    a = parser.parse_args()
    bundle(a.study, a.create)
