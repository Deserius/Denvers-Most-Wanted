# -*- coding: utf-8 -*-
"""
RealDenver - free-asset importer (Unreal Editor Python).

Imports the CC0 library fetched by Import/tools/fetch_free_assets.py
(Import/FreeAssets/manifest.json is the single source of truth) into:

    /Game/RealDenver/FreeAssets/Textures/<Category>/<asset_id>/  textures
    /Game/RealDenver/FreeAssets/Materials/<material_set>         PBR materials
    /Game/RealDenver/FreeAssets/Models/<Category>/<asset_id>/    glTF models
    /Game/RealDenver/FreeAssets/HDRI/                            sky HDRIs

Run from the editor Python console (or via rd_setup):

    from rd_setup import import_free_assets
    import_free_assets()                       # everything
    import_free_assets(only=["asphalt_01"])    # just one asset id

Or by commandlet on a PC with the editor installed:

    UnrealEditor-Cmd.exe RealDenver.uproject -run=pythonscript ^
        -script=".../Source/RealDenverEditor/Import/rd_import_free_assets.py"

Material wiring (per texture set):
  BaseColor  <- diffuse / Color map (sRGB)
  Normal     <- DirectX normal map when available (nor_dx / NormalDX),
                else OpenGL (nor_gl / NormalGL). UE expects DirectX-style
                tangents for standalone textures. TC_NORMALMAP, linear.
  Roughness  <- separate Roughness map if present, else ARM.G channel
  Metallic   <- Metalness map if present, else ARM.B channel, else 0.0
  (Poly Haven ARM packing assumed: R=AO, G=Roughness, B=Metalness.
   Displacement/AO maps are imported but not wired into the material;
   enable tessellation/AO multiply manually if desired.)

Models are imported from their self-contained .gltf+textures folders via
the standard Interchange glTF importer. After import, enable Nanite per
mesh (Static Mesh editor > Nanite) for the big street props/trees.

HDRI: .hdr files import as sky textures. If yours lands as Texture2D,
convert via the texture's right-click menu in the Content Browser
("Create Cubemap" / equirect-to-cubemap) and assign it to the SkyLight
actor's Cubemap slot (see Import/FreeAssets/README.md).

All assets are CC0 1.0 (Poly Haven / ambientCG) - no attribution required,
commercial use permitted. Provenance lives in Import/FreeAssets/manifest.json.
"""

import json
import os
import traceback

import unreal

FREE_ROOT = "/Game/RealDenver/FreeAssets"


def project_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    # Source/RealDenverEditor/Import/<this file> -> project root is 3 levels up.
    return os.path.normpath(os.path.join(here, "..", "..", ".."))


def load_manifest():
    path = os.path.join(project_dir(), "Import", "FreeAssets", "manifest.json")
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def texture_role(fname):
    """Classify a texture filename into its PBR role (PH + ambientCG names)."""
    f = fname.lower()
    base = os.path.basename(f)
    if base.endswith(".png") and "_color" not in f and "diffuse" not in f:
        return "preview"  # ambientCG preview render (e.g. Asphalt006.png)
    if "normaldx" in f or "nor_dx" in f or "normal_dx" in f:
        return "normal_dx"
    if "normalgl" in f or "nor_gl" in f or "normal" in f:
        return "normal_gl"
    if "_arm_" in f:
        return "arm"
    if "ambientocclusion" in f or "_ao_" in f or "_ao." in f:
        return "ao"
    if "roughness" in f or "_rough" in f:
        return "roughness"
    if "metalness" in f or "_metal" in f:
        return "metalness"
    if "displacement" in f or "_disp" in f:
        return "displacement"
    if "opacity" in f:
        return "opacity"
    if "diffuse" in f or "_color" in f or "_diff_" in f or "_diff." in f:
        return "basecolor"
    return "other"


def _norm_asset_path(p):
    """'/Game/.../Name.Name' -> '/Game/.../Name' for EditorAssetLibrary."""
    p = str(p)
    if "." in p.rsplit("/", 1)[-1]:
        p = p.rsplit(".", 1)[0]
    return p


