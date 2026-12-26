# -*- coding: utf-8 -*-
"""
Real Denver - geo importer (Unreal Editor Python).

Run inside the editor (Window > Output Log is fine, or the Python console):

    import sys
    import unreal
    unreal.EditorMisc...  # (not needed)

From the editor Python console / `rd_setup` bootstrap (Content/Python):

    from rd_setup import build_downtown
    build_downtown()

Or via commandlet on the user's PC:

    UnrealEditor-Cmd.exe RealDenver.uproject -run=pythonscript ^
        -script=".../Source/RealDenverEditor/Import/rd_import_geo.py"

Coordinate system (matches Import/Geo/meta.json and URDWorldSubsystem):
  geo E/N are meters east/north of lon -104.99980, lat 39.74725.
  UE world cm:  X = E*100,  Y = N*100,  Z = elevation_m*100.

The pure-Python helpers at the top (TerrainGrid, OBJ writer, bbox math) need
no `unreal` module and are unit-testable outside the editor.
"""

import gzip
import json
import math
import os
import struct
import sys
import array
import traceback

# --------------------------------------------------------------------------
# Pure-Python geo helpers (no unreal dependency)
# --------------------------------------------------------------------------


def project_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    # Source/RealDenverEditor/Import/<this file> -> project root is 3 levels up.
    return os.path.normpath(os.path.join(here, "..", "..", ".."))


_GEO_DIR_OVERRIDE = [None]


def geo_dir():
    if _GEO_DIR_OVERRIDE[0]:
        return _GEO_DIR_OVERRIDE[0]
    return os.path.join(project_dir(), "Import", "Geo")


def saved_import_dir():
    d = os.path.join(project_dir(), "Saved", "RealDenverImport")
    if not os.path.isdir(d):
        os.makedirs(d)
    return d


def ensure_plain_jsons(directory=None):
    """Decompress shipped .json.gz next to themselves (runtime reads .json)."""
    directory = directory or geo_dir()
    made = []
    for name in sorted(os.listdir(directory)):
        if not name.endswith(".json.gz"):
            continue
        plain = os.path.join(directory, name[:-3])
        gz = os.path.join(directory, name)
        if (not os.path.exists(plain)) or os.path.getmtime(gz) > os.path.getmtime(plain):
            with gzip.open(gz, "rb") as f:
                data = f.read()
            with open(plain, "wb") as f:
                f.write(data)
            made.append(name)
    return made


def load_geo_json(name, directory=None):
    directory = directory or geo_dir()
    plain = os.path.join(directory, name + ".json")
    if not os.path.exists(plain):
        ensure_plain_jsons(directory)
    with open(plain, "r") as f:
        return json.load(f)


