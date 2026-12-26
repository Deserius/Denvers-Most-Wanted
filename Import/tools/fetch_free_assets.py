# -*- coding: utf-8 -*-
"""
RealDenver - free (CC0) asset acquisition pipeline.

Downloads a curated set of CC0 assets from Poly Haven (official API) and
ambientCG (direct ZIP endpoint) into Import/FreeAssets/, organised by
category, and writes:
    Import/FreeAssets/manifest.json   (machine-readable catalog)
    Import/FreeAssets/LICENSES.md     (human-readable license record)

Licenses: Poly Haven and ambientCG assets are CC0 1.0. No attribution is
required, but every asset keeps full source/license provenance in the
manifest anyway. Fab assets are intentionally NOT handled here: they
require an Epic Games account download and per-listing license checks
(see Import/FreeAssets/README.md).

Usage:
    python3 Import/tools/fetch_free_assets.py [--only textures|hdri|models|ambient]

Safe to re-run: already-downloaded files are skipped. Originals are never
overwritten. A global byte budget caps total download size per run.
"""

import hashlib
import io
import json
import os
import sys
import urllib.parse
import urllib.request
import zipfile
from datetime import datetime, timezone

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
OUT = os.path.join(ROOT, "Import", "FreeAssets")
PH_API = "https://api.polyhaven.com"
UA = {"User-Agent": "RealDenver-AssetPipeline/1.0"}
MAX_FILE_MB = 30
MAX_TOTAL_MB = 60  # per-run download budget (protects sandbox disk/snapshot)
MAPS = ["Diffuse", "nor_gl", "nor_dx", "Rough", "Displacement", "AO", "ARM"]
MAP_TOKEN = {"Diffuse": "diffuse", "nor_gl": "normal", "Rough": "roughness",
             "nor_dx": "normal_dx", "Displacement": "displacement", "AO": "ao", "ARM": "arm"}

state = {"bytes": 0, "assets": [], "failures": []}


def http_get(url, timeout=120):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def _md5_of(path):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def download(url, dest):
    """Stream url -> dest in 1 MB chunks (never holds a whole file in RAM).
    Returns dict(file,size,md5,skipped). Skips existing files."""
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    if os.path.exists(dest) and os.path.getsize(dest) > 0:
        return {"file": dest, "size": os.path.getsize(dest), "md5": _md5_of(dest), "skipped": True}
    hasher = hashlib.md5()
    written = 0
    tmp = dest + ".part"
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=120) as r, open(tmp, "wb") as fh:
            while True:
                chunk = r.read(1024 * 1024)
                if not chunk:
                    break
                written += len(chunk)
                if written > MAX_FILE_MB * 1024 * 1024:
                    raise ValueError("file too large: >%.0f MB" % MAX_FILE_MB)
                if state["bytes"] + written > MAX_TOTAL_MB * 1024 * 1024:
                    raise RuntimeError("download budget %.0f MB reached" % MAX_TOTAL_MB)
                hasher.update(chunk)
                fh.write(chunk)
    except BaseException:
        if os.path.exists(tmp):
            os.remove(tmp)
        raise
    os.rename(tmp, dest)
    state["bytes"] += written
    return {"file": dest, "size": written, "md5": hasher.hexdigest(), "skipped": False}


def rel(path):
    return os.path.relpath(path, ROOT).replace(os.sep, "/")


def walk_entries(node, trail=()):
    """Yield (trail_tuple, entry_dict) for every dict containing a 'url'."""
    if isinstance(node, dict):
        if "url" in node:
            yield trail, node
        for k, v in node.items():
            yield from walk_entries(v, trail + (str(k),))
    elif isinstance(node, list):
        for i, v in enumerate(node):
            yield from walk_entries(v, trail + (str(i),))


def ph_first_ok(candidates):
    """Return (asset_id, files_json) for the first candidate that exists."""
    for aid in candidates:
        try:
            data = json.loads(http_get("%s/files/%s" % (PH_API, aid), timeout=30))
            return aid, data
        except Exception:
            continue
    return None, None


