"""Bundle the prospective kernel, configuration and selected case IDs for offline use."""
import csv
import json
from pathlib import Path

from .m3b_run import CFG, ROOT, check_source


def build(root=ROOT):
    check_source()
    src = Path(__file__).parent
    with (root/"cases.csv").open() as f:
        cases = list(csv.DictReader(f))
    engine = (src/"m3_engine.js").read_text() + (src/"m3b_engine.js").read_text()
    html = (src/"m3b_explorer.html").read_text().replace("/*ENGINE*/",engine)
    html = html.replace("/*DESIGN*/null",json.dumps(CFG)).replace("/*CASES*/[]",json.dumps(cases))
    (root/"explorer.html").write_text(html)


if __name__=="__main__":
    build()
