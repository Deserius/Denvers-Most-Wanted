# -*- coding: utf-8 -*-
"""
RealDenver - wide-map streaming geo generator (Patch AL).

Builds Import/GeoWide/ from the existing tiles:
  * Import/Geo      (downtown survey/lidar tile - highest priority in its bbox)
  * Import/GeoMetro (full-metro OSM tile: Golden..Aurora, C-470..144th)
  * DIA layer from an Overpass dump (/tmp/dia_overpass.json if present):
    runways/taxiways/aprons + airport buildings + highways east of the
    GeoMetro east edge (-104.62) so Denver Intl is fully included.

Output (same record schema the preview builders already consume):
  tiles/{buildings,roads,sidewalks,trees,parks,streams}_{ix}_{iy}.json.gz
      2000 m tiles keyed by floor(e/2000),floor(n/2000); the preview loads the
      3x3 tiles around the player and streams more as you travel.
  index.json        tile counts + wide bounds
  landmarks_wide.json  downtown landmarks + wide curated landmarks (incl. DIA)
  major_roads.json  decimated arterial/highway polylines for the overview map
  airport.json      DIA runways / taxiways / aprons for the airfield builder

Wide bounds (game E/N metres, origin -104.9998/39.74725 as in Import/Geo):
  west  E_MIN -24000  (Golden / C-470 west segment, just west of the beltway)
  east  E_MAX  42000  (past DIA's east runway/property line, E-470 corridor)
  south N_MIN -19500  (just south of C-470)
  north N_MAX  18500  (north of 120th Ave, covering DIA's north runways)

Terrain elevations are NOT regenerated: the preview samples the GeoMetro
terrarium grid and clamps at its edges (the east extension is flat plains).

Usage:
  python3 Import/tools/gen_geowide.py [--dia /tmp/dia_overpass.json] [--out Import/GeoWide]
"""
import argparse
import gzip
import resource
import json
import math
import os
from collections import OrderedDict

LON0 = -104.9998
LAT0 = 39.74725
E_PER_DEG = 85590.88915535544
N_PER_DEG = 110540.0

E_MIN, E_MAX = -24000, 42000
N_MIN, N_MAX = -19500, 18500
TILE = 2000
# Downtown survey tile bbox (+ margin): GeoMetro records inside are superseded by Geo.
CORE_SKIP = (-2650, -2150, 2250, 1950)  # eMin, nMin, eMax, nMax


def lonlat_to_en(lon, lat):
    return [round((lon - LON0) * E_PER_DEG, 2), round((lat - LAT0) * N_PER_DEG, 2)]


def iter_json_array(path):
    """Yield records from a top-level JSON array without materialising it all."""
    with open(path, "rb") as fh:
        text = fh.read().decode("utf-8")
    dec = json.JSONDecoder()
    idx = text.find("[") + 1
    n = len(text)
    while True:
        while idx < n and text[idx] in " \n\r\t,":
            idx += 1
        if idx >= n or text[idx] == "]":
            break
        obj, idx = dec.raw_decode(text, idx)
        yield obj


class TileWriter(object):
    """Lazy gzip JSON-array writers per (layer, ix, iy), LRU-capped handles."""

    def __init__(self, out_dir):
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (16384, resource.getrlimit(resource.RLIMIT_NOFILE)[1]))
        except Exception:
            pass
        self.evicted_keys = set()
        self.dir = os.path.join(out_dir, "tiles")
        os.makedirs(self.dir, exist_ok=True)
        self.handles = OrderedDict()
        self.counts = {}   # (layer,ix,iy) -> n
        self.totals = {}

    def _open(self, key):
        layer, ix, iy = key
        if key in self.handles:
            self.handles.move_to_end(key)
            return self.handles[key]
        if len(self.handles) >= 4096:
            k0, fh0 = self.handles.popitem(last=False)
            self.evicted_keys.add(k0)
            fh0.close()
        path = os.path.join(self.dir, "%s_%d_%d.json.gz" % (layer, ix, iy))
        existed = key in self.counts
        fh = gzip.open(path, "at", compresslevel=6) if existed else gzip.open(path, "wt", compresslevel=6)
        if not existed:
            fh.write("[")
            self.counts[key] = 0
        self.handles[key] = fh
        return fh

    def write(self, layer, ix, iy, rec):
        key = (layer, ix, iy)
        fh = self._open(key)
        if self.counts[key]:
            fh.write(",")
        json.dump(rec, fh, separators=(",", ":"))
        self.counts[key] += 1
        self.totals[layer] = self.totals.get(layer, 0) + 1

    def close(self):
        open_keys = set(self.handles.keys())
        for fh in list(self.handles.values()):
            fh.write("]")
            fh.close()
        self.handles.clear()
        # Files evicted mid-array by the LRU cap still need their closing
        # bracket: append it as a continuation gzip member (decompressors
        # concatenate members, yielding one valid JSON array).
        for (layer, ix, iy) in self.counts:
            if (layer, ix, iy) in open_keys:
                continue
            path = os.path.join(self.dir, "%s_%d_%d.json.gz" % (layer, ix, iy))
            with gzip.open(path, "at", compresslevel=6) as fh:
                fh.write("]")


