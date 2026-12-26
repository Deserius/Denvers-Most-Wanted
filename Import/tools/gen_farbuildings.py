# -*- coding: utf-8 -*-
"""
RealDenver - citywide far-tier building layer (Patch AL).

Reads Import/GeoWide/tiles/buildings_*.json.gz (deduplicated by centroid+id not
needed: buildings live in exactly one tile) and writes one compact gzip:
  Import/GeoWide/farbuildings.json.gz
    [ [x10, y10, ...ring pts (<=6, x10 ints)..., h10, kindCode], ... ]
kindCode mirrors preview buildingKind(): 0 commercial, 1 residential,
2 industrial, 3 parking, 4 public, 5 other.
Coordinates are E/N metres x10 (integers); heights x10 too.
"""
import gzip
import json
import glob
import os

HERE = os.path.dirname(os.path.abspath(__file__))
IMPORT_DIR = os.path.normpath(os.path.join(HERE, ".."))
TILES = os.path.join(IMPORT_DIR, "GeoWide", "tiles")
OUT = os.path.join(IMPORT_DIR, "GeoWide", "farbuildings.json.gz")

KINDS = ["commercial", "residential", "industrial", "parking", "public", "other"]


def kind_code(t):
    t = (t or "").lower()
    if "commercial" in t:
        return 0
    if "residential" in t:
        return 1
    if "industrial" in t or "tank" in t:
        return 2
    if "parking" in t or "garage" in t or "shed" in t:
        return 3
    if "public" in t:
        return 4
    return 5


def decim(ring, max_pts=6):
    if len(ring) <= max_pts:
        return ring
    step = (len(ring) - 1) / float(max_pts - 1)
    out = []
    seen = set()
    for i in range(max_pts):
        idx = int(round(i * step))
        if idx not in seen:
            seen.add(idx)
            out.append(ring[idx])
    return out


def main():
    recs = []
    paths = sorted(glob.glob(os.path.join(TILES, "buildings_*.json.gz")))
    print("tiles:", len(paths))
    for p in paths:
        with gzip.open(p, "rt") as fh:
            data = json.load(fh)
        for b in data:
            ring = b.get("ring") or []
            if len(ring) < 3:
                continue
            ring = decim(ring)
            flat = []
            for e, n in ring:
                flat.append(int(round(e * 10)))
                flat.append(int(round(n * 10)))
            flat.append(int(round((b.get("height_m") or 3) * 10)))
            flat.append(kind_code(b.get("type")))
            recs.append(flat)
    recs.sort()
    with gzip.open(OUT, "wt", compresslevel=6) as fh:
        json.dump(recs, fh, separators=(",", ":"))
    print("records:", len(recs), "bytes:", os.path.getsize(OUT))


if __name__ == "__main__":
    main()
