"""Pack the sealed frozen decisions and visit counts for an offline viewer."""

from base64 import b64encode
from pathlib import Path
import json
import struct

from .game import OFFERS
from .h3_run import ROOT, iter_blocks

RECORD = struct.Struct("<32H")  # Two decision masks and 15 counts for each window.


def pack(block):
    arms = block["arms"]
    data = bytearray(arms["H"]["choices"])
    for name in "ABCD":
        arm = arms[name]
        data.extend(arm["choices"])
        for pair in range(8):
            masks = [sum(v << j for j, v in enumerate(arm[role][pair])) for role in ("a", "b")]
            data.extend(RECORD.pack(*masks, *arm["visits"][pair], *arm["recent"][pair]))
    return data


def render():
    script = Path(__file__).with_name("h3_schedule.js").read_text()
    template = Path(__file__).with_name("h3_explorer.html").read_text()
    data = b64encode(b"".join(pack(b) for b in iter_blocks())).decode()
    return (template.replace("/*SCHEDULE*/", script).replace("/*OFFERS*/", json.dumps(OFFERS))
            .replace("/*POLICIES*/", data))


if __name__ == "__main__":
    (ROOT/"explorer.html").write_text(render())