def decimate(pts, min_dist):
    if len(pts) < 3:
        return pts
    out = [pts[0]]
    md2 = min_dist * min_dist
    for p in pts[1:-1]:
        q = out[-1]
        if (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= md2:
            out.append(p)
    if pts[-1] != out[-1]:
        out.append(pts[-1])
    return out


def centroid(pts):
    return (sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts))


def clip_pts(pts, pad=800):
    """Keep the longest contiguous run of points inside the wide bounds."""
    best, cur = [], []
    for p in pts:
        if E_MIN - pad <= p[0] <= E_MAX + pad and N_MIN - pad <= p[1] <= N_MAX + pad:
            cur.append(p)
        else:
            if len(cur) > len(best):
                best = cur
            cur = []
    if len(cur) > len(best):
        best = cur
    return best


def bbox(pts):
    es = [p[0] for p in pts]
    ns = [p[1] for p in pts]
    return min(es), min(ns), max(es), max(ns)


def in_core_skip(e, n, pad=0):
    return CORE_SKIP[0] - pad <= e <= CORE_SKIP[2] + pad and CORE_SKIP[1] - pad <= n <= CORE_SKIP[3] + pad


def bbox_in_core(bb):
    return bb[0] >= CORE_SKIP[0] and bb[1] >= CORE_SKIP[1] and bb[2] <= CORE_SKIP[2] and bb[3] <= CORE_SKIP[3]


def tiles_for_bbox(bb, inflate=0):
    ix0 = int(math.floor((bb[0] - inflate) / TILE))
    ix1 = int(math.floor((bb[2] + inflate) / TILE))
    iy0 = int(math.floor((bb[1] - inflate) / TILE))
    iy1 = int(math.floor((bb[3] + inflate) / TILE))
    for ix in range(ix0, ix1 + 1):
        for iy in range(iy0, iy1 + 1):
            yield ix, iy


def tile_of(e, n):
    return int(math.floor(e / TILE)), int(math.floor(n / TILE))


def inside_wide(e, n, pad=0):
    return E_MIN - pad <= e <= E_MAX + pad and N_MIN - pad <= n <= N_MAX + pad


DIA_ROAD_STYLE = {
    "motorway": ("Interstate-Urban", 26, 65), "trunk": ("Arterial", 22, 55),
    "primary": ("Arterial", 20, 45), "secondary": ("Collector", 16, 35),
    "tertiary": ("Collector", 13, 30), "residential": ("Local-Urban", 9, 25),
    "unclassified": ("Local-Urban", 9, 30), "living_street": ("Local-Urban", 7, 15),
    "service": ("Local-Urban", 8, 15),
}


def parse_height_m(tags):
    h = tags.get("height")
    if h:
        try:
            return max(2.5, min(150.0, float(str(h).replace("m", "").strip())))
        except ValueError:
            pass
    lv = tags.get("building:levels")
    if lv:
        try:
            return max(2.5, min(150.0, float(lv) * 3.1))
        except ValueError:
            pass
    t = tags.get("building", "")
    if t in ("terminal", "airport_terminal"):
        return 28.0
    if t in ("hangar",):
        return 12.0
    if t in ("house", "residential", "detached", "bungalow", "cabin", "hut"):
        return 5.5
    if t in ("church", "chapel", "temple"):
        return 12.0
    if t in ("school", "kindergarten"):
        return 7.0
    return 4.5


