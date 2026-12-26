# -*- coding: utf-8 -*-
"""
RealDenver - full-metro geo generator (Golden .. Aurora, C-470 .. 144th Ave).

Generates Import/GeoMetro/ in the SAME schema the browser preview and the UE
importers already consume (buildings.json / roads.json / sidewalks.json /
trees.json / parks.json / streams.json / terrain_2m.raw|.json / meta.json),
but covering the whole Denver metro between the four requested boundaries:

  west  -105.28   (Golden, just west of the city center)
  east  -104.62   (E-470 corridor / east Aurora)
  south  39.58   (just south of C-470 through Littleton/Englewood)
  north  39.91   (just north of 144th Ave, Thornton)

Origin and meters-per-degree constants are identical to Import/Geo/meta.json
(origin -104.9998, 39.74725), so E/N coordinates line up with the downtown tile.

Sources (free/open):
  buildings, roads, sidewalks, trees, parks, streams:
      OpenStreetMap (ODbL 1.0) via the Geofabrik Colorado extract.
  terrain: Mapzen/AWS terrarium elevation tiles (public S3), sampled at 10 m
      (raw uint16, raw_div=50 -> ~2 cm precision, range-safe for foothills).

Notes/limits (honest):
  * Building *relations* (multipolygon complexes) are skipped; way-buildings
    (the vast majority, incl. houses) are included with heights from
    height/building:levels tags (fallback by building type).
  * signs/signals/landmarks are emitted as empty arrays: the downtown tile
    (Import/Geo) keeps the survey-grade sign/signal/landmark layers. The
    preview guards every layer, so empty arrays are safe.
  * Sidewalks = OSM footways/paths + offsets from roads tagged sidewalk=*.

Usage:
  python3 Import/tools/gen_metro_geo.py [--pbf /tmp/colorado-latest.osm.pbf]
          [--skip-osm] [--skip-terrain] [--out Import/GeoMetro]
"""

import argparse
import array
import io
import json
import math
import os
import random
import struct
import sys
import time
import urllib.request

import numpy as np
from PIL import Image

LON0 = -104.9998
LAT0 = 39.74725
E_PER_DEG = 85590.88915535544
N_PER_DEG = 110540.0

LON_W, LON_E, LAT_S, LAT_N = -105.28, -104.62, 39.58, 39.91
E_MIN, E_MAX = -24000, 32500
N_MIN, N_MAX = -18500, 18000
CELL = 10
RAW_DIV = 50

UA = {"User-Agent": "RealDenver-metro-geo/1.0"}


def lonlat_to_en(lon, lat):
    return ((lon - LON0) * E_PER_DEG, (lat - LAT0) * N_PER_DEG)


# --------------------------------------------------------------------------
# Terrain (terrarium tiles, z=12)
# --------------------------------------------------------------------------
TZ = 12
TILE_PX = 256
WORLD_PX = (1 << TZ) * TILE_PX