def ph_texture_set(slot):
    aid, files = ph_first_ok(slot["ids"])
    if not aid:
        raise RuntimeError("no PolyHaven texture found for %s" % slot["ids"])
    lower = {k.lower(): k for k in files.keys()}
    got = []
    for wm in MAPS:
        node = files.get(lower.get(wm.lower(), wm))
        if not isinstance(node, dict):
            continue
        picked = None
        for res in slot["res"]:
            sub = node.get(res)
            if not isinstance(sub, dict):
                continue
            for fmt in ("jpg", "png"):
                e = sub.get(fmt)
                if isinstance(e, dict) and e.get("url"):
                    picked = (res, fmt, e)
                    break
            if picked:
                break
        if not picked:
            continue
        res, fmt, e = picked
        fname = "%s_%s_%s.%s" % (aid, MAP_TOKEN.get(wm, wm.lower()), res, fmt)
        dest = os.path.join(OUT, slot["dest"], aid, fname)
        info = download(e["url"], dest)
        got.append({"map": wm, "resolution": res, "format": fmt, "source_url": e["url"],
                    "file": rel(dest), "size": info["size"], "md5": info["md5"] or e.get("md5")})
    if not got:
        raise RuntimeError("no downloadable maps for %s" % aid)
    return aid, got


def ph_hdri(slot):
    aid, files = ph_first_ok(slot["ids"])
    if not aid:
        raise RuntimeError("no PolyHaven HDRI found for %s" % slot["ids"])
    cands = []
    for trail, e in walk_entries(files):
        url = e.get("url", "")
        if url.endswith(".hdr") or url.endswith(".exr"):
            res = next((t for t in trail if t in ("1k", "2k", "4k", "8k")), None)
            if res in slot["res"]:
                cands.append((slot["res"].index(res), url, res, e))
    if not cands:
        raise RuntimeError("no hdr/exr file for %s" % aid)
    cands.sort(key=lambda c: c[0])
    _, url, res, e = cands[0]
    ext = ".hdr" if url.endswith(".hdr") else ".exr"
    dest = os.path.join(OUT, slot["dest"], aid + ext)
    info = download(url, dest)
    return aid, [{"map": "HDRI", "resolution": res, "format": ext[1:], "source_url": url,
                  "file": rel(dest), "size": info["size"], "md5": info["md5"] or e.get("md5")}]


def ph_model(slot):
    """Poly Haven models: download the .gltf JSON plus every texture it
    references (URIs are relative, e.g. 'textures/foo_diff_1k.jpg'), giving a
    self-contained glTF package that Unreal's glTF importer can consume."""
    aid, files = ph_first_ok(slot["ids"])
    if not aid:
        raise RuntimeError("no PolyHaven model found for %s" % slot["ids"])
    want_res = slot.get("res", ["1k", "2k", "4k"])
    cands = []
    for trail, e in walk_entries(files):
        url = e.get("url", "")
        if not url.endswith(".gltf"):
            continue
        res = next((t for t in trail if t in ("1k", "2k", "4k", "8k")), None)
        if res in want_res:
            cands.append((want_res.index(res), url, res))
    if not cands:
        raise RuntimeError("no .gltf download for %s" % aid)
    cands.sort()
    _, url, res = cands[0]
    dest_dir = os.path.join(OUT, slot["dest"], aid)
    os.makedirs(dest_dir, exist_ok=True)
    gltf_path = os.path.join(dest_dir, "%s_%s.gltf" % (aid, res))
    info = download(url, gltf_path)
    out_files = [{"map": "model", "resolution": res, "format": "gltf",
                  "source_url": url, "file": rel(gltf_path),
                  "size": info["size"], "md5": info["md5"]}]
    with open(gltf_path, "r", encoding="utf-8") as fh:
        gltf = json.load(fh)
    base = url.rsplit("/", 1)[0] + "/"
    # The glTF references textures by relative name, but the live files sit
    # under Models/jpg/<res>/... -- resolve through the API's own URL index.
    url_by_name = {}
    for _trail, _e in walk_entries(files):
        _u = _e.get("url", "")
        if _u:
            url_by_name.setdefault(_u.rsplit("/", 1)[-1], _u)
    for img in gltf.get("images", []):
        uri = img.get("uri", "")
        if not uri or uri.startswith("data:"):
            continue
        tex_name = os.path.basename(urllib.parse.urlparse(uri).path)
        tex_url = url_by_name.get(tex_name)
        if not tex_url:
            tex_url = uri if uri.startswith("http") else urllib.parse.urljoin(base, uri)
        tex_path = os.path.join(dest_dir, "textures", tex_name)
        tinfo = download(tex_url, tex_path)
        out_files.append({"map": "model_texture", "resolution": res,
                          "format": tex_name.rsplit(".", 1)[-1] if "." in tex_name else "",
                          "source_url": tex_url, "file": rel(tex_path),
                          "size": tinfo["size"], "md5": tinfo["md5"]})
    _h = hashlib.sha256()
    with open(gltf_path, "rb") as _fh:
        for _chunk in iter(lambda: _fh.read(1 << 20), b""):
            _h.update(_chunk)
    return aid, out_files, _h.hexdigest()

