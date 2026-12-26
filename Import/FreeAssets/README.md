# RealDenver — Free (CC0) Asset Library

A license-clean, $0 asset upgrade for the UE5 game and the browser preview.
Everything in this folder was downloaded by `Import/tools/fetch_free_assets.py`
from **Poly Haven** and **ambientCG** — both publish exclusively under
**CC0 1.0** (no attribution required, commercial use allowed). Full per-file
provenance (source URL, license, MD5, UE target path) is in
[`manifest.json`](manifest.json); the human-readable license record is
[`LICENSES.md`](LICENSES.md).

**Status (honest):** downloaded ✓ · catalogued ✓ · wired into the browser
preview roads/sidewalks ✓ · UE importer written + hardened (wires AO into
BaseColor, best-effort Nanite enable per mesh) — **not yet run** (there is no
Unreal Editor in the authoring sandbox; run it on your PC, steps below) ·
renderer config written (`Config/DefaultEngine.ini`, applies on next editor
launch). The full-metro map (`Import/GeoMetro/`, Golden→Aurora) builds in UE
via `build_metro()` — see step 7 below and `../GeoMetro/LICENSE_manifest.md`.

## What's inside (30 assets, ~184 MB, 0 failures)

| Group | Assets | Used for |
|---|---|---|
| Asphalt PBR sets | `asphalt_01` (2K hero), `asphalt_02` (1K worn), ambientCG `Asphalt006`, `Asphalt013` | Roads in UE + preview |
| Concrete | `brushed_concrete` (2K), ambientCG `Concrete022` | Sidewalks, curbs, plazas |
| Pavement/brick | `brick_pavement_02`, `brick_wall_001` | LoDo brick streets, facades |
| Ground/metal | `bicolour_gravel`, `Ground037`, `box_profile_metal_sheet` | Alleys, shoulders, cladding |
| HDRIs | `kloppenheim_06_puresky` (day), `highway_bridge_sunset` | SkyLight cubemaps |
| 3D props (glTF) | `fire_hydrant`, `concrete_road_barrier`, `concrete_road_barrier_02`, `painted_wooden_bench`, `modular_street_seating`, `metal_trash_can`, `street_lamp_01`, `street_lamp_02`, `modular_electricity_poles`, `modular_chainlink_fence`, `fir_tree_01`, `pine_tree_01`, `dead_tree_trunk`, `shrub_01`, `grass_medium_01`, `boulder_01`, `coast_rocks_02` | Street dressing + vegetation (instanced placement is editor-side, see below) |

Every texture set includes diffuse + **DirectX** normal (`nor_dx`/`NormalDX` —
UE's convention) + roughness + AO + ARM + displacement. Originals are never
modified; the preview uses separate 1K copies in `preview/tex/`.

## Browser preview (already integrated)

`preview/index.html` loads `preview/tex/asphalt_hero_1k.jpg`,
`asphalt_worn_1k.jpg` and `concrete_1k.jpg` (1K CC0 diffuse copies), repaints
the lane markings on top, and swaps them into the road/sidewalk materials.
If a JPG can't load, the procedural canvas texture remains — roads never break.

## Unreal Engine 5.9 (run this on your PC)

1. Open `RealDenver.uproject`. (The new `Config/DefaultEngine.ini` enables
   Lumen GI/reflections, Virtual Shadow Maps, TSR, volumetric fog and a 2 GB
   texture pool on launch.)
2. Editor Python console (Window → Output Log → Python):
   `from rd_setup import import_free_assets` then `import_free_assets()`
   — or commandlet:
   `UnrealEditor-Cmd.exe RealDenver.uproject -run=pythonscript -script="...\Source\RealDenverEditor\Import\rd_import_free_assets.py"`
3. This imports textures to `/Game/RealDenver/FreeAssets/Textures/...`,
   builds PBR materials (`M_AsphaltHero`, `M_AsphaltWorn`, `M_Concrete`,
   `M_BrickPavement`, `M_BrickWall`, `M_Gravel`, `M_MetalSheet`,
   `M_AmbAsphalt006`, …) in `.../FreeAssets/Materials/`, imports the glTF
   props to `.../FreeAssets/Models/...`, and imports the HDRIs.
4. Point the world at them: road/sidewalk meshes built by
   `rd_import_geo.py` take materials in the editor — assign the new
   `M_AsphaltHero` / `M_AsphaltWorn` / `M_Concrete` / `M_BrickPavement`.
5. Sky: select an imported HDRI; if it landed as Texture2D, right-click →
   create/convert to Cubemap, then assign it to your SkyLight actor's
   **Cubemap** slot. Add an **ExponentialHeightFog** actor with
   *Volumetric Fog* checked for atmosphere.
6. Nanite: the importer now *attempts* to enable Nanite on each imported
   static mesh (best-effort `nanite_settings.enabled`); verify on a couple of
   meshes (Static Mesh editor → Nanite panel) and toggle manually if your
   build ignored it. For the whole city, build **HLOD** proxies (World
   Partition → HLOD) once materials are assigned. None of this can be done
   headlessly — it needs the editor. Note the importer also wires each set's
   AO map into BaseColor (Diffuse × AO) with graceful fallback.
7. Full metro: `from rd_setup import build_metro` then `build_metro()`
   builds `Import/GeoMetro` (Golden→Aurora, C-470→144th: 635k building
   footprints/heights, 201k roads, terrain) as ISM masses with the same
   E/N frame. Expect a long editor import + large instance sets; save the
   level and build HLOD/World Partition afterwards. Downtown remains
   `build_downtown()` / `build_full()`.

Notes: Poly Haven ARM packing is assumed R=AO, G=Roughness, B=Metalness
(separate roughness maps are preferred where present). Displacement maps are
imported but not wired (turn on material tessellation to use them).

## Deliberately NOT included (and why)

- **Photoreal CC0 vehicles / buildings / characters do not exist** in Poly
  Haven or ambientCG (they publish textures, HDRIs and props). The UE game's
  12 vehicle specs (`Import/Vehicles/vehicle_specs.json`) already accept
  meshes when you have them; buildings keep their real footprints/heights and
  gain the PBR materials above. (The full Poly Haven model catalogue was
  re-checked: the only car-adjacent model is `covered_car`, a tarp-covered
  sculpture — not a drivable vehicle, so it was deliberately skipped.)
- **Kenney (CC0)** is stylized low-poly — excluded here because it fights the
  photoreal goal. Say the word and the fetch script can add Kenney props.
- **Fab free assets** (incl. free Megascans-style content) require *your* Epic
  account — they cannot be downloaded in the sandbox. Per-listing license
  check first: Fab Standard License allows commercial/private use and
  modification inside your projects, but some free listings are CC BY
  (attribution required) — price is not the license. Download candidates in
  the Fab launcher, keep the listing URL/license in this folder's manifest,
  then import like the glTF props above.
- Geographic data in `Import/Geo/` is OpenStreetMap-derived under **ODbL**
  (see `../Geo/LICENSE_manifest.md`) — that's data, not reusable 3D assets.

## Re-running / extending

`python3 Import/tools/fetch_free_assets.py` — safe to re-run (skips existing
files, 60 MB per-run budget, failures recorded in the manifest). Add new
assets as slots at the bottom of the script; manifest + LICENSES regenerate.
