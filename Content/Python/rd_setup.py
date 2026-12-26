# -*- coding: utf-8 -*-
"""
RealDenver editor bootstrap. Content/Python is on the editor Python path,
so from the Python console (View > Editor Utility / Output Log):

    from rd_setup import build_downtown, build_full, build_metro, build_vehicle_library, import_free_assets
    build_downtown()          # terrain + buildings + roads + trees + signs/signals
    build_vehicle_library()   # DA_VehicleLibrary from Import/Vehicles/vehicle_specs.json
    import_free_assets()      # CC0 library (Import/FreeAssets) -> materials/models/HDRI

Implementation lives in Source/RealDenverEditor/Import/.
"""

import os
import sys


def _import_dir():
    here = os.path.dirname(os.path.abspath(__file__))
    project = os.path.normpath(os.path.join(here, "..", ".."))
    return os.path.join(project, "Source", "RealDenverEditor", "Import")


if _import_dir() not in sys.path:
    sys.path.insert(0, _import_dir())

from rd_import_geo import build_all, build_downtown, build_full, build_metro  # noqa: E402,F401
from rd_import_vehicles import build_vehicle_library  # noqa: E402,F401
from rd_import_free_assets import import_free_assets  # noqa: E402,F401