def ambient_zip(slot):
    aid = slot["ids"][0]
    url = "https://ambientcg.com/get?file=%s_%s-JPG.zip" % (aid, slot["res"][0])
    dest_dir = os.path.join(OUT, slot["dest"], aid)
    os.makedirs(dest_dir, exist_ok=True)
    # Already extracted on a previous run? The source zip is deleted after
    # extraction, so re-downloading would waste the byte budget.
    existing = sorted(f for f in os.listdir(dest_dir)
                      if f.startswith(aid) and f.lower().endswith((".jpg", ".jpeg", ".png")))
    if len(existing) >= 4:
        extracted = []
        for fname in existing:
            target = os.path.join(dest_dir, fname)
            extracted.append({"map": "texture", "resolution": slot["res"][0],
                              "format": fname.rsplit(".", 1)[-1].lower(),
                              "source_url": url, "file": rel(target),
                              "size": os.path.getsize(target), "md5": _md5_of(target)})
        return aid, extracted, None
    zip_path = os.path.join(dest_dir, aid + "_source.zip")
    download(url, zip_path)
    _h = hashlib.sha256()
    with open(zip_path, "rb") as _fh:
        for _chunk in iter(lambda: _fh.read(1 << 20), b""):
            _h.update(_chunk)
    sha = _h.hexdigest()
    extracted = []
    with zipfile.ZipFile(zip_path) as zf:
        for name in zf.namelist():
            if name.endswith("/") or not name.lower().endswith((".jpg", ".jpeg", ".png")):
                continue
            target = os.path.join(dest_dir, os.path.basename(name))
            if not os.path.exists(target):
                with open(target, "wb") as fh:
                    fh.write(zf.read(name))
            extracted.append({"map": "texture", "resolution": slot["res"][0], "format": "jpg",
                              "source_url": url, "file": rel(target),
                              "size": os.path.getsize(target), "md5": None})
    os.remove(zip_path)
    if not extracted:
        raise RuntimeError("ambientCG zip for %s had no images" % aid)
    return aid, extracted, sha


TEXTURE_SLOTS = [
    {"key": "asphalt_hero", "ids": ["asphalt_01"], "res": ["2k"],
     "dest": "Textures/Asphalt", "material_set": "M_AsphaltHero",
     "notes": "Hero road asphalt. 1k diffuse copy also wired into the browser preview roads."},
    {"key": "asphalt_worn", "ids": ["asphalt_02", "asphalt_03"], "res": ["1k", "2k"],
     "dest": "Textures/Asphalt", "material_set": "M_AsphaltWorn", "notes": "Worn/older asphalt variant for residential + alleys."},
    {"key": "concrete", "ids": ["brushed_concrete", "anti_slip_concrete"], "res": ["2k", "1k"],
     "dest": "Textures/Concrete", "material_set": "M_Concrete", "notes": "Sidewalks, curbs, plazas. 1k diffuse also wired into the browser preview sidewalks."},
    {"key": "brick_pavement", "ids": ["brick_pavement_02", "brick_pavement"], "res": ["2k", "1k"],
     "dest": "Textures/Pavement", "material_set": "M_BrickPavement", "notes": "Brick pavers for LoDo/Capitol Hill sidewalks and plazas."},
    {"key": "brick_wall", "ids": ["brick_wall_001", "brown_brick_02", "brick_wall_02"], "res": ["1k", "2k"],
     "dest": "Textures/Brick", "material_set": "M_BrickWall", "notes": "Historic brick facades (LoDo warehouses, Capitol Hill)."},
    {"key": "gravel_ground", "ids": ["bicolour_gravel"], "res": ["1k", "2k"],
     "dest": "Textures/Ground", "material_set": "M_GravelGround", "notes": "Dirt/gravel shoulders, lots, open ground."},
    {"key": "metal_sheet", "ids": ["box_profile_metal_sheet"], "res": ["1k", "2k"],
     "dest": "Textures/Metal", "material_set": "M_MetalSheet", "notes": "Industrial roofing/cladding (RiNo warehouses)."},
]

HDRI_SLOTS = [
    {"key": "sky_day", "ids": ["kloppenheim_06_puresky", "kloppenheim_02_puresky", "hausdorf_clear_sky"],
     "res": ["2k", "1k"], "dest": "HDRI", "material_set": "SkyLight_Cubemap",
     "notes": "Clear blue Colorado daytime sky for the SkyLight cubemap (assign in editor, see README)."},
    {"key": "sky_sunset", "ids": ["highway_bridge_sunset", "belfast_sunset_puresky", "industrial_sunset_02_puresky"],
     "res": ["1k", "2k"], "dest": "HDRI", "material_set": "SkyLight_Cubemap_Sunset",
     "notes": "Golden-hour sky reference."},
]

