# Real Denver

> **Verification status as of 2026-12-26** — see `PROJECT_AUDIT.md` for the full audit:
> - Import committed on branch `arena/e0d412f1-denvers-most-wanted` (`6ecd68a`).
> - The browser preview (`preview/index.html`, three.js full-city) is served from the repo root and every file it fetches (data layers, terrain, splash, three.js) returns HTTP 200. The C++ inline game logic passes `node --check`. It has **not** been rendered in CI (no GPU/browser); `?geo=metro` / `?geo=wide` datasets are **not** in this repo.
> - The Unreal C++ has **not** been compiled, cooked, or run on this machine (UE 5.9 not installed). Author docs claim UE 5.9 compile success; treat as unverified.
> - Binaries were committed **without Git LFS** (git-lfs could not be installed in the import sandbox). Migration steps in `PROJECT_AUDIT.md` §7.6.
> - Metro/Wide Geo datasets, `Content/Maps/*.umap`, Enhanced Input assets, and all `.uasset` content are still missing — the project opens to an empty world until Milestone M1 (see `PROJECT_AUDIT.md` §9–10).
> - **Graphics pass (2026-12-26):** browser preview High preset now 2048 px shadows + 1.75× pixel ratio; Ultra streams CC0 2K ground detail (`preview/tex/2k/`); adaptive resolution now steps pixel ratio back *up* at ≥58 FPS with 42 FPS step-down hysteresis; UE `DefaultEngine.ini` adds 4 GB texture pool, `r.StaticMeshLODDistanceScale=0.8`, `r.Shadow.ContactShadows=1` (declarative — not editor-verified here). Controls, simulation and input paths untouched.
> - **Gameplay/graphics pass 2 (2026-12-26):** vehicles now sample the exact terrain triangles (no more ground clipping), no off-road phantom lift, parked cars never spawn inside buildings, steering uses a lateral-grip-limited model (understeer, not twitch), throttle/brake smoothing, body roll/dive, speed-widened chase FOV, synthesized engine + skid audio, crash camera shake + scrape sparks. Details: `PROJECT_AUDIT.md` Appendix B.
> - **Pass 3 (2026-12-26):** smoother streets (shoulder noise damped 0.35→0.15, body pitch/roll follows the road ribbon), stuck-throttle fix on focus loss, per-pad trigger auto-calibration (gas = gas, brake = brake), typing gate, asymmetric steering self-centre, PBR road/building sheen, marking night glow. Details: `PROJECT_AUDIT.md` Appendix C.
> - **Pass 4 (2026-12-26):** steering is far more responsive (grip 10.4, yaw cap 2.15 rad/s, 7 Hz turn-in, self-centre 13 Hz) — cars actually change direction at speed. New mission-start sequence: phone rings, cinematic letterbox bars, three-beat Maria briefing with radio squelch. Details: `PROJECT_AUDIT.md` Appendix D.
> - **Pass 5 (2026-12-26):** steering +50 % more sensitive (grip 15.6, yaw cap 3.2 rad/s). Real damage model: speed-lost-based car HP, engine sag (100/70/40 %), **instant write-off past ~54 mph**, totaled cars are permanently undrivable (smoke, auto-bailout for driven cars, re-entry blocked), insurance delivers a replacement hero car (−$300). HUD shows car condition. Details: `PROJECT_AUDIT.md` Appendix E.
> - **Pass 6 (2026-12-26):** steering +40 % again (grip 22, yaw cap 4.0 rad/s, 9.5 Hz turn-in). New stunt combo economy: CLOSE CALL near-misses and banked handbrake DRIFTS pay cash with a chain multiplier up to x5 (gold HUD popup, hidden in photo mode). Neon signage on tall downtown/LoDo/Capitol/RiNo buildings with buzz-flicker, brake-glow sprites on the hero car. Details: `PROJECT_AUDIT.md` Appendix F.
> - **Pass 7 (2026-12-26):** top-left sign now names the exact cross street you're standing on (`YOU ARE ON — Blake St × 15th St`, intersection-snapped). Bottom-left radar is a proper GTA-style mini-map: follows you, heading-up rotation by default, local zoom instead of whole-city, story/pickup/shop objective chevron with live distance. Details: `PROJECT_AUDIT.md` Appendix G.
> - **Pass 8 (2026-12-26):** full optimization directive, honestly scoped — zero-cost cinematic vignette, wind-rush ambience tied to speed, and a fourth graphics preset **Low** (0.75× pixel ratio, no shadows/traffic/lamps) alongside Ultra/High/Balanced and the existing auto-adjusting resolution. Lots of the directive was already in place (verified, listed); what's not possible here (SSAO/bloom post chain, measured FPS, photogrammetry facades) is explicitly listed in `PROJECT_AUDIT.md` Appendix H — no fake claims.
> - **Pass 9 (2026-12-26):** vehicle physics overhaul — real velocity/heading split (`latVel` sideslip model, not faked rotation). Speed-sensitive progressive steering (1.0×→0.57× lock as speed rises), progressive turn-in (7→9.5 Hz), pulsating arcade ABS that keeps steering alive during 60→0 stops, engine braking, punchier mid-range, launch-control wheelspin (~1.1 s) + throttle-handbrake burnouts, handbrake rear axle loses ~70 % lateral grip → controllable, holdable, recoverable drifts; grip recovers on release. Off-road/rain/storm grip multipliers; impacts scrub slide; chase cam swings toward the velocity vector mid-drift; jacked cars get the same model. **Static verification only — you must drive it; test checklist in `PROJECT_AUDIT.md` Appendix I.**
> - **Pass 10 (2026-12-26):** chop shops are now actual drive-in garages — the mouth faces the road head-on, the whole front is drivable (only back wall, side walls and mouth pillars collide), clear `PULL IN & STOP · $200` signage, service radius widened to 9.5 m, and the job now fully repairs the hero car (carHp/dead/warnings reset). Details: `PROJECT_AUDIT.md` Appendix J.