def stitch_rings(member_geoms):
    """Greedy stitch of way geometries into closed rings (lon/lat pairs)."""
    chains = []
    for g in member_geoms:
        if g and len(g) >= 2:
            chains.append([tuple(p) for p in g])
    rings = []
    while chains:
        cur = chains.pop()
        grew = True
        while grew and cur[0] != cur[-1]:
            grew = False
            for i, c in enumerate(chains):
                if c[0] == cur[-1]:
                    cur = cur + c[1:]
                    chains.pop(i)
                    grew = True
                    break
                if c[-1] == cur[-1]:
                    cur = cur + list(reversed(c))[1:]
                    chains.pop(i)
                    grew = True
                    break
                if c[-1] == cur[0]:
                    cur = c[:-1] + cur
                    chains.pop(i)
                    grew = True
                    break
                if c[0] == cur[0]:
                    cur = list(reversed(c))[:-1] + cur
                    chains.pop(i)
                    grew = True
                    break
        if len(cur) >= 4:
            rings.append(cur)
    return rings


def main():
    here = os.path.dirname(os.path.abspath(__file__))          # .../Import/tools
    import_dir = os.path.normpath(os.path.join(here, ".."))    # .../Import
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(import_dir, "GeoWide"))
    ap.add_argument("--dia", default="/tmp/dia_overpass.json")
    args = ap.parse_args()
    out_dir = args.out
    os.makedirs(out_dir, exist_ok=True)
    W = TileWriter(out_dir)
    major = []
    seen_road_ids = set()
    next_dia_id = [9000000]

    def is_major(rec):
        name = (rec.get("name") or "").upper()
        if (rec.get("width_m") or 0) >= 18:
            return True
        fc = rec.get("funclass") or ""
        if "Interstate" in fc:
            return True
        return any(k in name for k in ("INTERSTATE", "I-25", "I-70", "I-76", "I-225", "I-270",
                                       "C-470", "E-470", "HWY", "BLVD", "PKWY")) and (rec.get("width_m") or 0) >= 13

    seen_bldg_centroids = set()

    def process(layer, rec, source):
        # returns True if written somewhere
        if layer == "buildings":
            ring = rec.get("ring") or []
            if len(ring) < 3:
                return False
            _bb = bbox(ring)
            if _bb[2] - _bb[0] > 1500 or _bb[3] - _bb[1] > 1500:
                return False  # e.g. airport-boundary rings mis-tagged as buildings
            ce, cn = centroid(ring)
            _ck = (round(ce / 4), round(cn / 4))
            if source == "dia" and _ck in seen_bldg_centroids:
                return False  # already covered by the GeoMetro tile
            seen_bldg_centroids.add(_ck)
            if not inside_wide(ce, cn):
                return False
            if source == "metro" and in_core_skip(ce, cn):
                return False
            rec = dict(rec)
            rec["ring"] = decimate(ring, 1.0)
            ix, iy = tile_of(ce, cn)
            W.write(layer, ix, iy, rec)
            return True
        if layer == "trees":
            e, n = rec.get("e"), rec.get("n")
            if e is None or not inside_wide(e, n):
                return False
            if source == "metro" and in_core_skip(e, n):
                return False
            ix, iy = tile_of(e, n)
            W.write(layer, ix, iy, rec)
            return True
        if layer == "parks":
            ring = rec.get("ring") or []
            if len(ring) < 3:
                return False
            ce, cn = centroid(ring)
            if not inside_wide(ce, cn, 500):
                return False
            if source == "metro" and in_core_skip(ce, cn):
                return False
            rec = dict(rec)
            rec["ring"] = decimate(ring, 5.0)
            ix, iy = tile_of(ce, cn)
            W.write(layer, ix, iy, rec)
            return True
        if layer == "roads":
            pts = rec.get("pts") or []
            if len(pts) < 2:
                return False
            bb = bbox(pts)
            if bb[2] < E_MIN or bb[0] > E_MAX or bb[3] < N_MIN or bb[1] > N_MAX:
                return False
            if source == "metro" and bbox_in_core(bb):
                return False
            rec = dict(rec)
            rec["pts"] = decimate(clip_pts(pts), 3.0)
            if len(rec["pts"]) < 2:
                return False
            bb = bbox(rec["pts"])
            for ix, iy in tiles_for_bbox(bb, 60):
                W.write(layer, ix, iy, rec)
            if rec.get("id") is not None:
                seen_road_ids.add(rec["id"])
            if is_major(rec):
                major.append({"pts": decimate(rec["pts"], 150), "width_m": rec.get("width_m", 9),
                              "name": rec.get("name", ""), "func": rec.get("funclass", "")})
            return True
        if layer == "sidewalks":
            pts = rec.get("pts") or []
            if len(pts) < 2:
                return False
            bb = bbox(pts)
            if bb[2] < E_MIN or bb[0] > E_MAX or bb[3] < N_MIN or bb[1] > N_MAX:
                return False
            if source == "metro" and bbox_in_core(bb):
                return False
            rec = dict(rec)
            rec["pts"] = decimate(clip_pts(pts), 3.0)
            if len(rec["pts"]) < 2:
                return False
            bb = bbox(rec["pts"])
            for ix, iy in tiles_for_bbox(bb, 20):
                W.write(layer, ix, iy, rec)
            return True
        if layer == "streams":
            pts = rec.get("pts") or []
            if len(pts) < 2:
                return False
            bb = bbox(pts)
            if bb[2] < E_MIN or bb[0] > E_MAX or bb[3] < N_MIN or bb[1] > N_MAX:
                return False
            if source == "metro" and bbox_in_core(bb):
                return False
            rec = dict(rec)
            rec["pts"] = decimate(clip_pts(pts), 10.0)
            if len(rec["pts"]) < 2:
                return False
            bb = bbox(rec["pts"])
            for ix, iy in tiles_for_bbox(bb, 20):
                W.write(layer, ix, iy, rec)
            return True
        return False

    # --- main layers: Geo (survey) first, then GeoMetro (OSM) everywhere else ---
    layers = ["buildings", "roads", "sidewalks", "trees", "parks", "streams"]
    for layer in layers:
        for source, sub in (("geo", "Geo"), ("metro", "GeoMetro")):
            path = os.path.join(import_dir, sub, layer + ".json")
            if not os.path.exists(path):
                continue
            print("streaming %s/%s.json ..." % (sub, layer), flush=True)
            n = 0
            for rec in iter_json_array(path):
                if process(layer, rec, source):
                    n += 1
            print("  kept %d" % n, flush=True)

    # --- DIA layer from Overpass ---
    airport = {"runways": [], "taxiways": [], "aprons": []}
    dia_landmark = None
    if os.path.exists(args.dia):
        print("processing DIA Overpass dump ...", flush=True)
        with open(args.dia) as fh:
            dia = json.load(fh)
        for el in dia.get("elements", []):
            tags = el.get("tags") or {}
            et = el.get("type")
            if et == "way" and tags.get("aeroway") == "runway":
                pts = [lonlat_to_en(g["lon"], g["lat"]) for g in el.get("geometry", [])]
                if len(pts) < 2:
                    continue
                ref = tags.get("ref", "")
                _rl = math.hypot(pts[-1][0] - pts[0][0], pts[-1][1] - pts[0][1])
                if not (len(ref) >= 2 and ref[:2].isdigit()) or _rl < 2000:
                    continue
                width = 45.7 if any(r in ref for r in ("17L", "17R", "18")) else 30.5
                try:
                    width = float(tags.get("width", width))
                except ValueError:
                    pass
                airport["runways"].append({"name": ref or tags.get("name", ""), "pts": pts, "width_m": width})
                major.append({"pts": decimate(pts, 150), "width_m": width,
                              "name": "RUNWAY " + ref, "func": "Airport"})
            elif et == "way" and tags.get("aeroway") == "taxiway":
                pts = [lonlat_to_en(g["lon"], g["lat"]) for g in el.get("geometry", [])]
                if len(pts) < 2:
                    continue
                try:
                    width = float(tags.get("width", 23))
                except ValueError:
                    width = 23
                airport["taxiways"].append({"name": tags.get("ref", ""), "pts": pts, "width_m": width})
            elif et == "way" and tags.get("aeroway") == "apron":
                ring = [lonlat_to_en(g["lon"], g["lat"]) for g in el.get("geometry", [])]
                if len(ring) >= 3:
                    airport["aprons"].append({"ring": ring})
            elif et == "node" and tags.get("aeroway") == "aerodrome":
                if dia_landmark is None or tags.get("ref") == "DEN":
                    e, n = lonlat_to_en(el["lon"], el["lat"])
                    dia_landmark = {"name": "Denver Intl Airport (DIA)", "e": e, "n": n,
                                    "year": "1995", "arch": None, "base_m": None, "curated": True}
            # highway ways east of the GeoMetro edge (not already seen)
            if et == "way" and tags.get("highway") and el.get("id") not in seen_road_ids:
                hwy = tags["highway"]
                base = hwy[:-5] if hwy.endswith("_link") else hwy
                fc, width, speed = DIA_ROAD_STYLE.get(base, ("Local-Urban", 9, 25))
                if tags.get("lanes"):
                    try:
                        width = max(6, min(40, int(tags["lanes"]) * 3.4))
                    except ValueError:
                        pass
                pts = [lonlat_to_en(g["lon"], g["lat"]) for g in el.get("geometry", [])]
                if len(pts) >= 2 and max(p[0] for p in pts) > 32000:
                    process("roads", {"id": el["id"], "pts": pts,
                                      "name": (tags.get("name") or "").upper(),
                                      "oneway": tags.get("oneway") in ("yes", "true", "1", "-1"),
                                      "speed": speed, "funclass": fc, "median": False,
                                      "width_m": width, "fz": 0, "tz": 0}, "dia")
            # buildings (ways + terminal/aerodrome ways)
            if et == "way" and ("building" in tags or tags.get("aeroway") == "terminal"):
                ring = [lonlat_to_en(g["lon"], g["lat"]) for g in el.get("geometry", [])]
                if len(ring) >= 3:
                    if ring[0] != ring[-1]:
                        ring = ring + [ring[0]]
                    if tags.get("building") not in ("no", "") or tags.get("aeroway") == "terminal":
                        next_dia_id[0] += 1
                        process("buildings", {"id": next_dia_id[0], "ring": ring,
                                              "height_m": round(parse_height_m(tags), 2),
                                              "base_m": None,
                                              "type": tags.get("building") or tags.get("aeroway") or "terminal",
                                              "base_source": "osm-dia"}, "dia")
            # building relations (terminal/concourses): stitch outer rings
            if et == "relation" and ("building" in tags or tags.get("type") == "multipolygon"):
                geoms = []
                for m in el.get("members", []):
                    if m.get("role") in ("outer", "", None) and m.get("geometry"):
                        geoms.append([(g["lon"], g["lat"]) for g in m["geometry"]])
                for ring_ll in stitch_rings(geoms):
                    ring = [lonlat_to_en(lon, lat) for lon, lat in ring_ll]
                    if len(ring) >= 4:
                        if ring[0] != ring[-1]:
                            ring = ring + [ring[0]]
                        next_dia_id[0] += 1
                        process("buildings", {"id": next_dia_id[0], "ring": ring,
                                              "height_m": round(parse_height_m(tags), 2),
                                              "base_m": None,
                                              "type": tags.get("building") or "terminal",
                                              "base_source": "osm-dia"}, "dia")
        print("  DIA: runways=%d taxiways=%d aprons=%d" %
              (len(airport["runways"]), len(airport["taxiways"]), len(airport["aprons"])), flush=True)

    W.close()
    # Normalize any LRU-evicted files to a single gzip member (browsers reject
    # multi-member gzip streams in DecompressionStream).
    for (layer, ix, iy) in sorted(W.evicted_keys):
        path = os.path.join(W.dir, "%s_%d_%d.json.gz" % (layer, ix, iy))
        with gzip.open(path, "rt") as fh:
            _data = fh.read()
        with gzip.open(path, "wt", compresslevel=6) as fh:
            fh.write(_data)
    if W.evicted_keys:
        print("normalized %d evicted tile files to single-member gzip" % len(W.evicted_keys))

    # --- index ---
    tiles = {}
    for (layer, ix, iy), cnt in W.counts.items():
        k = "%d,%d" % (ix, iy)
        tiles.setdefault(k, {})[layer] = cnt
    index = {
        "tile_m": TILE,
        "bounds": {"eMin": E_MIN, "eMax": E_MAX, "nMin": N_MIN, "nMax": N_MAX},
        "lonlat_bounds": {"west": LON0 + E_MIN / E_PER_DEG, "east": LON0 + E_MAX / E_PER_DEG,
                          "south": LAT0 + N_MIN / N_PER_DEG, "north": LAT0 + N_MAX / N_PER_DEG},
        "note": "120th Ave north / C-470 south+west / E-470 east incl. DIA; terrain sampled from ../GeoMetro (clamped at edges).",
        "tiles": tiles,
        "totals": W.totals,
    }
    with open(os.path.join(out_dir, "index.json"), "w") as fh:
        json.dump(index, fh, indent=1)

    # --- landmarks: downtown survey list + wide curated places ---
    landmarks = []
    geo_lm = os.path.join(import_dir, "Geo", "landmarks.json")
    if os.path.exists(geo_lm):
        with open(geo_lm) as fh:
            landmarks.extend(json.load(fh))
    WIDE_LANDMARKS = [
        ("Denver Intl Airport (DIA)", 39.8561, -104.6737),
        ("DIA Control Tower", 39.8509, -104.6580),
        ("Coors Field", 39.7559, -104.9943),
        ("Ball Arena", 39.7486, -105.0077),
        ("Empower Field at Mile High", 39.7440, -105.0245),
        ("Colorado State Capitol", 39.7392, -104.9844),
        ("Union Station", 39.7526, -104.9993),
        ("Red Rocks Amphitheatre", 39.6654, -105.2053),
        ("Coors Brewery — Golden", 39.7553, -105.2218),
        ("Denver Zoo", 39.7759, -104.9484),
        ("Denver Museum of Nature & Science", 39.7315, -104.9482),
        ("Wings Over the Rockies", 39.7762, -104.8840),
        ("Buckley Space Force Base", 39.7010, -104.7510),
        ("Anschutz Medical Campus", 39.7438, -104.8443),
        ("University of Denver", 39.6783, -104.9632),
        ("Denver Botanic Gardens", 39.7339, -104.9606),
        ("Chatfield Reservoir", 39.5510, -105.0620),
        ("Standley Lake", 39.8110, -105.0910),
        ("Barr Lake State Park", 39.9410, -104.7510),
        ("Aurora Municipal Center", 39.7271, -104.8317),
        ("Littleton", 39.6133, -105.0167),
        ("Lakewood", 39.7047, -105.0814),
        ("Golden", 39.7555, -105.2211),
        ("Thornton", 39.8688, -104.9719),
        ("Westminster", 39.8364, -105.0373),
        ("Arvada", 39.8028, -105.0874),
        ("Broomfield", 39.9205, -105.0867),
        ("Centennial", 39.5805, -104.8722),
        ("Highlands Ranch", 39.5464, -104.9566),
        ("Parker", 39.5186, -104.7614),
        ("Northfield / Stapleton", 39.8050, -104.8890),
    ]
    for name, lat, lon in WIDE_LANDMARKS:
        e, n = lonlat_to_en(lon, lat)
        if inside_wide(e, n, 2000):
            landmarks.append({"name": name, "e": e, "n": n, "year": None, "arch": None,
                              "base_m": None, "curated": True})
    if dia_landmark and not any(l.get("name") == dia_landmark["name"] for l in landmarks):
        landmarks.append(dia_landmark)
    with open(os.path.join(out_dir, "landmarks_wide.json"), "w") as fh:
        json.dump(landmarks, fh, separators=(",", ":"))

    with open(os.path.join(out_dir, "major_roads.json"), "w") as fh:
        json.dump(major, fh, separators=(",", ":"))
    with open(os.path.join(out_dir, "airport.json"), "w") as fh:
        json.dump(airport, fh, separators=(",", ":"))

    meta = {
        "origin_lon": LON0, "origin_lat": LAT0,
        "bounds": {"west_lon": LON0 + E_MIN / E_PER_DEG, "east_lon": LON0 + E_MAX / E_PER_DEG,
                   "south_lat": LAT0 + N_MIN / N_PER_DEG, "north_lat": LAT0 + N_MAX / N_PER_DEG},
        "note": "Wide streaming tile set (Patch AL). Terrain: ../GeoMetro/terrain_2m (edge-clamped east). "
                "Sources: Denver Open Data (Geo) + OpenStreetMap via GeoMetro + DIA Overpass (ODbL).",
    }
    with open(os.path.join(out_dir, "meta.json"), "w") as fh:
        json.dump(meta, fh, indent=1)

    print("DONE totals:", W.totals)
    print("tiles:", len(tiles), "major_roads:", len(major), "landmarks:", len(landmarks))


if __name__ == "__main__":
    main()
