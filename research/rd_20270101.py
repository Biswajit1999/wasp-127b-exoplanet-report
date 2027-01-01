#!/usr/bin/env python3
"""How strongly does time correlation affect the depth uncertainty?

Compute depth divided by formal and robust errors for each sector; leave-one-supported-sector-out inverse-variance weighted means only if at least two pass the stored support gate. Report the full sector table, including rejected fits.
Boundary: Low surface gravity is physical context, not a result of this noise calculation.

Run from any directory: python research/rd_20270101.py
Prints JSON; requires only the Python standard library.
"""
import csv
import hashlib
import io
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE = "figures/multisector_statistics.csv"
EXPECTED_GIT_BLOB = "635cdead90d1dd2ac6ffeba5c982b17792664451"
payload = (ROOT / SOURCE).read_bytes()
blob = hashlib.sha1(f"blob {len(payload)}\0".encode() + payload).hexdigest()
if blob != EXPECTED_GIT_BLOB:
    raise SystemExit(f"Input revision mismatch: {blob} != {EXPECTED_GIT_BLOB}")
raw = payload.decode("utf-8-sig")

def read_csv():
    return list(csv.DictReader(io.StringIO(raw)))

def read_json():
    return json.loads(raw)

rows=read_csv()
out=[]
good=[]
for r in rows:
    d,ef,er=[float(r[k]) for k in ("depth_ppm","formal_error_ppm","robust_error_ppm")]
    assert ef>0 and er>0
    supported=r["transit_supported"].lower()=="true"
    out.append([r["sector"],r["transit_events"],"yes" if supported else "no",round(d,2),round(d/ef,2),round(d/er,2),round(er/ef,2),None])
    if supported: good.append((r["sector"],d,er))
def weighted(g):
    return sum(d/e**2 for _,d,e in g)/sum(1/e**2 for _,d,e in g)
if len(good)>=2:
    full=weighted(good)
    for row in out:
        if row[2]=="yes":
            kept=[g for g in good if g[0]!=row[0]]
            row[-1]=round(weighted(kept)-full,2)
    spread=max(abs(r[-1]) for r in out if r[-1] is not None)
    headline=f"{len(good)} of {len(rows)} sectors pass; dropping one supported sector shifts the pooled depth by up to {spread:.2f} ppm."
elif len(good)==1:
    row=next(r for r in out if r[2]=="yes")
    headline=f"One supported sector; robust uncertainty is {row[6]:.2f} times formal uncertainty. Independent sector consistency cannot be measured."
else:
    headline=f"No supported sector among {len(rows)} fitted; a depth or cross-sector precision is not claimed."

columns = ["TESS sector","Events","Support","Fitted depth (ppm)","Formal depth/error","Robust depth/error","Error inflation","Deletion shift (ppm)"]
assert out and all(len(r) == len(columns) for r in out)
result = {
    "input": SOURCE,
    "input_git_blob": blob,
    "input_sha256": hashlib.sha256(payload).hexdigest(),
    "question": "How strongly does time correlation affect the depth uncertainty?",
    "method": "Compute depth divided by formal and robust errors for each sector; leave-one-supported-sector-out inverse-variance weighted means only if at least two pass the stored support gate. Report the full sector table, including rejected fits.",
    "headline": headline,
    "columns": columns,
    "rows": out,
    "boundary": "Low surface gravity is physical context, not a result of this noise calculation.",
}
print(json.dumps(result, indent=2, ensure_ascii=False, allow_nan=False))