class TerrainGrid(object):
    """Lidar DEM tile: row-major uint16, row 0 = south (n_min), col 0 = west (e_min).

    Elevation (m ASL) = zmin_m + raw/raw_div (raw_div from the tile meta; downtown lidar = 100, metro terrarium = 50).  Cell size is derived from extents
    (e_max-e_min)/nx so a mislabeled cell_m can never silently corrupt sampling.
    """

    def __init__(self, meta_path, raw_path):
        with open(meta_path, "r") as f:
            m = json.load(f)
        self.nx = int(m["nx"])
        self.ny = int(m["ny"])
        self.zmin = float(m["zmin_m"])
        self.raw_div = float(m.get("raw_div", 100))
        self.e_min = float(m["e_min"])
        self.n_min = float(m["n_min"])
        self.e_max = float(m.get("e_max", self.e_min + self.nx * float(m["cell_m"])))
        self.n_max = float(m.get("n_max", self.n_min + self.ny * float(m["cell_m"])))
        self.cell = (self.e_max - self.e_min) / float(self.nx)
        with open(raw_path, "rb") as f:
            data = f.read()
        count = self.nx * self.ny
        self.raw = array.array("H")
        self.raw.frombytes(data[: count * 2])
        if sys.byteorder == "big":
            self.raw.byteswap()

    @classmethod
    def load(cls, prefix="terrain_downtown_2m", directory=None):
        directory = directory or geo_dir()
        return cls(
            os.path.join(directory, prefix + ".json"),
            os.path.join(directory, prefix + ".raw"),
        )

    def contains(self, e, n):
        return self.e_min <= e <= self.e_max and self.n_min <= n <= self.n_max

    def sample_m(self, e, n):
        """Bilinear elevation (m ASL); clamps to the tile edge outside."""
        fx = (e - self.e_min) / self.cell
        fy = (n - self.n_min) / self.cell
        x0 = int(max(0, min(self.nx - 2, math.floor(fx))))
        y0 = int(max(0, min(self.ny - 2, math.floor(fy))))
        tx = max(0.0, min(1.0, fx - x0))
        ty = max(0.0, min(1.0, fy - y0))

        def at(x, y):
            return self.raw[y * self.nx + x]

        v = (
            at(x0, y0) * (1 - tx) * (1 - ty)
            + at(x0 + 1, y0) * tx * (1 - ty)
            + at(x0, y0 + 1) * (1 - tx) * ty
            + at(x0 + 1, y0 + 1) * tx * ty
        )
        return self.zmin + v / self.raw_div

    def geo_to_ue(self, e, n, elev_m=None):
        if elev_m is None:
            elev_m = self.sample_m(e, n)
        return (e * 100.0, n * 100.0, elev_m * 100.0)