def import_file(abs_path, dest_path):
    """Import one file with AssetImportTask; return list of object paths."""
    task = unreal.AssetImportTask()
    task.filename = abs_path
    task.destination_path = dest_path
    task.replace_existing = True
    task.automated = True
    task.save = True
    unreal.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    return [str(p) for p in task.imported_object_paths]


def configure_texture(tex, role):
    if role in ("normal_dx", "normal_gl"):
        tex.set_editor_property(
            "compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
        tex.set_editor_property("srgb", False)
    elif role == "basecolor":
        tex.set_editor_property("srgb", True)
    else:
        tex.set_editor_property("srgb", False)
    unreal.EditorAssetLibrary.save_loaded_asset(tex)


def build_material(mat_name, tex_by_role):
    """Create one PBR material from role->texture-asset mapping."""
    pkg = FREE_ROOT + "/Materials"
    full = pkg + "/" + mat_name
    if unreal.EditorAssetLibrary.does_asset_exist(full):
        unreal.EditorAssetLibrary.delete_asset(full)
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    mat = tools.create_asset(mat_name, pkg, unreal.Material, unreal.MaterialFactoryNew())
    mel = unreal.MaterialEditingLibrary
    MP = unreal.MaterialProperty

    def sample(role, x, y, out_pin, prop, sampler=None):
        tex = tex_by_role.get(role)
        if not tex:
            return False
        e = mel.create_material_expression(
            mat, unreal.MaterialExpressionTextureSample, x, y)
        e.set_editor_property("texture", tex)
        if sampler is not None:
            e.set_editor_property("sampler_type", sampler)
        return mel.connect_material_property(e, out_pin, prop)

    _ao_wired = False
    if "ao" in tex_by_role and "basecolor" in tex_by_role:
        try:
            _bc = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 0)
            _bc.set_editor_property("texture", tex_by_role["basecolor"])
            _ao = mel.create_material_expression(mat, unreal.MaterialExpressionTextureSample, -420, 470)
            _ao.set_editor_property("texture", tex_by_role["ao"])
            _mul = mel.create_material_expression(mat, unreal.MaterialExpressionMultiply, -140, 60)
            mel.connect_material_expressions(_bc, "RGB", _mul, "A")
            mel.connect_material_expressions(_ao, "R", _mul, "B")
            mel.connect_material_property(_mul, "", MP.MP_BASE_COLOR)
            _ao_wired = True
        except Exception:
            _ao_wired = False
    if not _ao_wired:
        sample("basecolor", -420, 0, "RGB", MP.MP_BASE_COLOR)

    normal_role = "normal_dx" if "normal_dx" in tex_by_role else "normal_gl"
    sample(normal_role, -420, 180, "RGB", MP.MP_NORMAL,
           unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)

    if "roughness" in tex_by_role:
        sample("roughness", -420, 360, "R", MP.MP_ROUGHNESS)
    elif "arm" in tex_by_role:
        sample("arm", -420, 360, "G", MP.MP_ROUGHNESS)

    if "metalness" in tex_by_role:
        sample("metalness", -420, 540, "R", MP.MP_METALLIC)
    elif "arm" in tex_by_role:
        sample("arm", -420, 540, "B", MP.MP_METALLIC)
    else:
        c = mel.create_material_expression(
            mat, unreal.MaterialExpressionConstant, -420, 540)
        c.set_editor_property("r", 0.0)
        mel.connect_material_property(c, "", MP.MP_METALLIC)

    try:
        mel.recompile_material(mat)
    except Exception:
        pass
    unreal.EditorAssetLibrary.save_loaded_asset(mat)
    return full