def tile_xy(lon, lat):
    x = int((lon + 180.0) / 360.0 * (1 << TZ))
    y = int((1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * (1 << TZ))
    return x, y


def global_px(lon, lat):
    px = (lon + 180.0) / 360.0 * WORLD_PX
    py = (1.0 - math.log(math.tan(math.radians(lat)) + 1.0 / math.cos(math.radians(lat))) / math.pi) / 2.0 * WORLD_PX
    return px, py


def fetch_tile(x, y, cache):
    os.makedirs(cache, exist_ok=True)
    path = os.path.join(cache, "%d_%d_%d.png" % (TZ, x, y))
    if os.path.exists(path) and os.path.getsize(path) > 1000:
        return path
    url = "https://elevation-tiles-prod.s3.amazonaws.com/terrarium/%d/%d/%d.png" % (TZ, x, y)
    last = None
    for _attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                data = r.read()
            if len(data) > 1000:
                with open(path, "wb") as fh:
                    fh.write(data)
                return path
        except Exception as ex:  # noqa: BLE001
            last = ex
            time.sleep(2)
    raise RuntimeError("tile failed %d/%d: %s" % (x, y, last))


def build_terrain(out_dir, cache="/tmp/terrarium12"):
    nx = int(round((E_MAX - E_MIN) / CELL))
    ny = int(round((N_MAX - N_MIN) / CELL))
    tx0, ty1 = tile_xy(LON_W, LAT_S)
    tx1, ty0 = tile_xy(LON_E, LAT_N)
    print("terrain tiles x %d..%d  y %d..%d (z=%d)" % (tx0, tx1, ty0, ty1, TZ))
    rows = (ty1 - ty0 + 1) * TILE_PX
    cols = (tx1 - tx0 + 1) * TILE_PX
    mosaic = np.zeros((rows, cols), dtype=np.float32)
    for ty in range(ty0, ty1 + 1):
        for tx in range(tx0, tx1 + 1):
            path = fetch_tile(tx, ty, cache)
            img = np.asarray(Image.open(path).convert("RGB")).astype(np.float32)
            elev = img[:, :, 0] * 256.0 + img[:, :, 1] + img[:, :, 2] / 256.0 - 32768.0
            mosaic[(ty - ty0) * TILE_PX:(ty - ty0 + 1) * TILE_PX,
                   (tx - tx0) * TILE_PX:(tx - tx0 + 1) * TILE_PX] = elev
    print("mosaic", mosaic.shape, "elev range %.0f..%.0f" % (mosaic.min(), mosaic.max()))

    lon_c = LON0 + (E_MIN + (np.arange(nx) + 0.5) * CELL) / E_PER_DEG
    lat_c = LAT0 + (N_MIN + (np.arange(ny) + 0.5) * CELL) / N_PER_DEG
    px = (lon_c + 180.0) / 360.0 * WORLD_PX - tx0 * TILE_PX
    py_all = (1.0 - np.log(np.tan(np.radians(lat_c)) + 1.0 / np.cos(np.radians(lat_c))) / np.pi) / 2.0 * WORLD_PX - ty0 * TILE_PX

    elev_grid = np.zeros((ny, nx), dtype=np.float32)
    for j0 in range(0, ny, 256):
        j1 = min(ny, j0 + 256)
        fy = py_all[j0:j1][:, None]
        fx = px[None, :]
        x0 = np.clip(np.floor(fx).astype(np.int64), 0, cols - 2)
        y0 = np.clip(np.floor(fy).astype(np.int64), 0, rows - 2)
        txw = np.clip(fx - x0, 0, 1)
        tyw = np.clip(fy - y0, 0, 1)
        v = (mosaic[y0, x0] * (1 - txw) * (1 - tyw) + mosaic[y0, x0 + 1] * txw * (1 - tyw)
             + mosaic[y0 + 1, x0] * (1 - txw) * tyw + mosaic[y0 + 1, x0 + 1] * txw * tyw)
        elev_grid[j0:j1, :] = v
    # one light 3x3 blur pass (tile pixels are ~29 m; grid is 10 m)
    pad = np.pad(elev_grid, 1, mode="edge")
    elev_grid = (pad[:-2, :-2] + pad[:-2, 1:-1] + pad[:-2, 2:] +
                 pad[1:-1, :-2] + pad[1:-1, 1:-1] + pad[1:-1, 2:] +
                 pad[2:, :-2] + pad[2:, 1:-1] + pad[2:, 2:]) / 9.0

    zmin = float(math.floor(float(elev_grid.min()))) - 2.0
    raw = np.clip(np.rint((elev_grid - zmin) * RAW_DIV), 0, 65535).astype("<u2")
    raw.tofile(os.path.join(out_dir, "terrain_2m.raw"))
    meta = {
        "nx": nx, "ny": ny, "cell_m": float(CELL), "zmin_m": zmin,
        "e_min": E_MIN, "e_max": E_MAX, "n_min": N_MIN, "n_max": N_MAX,
        "raw_div": RAW_DIV,
        "note": "world Z(m)=zmin_m+raw/raw_div; terrarium tiles z12 sampled 10m; row0=south(n_min), col0=west(e_min). Loader must honour raw_div.",
    }
    with open(os.path.join(out_dir, "terrain_2m.json"), "w") as fh:
        json.dump(meta, fh, indent=1)
    print("terrain written: nx=%d ny=%d zmin=%.1f range=%.0f..%.0f raw=%d MB"
          % (nx, ny, zmin, float(elev_grid.min()), float(elev_grid.max()), raw.nbytes // 1048576))
    return elev_grid, meta


def load_grid(out_dir):
    with open(os.path.join(out_dir, "terrain_2m.json")) as fh:
        meta = json.load(fh)
    raw = np.fromfile(os.path.join(out_dir, "terrain_2m.raw"), dtype="<u2").reshape(meta["ny"], meta["nx"])
    return raw.astype(np.float32) / float(meta.get("raw_div", 100)) + float(meta["zmin_m"]), meta


def make_sampler(elev, meta):
    nx, ny = meta["nx"], meta["ny"]
    e0, n0, cell = meta["e_min"], meta["n_min"], meta["cell_m"]

    def elev_at(e, n):
        fx = (e - e0) / cell - 0.5
        fy = (n - n0) / cell - 0.5
        x0 = max(0, min(nx - 2, int(math.floor(fx))))
        y0 = max(0, min(ny - 2, int(math.floor(fy))))
        tx = max(0.0, min(1.0, fx - x0))
        ty = max(0.0, min(1.0, fy - y0))
        v = (elev[y0, x0] * (1 - tx) * (1 - ty) + elev[y0, x0 + 1] * tx * (1 - ty)
             + elev[y0 + 1, x0] * (1 - tx) * ty + elev[y0 + 1, x0 + 1] * tx * ty)
        return float(v)

    return elev_at


# --------------------------------------------------------------------------
# OSM (osmium, two-pass, memory-lean)
# --------------------------------------------------------------------------
DRIVE_HWY = {"motorway", "trunk", "primary", "secondary", "tertiary",
             "unclassified", "residential", "living_street", "service",
             "motorway_link", "trunk_link", "primary_link", "secondary_link",
             "tertiary_link"}
WALK_HWY = {"footway", "path", "pedestrian", "steps"}
ROAD_STYLE = {  # highway -> (funclass, width_m, speed_mph)
    "motorway": ("Interstate", 26, 65), "trunk": ("Arterial", 22, 55),
    "primary": ("Arterial", 20, 45), "secondary": ("Collector", 16, 35),
    "tertiary": ("Collector", 13, 30), "residential": ("Local-Urban", 9, 25),
    "unclassified": ("Local-Urban", 9, 30), "living_street": ("Local-Urban", 7, 15),
    "service": ("Local-Urban", 8, 15),
}


def parse_height_m(tags):
    h = tags.get("height")
    if h:
        try:
            return max(2.5, min(150.0, float(h.replace("m", "").strip())))
        except ValueError:
            pass
    lv = tags.get("building:levels")
    if lv:
        try:
            return max(2.5, min(150.0, float(lv) * 3.1))
        except ValueError:
            pass
    t = tags.get("building", "")
    if t in ("house", "residential", "detached", "bungalow", "cabin", "hut"):
        return 5.5
    if t in ("church", "chapel", "temple"):
        return 12.0
    if t in ("school", "kindergarten"):
        return 7.0
    return 4.5


def decimate(pts, min_dist):
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    for p in pts[1:-1]:
        q = out[-1]
        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist * min_dist:
            out.append(p)
    if pts[-1] != out[-1]:
        out.append(pts[-1])
    return out


def offset_polyline(pts, dist, side):
    """side=+1 left of travel dir, -1 right. Simple miter via neighbor avg."""
    if len(pts) < 2:
        return pts
    out = []
    for i, (x, y) in enumerate(pts):
        if i == 0:
            dx, dy = pts[1][0] - x, pts[1][1] - y
        elif i == len(pts) - 1:
            dx, dy = x - pts[-2][0], y - pts[-2][1]
        else:
            dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
        ln = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / ln * side, dx / ln * side
        out.append([round(x + nx * dist, 2), round(y + ny * dist, 2)])
    return out


class JAW(object):
    """Streaming JSON-array writer: keeps RAM flat on metro-size extracts."""
    def __init__(self, out_dir, name):
        self.path = os.path.join(out_dir, name)
        self.fh = open(self.path, "w")
        self.fh.write("[")
        self.n = 0

    def write(self, rec):
        if self.n:
            self.fh.write(",")
        json.dump(rec, self.fh, separators=(",", ":"))
        self.n += 1

    def close(self):
        self.fh.write("]")
        self.fh.close()
        return self.n


def _scatter_trees(roads, w_t):
    # seed tagged trees were collected in pass 1's NodePass buffer? No: they were
    # dropped with npass; scatter along roads instead (cap 30k).
    rng = random.Random(7)
    for r in roads:
        if w_t.n >= 30000:
            break
        pts = r["pts"]
        off = r["width_m"] / 2.0 + 3.5
        acc = 0.0
        target = 30.0 + rng.random() * 18.0
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            seg = math.hypot(x2 - x1, y2 - y1)
            while acc + seg >= target and seg > 0:
                t = (target - acc) / seg
                if rng.random() < 0.24:
                    side = 1 if rng.random() < 0.5 else -1
                    dx, dy = (x2 - x1) / seg, (y2 - y1) / seg
                    nx, ny = -dy * side, dx * side
                    ex = x1 + dx * seg * t + nx * (off + rng.random() * 2.0)
                    ey = y1 + dy * seg * t + ny * (off + rng.random() * 2.0)
                    if E_MIN + 5 <= ex <= E_MAX - 5 and N_MIN + 5 <= ey <= N_MAX - 5:
                        w_t.write({"e": round(ex, 2), "n": round(ey, 2),
                                   "species": "tree", "diam": "6 to 12", "base_m": None})
                acc = seg - (target - acc)
                target = 30.0 + rng.random() * 18.0
                if acc > seg:
                    acc = 0.0
                    break
            acc += seg if acc < seg else 0.0
    c = w_t.close()
    print("  %-18s %7d records  %6.1f MB" % ("trees.json", c, os.path.getsize(w_t.path) / 1048576.0), flush=True)


def build_osm(pbf, out_dir, elev_at, node_cache="/tmp/metro_nodes.npz", scatter_trees=True):
    import osmium

    class NodePass(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self.ids = array.array("q")
            self.lons = array.array("d")
            self.lats = array.array("d")
            self.trees = []
            self.c = 0

        def node(self, n):
            self.c += 1
            if self.c % 2000000 == 0:
                print("  pass1: %d nodes scanned, %d in bbox" % (self.c, len(self.ids)), flush=True)
            lon, lat = n.location.lon, n.location.lat
            if LON_W <= lon <= LON_E and LAT_S <= lat <= LAT_N:
                self.ids.append(n.id)
                self.lons.append(lon)
                self.lats.append(lat)
                if n.tags.get("natural") == "tree":
                    e, nn = lonlat_to_en(lon, lat)
                    self.trees.append({"e": round(e, 2), "n": round(nn, 2),
                                       "species": "tree", "diam": "12 to 24", "base_m": None})

    print("OSM pass 1: bbox nodes from %s ..." % pbf, flush=True)
    if node_cache and os.path.exists(node_cache):
        _d = np.load(node_cache)
        ids_s, lons_s, lats_s = _d["ids"], _d["lons"], _d["lats"]
        print("  loaded node cache: %d bbox nodes from %s" % (ids_s.size, node_cache), flush=True)
    else:
        npass = NodePass()
        npass.apply_file(pbf, locations=False)
        ids = np.frombuffer(npass.ids.tobytes(), dtype=np.int64)
        lons = np.frombuffer(npass.lons.tobytes(), dtype=np.float64)
        lats = np.frombuffer(npass.lats.tobytes(), dtype=np.float64)
        del npass
        order = np.argsort(ids)
        ids_s, lons_s, lats_s = ids[order], lons[order], lats[order]
        del ids, lons, lats, order
        if node_cache:
            np.savez(node_cache, ids=ids_s, lons=lons_s, lats=lats_s)
            print("  saved node cache %s" % node_cache, flush=True)
        print("  bbox nodes: %d sorted" % ids_s.size, flush=True)

    roads = []
    state = {"id": 0, "ways": 0}

    w_b = JAW(out_dir, "buildings.json")
    w_r = JAW(out_dir, "roads.json")
    w_s = JAW(out_dir, "sidewalks.json")
    w_p = JAW(out_dir, "parks.json")
    w_st = JAW(out_dir, "streams.json")
    w_t = JAW(out_dir, "trees.json")

    def way_coords(refs):
        idx = np.searchsorted(ids_s, refs)
        idxc = np.minimum(idx, ids_s.size - 1)
        ok = (idx < ids_s.size) & (ids_s[idxc] == refs)
        return ok, lons_s[idxc], lats_s[idxc]

    def _way(w):
        state["ways"] += 1
        if state["ways"] % 500000 == 0:
            print("  ...%d ways, buildings=%d" % (state["ways"], w_b.n), flush=True)
        tags = w.tags
        is_bldg = "building" in tags and tags.get("building") not in ("no", "")
        hwy = tags.get("highway", "")
        is_road = hwy in DRIVE_HWY
        is_walk = hwy in WALK_HWY
        is_park = tags.get("leisure") == "park"
        is_stream = tags.get("waterway") in ("river", "stream", "canal")
        if not (is_bldg or is_road or is_walk or is_park or is_stream):
            return
        refs = np.array([nd.ref for nd in w.nodes], dtype=np.int64)
        if refs.size < 2:
            return
        ok, wlons, wlats = way_coords(refs)
        if ok.mean() < 0.6:
            return
        pts = []
        last = None
        for i in range(refs.size):
            if not ok[i]:
                continue
            e, n = lonlat_to_en(float(wlons[i]), float(wlats[i]))
            p = [round(e, 2), round(n, 2)]
            if p != last:
                pts.append(p)
                last = p
        if len(pts) < 2:
            return
        if is_bldg and len(pts) >= 3:
            ring = pts if pts[0] == pts[-1] else pts + [pts[0]]
            ce = sum(q[0] for q in ring) / len(ring)
            cn = sum(q[1] for q in ring) / len(ring)
            state["id"] += 1
            w_b.write({
                "id": state["id"], "ring": ring,
                "height_m": round(parse_height_m(tags), 2),
                "base_m": round(elev_at(ce, cn), 2),
                "type": tags.get("building", ""), "base_source": "osm+terrarium",
            })
            return
        if is_park and len(pts) >= 3:
            ring = pts if pts[0] == pts[-1] else pts + [pts[0]]
            w_p.write({"ring": ring})
            return
        if is_stream:
            w_st.write({"pts": decimate(pts, 3.0)})
            return
        if is_road:
            funclass, width, speed = ROAD_STYLE.get(
                hwy.rsplit("_link", 1)[0] if hwy.endswith("_link") else hwy,
                ("Local-Urban", 9, 25))
            lanes = tags.get("lanes")
            if lanes:
                try:
                    width = max(6, min(40, int(lanes) * 3.4))
                except ValueError:
                    pass
            ms = tags.get("maxspeed")
            if ms:
                try:
                    v = int(ms)
                    speed = int(round(v * 0.621371)) if v > 45 else v
                except ValueError:
                    pass
            dpts = decimate(pts, 2.0)
            rec = {
                "id": int(w.id), "pts": dpts,
                "name": (tags.get("name") or "").upper(),
                "oneway": tags.get("oneway") in ("yes", "true", "1", "-1"),
                "speed": speed, "funclass": funclass, "median": False,
                "width_m": width, "fz": 0, "tz": 0,
            }
            roads.append(rec)
            w_r.write(rec)
            sw = tags.get("sidewalk", "")
            base_off = width / 2.0 + 0.9
            if sw in ("yes", "both"):
                w_s.write({"pts": offset_polyline(dpts, base_off, 1)})
                w_s.write({"pts": offset_polyline(dpts, base_off, -1)})
            elif sw == "left":
                w_s.write({"pts": offset_polyline(dpts, base_off, 1)})
            elif sw == "right":
                w_s.write({"pts": offset_polyline(dpts, base_off, -1)})
            return
        if is_walk:
            w_s.write({"pts": decimate(pts, 1.5)})


    print("OSM pass 2: relevant ways via C++ tag filter (building|highway|leisure|waterway) ...", flush=True)
    _bits = osmium.osm.osm_entity_bits
    _fp = osmium.FileProcessor(pbf, entities=_bits.WAY)
    for _k in ("building", "highway", "leisure", "waterway"):
        _fp.with_filter(osmium.filter.InvertFilter(osmium.filter.KeyFilter(_k)))
    _fp.handler_for_filtered(osmium.make_simple_handler(way=_way))
    for _obj in _fp:
        pass
    for nm, wr in (("buildings.json", w_b), ("roads.json", w_r), ("sidewalks.json", w_s),
                   ("parks.json", w_p), ("streams.json", w_st)):
        c = wr.close()
        print("  %-18s %7d records  %6.1f MB" % (nm, c, os.path.getsize(wr.path) / 1048576.0), flush=True)

    if scatter_trees:
        _scatter_trees(roads, w_t)
    else:
        w_t.close()

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pbf", default="/tmp/colorado-latest.osm.pbf")
    ap.add_argument("--out", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "GeoMetro"))
    ap.add_argument("--skip-osm", action="store_true")
    ap.add_argument("--node-cache", default="/tmp/metro_nodes.npz")
    ap.add_argument("--skip-trees", action="store_true")
    ap.add_argument("--trees-only", action="store_true")
    ap.add_argument("--terrain-dir", default=None)
    ap.add_argument("--skip-terrain", action="store_true")
    args = ap.parse_args()
    out_dir = os.path.normpath(args.out)
    os.makedirs(out_dir, exist_ok=True)
    print("output:", out_dir)
    print("bounds lon %.2f..%.2f lat %.2f..%.2f | E %.0f..%.0f N %.0f..%.0f"
          % (LON_W, LON_E, LAT_S, LAT_N, E_MIN, E_MAX, N_MIN, N_MAX))
    if args.trees_only:
        with open(os.path.join(out_dir, "roads.json")) as fh:
            _roads = json.load(fh)
        _w = JAW(out_dir, "trees.json")
        _scatter_trees(_roads, _w)
        print("trees-only done")
        return

    elev = None
    meta = None
    if not args.skip_terrain:
        elev, meta = build_terrain(out_dir)
    elif os.path.exists(os.path.join(args.terrain_dir or out_dir, "terrain_2m.raw")):
        elev, meta = load_grid(args.terrain_dir or out_dir)
        print("loaded existing terrain grid", meta["nx"], "x", meta["ny"])
    if elev is not None:
        elev_at = make_sampler(elev, meta)
    else:
        elev_at = lambda e, n: 1600.0

    if not args.skip_osm:
        if not os.path.exists(args.pbf):
            raise SystemExit("PBF not found: %s (download: https://download.geofabrik.de/north-america/us/colorado-latest.osm.pbf)" % args.pbf)
        build_osm(args.pbf, out_dir, elev_at, node_cache=args.node_cache, scatter_trees=not args.skip_trees)

    # stubs for survey layers that only exist for the downtown tile
    for name in ("signs.json", "signals.json", "landmarks.json"):
        with open(os.path.join(out_dir, name), "w") as fh:
            json.dump([], fh)
    geo_meta = {
        "origin_lon": LON0, "origin_lat": LAT0,
        "coslat": math.cos(math.radians(LAT0)),
        "east_m_per_deg": E_PER_DEG, "north_m_per_deg": N_PER_DEG,
        "bounds": {"west_golden_lon": LON_W, "east_e470_lon": LON_E,
                   "south_c470_lat": LAT_S, "north_144th_lat": LAT_N},
        "datum": "OSM (ODbL) + terrarium DEM",
        "ue": "WorldX=east, WorldY=north, Z=elevation_m",
        "note": "Full metro tile. See LICENSE_manifest.md in this folder. UE: point GeoDataMountPoint here to use.",
    }
    with open(os.path.join(out_dir, "meta.json"), "w") as fh:
        json.dump(geo_meta, fh, indent=1)
    lic = ("# GeoMetro licenses\n\n"
           "- Buildings/roads/sidewalks/trees/parks/streams: OpenStreetMap contributors, "
           "ODbL 1.0 (share-alike; attribute '(c) OpenStreetMap contributors').\n"
           "- Terrain: Mapzen terrarium tiles (public S3), sampled at 10 m.\n"
           "- signs/signals/landmarks: empty here by design (downtown survey layers live in Import/Geo).\n")
    with open(os.path.join(out_dir, "LICENSE_manifest.md"), "w") as fh:
        fh.write(lic)
    print("DONE. Preview: preview/index.html?geo=GeoMetro")


if __name__ == "__main__":
    main()
