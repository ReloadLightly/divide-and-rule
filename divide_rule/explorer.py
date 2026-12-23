"""Pack 13,200 records into one offline HTML document with no external assets."""

import base64
import json
import struct
from pathlib import Path

from .game import OFFERS
from .study import design, load_runs


def encode(runs):
    """One 36-byte record per trio. Visits refer to the realized agreement state."""
    data = bytearray()
    for r in runs:
        a, b = r["joins"]
        choices = r["choice"][0] + 16*r["choice"][1]
        masks = [sum(bit << i for i, bit in enumerate(r[role])) for role in ("a", "b")]
        visits = [on if r["on"] else total-on for total, on in zip(r["visits"], r["visits_on"])]
        data.extend(struct.pack("<BB17H", 2*a+b, choices, *masks, *visits))
    return base64.b64encode(data).decode()


def render():
    cells = {f"{study}-{regime}-{p}": encode(load_runs(study, regime, p))
             for study, regime, p, _ in design() if study in {"replication", "parity"}}
    template = Path(__file__).with_name("explorer.html").read_text()
    return template.replace("/*OFFERS*/", json.dumps(OFFERS)).replace("/*CELLS*/", json.dumps(cells))


if __name__ == "__main__":
    Path("results/explorer.html").write_text(render())