def import_texture_set(asset):
    """Import all maps of one texture set and build its material."""
    aid = asset["id"]
    dest = asset.get("ue_target_path") or (FREE_ROOT + "/Textures")
    dest = dest.rstrip("/") + "/" + aid
    root = project_dir()
    tex_by_role = {}
    for f in asset["files"]:
        role = texture_role(f["file"])
        if role in ("preview", "other"):
            continue
        abs_path = os.path.join(root, f["file"])
        if not os.path.exists(abs_path):
            unreal.log_warning("RealDenver free assets: missing %s" % abs_path)
            continue
        paths = import_file(abs_path, dest)
        tex = None
        for p in paths:
            cand = unreal.EditorAssetLibrary.load_asset(_norm_asset_path(p))
            if cand and isinstance(cand, unreal.Texture):
                tex = cand
        if tex:
            # Prefer DirectX normals when both flavours exist.
            if role == "normal_gl" and "normal_dx" in tex_by_role:
                unreal.EditorAssetLibrary.delete_asset(
                    _norm_asset_path(tex.get_path_name()))
                continue
            configure_texture(tex, role)
            tex_by_role[role] = tex
    mat_name = asset.get("material_set") or ("M_" + aid)
    return build_material(mat_name, tex_by_role)


def _try_enable_nanite(sm):
    """Best-effort Nanite enable (UE5.9 Python). Never raises: if the
    property path differs on the user's build, the mesh still imports and
    Nanite can be toggled in the Static Mesh editor (see README)."""
    try:
        s = sm.get_editor_property("nanite_settings")
        s.set_editor_property("enabled", True)
        sm.set_editor_property("nanite_settings", s)
        unreal.EditorAssetLibrary.save_loaded_asset(sm)
    except Exception:
        pass


def import_model(asset):
    """Import the .gltf (its textures/ folder resolves automatically)."""
    aid = asset["id"]
    dest = (asset.get("ue_target_path") or (FREE_ROOT + "/Models")).rstrip("/") + "/" + aid
    root = project_dir()
    imported = []
    for f in asset["files"]:
        if f.get("map") == "model" and f["file"].lower().endswith(".gltf"):
            abs_path = os.path.join(root, f["file"])
            imported.extend(import_file(abs_path, dest))
    for _p in imported:
        try:
            _o = unreal.EditorAssetLibrary.load_asset(_norm_asset_path(_p))
            if _o and isinstance(_o, unreal.StaticMesh):
                _try_enable_nanite(_o)
        except Exception:
            pass
    return imported


def import_hdri(asset):
    dest = asset.get("ue_target_path") or (FREE_ROOT + "/HDRI")
    root = project_dir()
    imported = []
    for f in asset["files"]:
        if f["file"].lower().endswith((".hdr", ".exr")):
            abs_path = os.path.join(root, f["file"])
            imported.extend(import_file(abs_path, dest))
    return imported


def import_free_assets(only=None):
    """Import the whole CC0 library (or only the given asset ids)."""
    manifest = load_manifest()
    summary = {"materials": [], "models": {}, "hdri": [], "failures": []}
    root_hint = os.path.join(project_dir(), "Import", "FreeAssets")
    if not os.path.isdir(root_hint):
        raise RuntimeError("FreeAssets folder not found: %s" % root_hint)
    for asset in manifest["assets"]:
        aid = asset["id"]
        if only and aid not in only:
            continue
        category = asset.get("category", "")
        try:
            if category.startswith("Textures"):
                mat = import_texture_set(asset)
                summary["materials"].append(mat)
                unreal.log("RealDenver free assets: material %s" % mat)
            elif category.startswith("Models"):
                objs = import_model(asset)
                summary["models"][aid] = objs
                unreal.log("RealDenver free assets: model %s (%d objects)"
                           % (aid, len(objs)))
            elif category == "HDRI":
                objs = import_hdri(asset)
                summary["hdri"].extend(objs)
                unreal.log("RealDenver free assets: hdri %s -> %s" % (aid, objs))
            else:
                unreal.log_warning("RealDenver free assets: category %r for %s "
                                   "not handled yet" % (category, aid))
        except Exception:
            err = traceback.format_exc()
            summary["failures"].append((aid, err))
            unreal.log_error("RealDenver free assets: FAILED %s\n%s" % (aid, err))
    unreal.log("RealDenver free assets done: %d materials, %d models, "
               "%d hdris, %d failures"
               % (len(summary["materials"]), len(summary["models"]),
                  len(summary["hdri"]), len(summary["failures"])))
    return summary


if __name__ == "__main__":
    import_free_assets()