An open-world driving/exploration game set in **real Denver, Colorado**, built
from actual survey data: lidar terrain (2 m DEM), 9,386 building footprints with
heights and ground elevations, 1,891 road centerlines with widths/speeds/one-way
flags, 21,971 inventoried trees, 24,881 signs, 313 signals and 154 landmarks.

Engine: **Unreal Engine 5.9**, C++ (`Source/RealDenver`) + Editor Python import
pipeline (`Source/RealDenverEditor/Import`). Plugins: Chaos Vehicles, Enhanced
Input, PCG, PythonScriptPlugin, EditorScriptingUtilities.

> **Hardware reality check:** this project was authored and compile-checked in a
> headless sandbox with no GPU. The C++ compiles cleanly against UE 5.9, but
> nothing was rendered or play-tested in-engine. On a machine without a discrete
> GPU, UE5 will still run but photoreal targets (Lumen/Nanite/RT) are not
> achievable — use the Low quality preset. Expect to assign real vehicle/building
> meshes (see below); the code and data are complete, the art pass is yours.

## Layout

```
Source/RealDenver/
  Core/      GameMode, PlayerController, HUD, GameInstance, settings subsystems
  Player/    ARDPedestrianCharacter (Enhanced Input, 1st/3rd person)
  Vehicles/  ARDDrivableVehicle (Chaos Vehicles, data-driven FRDVehicleSpec),
             URDVehicleLibrary (registry), vehicle manager, enter/exit component
  AI/        ARDTrafficAIController + URDTrafficSubsystem (traffic on real roads)
  World/     URDWorldSubsystem: roads/buildings records, geo<->UE conversion,
             lidar terrain sampling; FRDBuildingRecord/FRDRoadRecord (RDGeoData.h)
  Systems/   Weather + time-of-day, ambience audio, asset library (materials/meshes)
Import/Geo/  Denver data (.json.gz canonical; .json runtime copies) - see
             Import/Geo/LICENSE_manifest.md for sources
Import/Vehicles/vehicle_specs.json   12 drivable vehicle specs (sedan..semi..bus)
Content/Python/rd_setup.py           editor bootstrap: build_downtown() etc.
```

