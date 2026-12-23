"""Pack policies plus executable reconstruction code into an offline paired reader."""
import argparse
import base64
from pathlib import Path
import json
import struct

from . import archive


def examples(sid, record, found):
    """First strict discordance of each sign in assigned order, for illustration."""
    if sid != "m4" or len(found) == 2:
        return
    for i, pair in enumerate(record["data"][:16]):
        x, y = (pair["a"][arm]["path"][-1][1] for arm in ("active", "blind"))
        if {x, y} == {0, 3}:
            label = "RR with credit" if x == 0 else "AA with credit"
            found.setdefault(label, [record["block"], i])


def build(sid, development=False):
    cfg = archive.config(sid)
    root = Path("results/lab")/sid
    if development:
        work = Path(".lab-work")/("dev-"+sid)
        data = [json.loads(archive.checkpoint(work, cfg, 0, True, archive.dev_version(cfg)))]
        cfg = dict(cfg, blocks=1)
        dest = work/"explorer.html"
    else:
        from .publication import read
        read(sid, root)
        data = archive.records(cfg, root)
        dest = root/"explorer.html"
    raw, found = bytearray(), {}
    for record in data:
        examples(sid, record, found)
        raw.extend(z["choice"] for z in record["panel"])
        for pair in record["data"]:
            for arm in cfg["arms"]:
                policy = pair["a"][arm]["policy"]
                raw.extend(struct.pack("<I", int(policy, 4)))
    meta = dict(cfg=cfg, development=development, examples=found,
                packed=base64.b64encode(raw).decode(),
                source=archive.source(archive.config(sid)))
    scripts = ["divide_rule/m3_engine.js", "lab/kernel.js", *cfg.get("kernels", []),
               f"lab/{sid}.js", f"lab/view_{sid}.js", "lab/explorer.js"]
    code = "\n".join(Path(p).read_text() for p in scripts)
    text = Path("lab/explorer.html").read_text().replace("%%ID%%", sid.upper())
    text = text.replace("/*META*/", "const labRecord="+json.dumps(meta)+";").replace("/*CODE*/", code)
    dest.write_text(text)
    print(dest, len(raw), "bytes of frozen policy and panel codes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("study")
    parser.add_argument("--development", action="store_true")
    args = parser.parse_args()
    build(args.study, args.development)