MODEL_SLOTS = [
    {"key": "fire_hydrant", "ids": ["fire_hydrant"], "dest": "Models/StreetProps", "material_set": "SM_FireHydrant", "notes": "Street prop (instanced placement at corners in importer phase 2)."},
    {"key": "road_barrier", "ids": ["concrete_road_barrier", "concrete_road_barrier_02"], "dest": "Models/StreetProps", "material_set": "SM_ConcreteBarrier", "notes": "Concrete road barrier."},
    {"key": "bench", "ids": ["painted_wooden_bench"], "dest": "Models/StreetProps", "material_set": "SM_Bench", "notes": "Park bench."},
    {"key": "street_seating", "ids": ["modular_street_seating"], "dest": "Models/StreetProps", "material_set": "SM_StreetSeating", "notes": "Modular street seating blocks."},
    {"key": "power_poles", "ids": ["modular_electricity_poles"], "dest": "Models/UrbanInfrastructure", "material_set": "SM_UtilityPoles", "notes": "Utility poles along alleys/side streets."},
    {"key": "fir_tree", "ids": ["fir_tree_01"], "dest": "Models/Vegetation", "material_set": "SM_FirTree", "notes": "Conifer (blue spruce family) hero tree."},
    {"key": "dead_tree", "ids": ["dead_tree_trunk", "dead_tree_trunk_02"], "dest": "Models/Vegetation", "material_set": "SM_DeadTree", "notes": "Dead trunk/snag."},
    {"key": "boulder", "ids": ["boulder_01", "coast_rocks_01"], "dest": "Models/Rocks", "material_set": "SM_Boulder", "notes": "Rock for parks/open ground."},
    {"key": "street_lamp_01", "ids": ["street_lamp_01"], "res": ["1k"], "dest": "Models/StreetProps", "material_set": "SM_StreetLamp01", "notes": "Modern streetlight (instanced along arterials)."},
    {"key": "street_lamp_02", "ids": ["street_lamp_02"], "res": ["1k"], "dest": "Models/StreetProps", "material_set": "SM_StreetLamp02", "notes": "Streetlight variant (residential streets)."},
    {"key": "metal_trash_can", "ids": ["metal_trash_can"], "res": ["1k"], "dest": "Models/StreetProps", "material_set": "SM_TrashCan", "notes": "Metal trash can (sidewalk corners/parks)."},
    {"key": "chainlink_fence", "ids": ["modular_chainlink_fence"], "res": ["1k"], "dest": "Models/UrbanInfrastructure", "material_set": "SM_ChainlinkFence", "notes": "Modular chain-link fence (lots, utilities, construction)."},
    {"key": "pine_tree", "ids": ["pine_tree_01"], "res": ["1k"], "dest": "Models/Vegetation", "material_set": "SM_PineTree", "notes": "Pine tree (Denver ponderosa family) for parks/foothills edge."},
    {"key": "shrub", "ids": ["shrub_01"], "res": ["1k"], "dest": "Models/Vegetation", "material_set": "SM_Shrub", "notes": "Shrub for landscaping/park edges."},
    {"key": "grass_tuft", "ids": ["grass_medium_01"], "res": ["1k"], "dest": "Models/Vegetation", "material_set": "SM_GrassTuft", "notes": "Grass tuft clumps for verges/open ground (instanced, sparse)."},
    {"key": "road_barrier_02", "ids": ["concrete_road_barrier_02"], "res": ["1k"], "dest": "Models/StreetProps", "material_set": "SM_ConcreteBarrier02", "notes": "Concrete barrier variant (construction/roadworks)."},
    {"key": "coast_rocks_02", "ids": ["coast_rocks_02"], "res": ["1k"], "dest": "Models/Rocks", "material_set": "SM_CoastRocks02", "notes": "Rock cluster (parks, drainage, foothills edge)."},
]

