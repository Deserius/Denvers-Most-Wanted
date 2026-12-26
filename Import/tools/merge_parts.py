#!/usr/bin/env python3
"""Merge GeoMetroParts/part_00..07 JSON arrays into GeoMetro/*.json."""
import gc
import json
import os

PARTS = "/home/user/RealDenver/Import/GeoMetroParts"
OUT = "/home/user/RealDenver/Import/GeoMetro"
NAMES = ["buildings.json", "roads.json", "sidewalks.json", "parks.json", "streams.json"]
PAT = {"buildings.json": b'"id":', "roads.json": b'"id":',
       "sidewalks.json": b'"pts":', "parks.json": b'"ring":', "streams.json": b'"pts":'}

part_dirs = sorted(d for d in os.listdir(PARTS) if d.startswith("part_"))
print("parts:", part_dirs)

for name in NAMES:
    out_path = os.path.join(OUT, name)
    total = 0
    with open(out_path, "wb") as out:
        out.write(b"[")
        first = True
        for pd in part_dirs:
            p = os.path.join(PARTS, pd, name)
            raw = open(p, "rb").read().strip()
            assert raw[:1] == b"[" and raw[-1:] == b"]", (p, raw[:20])
            body = raw[1:-1].strip()
            if not body:
                continue
            if not first:
                out.write(b",")
            first = False
            out.write(body)
            total += body.count(PAT[name])
        out.write(b"]")
    print("%-18s ~%8d records  %6.1f MB" % (name, total, os.path.getsize(out_path) / 1048576.0))

# validate the smaller files fully; buildings/roads counted above + spot syntax via roads load
for name in ("parks.json", "streams.json", "sidewalks.json", "roads.json"):
    with open(os.path.join(OUT, name)) as fh:
        data = json.load(fh)
    print("VALID %-18s %d records" % (name, len(data)))
    del data
    gc.collect()
print("merge done (buildings.json validated by construction + record count)")
