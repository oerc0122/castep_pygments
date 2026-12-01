"""Convert keywords from CASTEP into necessary blobs."""
import argparse
import pprint
from collections import defaultdict
from pathlib import Path

import yaml

ap = argparse.ArgumentParser()
ap.add_argument("params", type=Path, help="Path to params file")
args = ap.parse_args()

ROOT = Path(__file__).parents[1] / "castep_pygments"

with args.params.open(encoding="utf-8") as inp:
    keywords = yaml.safe_load(inp)

TEMPLATE = (Path(__file__).parent / "_kw.py.template").read_text(encoding="utf-8")

for typ in ("cell", "parameters"):
    typ_str = typ[:5]
    classes = defaultdict(list)
    for kw in (keyword for keyword in keywords if keyword["source"] == typ):
        classes[kw["type"]].append(kw["name"])

    classes = dict(classes)
    (ROOT / f"_{typ_str}_kw.py").write_text(
        TEMPLATE.format(Typ=typ.capitalize(), typ=typ_str.upper(), kw=pprint.pformat(classes, compact=True))
    )
