"""Verify the Git order of protocol, training, scoring, audit and publication.

This checks the reachable commit graph. Remote ref equality today cannot prove
the time a tag was pushed. Publication timing also depends on the recorded run.
"""
import argparse
from pathlib import Path
import json
import subprocess


def git(*args):
    return subprocess.check_output(["git", *args], text=True).strip()


def history(sid, remotes):
    tag = sid+"-protocol-v1"
    assert git("cat-file", "-t", tag) == "tag"
    p = git("rev-parse", tag+"^{}")
    lock = f"configs/lab/{sid}.lock.json"
    sources = json.loads(Path(lock).read_text())["files"]
    assert not git("diff", "--name-only", p, "HEAD", "--", lock, *sources), sid+" protocol drift"
    root = "results/lab/"+sid
    assert not git("ls-tree", "-r", p, "--", root), sid+" earlier output"
    commits = [p]
    for path in [root+"/seal.json", root+"/analysis.json", root+"/audit.json",
                 f"docs/lab/{sid}_report.md"]:
        changes = git("log", "--diff-filter=A", "--format=%H", "--", path).splitlines()
        assert len(changes) == 1, path
        previous, current = commits[-1], changes[0]
        assert previous != current and git("merge-base", previous, current) == previous, path
        commits.append(current)
    for early, absent in [(commits[1], "summary.csv"), (commits[2], "audit.json")]:
        assert not git("ls-tree", "-r", early, "--", root+"/"+absent)
    assert not git("diff", "--name-only", commits[1], "HEAD", "--", root+"/raw", root+"/seal.json")
    assert not git("diff", "--name-only", commits[2], "HEAD", "--", root+"/analysis.json",
                   root+"/summary.csv", root+"/numerators.csv.gz", root+"/denominators.csv.gz")
    assert not git("diff", "--name-only", commits[3], "HEAD", "--", root+"/audit.json")
    release = sid+"-v1.0"
    assert git("cat-file", "-t", release) == "tag"
    r = git("rev-parse", release+"^{}")
    assert git("merge-base", r, commits[-1]) == commits[-1]
    if remotes is not None:
        for t, c in ((tag, p), (release, r)):
            assert remotes["refs/tags/"+t+"^{}"] == c
            assert remotes["refs/tags/"+t] == git("rev-parse", t)
    print(sid, " > ".join(c[:10] for c in commits), "release", r[:10])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--remote", action="store_true")
    parser.add_argument("studies", nargs="+")
    args = parser.parse_args()
    refs = None
    if args.remote:
        refs = {r: c for c, r in (line.split() for line in git("ls-remote", "origin").splitlines())}
        assert refs["refs/heads/main"] == git("rev-parse", "HEAD")
        print("Remote main matches HEAD", refs["refs/heads/main"])
    for study in args.studies:
        history(study, refs)
