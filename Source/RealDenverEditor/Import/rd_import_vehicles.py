# -*- coding: utf-8 -*-
"""
Real Denver - vehicle library builder (Unreal Editor Python).

Creates /Game/RealDenver/Vehicles/DA_VehicleLibrary (URDVehicleLibrary
DataAsset) from Import/Vehicles/vehicle_specs.json so every spec in that
file is immediately drivable/traffic-spawnable via ARDDrivableVehicle.

Meshes are intentionally empty until curated vehicle skeletal meshes are
imported into the project; set "mesh" in the JSON (a /Game/... path) and
re-run:

    from rd_setup import build_vehicle_library
    build_vehicle_library()

Wheel bone names MUST match the imported mesh skeleton (the JSON defaults
FL/FR/RL/RR match common UE vehicle skeletons; edit per vehicle).

NOTE: reflected-struct construction from Python varies slightly between
engine builds, so each field set is guarded. If the DataAsset ends up empty
on your build, create it manually in the editor (Content Browser >
RIGHT-CLICK > Miscellaneous > Data Asset > RDVehicleLibrary) and paste the
same values from vehicle_specs.json - the runtime code is identical either way.
"""

import json
import os
import traceback

DEST_PATH = "/Game/RealDenver/Vehicles"
ASSET_NAME = "DA_VehicleLibrary"


def _project_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.normpath(os.path.join(here, "..", "..", ".."))


def _specs_path():
    return os.path.join(_project_dir(), "Import", "Vehicles", "vehicle_specs.json")


def _load_specs():
    with open(_specs_path(), "r") as f:
        return json.load(f)


def _try_set(obj, prop, value):
    """Set a reflected property/struct field by snake_case name, tolerantly."""
    try:
        obj.set_editor_property(prop, value)
        return True
    except Exception:
        pass
    try:
        setattr(obj, prop, value)
        return True
    except Exception:
        return False


def _struct_class(unreal, *candidates):
    for name in candidates:
        cls = getattr(unreal, name, None)
        if cls is not None:
            return cls
    return None


def _make_wheel_spec(unreal, wheel_struct_cls, bone, wheel_class_path):
    spec = wheel_struct_cls()
    _try_set(spec, "bone_name", bone)
    _try_set(spec, "additional_offset", unreal.Vector(0.0, 0.0, 0.0))
    if wheel_class_path:
        try:
            wc = unreal.load_class(None, wheel_class_path)
        except Exception:
            wc = None
        if wc is not None:
            _try_set(spec, "wheel_class", wc)
            _try_set(spec, "wheel_class", unreal.SoftClassPath(wheel_class_path))
    return spec


def _make_vehicle_spec(unreal, spec_struct_cls, wheel_struct_cls, entry, default_wheel_class):
    spec = spec_struct_cls()
    _try_set(spec, "id", entry["id"])
    _try_set(spec, "display_name", entry.get("display_name", entry["id"]))
    # Enum values surface in Python as unreal.RDVehicleClass.SEDAN (upper-case) on most builds.
    enum_cls = _struct_class(unreal, "RDVehicleClass", "ERDVehicleClass")
    class_name = entry.get("class", "Sedan")
    enum_val = None
    if enum_cls is not None:
        for cand in (class_name.upper(), class_name, class_name.lower()):
            enum_val = getattr(enum_cls, cand, None)
            if enum_val is not None:
                break
    _try_set(spec, "class", enum_val if enum_val is not None else class_name)
    mesh_path = entry.get("mesh") or ""
    if mesh_path:
        _try_set(spec, "mesh", unreal.SoftObjectPath(mesh_path))
    bones = entry.get("wheels") or ["FL", "FR", "RL", "RR"]
    wheels = [
        _make_wheel_spec(unreal, wheel_struct_cls, bone, default_wheel_class)
        for bone in bones
    ]
    _try_set(spec, "wheels", wheels)
    _try_set(spec, "mass_kg", float(entry.get("mass_kg", 1500)))
    _try_set(spec, "engine_max_torque", float(entry.get("engine_max_torque", 500)))
    _try_set(spec, "engine_max_rpm", float(entry.get("engine_max_rpm", 6000)))
    _try_set(spec, "final_drive_ratio", float(entry.get("final_drive_ratio", 3.5)))
    _try_set(spec, "steer_angle_deg", float(entry.get("steer_angle_deg", 35)))
    _try_set(spec, "max_speed_kmh", float(entry.get("max_speed_kmh", 180)))
    return spec


def build_vehicle_library():
    import unreal

    data = _load_specs()
    default_wheel_class = data.get("default_wheel_class", "/Script/ChaosVehicles.ChaosVehicleWheel")

    spec_cls = _struct_class(unreal, "RDVehicleSpec", "FRDVehicleSpec")
    wheel_cls = _struct_class(unreal, "RDWheelSpec", "FRDWheelSpec")
    if spec_cls is None or wheel_cls is None:
        unreal.log_warning(
            "[RealDenver] RDVehicleSpec struct not exposed to Python on this build; "
            "create DA_VehicleLibrary manually (see vehicle_specs.json)."
        )
        return None

    unreal.EditorAssetLibrary.make_directory(DEST_PATH)
    full = "%s/%s" % (DEST_PATH, ASSET_NAME)
    lib = unreal.EditorAssetLibrary.load_asset(full)
    if not lib:
        tools = unreal.AssetToolsHelpers.get_asset_tools()
        lib_cls = _struct_class(unreal, "RDVehicleLibrary", "URDVehicleLibrary")
        lib = tools.create_asset(ASSET_NAME, DEST_PATH, lib_cls, unreal.DataAssetFactory())
    if not lib:
        unreal.log_warning("[RealDenver] failed to create vehicle library asset")
        return None

    specs = [
        _make_vehicle_spec(unreal, spec_cls, wheel_cls, entry, default_wheel_class)
        for entry in data.get("specs", [])
    ]
    ok = _try_set(lib, "vehicles", specs)
    unreal.EditorAssetLibrary.save_loaded_asset(lib)
    unreal.log(
        "[RealDenver] DA_VehicleLibrary saved with %d specs (property set ok=%s). "
        "Assign meshes + verify wheel bone names per vehicle in the details panel."
        % (len(specs), ok)
    )
    return lib


if __name__ == "__main__":
    build_vehicle_library()
