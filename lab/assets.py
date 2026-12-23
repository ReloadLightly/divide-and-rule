"""Build deterministic data bundles locally or verify GitHub's asset digests."""
import argparse
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from .archive import require, sha, write


def git(*args):
    return subprocess.check_output(["git", *args])


def asset_files(sid, paper=False):
    # Select bytes from the release tag, even on a newer working branch.
    require(sid.startswith("m") and sid[1:].isdigit(), "study ID")
    tag = sid+"-v1.0"
    root = f"results/lab/{sid}"
    require(git("cat-file", "-t", tag).strip() == b"tag", "expected an annotated tag")
    ls = git("ls-tree", "-r", "--name-only", tag, "--", root).decode().splitlines()
    html = root+"/explorer.html"
    ls.remove(html)
    require(all(root+"/"+f in ls for f in ("audit.json", "seal.json", "analysis.json",
                                           "summary.csv", "SHA256SUMS")), "incomplete release")
    data = git("archive", "--format=zip", "-0", tag, "--", *ls)
    output = {sid.upper()+"-data-v1.zip": data,
              sid.upper()+"-explorer.html": git("show", f"{tag}:{html}")}
    if paper:
        output["divide-and-rule.pdf"] = git("show", f"{tag}:manuscript/paper.pdf")
    checksums = "\n".join(sha(body)+"  "+name for name, body in output.items())+"\n"
    output["SHA256SUMS"] = checksums.encode()
    return output


def release(sid, dest, paper=False, verify_remote=False):
    assets = asset_files(sid, paper)
    for name, data in assets.items():
        write(dest/name, data)
        if name.endswith(".zip"):
            with ZipFile(dest/name) as z:
                require(z.testzip() is None, "damaged ZIP")
                folder = f"results/lab/{sid}/"
                table = z.read(folder+"SHA256SUMS").decode().splitlines()
                digests = dict(line.split("  ", 1)[::-1] for line in table)
                for path in z.namelist():
                    if not path.endswith("/") and path != folder+"SHA256SUMS":
                        require(sha(z.read(path)) == digests[path], path)
                require(sha(assets[sid.upper()+"-explorer.html"]) ==
                        digests[folder+"explorer.html"], "wrong explorer")
        print(name, len(data), sha(data))
    if verify_remote:
        tag = sid+"-v1.0"
        head = git("rev-parse", tag+"^{}").decode().strip()
        remote = git("ls-remote", "origin", "refs/tags/"+tag+"^{}").decode().split()
        require(remote and remote[0] == head, "remote tag mismatch")
        endpoint = "repos/ReloadLightly/divide-and-rule/releases/tags/"+tag
        obj = json.loads(subprocess.check_output(["gh", "api", endpoint]))
        require(obj["tag_name"] == tag and not obj["draft"], "unpublished release")
        reports = {a["name"]: a for a in obj["assets"]}
        require(sorted(reports) == sorted(assets), "asset list")
        for name, body in assets.items():
            result = reports[name]
            require(result["state"] == "uploaded" and result["size"] == len(body), name)
            digest = result.get("digest")
            if not digest:
                downloaded = subprocess.check_output(["gh", "api", "-H",
                                                       "Accept: application/octet-stream",
                                                       result["url"]])
                digest = "sha256:"+sha(downloaded)
            require(digest == "sha256:"+sha(body), name+" differs from local asset")
        print("Verified", obj["html_url"], head, "and all", len(assets), "assets.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study")
    parser.add_argument("--paper", action="store_true")
    parser.add_argument("--verify-remote", action="store_true")
    args = parser.parse_args()
    release(args.study, Path(".lab-work/releases")/args.study, args.paper, args.verify_remote)