def write_terrain_obj(grid, out_path, step=4, z_lift_m=0.0):
    """Write a terrain OBJ in UE centimeters (X=east, Y=north, Z=up).

    step is in grid cells (2 m each); step=4 -> 8 m mesh grid.
    Returns (vertex_count, triangle_count).
    """
    cols = list(range(0, grid.nx, step))
    rows = list(range(0, grid.ny, step))
    if cols[-1] != grid.nx - 1:
        cols.append(grid.nx - 1)
    if rows[-1] != grid.ny - 1:
        rows.append(grid.ny - 1)
    index = {}
    verts = []
    normals = []
    uvs = []
    for j, iy in enumerate(rows):
        for i, ix in enumerate(cols):
            e = grid.e_min + ix * grid.cell
            n = grid.n_min + iy * grid.cell
            z = grid.sample_m(e, n) + z_lift_m
            index[(i, j)] = len(verts) + 1  # OBJ is 1-based
            verts.append((e * 100.0, n * 100.0, z * 100.0))
            uvs.append((e / 500.0, n / 500.0))
            # Normal from central differences (m per m).
            ez = (grid.sample_m(min(e + grid.cell, grid.e_max), n)
                  - grid.sample_m(max(e - grid.cell, grid.e_min), n)) / (2.0 * grid.cell)
            nz = (grid.sample_m(e, min(n + grid.cell, grid.n_max))
                  - grid.sample_m(e, max(n - grid.cell, grid.n_min))) / (2.0 * grid.cell)
            nx_, ny_, nz_ = -ez, -nz, 1.0
            ll = math.sqrt(nx_ * nx_ + ny_ * ny_ + nz_ * nz_) or 1.0
            normals.append((nx_ / ll, ny_ / ll, nz_ / ll))
    tris = 0
    with open(out_path, "w") as f:
        f.write("# Real Denver lidar terrain (CO_DRCOG_2_2020), UE cm, X=east Y=north Z=up\n")
        for v in verts:
            f.write("v %.2f %.2f %.2f\n" % v)
        for vn in normals:
            f.write("vn %.4f %.4f %.4f\n" % vn)
        for uv in uvs:
            f.write("vt %.4f %.4f\n" % uv)
        for j in range(len(rows) - 1):
            for i in range(len(cols) - 1):
                a = index[(i, j)]
                b = index[(i + 1, j)]
                c = index[(i, j + 1)]
                d = index[(i + 1, j + 1)]
                f.write("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (a, a, a, b, b, b, c, c, c))
                f.write("f %d/%d/%d %d/%d/%d %d/%d/%d\n" % (b, b, b, d, d, d, c, c, c))
                tris += 2
    return len(verts), tris


def ring_stats(ring):
    """Centroid, bbox size (m) and dominant-edge yaw (deg) for a footprint ring."""
    mx = sum(p[0] for p in ring) / len(ring)
    my = sum(p[1] for p in ring) / len(ring)
    xs = [p[0] for p in ring]
    ys = [p[1] for p in ring]
    # Dominant edge direction (longest segment) -> yaw for the box approximation.
    best_len, best_yaw = -1.0, 0.0
    for i in range(len(ring) - 1):
        dx = ring[i + 1][0] - ring[i][0]
        dy = ring[i + 1][1] - ring[i][1]
        ln = dx * dx + dy * dy
        if ln > best_len:
            best_len = ln
            best_yaw = math.degrees(math.atan2(dy, dx))
    return (mx, my), (max(xs) - min(xs), max(ys) - min(ys)), best_yaw


def building_kind(type_str):
    t = (type_str or "").lower()
    if "commercial" in t:
        return "commercial"
    if "residential" in t:
        return "residential"
    if "industrial" in t or "tank" in t:
        return "industrial"
    if "parking" in t or "garage" in t or "shed" in t:
        return "parking"
    if "public" in t:
        return "public"
    return "other"


def tree_height_m(diam):
    """Diameter class string ('6 to 12' inches) -> approximate canopy height (m)."""
    try:
        lo = float(str(diam).split()[0])
    except Exception:
        return 7.0
    return max(4.0, min(14.0, 4.0 + lo * 0.45))


# --------------------------------------------------------------------------
# Unreal Editor build steps (import unreal lazily; guarded per-section)
# --------------------------------------------------------------------------


def _unreal():
    import unreal  # noqa

    return unreal


def _log(msg):
    unreal = _unreal()
    unreal.log("[RealDenver] %s" % msg)


def _actor_subsystem():
    unreal = _unreal()
    return unreal.get_editor_subsystem(unreal.EditorActorSubsystem)


def _spawn(cls, location, rotation=None, label=None):
    unreal = _unreal()
    rot = rotation or unreal.Rotator(roll=0.0, pitch=0.0, yaw=0.0)
    actor = _actor_subsystem().spawn_actor_from_class(cls, location, rot)
    if label and actor:
        try:
            actor.set_actor_label(label)
        except Exception:
            pass
    return actor


def _make_simple_material(name, r, g, b, roughness=0.9):
    """Create (or reuse) a flat-color material asset. Returns material or None."""
    unreal = _unreal()
    path = "/Game/RealDenver/Materials"
    full = "%s/%s" % (path, name)
    existing = unreal.EditorAssetLibrary.load_asset(full)
    if existing:
        return existing
    try:
        unreal.EditorAssetLibrary.make_directory(path)
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        mat = tools.create_asset(name, path, unreal.Material, unreal.MaterialFactoryNew())
        if not mat:
            return None
        expr = unreal.MaterialEditingLibrary.create_material_expression(
            mat, unreal.MaterialExpressionConstant3Vector, -300, 0
        )
        expr.set_editor_property("constant", unreal.LinearColor(r, g, b, 1.0))
        unreal.MaterialEditingLibrary.connect_material_property(
            expr, "", unreal.MaterialProperty.MP_BASE_COLOR
        )
        rough = unreal.MaterialEditingLibrary.create_material_expression(
            mat, unreal.MaterialExpressionConstant, -300, 200
        )
        rough.set_editor_property("r", roughness)
        unreal.MaterialEditingLibrary.connect_material_property(
            rough, "", unreal.MaterialProperty.MP_ROUGHNESS
        )
        unreal.MaterialEditingLibrary.recompile_material(mat)
        unreal.EditorAssetLibrary.save_loaded_asset(mat)
        return mat
    except Exception:
        _log("material create failed for %s:\n%s" % (name, traceback.format_exc()))
        return None


def _spawn_ism(label, mesh, material, transforms):
    """transforms: list of (location_cm_tuple, yaw_deg, scale_tuple)."""
    unreal = _unreal()
    actor = _spawn(unreal.InstancedStaticMeshActor, unreal.Vector(0, 0, 0), label=label)
    if not actor:
        return 0
    comps = actor.get_components_by_class(unreal.InstancedStaticMeshComponent)
    if not comps:
        _log("ISM %s: no InstancedStaticMeshComponent" % label)
        return 0
    comp = comps[0]
    comp.set_static_mesh(mesh)
    if material:
        comp.set_material(0, material)
    try:
        comp.set_editor_property("mobility", unreal.ComponentMobility.STATIC)
    except Exception:
        pass
    for loc, yaw, scale in transforms:
        t = unreal.Transform()
        t.translation = unreal.Vector(*loc)
        t.rotation = unreal.Rotator(roll=0.0, pitch=0.0, yaw=yaw).quaternion()
        t.scale3d = unreal.Vector(*scale)
        try:
            comp.add_instance(t, False)
        except TypeError:
            comp.add_instance(t)
    return len(transforms)


def _load_engine_mesh(path):
    unreal = _unreal()
    mesh = unreal.EditorAssetLibrary.load_asset(path)
    return mesh


# ----- sections ------------------------------------------------------------


def ensure_plain():
    made = ensure_plain_jsons()
    _log("plain JSON ready (decompressed: %s)" % (", ".join(made) or "already present"))
    return made


def build_terrain(prefix="terrain_downtown_2m", step=4):
    unreal = _unreal()
    grid = TerrainGrid.load(prefix)
    obj_path = os.path.join(saved_import_dir(), prefix + ".obj")
    _log("writing terrain OBJ (step=%d cells)... " % step)
    nv, nt = write_terrain_obj(grid, obj_path, step=step)
    _log("terrain OBJ: %d verts, %d tris -> %s" % (nv, nt, obj_path))

    tools = unreal.AssetToolsHelpers.get_asset_tools()
    task = unreal.AssetImportTask()
    task.set_editor_property("filename", obj_path)
    task.set_editor_property("destination_path", "/Game/RealDenver/Geo")
    task.set_editor_property("automated", True)
    task.set_editor_property("replace_existing", True)
    task.set_editor_property("save", True)
    tools.import_asset_tasks([task])
    imported = task.get_editor_property("imported_object_paths")
    mesh = None
    for p in imported or []:
        mesh = unreal.EditorAssetLibrary.load_asset(str(p))
        if mesh:
            break
    if not mesh:
        _log("terrain import produced no mesh; check Output Log import errors")
        return None

    actor = _spawn(unreal.StaticMeshActor, unreal.Vector(0, 0, 0), label="RD_Terrain_" + prefix)
    if actor:
        comp = actor.get_components_by_class(unreal.StaticMeshComponent)
        if comp:
            comp[0].set_static_mesh(mesh)
        # Guard against OBJ importers treating units as meters: UE expects cm.
        try:
            ext = mesh.get_bounds().box_extent
            expected_cm = (grid.e_max - grid.e_min) * 100.0 * 0.5
            diff = abs(ext.x - expected_cm)
            if diff > expected_cm * 0.5 and ext.x > 1.0:
                actor.set_actor_scale3d(unreal.Vector(100.0, 100.0, 100.0))
                _log("terrain mesh bounds suggest meter units; scaled actor x100")
        except Exception:
            pass
    _log("terrain actor spawned (%s)" % prefix)
    return actor


def build_buildings(downtown_only=True, materialize=True):
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_downtown_2m") if downtown_only else TerrainGrid.load("terrain_2m")
    buildings = load_geo_json("buildings")
    cube = _load_engine_mesh("/Engine/BasicShapes/Cube.Cube")
    colors = {
        "commercial": (0.32, 0.38, 0.48),
        "residential": (0.62, 0.52, 0.40),
        "industrial": (0.45, 0.44, 0.42),
        "parking": (0.55, 0.55, 0.56),
        "public": (0.70, 0.64, 0.52),
        "other": (0.58, 0.57, 0.54),
    }
    buckets = {}
    kept = 0
    for b in buildings:
        (cx, cy), (sx, sy), yaw = ring_stats(b["ring"])
        if downtown_only and not grid.contains(cx, cy):
            continue
        h = max(2.0, float(b.get("height_m") or 3.0))
        base = b.get("base_m")
        if base is None:
            base = grid.sample_m(cx, cy)
        sx = max(2.0, sx)
        sy = max(2.0, sy)
        loc = (cx * 100.0, cy * 100.0, (float(base) + h * 0.5) * 100.0)
        kind = building_kind(b.get("type"))
        buckets.setdefault(kind, []).append((loc, yaw, (sx / 100.0, sy / 100.0, h / 100.0)))
        kept += 1
    total = 0
    for kind in sorted(buckets):
        mat = _make_simple_material("M_RD_%s" % kind, *colors[kind]) if materialize else None
        n = _spawn_ism("RD_Buildings_%s" % kind, cube, mat, buckets[kind])
        total += n
        _log("buildings[%s]: %d instances" % (kind, n))
    _log("buildings total: %d (box-mass v1; exact footprint extrusion is phase 2)" % total)
    return total


def build_roads(downtown_only=True):
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_downtown_2m") if downtown_only else TerrainGrid.load("terrain_2m")
    roads = load_geo_json("roads")
    cube = _load_engine_mesh("/Engine/BasicShapes/Cube.Cube")
    mat = _make_simple_material("M_RD_Asphalt", 0.07, 0.07, 0.075, roughness=1.0)
    transforms = []
    for r in roads:
        pts = r.get("pts") or []
        width = float(r.get("width_m") or 9.0)
        for i in range(len(pts) - 1):
            (x1, y1), (x2, y2) = pts[i], pts[i + 1]
            mx, my = (x1 + x2) * 0.5, (y1 + y2) * 0.5
            if downtown_only and not grid.contains(mx, my):
                continue
            seg = math.hypot(x2 - x1, y2 - y1)
            if seg < 0.5:
                continue
            yaw = math.degrees(math.atan2(y2 - y1, x2 - x1))
            z = grid.sample_m(mx, my)
            loc = (mx * 100.0, my * 100.0, z * 100.0 + 7.0)
            transforms.append((loc, yaw, (seg / 100.0, width / 100.0, 0.14)))
    n = _spawn_ism("RD_Roads", cube, mat, transforms)
    _log("road segments: %d" % n)
    return n


def build_trees(downtown_only=True):
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_downtown_2m") if downtown_only else TerrainGrid.load("terrain_2m")
    trees = load_geo_json("trees")
    cone = _load_engine_mesh("/Engine/BasicShapes/Cone.Cone")
    mat = _make_simple_material("M_RD_TreeGreen", 0.10, 0.28, 0.07)
    transforms = []
    for t in trees:
        e, n = float(t["e"]), float(t["n"])
        if downtown_only and not grid.contains(e, n):
            continue
        h = tree_height_m(t.get("diam"))
        base = t.get("base_m")
        if base is None:
            base = grid.sample_m(e, n)
        # Engine cone is 100 cm tall with origin at center.
        loc = (e * 100.0, n * 100.0, (float(base) + h * 0.5) * 100.0)
        s = h / 100.0
        transforms.append((loc, 0.0, (s * 0.7, s * 0.7, s)))
    n = _spawn_ism("RD_Trees", cone, mat, transforms)
    _log("trees: %d" % n)
    return n


def build_street_furniture(downtown_only=True):
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_downtown_2m") if downtown_only else TerrainGrid.load("terrain_2m")
    cube = _load_engine_mesh("/Engine/BasicShapes/Cube.Cube")
    pole_mat = _make_simple_material("M_RD_Pole", 0.25, 0.26, 0.27)

    def pole_transforms(name, height_m, thick_m):
        out = []
        for rec in load_geo_json(name):
            e, n = float(rec["e"]), float(rec["n"])
            if downtown_only and not grid.contains(e, n):
                continue
            base = rec.get("base_m")
            if base is None:
                base = grid.sample_m(e, n)
            loc = (e * 100.0, n * 100.0, (float(base) + height_m * 0.5) * 100.0)
            out.append((loc, 0.0, (thick_m, thick_m, height_m)))
        return out

    total = 0
    for name, label, h, th in (
        ("signs", "RD_Signs", 5.5, 0.12),
        ("signals", "RD_Signals", 6.0, 0.22),
    ):
        transforms = pole_transforms(name, h, th)
        total += _spawn_ism(label, cube, pole_mat, transforms)
        _log("%s: %d poles (v1 massing)" % (label, len(transforms)))
    return total


def build_landmarks():
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_2m")
    out = 0
    for lm in load_geo_json("landmarks"):
        e, n = float(lm["e"]), float(lm["n"])
        base = lm.get("base_m") or grid.sample_m(e, n)
        loc = unreal.Vector(e * 100.0, n * 100.0, float(base) * 100.0)
        actor = _spawn(unreal.Actor, loc, label="LM_" + str(lm.get("name", "landmark"))[:40])
        if actor:
            out += 1
    _log("landmark markers: %d" % out)
    return out


def build_nav_bounds():
    unreal = _unreal()
    grid = TerrainGrid.load("terrain_downtown_2m")
    cx = (grid.e_min + grid.e_max) * 0.5 * 100.0
    cy = (grid.n_min + grid.n_max) * 0.5 * 100.0
    cz = grid.sample_m(cx / 100.0, cy / 100.0) * 100.0 + 5000.0
    actor = _spawn(unreal.NavMeshBoundsVolume, unreal.Vector(cx, cy, cz), label="RD_NavBounds_Downtown")
    if actor:
        try:
            actor.set_actor_scale3d(unreal.Vector(13.0, 11.0, 2.0))
        except Exception:
            pass
    _log("nav bounds spawned; build navigation (F6 / Build > Build Navigation) then play")
    return actor


SECTIONS = [
    ("terrain", lambda downtown: build_terrain("terrain_downtown_2m" if downtown else "terrain_2m")),
    ("buildings", lambda downtown: build_buildings(downtown)),
    ("roads", lambda downtown: build_roads(downtown)),
    ("trees", lambda downtown: build_trees(downtown)),
    ("street furniture", lambda downtown: build_street_furniture(downtown)),
    ("landmarks", lambda downtown: build_landmarks()),
    ("nav bounds", lambda downtown: build_nav_bounds()),
]


def build_all(downtown_only=True, sections=None):
    """Build the Denver level content. downtown_only=False = full 4.4x3.3 km tiles."""
    ensure_plain()
    wanted = set(sections) if sections else None
    summary = {}
    for name, fn in SECTIONS:
        if wanted and name not in wanted:
            continue
        try:
            summary[name] = fn(downtown_only)
            _log("section ok: %s" % name)
        except Exception:
            _log("section FAILED: %s\n%s" % (name, traceback.format_exc()))
            summary[name] = "FAILED"
    _log("build_all downtown_only=%s summary=%s" % (downtown_only, summary))
    _log("NEXT: File > Save Level, then Build > Build Navigation, then Play.")
    return summary


def build_downtown():
    return build_all(downtown_only=True)


def build_full():
    return build_all(downtown_only=False)


def build_metro():
    """Full-metro tile (Import/GeoMetro): Golden (west) .. Aurora/E-470
    (east), C-470 (south) .. 144th Ave (north). Same E/N frame and JSON
    schemas as Import/Geo. signs/signals/landmarks are empty arrays in
    GeoMetro (downtown survey layers), so those sections build no-ops.
    Memory note: buildings/roads become large ISM instance sets in the
    editor (hundreds of thousands) - let the import run, then save the
    level and build HLOD/World Partition proxies (see FreeAssets README).
    """
    _GEO_DIR_OVERRIDE[0] = os.path.join(project_dir(), "Import", "GeoMetro")
    try:
        return build_all(downtown_only=False)
    finally:
        _GEO_DIR_OVERRIDE[0] = None


if __name__ == "__main__":
    build_downtown()
