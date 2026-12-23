"""Local laboratory. From the repository root, run python -m lab --help."""
import argparse
import json
import os
from pathlib import Path

from . import archive

os.environ["OPENBLAS_NUM_THREADS"] = "1"


def status():
    print(Path("RESEARCH_STATUS.md").read_text().strip())
    for p in sorted(Path("configs/lab").glob("m[0-9]*.json")):
        if "." in p.stem:
            continue
        cfg = archive.config(p.stem)
        root = Path("results/lab")/p.stem
        phases = [f for f in ("seal", "analysis", "audit") if (root/(f+".json")).exists()]
        locked = archive.lockfile(cfg).exists()
        if locked:
            archive.source(cfg)
        count = len(list((Path(".lab-work")/p.stem).glob("*.gz")))
        print(f"\n{p.stem} | {cfg['question']} | "
              f"{'registered' if locked else 'draft'} | {', '.join(phases) or 'pre-seal'} | "
              f"local checkpoints {count}/{cfg['blocks']}")
    memory = Path("docs/lab/memory.json")
    if memory.exists():
        print("\nFrontier:", json.loads(memory.read_bytes())["frontier"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="cmd", required=True)
    sub.add_parser("status", help="show research state, registered sources and local progress")
    for name, help_text in [
        ("register", "commit to an allocation and hash sources locally, without training"),
        ("pilot", "measure precision and runtime in a disjoint development namespace"),
        ("run", "train missing blocks and seal in allocation order"),
        ("resume", "equivalent to run, rejecting invalid checkpoint files"),
        ("inspect", "check the full sealed training archive without scoring"),
        ("analyze", "score the entire sealed archive and write block ledgers"),
        ("validate", "independently re-estimate all results, optionally replay training"),
        ("report", "regenerate the evidence report and figures after full validation"),
    ]:
        p = sub.add_parser(name, help=help_text)
        p.add_argument("study", help="study ID such as m4")
        if name != "register":
            p.add_argument("--root", type=Path, help="study output directory")
            p.add_argument("--work", type=Path, help="checkpoint directory")
            p.add_argument("--workers", type=int, default=3)
        if name == "pilot":
            p.add_argument("--count", type=int, default=64)
        if name == "validate":
            p.add_argument("--deep", action="store_true", help="full resumable scalar replay")
    args = parser.parse_args()
    if args.cmd == "status":
        return status()
    sid = args.study
    cfg = archive.config(sid)
    if args.cmd == "register":
        print(archive.register(cfg))
        return
    root = args.root or Path("results/lab")/sid
    work = args.work or Path(".lab-work")/(("dev-" if args.cmd == "pilot" else "")+sid)
    if args.cmd == "pilot":
        from .inference import pilot
        print(pilot(cfg, work, args.workers, args.count))
    elif args.cmd in ("run", "resume", "inspect"):
        if not (root/"seal.json").exists() and args.cmd != "inspect":
            archive.train(cfg, work, args.workers)
            archive.seal(cfg, work, root)
        print("Verified sealed blocks", sum(1 for _ in archive.records(cfg, root)))
    elif args.cmd == "analyze":
        from .inference import analyze
        print(analyze(cfg, root))
    elif args.cmd == "validate":
        from .audit import validate
        print(validate(sid, root, work, args.workers, args.deep))
    else:
        from .publication import report
        report(cfg, root)


if __name__ == "__main__":
    main()
