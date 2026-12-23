"""Small, self-contained browser replay. Embed published actions and panel offers."""
import base64
import csv
import json
from pathlib import Path

from .m3_run import ROOT, iter_blocks


def pack(record):
    arms = record["arms"]
    data = bytearray(arms["H"]["choices"])
    for label in "ABCD":
        arm = arms[label]
        for x,y in zip(arm["a"],arm["b"],strict=True):
            code = sum((2*a+b) << (2*k) for k,(a,b) in enumerate(zip(x,y,strict=True)))
            data.extend(code.to_bytes(4,"little"))
    return data


def render(records, cases):
    template = Path(__file__).with_suffix(".html").read_text()
    engine = Path(__file__).with_name("m3_engine.js").read_text()
    choices = base64.b64encode(b"".join(pack(record) for record in records)).decode()
    examples = [[int(c["block"]),int(c["pair"]),c["arm"],int(c["offer"]),c["selection"],
                 int(c["first_aa"] or c["first_rr"] or c["first"] or 1)]
                for c in cases if c["arm"] in "AB"]
    return (template.replace("/*ENGINE*/",engine).replace("/*EXAMPLES*/",json.dumps(examples))
            .replace("/*ARCHIVE*/",choices))


def main():
    with (ROOT/"cases.csv").open() as f:
        source = render((record for record,_ in iter_blocks()),csv.DictReader(f))
    (ROOT/"explorer.html").write_text(source)


if __name__ == "__main__":
    main()