AMBIENT_SLOTS = [
    {"key": "amb_asphalt006", "ids": ["Asphalt006"], "res": ["1K"], "dest": "Textures/ambientCG", "material_set": "M_AmbAsphalt006", "notes": "ambientCG asphalt variant."},
    {"key": "amb_asphalt013", "ids": ["Asphalt013"], "res": ["1K"], "dest": "Textures/ambientCG", "material_set": "M_AmbAsphalt013", "notes": "ambientCG asphalt variant."},
    {"key": "amb_concrete022", "ids": ["Concrete022"], "res": ["1K"], "dest": "Textures/ambientCG", "material_set": "M_AmbConcrete022", "notes": "ambientCG concrete variant."},
    {"key": "amb_ground037", "ids": ["Ground037"], "res": ["1K"], "dest": "Textures/ambientCG", "material_set": "M_AmbGround037", "notes": "ambientCG grass-dirt ground variant."},
]


def add_asset(slot, source, aid, files, sha=None):
    entry = {
        "id": aid,
        "name": aid,
        "category": slot["dest"],
        "source": source,
        "source_url": ("%s/a/%s" % ("https://polyhaven.com", aid) if source == "PolyHaven"
                       else "https://ambientcg.com/view?id=%s" % aid),
        "license": "CC0 1.0",
        "attribution_required": False,
        "commercial_use": True,
        "files": files,
        "ue_target_path": "/Game/RealDenver/FreeAssets/" + slot["dest"],
        "material_set": slot.get("material_set"),
        "archive_sha256": sha,
        "import_status": "downloaded; pending editor import (rd_import_freeassets.build_free_assets)",
        "implementation_status": slot.get("notes", ""),
    }
    state["assets"].append(entry)
    mb = sum(f["size"] for f in files) / 1048576.0
    print("  OK %-28s %2d files %6.2f MB" % (aid, len(files), mb))
    return entry


def run_group(name, fn, slots):
    print("[%s] %d assets" % (name, len(slots)))
    for slot in slots:
        try:
            out = fn(slot)
            if len(out) == 3:
                add_asset(slot, slot.get("_source", "PolyHaven"), out[0], out[1], out[2])
            else:
                add_asset(slot, slot.get("_source", "PolyHaven"), out[0], out[1])
        except Exception as e:
            state["failures"].append({"key": slot["key"], "error": str(e)})
            print("  FAIL %-28s %s" % (slot["key"], e))


def main():
    only = None
    if "--only" in sys.argv:
        only = sys.argv[sys.argv.index("--only") + 1]
    os.makedirs(OUT, exist_ok=True)
    for s in AMBIENT_SLOTS:
        s["_source"] = "ambientCG"
    groups = [("textures", ph_texture_set, TEXTURE_SLOTS),
              ("hdri", ph_hdri, HDRI_SLOTS),
              ("models", ph_model, MODEL_SLOTS),
              ("ambient", ambient_zip, AMBIENT_SLOTS)]
    for gname, fn, slots in groups:
        if only and only != gname:
            continue
        run_group(gname, fn, slots)

    total = sum(f["size"] for a in state["assets"] for f in a["files"])
    manifest = {
        "project": "RealDenver",
        "generated_by": "Import/tools/fetch_free_assets.py",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "license_summary": "All downloaded assets are CC0 1.0 (Poly Haven / ambientCG). Attribution not required; provenance retained per asset.",
        "osm_note": "Road/building geo data in Import/Geo is OSM-derived (ODbL) - see Import/Geo/LICENSE_manifest.md.",
        "fab_note": "Fab assets are NOT downloaded by this script (Epic account required). See Import/FreeAssets/README.md for the curated free-Fab workflow and license checks.",
        "total_bytes": total,
        "assets": state["assets"],
        "failures": state["failures"],
    }
    mpath = os.path.join(OUT, "manifest.json")
    with open(mpath, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)

    lines = ["# RealDenver FreeAssets - LICENSES", "",
             "Generated by `Import/tools/fetch_free_assets.py` on %s." % manifest["generated_at"],
             "All assets below are **CC0 1.0** (Poly Haven / ambientCG). No attribution required.",
             "Geographic data (Import/Geo) is OpenStreetMap-derived under ODbL - see `Import/Geo/LICENSE_manifest.md`.", "",
             "| Asset | Source | License | Files |", "|---|---|---|---|"]
    for a in state["assets"]:
        lines.append("| [%s](%s) | %s | %s | %d |" % (a["id"], a["source_url"], a["source"], a["license"], len(a["files"])))
    lines += ["", "## Failures (skipped gracefully)", ""]
    for fl in state["failures"]:
        lines.append("- %s: %s" % (fl["key"], fl["error"]))
    with open(os.path.join(OUT, "LICENSES.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    print("\nManifest: %s" % rel(mpath))
    print("Assets OK: %d   Failures: %d   Total size: %.1f MB" % (len(state["assets"]), len(state["failures"]), total / 1048576.0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