Coordinates: geo E/N in meters from lon −104.99980, lat 39.74725
(`Import/Geo/meta.json`). UE: `X=E*100, Y=N*100, Z=elev_m*100` (cm).

## Build & run (your PC)

1. Install **Unreal Engine 5.9** (Epic Launcher). Clone/copy this folder,
   right-click `RealDenver.uproject` → *Generate Visual Studio project files*
   (or open; it will prompt), then open the project. First open compiles the
   C++ modules — let it finish.
2. Create/load a level. In **World Settings**, set *GameMode Override* =
   `RDGameMode`. Save the level.
3. Build the city from the data (editor Python console, or
   `Window > Developer Console`):

   ```python
   from rd_setup import build_downtown, build_vehicle_library
   build_downtown()            # terrain mesh + buildings + roads + trees + signs/signals + nav bounds
   build_vehicle_library()     # /Game/RealDenver/Vehicles/DA_VehicleLibrary
   ```

   Commandlet alternative:
   `UnrealEditor-Cmd RealDenver.uproject -run=pythonscript -script="Source/RealDenverEditor/Import/rd_import_geo.py"`

   `build_full()` instead builds the full 4.4×3.3 km tiles. Sections can be
   rebuilt individually: `from rd_import_geo import build_roads` etc.
4. **Build > Build Navigation** (F6), then save the level and Play.

### Imported content (v1 fidelity notes)

- **Buildings** are ISM box massing per real footprint bbox/height/base
  elevation (exact footprint extrusion is phase 2). Materials are flat colors
  created by the importer (`/Game/RealDenver/Materials/M_RD_*`); plug facade
  materials into `URDAssetLibrarySubsystem.BuildingMaterials` per type.
- **Roads** are flattened ISM segments following real centerlines/widths,
  draped on the lidar terrain.
- **Terrain** is a real lidar DEM mesh (downtown tile by default, 8 m mesh grid).
- **Trees/signs/signals** are ISM placeholder massing at inventoried locations.
- **Vehicles**: specs exist for 12 classes, but `mesh` is empty until you import
  vehicle skeletal meshes (Fab/Sketchfab/your own). Set `mesh` in
  `Import/Vehicles/vehicle_specs.json`, adjust wheel `bone_name`s to match each
  skeleton, re-run `build_vehicle_library()`, then assign the library to
  `URDTrafficSubsystem.DefaultVehicleLibrary` / spawn via the vehicle manager.
  A vehicle with no mesh still simulates but is invisible — by design, so the
  pipeline fails loudly instead of silently shipping placeholders.

### Input setup (one-time, ~5 minutes)

Gameplay code binds Enhanced Input assets by soft path (slots on
`ARDPedestrianCharacter` / `ARDPlayerController`). Create in the editor:

- `IA_Move` (Axis2D: WASD), `IA_Look` (Axis2D: mouse), `IA_Jump` (bool: Space),
  `IA_EnterVehicle` (bool: E) — vehicle driving uses the Chaos Vehicles default
  input axes unless you bind your own actions on the vehicle pawn.
- One `InputMappingContext` mapping the above; assign it to the character and
  player controller slots above.

### Runtime world data

`URDWorldSubsystem.LoadGeoDirectory("Import/Geo")` reads the plain-JSON copies
in `Import/Geo` (the importer regenerates them from `.json.gz`). Call it from
your level/GameMode at runtime for traffic spawning on real roads; the editor
importer bakes the static city into the level.

## Quality presets

`URDSettingsSubsystem` applies Low→Cinematic scalability presets
(`ERDQualityPreset`); RDGameInstance restores the saved preset at boot.
Weak/integrated GPUs: use **Low**.

## Regenerating the DEM

`Import/tools/gen_terrain_from_lidar_rasters.py` rebuilds `terrain_*.raw` and
re-snaps building bases from the intermediate 1 m lidar rasters described in
`Import/Geo/LICENSE_manifest.md` (rasters themselves are not shipped).
