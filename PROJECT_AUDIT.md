# Real Denver — Project Audit (2026-12-26)

**Branch:** `arena/e0d412f1-denvers-most-wanted` (branched from `main` @ `f1cbce3` "Initial commit")
**Scope:** import the Google Drive project into this repo, make it previewable, and audit it. This is **not** a game build — per the master directive, this session is the audit session.
**Date:** 2026-12-26 (UTC)

> **What this environment is — read this first.**
> This audit was produced in a sandbox with: **no Unreal Engine toolchain, no GPU, no browser, ~2 GB RAM, and a file-syncing filesystem.** Consequently:
> - The C++ was **never compiled here**. No claim is made that it builds in this environment.
> - The browser preview was **never rendered here**. It was verified only by static checks + HTTP serving of every file it fetches (all HTTP 200).
> - Everything labelled *"verified"* below was actually observed in this session. Everything labelled *"claimed"* is the project author's own status doc, reproduced, not independently confirmed.
> - One file-type accident happened: the root `index.html` was deleted once and re-fetched from Drive; it was re-fetched and then normalized by the Rocket-Loader fix (see Appendix A). No project data was lost.

**Commits produced this session:**
| Commit | Contents |
| --- | --- |
| `6ecd68a` | Import Real Denver project from Google Drive (verbatim bytes, paths preserved; 330 files, ~211 MB) |
| `e3d9ad7` | preview: strip Cloudflare Rocket Loader obfuscation so the full-city preview boots anywhere (4 HTML files, logic untouched) |
| (this commit) | `PROJECT_AUDIT.md` (this file), merged root `README.md` with verification status |

---

## 1. Existing project inventory

### 1.1 Repository tree (as imported)

```
.                       repo root == UE project root == static site root
├─ README.md            project README (imported verbatim; see merged root README)
├─ RealDenver.uproject  EngineAssociation "5.9"; plugins: ChaosVehicles, EnhancedInput, PCG,
│                       GeometryScripting, PythonScriptPlugin, EditorScriptingUtilities,
│                       ModelingToolsEditorMode
├─ index.html           redirect → preview/index.html (meta refresh + JS location.replace)
├─ .gitignore           UE generated dirs, Python, OS cruft (173 B)
├─ Config/
│   ├─ DefaultEngine.ini  renderer defaults: Lumen + VSM + TSR + volumetric fog (author-added)
│   └─ DefaultGame.ini    RDDeveloperSettings: GeoDataMountPoint, AssetLibraryRoot
├─ Source/
│   ├─ RealDenver.Target.cs, RealDenverEditor.Target.cs
│   ├─ RealDenver/            runtime module (API macro REALDENVER_API)
│   │   ├─ Core/      RDGameInstance, RDGameMode, RDHUD, RDPlayerController, RDPlayerState,
│   │   │             RDDeveloperSettings, RDSaveSettings, RDSettingsSubsystem, RDTypes.h
│   │   ├─ Player/    RDPedestrianCharacter (Enhanced Input, 1st/3rd person)
│   │   ├─ Vehicles/  RDDrivableVehicle (Chaos AWheeledVehiclePawn), RDVehicleLibrary,
│   │   │             RDVehicleManagerSubsystem, RDVehiclePlayerComponent, RDVehicleSpec.h
│   │   ├─ AI/        RDTrafficAIController, RDTrafficSubsystem
│   │   ├─ World/     RDGeoData.h (FRDBuildingRecord/FRDRoadRecord/FRDTerrainMeta),
│   │   │             RDWorldSubsystem (UWorldSubsystem)
│   │   └─ Systems/   RDWeatherSubsystem, RDAmbienceSubsystem, RDAssetLibrarySubsystem
│   └─ RealDenverEditor/     editor-only module
│       └─ Import/    rd_import_geo.py (22.4 KB), rd_import_free_assets.py (12.4 KB),
│                     rd_import_vehicles.py (5.8 KB)
├─ Import/
│   ├─ Geo/           30 files — real Denver data (see 1.3)
│   ├─ FreeAssets/    177 MB — CC0 library (manifest.json, LICENSES.md): HDRI (2),
│   │               17 glTF props w/ 1K textures, 11 texture material sets (1K/2K)
│   ├─ tools/         8 Python generators/fetchers (provenance chain for Geo)
│   └─ Vehicles/      vehicle_specs.json (12 specs: sedan…semi…bus)
├─ Content/Python/    rd_setup.py (editor bootstrap: build_downtown(), build_vehicle_library()…)
├─ preview/           46 files, 12 MB — self-contained three.js "Full City Live Preview"
│   ├─ index.html    891 KB (embedded AI-generated splash poster data-URI; full game)
│   ├─ three.min.js  608 KB, tex/ (6 jpgs), splash_bg.jpg / splash_enter.png / splash_loading.png
│   ├─ probe37.html (466 KB dev artifact), index_v1_backup.html (36 KB)
│   └─ *_preview.png screenshots (dev evidence, ~4.5 MB)
├─ GRAPHICS_UPGRADE_STATUS.md   author status doc (2026-12-22)
├─ POSTER_STORY_STATUS.md       author status doc (2026-12-22, patches S1–W)
└─ PROJECT_AUDIT.md             this file
```

### 1.2 Counts & sizes

| Metric | Value |
| --- | --- |
| Files (git tracked) | 330 |
| Total working tree | ~211 MB (.git pack ≈ 194 MB) |
| Source C++/Python LOC | **3,076** (Runtime ~800 LOC C++, Editor importer ~1,300 LOC Python) |
| Largest file | `Import/Geo/terrain_2m.raw` — 7,260,000 B (verified nx·ny·2 = 2200·1650·2 ✓) |
| Top-level sizes | Import/ 201 MB · preview/ 12 MB · Source/ 257 KB · Config/ 8 KB |
| Zero-byte files | none |

### 1.3 Real-world data inventory (counted from the JSON, not from docs)

| Layer | Records | | Layer | Records |
| --- | --- | --- | --- | --- |
| buildings | 9,386 | | streams | 19 |
| roads | 1,891 | | curbs | 4,201 |
| sidewalks | 14,177 | | rails | 220 |
| trees | 21,971 | | bridges | 170 |
| signs | 24,881 | | parks | 33 |
| signals | 313 | | landmarks | 154 |

Terrain: `terrain_2m.raw` 2200×1650 @2 m (4.4×3.3 km, zmin 1569.17 m, uint16, `Z = zmin + raw/100`);
`terrain_downtown_2m.raw` 1300×1100 @2 m (2.6×2.2 km). Both from DRCOG tile CO_DRCOG_2_2020 (lidar).
Origin lon −104.99980, lat 39.74725 (`Import/Geo/meta.json`). UE mapping: `X=E*100, Y=N*100, Z=elev*100`.

### 1.4 Documentation shipped with the project

- `GRAPHICS_UPGRADE_STATUS.md` — author's asset-pipeline audit (2026-12-22): free-asset library, full-metro OSM map (635k buildings / 201k roads — **not included** in the Drive copy, see §5/§7), UE renderer changes, metro preview mode `?geo=metro`.
- `POSTER_STORY_STATUS.md` — author's poster/story/siren/color pass (2026-12-22): "DENVER's MOST WANTED" splash, 3-chapter story mode, lock-on aim, minimap zoom, ~700 stealable parked cars, traffic 84, NPC pool 700.
- Both docs repeatedly state that **no UE editor was ever run and no GPU browser screenshot was ever taken**; logic was verified by node test suites (patchG 22/22, metrofar 14/14, story 28/28, autoaim 6/6, map 16/16, locknav 11/11 — all PASS, author-run). The test suites themselves are **not in this repo** (they lived in the non-imported `pptr-probe/` tooling folder), so they cannot be re-run here either.

### 1.5 Deliberately not imported (Drive root, sibling of `RealDenver/`)

`.conda/` (env specs), `.mamba/` (package cache), `pptr-probe/` (Puppeteer/probe harness), `Unselected files/` (`splash_bg-ezuol2-1.jpg`, an unused alternate) — environment/tooling and a duplicate asset, not project files. Nothing from them was copied.

---

## 2. Unreal Engine version and compatibility report

| Item | Value | Notes |
| --- | --- | --- |
| Engine association | **UE 5.9** (`"EngineAssociation": "5.9"`) | Current-generation engine; not LTS (UE5 has no LTS line; 5.4/5.5/5.6 widely used in production) |
| Targets | `RealDenverTarget` (Game), `RealDenverEditorTarget` (Editor) | `BuildSettingsVersion.Latest`, `EngineIncludeOrderVersion.Latest` |
| Platforms | Not specified (no `<Platform>` restrictions; PC-centric) | No console/mobile packaging config present |
| C++ standard | UE5 default (C++17/20-compatible) | No custom `-std` flags; shared PCHs |
| Runtime module | `RealDenver` (Default loading phase) | Deps: Core, CoreUObject, Engine, InputCore, EnhancedInput, PhysicsCore, Chaos, ChaosVehicles, ChaosVehiclesCore, AIModule, NavigationSystem, GameplayTasks, Json, AnimGraphRuntime, UMG, Slate, SlateCore, DeveloperSettings, RHI |
| Editor module | `RealDenverEditor` (PostEngineInit, Editor-only) | Deps: UnrealEd, Slate(+Core), EditorStyle, EditorSubsystem, Projects, PythonScriptPlugin, EditorScriptingUtilities, AssetTools, ContentBrowser, LevelEditor, Json(Utilities), **RealDenver** |
| Plugins enabled | ChaosVehiclesPlugin, EnhancedInput, PCG, GeometryScripting, PythonScriptPlugin (Editor), EditorScriptingUtilities (Editor), ModelingToolsEditorMode (Editor) | **All stock 5.x plugins**; no third-party engine plugins; no source-built plugins |
| Renderer config | Lumen GI + reflections, Virtual Shadow Maps, TSR upscaling, volumetric fog, 4 GB streaming pool, LOD bias 0.8, contact shadows (extended 2026-12-26 in the graphics pass; `Config/DefaultEngine.ini`) | Requires **DX12 or Vulkan (SM6)**; DX11 cannot run Lumen/VSM. File takes effect on editor restart (as noted in the file itself) |
| Input system | Enhanced Input (code binds by soft path) | **No InputMappingContext/IA assets exist yet** — see §5 |
| Assets format | None yet (zero `.uasset`) | Import pipeline is editor-Python (`unreal` module) invoked manually |

**Compatibility verdict: UE 5.9 is the correct engine for this project; nothing in it requires migration.**
Risks are ordinary 5.x-API-drift items in the editor Python importer (see §6.3), plus settings that only work on DX12/Vulkan.

**Plugin utilization check:** PCG and GeometryScripting are enabled but referenced nowhere in the shipped C++/Python (reserved for the metro-scale import). `AnimGraphRuntime` and `UMG`/`Slate` are declared but the code contains no UMG widgets (HUD is a bare `AHUD` subclass) — declared-but-unused dependencies add compile surface; prune deliberately later rather than accidentally.

---

## 3. C++ architecture report

### 3.1 Module & dependency graph

```
RealDenverEditor (Editor) ──depends on──> RealDenver (Runtime)
        │                                        │
        └─ uses unreal.* Python API              └─ depends on: Engine/Chaos/AIModule/NavigationSystem/UMG…
           + UnrealEd C++ APIs                      NO dependency back to the editor module ✓
```

One-way dependency, no cycles. Both modules are thin (see LOC). The editor module contains no game logic — it generates content; the runtime module contains no editor APIs — clean cook path.

### 3.2 Class map (Runtime, `REALDENVER_API`)

| Folder | Class | Role | State |
| --- | --- | --- | --- |
| Core | `ARDGameMode` | default GameMode (pawn = pedestrian? set in class) | minimal (`.cpp` 620 B) |
| Core | `ARDGameInstance` | boot: quality preset restore, RDSettingsSubsystem handshake | minimal |
| Core | `ARDPlayerController` | Enhanced Input binding (soft paths) | minimal |
| Core | `ARDPlayerState` | trivial | stub |
| Core | `ARHHUD`→`RDHUD` | bare AHUD subclass | stub |
| Core | `ARDDeveloperSettings` | `UDeveloperSettings`: GeoDataMountPoint, AssetLibraryRoot | fine |
| Core | `ARDSaveSettings` | USTRUCT for saved graphics settings | fine |
| Core | `URDSettingsSubsystem` | apply Low→Cinematic scalability presets | present |
| Player | `ARDPedestrianCharacter` | 1st/3rd person, Enhanced Input | present, **unbound assets** |
| Vehicles | `ARDDrivableVehicle` | `AWheeledVehiclePawn` + data-driven `FRDVehicleSpec` via `URDVehicleLibrary` | complete logic; **no skeletal meshes** |
| Vehicles | `URDVehicleLibrary` | registry DataAsset (built by `build_vehicle_library()`) | present |
| Vehicles | `URDVehicleManagerSubsystem` | spawn/manage fleet | present |
| Vehicles | `URDVehiclePlayerComponent` | enter/exit vehicle on pawn | present |
| AI | `ARDTrafficAIController` | AIController for traffic (destination assignment) | minimal (1.3 KB) |
| AI | `URDTrafficSubsystem` | `UWorldSubsystem` spawn/maintain traffic on real roads | present, unproven |
| World | `FRDBuildingRecord / FRDRoadRecord / FRDTerrainMeta` | typed mirrors of Geo JSON | correct, documented |
| World | `URDWorldSubsystem` | `UWorldSubsystem`: parse buildings/roads JSON, load uint16 DEM, bilinear elevation sampling, geo↔world conversions, random/nearest road point queries | **most complete module** (9.3 KB cpp) |
| Systems | `URDWeatherSubsystem` | time-of-day / weather scaffold | present |
| Systems | `URDAmbienceSubsystem` | audio ambience scaffold | present (no assets) |
| Systems | `URDAssetLibrarySubsystem` | material/mesh registry (BuildingMaterials[] etc.) | present (unassigned) |

### 3.3 Data model

Geo data flows: `.json.gz` (canonical, shipped) → decompressed `.json` (runtime, regenerated by `rd_import_geo.ensure_plain_jsons()`) → editor importer bakes **ISM actors into the level** (build-time) *and* `URDWorldSubsystem` parses the same JSON at runtime (for traffic spawning/queries). `terrain_*.raw` is uint16 LE, row 0 = south, `Z = zmin_m + raw/100`.

### 3.4 Strengths

- Clean Runtime/Editor split; single-direction deps; API macros used consistently; USTRUCT BlueprintTypes; subsystems instead of singletons; data-driven vehicles (spec JSON, not hardcoded classes); world-agnostic geo↔UE conversion in one subsystem; terrain bilinear sampling with bounds checks; JSON parse failures log rather than crash (claims — code inspection, not runtime test).
- The importer (`rd_import_geo.py`) builds terrain, buildings (ISM box massing), roads, trees, street furniture, landmarks, nav bounds — `build_downtown()`, `build_full()`, `build_metro()` entry points all defined.

### 3.5 Concerns (architecture-level)

1. **Runtime JSON parsing of 4.5 MB `buildings.json` on the game thread** at level boot (traffic needs it). Acceptable for bring-up; bake to a binary asset or memory-map in Phase 2.
2. **Duplicate data copies** (.json.gz canonical + .json runtime copies, both committed) — drift risk; `ensure_plain_jsons()` mitigates in editor.
3. **`AnimGraphRuntime`, `UMG`, `Slate` declared but unused** — prune or use.
4. **No interface/abstraction for "city content"** between importer and runtime — fine at this scale; revisit if Metro lands (~635k buildings will need World Partition + HLOD, not ISMs in one level).
5. **`RDGameMode` exists but nothing proves it is assigned anywhere** — no level, so no World Settings override exists. The project cannot spawn the player right now even if compiled.

---

## 4. Existing functional systems

Status legend: **Code** = written and present · **Author-claimed** = shipped in docs as working, unverified here · **Verified here** = observed this session · **Missing** = absent.

| # | System | What exists | Status |
| --- | --- | --- | --- |
| 1 | Terrain (lidar DEM → mesh) | importer `build_terrain()`; runtime sampler in `URDWorldSubsystem` | Code; data verified present (2 tiles) |
| 2 | Buildings | ISM box massing w/ per-footprint height/base (`build_buildings`) | Code; data verified (9,386) |
| 3 | Roads | ISM segments on centerlines, draped on lidar | Code; data verified (1,891) |
| 4 | Trees / signs / signals / street furniture | ISM placeholders at inventoried positions | Code; data verified (21,971 / 24,881 / 313) |
| 5 | Landmarks / nav bounds | `build_landmarks`, `build_nav_bounds` | Code; data present (154) |
| 6 | Geo→UE coordinate pipeline | `meta.json` origin, `GeoToWorld/WorldToGeo` | Code; meta verified |
| 7 | Vehicle simulation | Chaos Vehicles pawn + spec JSON (12 specs) | Code; **no vehicle meshes** |
| 8 | Traffic AI | spawn on real roads w/ destinations | Code; minimal AI, never run |
| 9 | Player on foot | Enhanced Input character | Code; **no IMC/IA assets** |
| 10 | Enter/exit vehicles | `RDVehiclePlayerComponent` | Code; untested |
| 11 | Settings / scalability presets | `URDSettingsSubsystem`, `RDGameInstance` boot restore | Code; untested |
| 12 | Weather / time-of-day | `URDWeatherSubsystem` | Code scaffold; no effects/actors |
| 13 | Ambience audio | `URDAmbienceSubsystem` | Code scaffold; no assets |
| 14 | Save settings | `RDSaveSettings` USTRUCT | Code; no serialization pipeline |
| 15 | Editor import pipeline | `rd_import_geo.py` (build_all/downtown/full/metro) | Code; Python, never run here |
| 16 | Free-asset ingestion | `fetch_free_assets.py` (already run; manifest + LICENSES committed) | **Author-claimed complete** (30/30 CC0) |
| 17 | Vehicle library build | `build_vehicle_library()` | Code; never run |
| 18 | Browser preview ("Full City Live Preview") | three.js; downtown mode (default), `?geo=metro`, `?geo=wide`; story mode 3 chapters; sirens; ~700 parked cars; traffic; NPCs; auto-aim; minimap zoom; splash; save settings in localStorage | Code present; **hosting fixed this session**; serving verified; **never rendered here** |
| 19 | Repo import + preview hosting | commits `6ecd68a`, `e3d9ad7` | **Verified** |
| 20 | Data serving for preview | all 22 files the page fetches return HTTP 200 | **Verified** |

**Headline:** everything is at the "written, data-in-hand" stage; nothing is at the "running, rendered, played" stage in this environment.

---

## 5. Missing systems

Ordered by blocking effect on "load the project and preview the full city" in UE:

1. **No levels (`Content/Maps/*.umap`)** — the project opens with nothing; no World Partition config, no lighting rig, no PlayerStart.
2. **Enhanced Input assets** — `IA_Move`, `IA_Look`, `IA_Jump`, `IA_EnterVehicle` + a mapping context; code binds by soft path and will no-op without them. (Author documents this as a "~5 minute" setup.)
3. **No `.uasset` content whatsoever** — zero meshes, materials, textures imported; the CC0 library (§7) is raw files awaiting the import pipeline.
4. **Vehicle skeletal meshes** — `vehicle_specs.json` has 12 specs, all `"mesh": ""`; cars simulate invisibly **by design** (fail-loud), but there is nothing to see until you import vehicle meshes (Fab/Sketchfab/Megascans/own) and re-run `build_vehicle_library()`.
5. **Facade materials** — importer creates flat `M_RD_*` materials; `URDAssetLibrarySubsystem.BuildingMaterials` is empty; no textured/windowed facades, no roof variation.
6. **Exact-footprint building extrusion** — v1 is box massing; real footprint extrude + Nanite is Phase 2 (author's own note).
7. **Navmesh / pedestrian AI** — nothing proves F6 navigation was ever built; `ARDPedestrianCharacter` has no AI driver; traffic AI is minimal (nearest-road + destination; no lane discipline, signals despite 313 signal records, right-of-way, turn queues).
8. **HUD / UI** — `RDHUD` is empty; no speedo, no objective marker, no pause menu, no settings UI (subsystem only).
9. **Save games** — no `SaveGame` object pipeline; `RDSaveSettings` is an in-memory struct.
10. **Audio content** — ambience subsystem with zero sound assets; no radio, no engine loop.
11. **Atmosphere & lighting actors** — renderer ini references volumetric fog but no ExponentialHeightFog actor, DirectionalLight, SkyAtmosphere, or PPV exists in any level (there are no levels).
12. **Story/quest/police logic (UE side)** — exists only in the JS preview (3 chapters, $-bonuses); the UE game has no quest framework, no wanted system, no objectives.
13. **Metro/Wide datasets** — `Import/GeoMetro/` and `Import/GeoWide/` (full 57×36 km metro: ~635k buildings, 201k roads, airport, far-buildings tiles) are **referenced by `?geo=metro|wide` but are NOT in this repo or in the Drive copy** — those preview modes will fail to load. Default downtown mode is unaffected (all its files are present and serve 200).
14. **`farbuildings.json.gz`, `Import/GeoWide/tiles/*`, `airport.json`, `major_roads.json`, `index.json`, `landmarks_wide.json`** — same missing metro/wide set.
15. **CI/CD** — no `.github/workflows`; no BuildGraph; nothing compiles UE on push (and note: compiling UE 5.9 in hosted CI requires an Epic-licensed runner — see §8).
16. **Tests** — UE Automation tests: none. Preview node suites: exist on author's machine, not committed.
17. **Root LICENSE** — FreeAssets has `LICENSES.md` (CC0) and Geo has `LICENSE_manifest.md` (Denver Open Data / DRCOG lidar), but there is no root LICENSE for the code or an EULA for the game.
18. **`.gitattributes` / Git LFS setup** — see §7.6 (git-lfs unavailable in this sandbox; policy and migration command provided).
19. **Cooked/packaged builds** — nothing; .uproject has no packaging sections beyond defaults.
20. **Localization, accessibility, platform targets** — none.

---

## 6. Compilation and dependency risks

### 6.0 Honesty statement

**Nothing in this repository has been compiled by the tool that produced this audit.** There is no UE 5.9 toolchain here; the closest available evidence is (a) author docs claiming the code "compiles cleanly against UE 5.9" (2026-12-22, author's machine), and (b) source inspection in this session. Treat (a) as true-until-broken, not as verified.

### 6.1 Build-blocking risks (must resolve in the first editor session)

| # | Risk | Likelihood | Mitigation |
| --- | --- | --- | --- |
| B1 | **No UE 5.9 toolchain on this machine** — cannot compile, cannot cook, cannot Play | certain here | Do Phase 1 (M1) on a UE 5.9 dev PC (see §10) |
| B2 | Editor-Python API drift — `rd_import_geo.py` targets `unreal.*` (FSoftObjectPaths, ISM components, asset tools) whose property/ctor names shift between 5.x releases | high (small) | Expect ≤1 day of fixes in first import run; fix-forward on branch |
| B3 | `FileVersion: 3` uproject + `BuildSettingsVersion.Latest` — requires the *exact* installed 5.9 to match or be newer | low | Install 5.9.x; or pin `BuildSettingsVersion.V5_4`-style on downgrade (not recommended) |
| B4 | First open compiles 2 modules; any error there blocks everything downstream | — | Capture `Saved/Logs/`; fix; commit |

### 6.2 Rendering/runtime risks

| # | Risk | Notes |
| --- | --- | --- |
| R1 | **Lumen + VSM + TSR require DX12/Vulkan (SM6)** — on DX11 the project will error or fall back; on weak GPUs it will be unusable | Author already ships `ERDQualityPreset::Low` path via `URDSettingsSubsystem`; use it |
| R2 | `r.Streaming.PoolSize=4096` (raised from 2048 in the graphics pass) may exceed iGPU texture budgets | ini documents the 2048 fallback; Low preset remains for weak GPUs |
| R3 | `DefaultEngine.ini` renderer block applies **on editor restart only** | As the file itself warns |
| R4 | uint16 DEM endianness assumed LE; `nx*ny*2 = 7,260,000` ✓ but `raw_div` is 100 while metro GeoMetro uses 50 — check per-file `terrain_*.json` (`terrain_2m.json` says `raw/100` ✓) | verified for downtown + default tile |
| R5 | Runtime `JSON.parse` of 4.5 MB on game thread at boot | hitch once; bake to binary asset later |
| R6 | `.json`/`.json.gz` duplication can drift silently | single-source: `.json.gz` + `ensure_plain_jsons()` in importer |

### 6.3 Dependency risks

| # | Dependency | Risk |
| --- | --- | --- |
| D1 | UE stock plugins only — no third-party engine deps | **low** — good hygiene |
| D2 | Python importer requires PythonScriptPlugin in editor builds | editor-only ✓ correct TargetAllowList |
| D3 | PCG + GeometryScripting enabled, unused | dead weight; harmless; remove or use |
| D4 | ChaosVehicles: spec JSON assumes bone names matching imported skeletons — **will silently wallow if wrong** | validate on import in M3 |
| D5 | `ubt` module deps: `EditorStyle` (deprecated-ish) in editor module | compiles today; migrate to `EditorStyle`→`EditorWidgets` if warnings-as-errors enabled |
| D6 | `AnimGraphRuntime`, `UMG`, `Slate*` declared, unused in Runtime | prune at leisure |
| D7 | **No network/version-locked dependency manifest** for the data pipeline (Python tools use stdlib + numpy? check per-script headers before running at scale) | document env in Phase 2 |
| D8 | GitHub repo stores binaries inline (no LFS — see §7.6) | clone = 211 MB; fine now; migrate before Metro import |

### 6.4 Legal/licensing risks

| # | Item | Risk |
| --- | --- | --- |
| L1 | Splash poster is **AI-generated** (per POSTER_STORY_STATUS.md) | redistribution/commercial rights unclear — replace or license for release |
| L2 | Geo data = City & County of Denver Open Data (public domain-ish, verify terms) — NOT ODbL; the OSM/ODbL note applies only to the absent Metro set | verify before monetization |
| L3 | Lidar = DRCOG tile CO_DRCOG_2_2020 (regional open data) | verify redistribution in packaged builds |
| L4 | CC0 assets (Poly Haven, ambientCG) | no attribution required; manifest retained ✓ |
| L5 | `pptr-probe`/`.conda` excluded from repo — they contained no licensed content lost | none |

---

## 7. Asset and storage report

### 7.1 FreeAssets (177 MB, `Import/FreeAssets/`)

| Group | Assets | Files | Size | License |
| --- | --- | --- | --- | --- |
| Textures (Poly Haven) | 7 materials (asphalt_01/02, brushed_concrete, brick_pavement_02, brick_wall_001, bicolour_gravel, box_profile_metal_sheet) | 6–7 maps each (1K/2K) | ~120 MB | CC0 1.0 |
| Textures (ambientCG) | 4 (Asphalt006, Asphalt013, Concrete022, Ground037) | 6–7 maps each (1K) | ~35 MB | CC0 1.0 |
| Models (glTF 1K) | 17 props (2 barriers, hydrant, trash can, seating, bench, 2 lamps, fence, poles, 5 veg/rock) | gltf + 3–12 jpg maps each | ~45 MB | CC0 1.0 |
| HDRI | 2 (`kloppenheim_06_puresky.hdr` 4.4 MB, `highway_bridge_sunset.exr` 5.7 MB) | 2 | ~10 MB | CC0 1.0 |
| Manifest/licenses | `manifest.json` (99 KB — per-file sizes + MD5s + source URLs), `LICENSES.md` | 2 | ~100 KB | — |

`manifest.json` declares `total_bytes = 192,966,589` (≈184 MiB, incl. 2K sets) with zero failures. All 30 assets are CC0 1.0, commercial use allowed. **No asset has been imported into UE yet** — these are raw files; "integrated" applies only after the Phase 1/3 import runs.

### 7.2 Geo data (24 MB, `Import/Geo/`)

| File set | Size | Purpose |
| --- | --- | --- |
| Layers `*.json` + `*.json.gz` (13 layers) | ~18 MB | buildings, roads, sidewalks, curbs, trees, signs, signals, parks, streams, rails, bridges, landmarks |
| `terrain_2m.raw` + `.json` | 7.3 MB | lidar DEM 4.4×3.3 km (2 m) — downtown tile |
| `terrain_downtown_2m.raw` + `.json` | 2.9 MB | lidar DEM 2.6×2.2 km — tight downtown crop |
| `LICENSE_manifest.md`, `meta.json` | 2 KB | provenance + projection (NAD83 → local meters E/N; origin lon −104.99980, lat 39.74725) |

### 7.3 Preview (12 MB, `preview/`)

`index.html` 891 KB (splash poster embedded as data-URI) · `three.min.js` 608 KB · `tex/` 1.2 MB · splash art 4.7 MB · ~30 dev screenshots 4.5 MB · `probe37.html` 466 KB · `index_v1_backup.html` 36 KB. The screenshots and `probe37.html` are dev artifacts — keep (small) or prune (Phase 2); not required at runtime.

### 7.4 Vehicles (3 KB)

`vehicle_specs.json` — 12 specs (sedan → semi → bus): engine/mass/brake/wheel/suspension data + **`"mesh": ""` for all 12** (fail-loud design). No vehicle content shipped.

### 7.5 Repo-scale storage

211 MB working tree / ~194 MB pack. Largest single file 7.26 MB. No file approaches GitHub's 100 MB per-file cap; repo is far below recommended 1 GB soft cap. **However, the author's metro import (~635k buildings, 201k roads — `Import/GeoMetro/` ~hundreds of MB) and any future facade/texture content will push this past comfortable plain-git territory — migrate to LFS before that lands (see 7.6).**

### 7.6 Git LFS — status and exact migration

git-lfs is **not installed in this sandbox**, and this environment cannot install it: no `apt` access, `github.com/git-lfs/git-lfs` release asset hosts are blocked (curl exit 35 / 000), and the `git-lfs` packages on npm/PyPI are placeholders or fetch-only clients that cannot push. Inline (non-LFS) binaries were therefore committed — working, but documented here as tech debt.

Ready-to-run migration on any machine with git-lfs ≥ 3.x:

```bash
git lfs install
git lfs migrate import --everything \
  --include="Import/FreeAssets/**"
# IMPORTANT: do NOT LFS preview/** or Import/Geo/** — GitHub Pages serves
# pointer files, not bytes, and the browser preview fetches those directly.
# If LFS coverage of Geo is desired instead, host the preview elsewhere
# (e.g., a release asset or CDN) and include Import/Geo/** as well.
git push --force-with-lease origin arena/e0d412f1-denvers-most-wanted
```

After migration, verify `git lfs ls-files | wc -l` matches expectations, and note that existing clones must `git lfs pull`. **Binary blobs stay in history** (migration rewrites pointers); the pack will grow.

Generated content stays out of git (already honored): `Binaries/`, `Intermediate/`, `DerivedDataCache/`, `Saved/`, `*.sln`, `.venv`, `__pycache__/` — all in `.gitignore` ✓.

---

## 8. Recommended project architecture

1. **Keep the two-module split** (Runtime `RealDenver` / Editor `RealDenverEditor`). Do not merge them; do not add a third module until content exists.
2. **Fix content layout now, before import:**
   ```
   Content/Maps/L_Downtown.umap        (World Partition + One File Per Actor for Phase 4)
   Content/Input/IMC_Default.uasset, IA_Move/Look/Jump/EnterVehicle
   Content/Materials/M_RD_*            (importer-created)
   Content/Assets/…                    (imported FreeAssets via rd_import_free_assets.py)
   ```
3. **Build-time bake, minimal runtime parse.** Keep `urd_world_subsystem` for traffic queries; move static placement to baked ISMs; avoid runtime JSON on the critical path (bake `buildings` into a `UDataAsset` or a compact binary `.uasset` in Phase 2).
4. **World Partition + HLOD for the full city** (4.4×3.3 km is borderline for one map; metro 57×36 km is mandatory-WP). The downtown tile can ship as a simple persistent level.
5. **Data as source of truth:** `Import/Geo/*.json.gz` canonical; `.json` regenerated, never hand-edited; `meta.json` projection constants live in exactly one place (`URDWorldSubsystem`).
6. **Input layer:** one `UInputMappingContext` (Default) + Enhanced Input assets as project content; soft-path pattern already used by code is fine.
7. **Docs as code:** keep `README.md` (operations), this audit, `GRAPHICS_UPGRADE_STATUS.md` / `POSTER_STORY_STATUS.md` under `docs/` (move, don't delete), plus this audit's successor `docs/VERIFICATION_LOG.md` filled in as each phase lands.
8. **CI reality check:** GitHub-hosted runners cannot compile UE 5.9 without an Epic source license and a multi-GB engine install each run — impractical/against EULA for most orgs. Use a self-hosted runner on a machine with UE 5.9 installed: run `RunUAT.bat BuildGraph -script=…` or a simple `UnrealBuildTool → Engine/Build/BatchFiles/Build.bat RealDenverEditor Win64 Development` on push to `main`. Until that exists, "CI green" must mean "docs/data validation only" (e.g., a workflow that validates `manifest.json` MD5s + `python -m json.tool` on all Geo JSON).
9. **Branching:** `main` = protected, always-green; milestone branches `Milestone/M1-bringup`, `Milestone/M2-downtown-playable`, … merged via PR with this audit's §10-style acceptance checklist in the PR body. The current branch `arena/e0d412f1-denvers-most-wanted` remains the integration branch for the import until M1 passes, then PR to `main`.
10. **Dependency hygiene:** prune `AnimGraphRuntime`, `UMG`, `Slate`, `SlateCore`, `EditorStyle` (if unused after first compile); keep plugin list identical to uproject; no new plugins without an ADR note in `docs/`.
11. **Licensing gate (release blocker):** add root `LICENSE` (code) + `docs/THIRD_PARTY.md` aggregating `FreeAssets/LICENSES.md`, `Geo/LICENSE_manifest.md`, and a decision on the AI-generated splash poster; verify Denver Open Data terms for packaged distribution.
12. **Namespacing:** keep `RD` prefix consistently (classes, assets, folders `/Game/RealDenver/…`), as the code already does.

---

## 9. Detailed phased implementation roadmap

Each phase ends with **completion criteria that are actually checkable**. Do not start a phase with the previous phase's criteria red.

**Phase 0 — Repository & import (this session).** ✅ DONE
Criteria: project committed; preview served; audit delivered. → 6ecd68a, e3d9ad7, this file.

**Phase 1 — Editor bring-up ("M1").** UE 5.9 PC; generate VS project files; compile `RealDenverEditor Win64 Development`; open `.uproject`; fix importer API drift; create `L_Downtown.umap` (World Settings → GameMode Override = `RDGameMode`); create IMC/IA assets; `build_downtown()` in Python console; Build Navigation (F6); PIE.
*Completion criteria:* clean compile log committed (`docs/build/phase1_compile_log.txt`); PIE boots; player walks (WASD), jumps (Space), enters a spec'd vehicle (E) and drives 100 m on the downtown tile without a crash; terrain elevation under the car matches DEM within 5 cm at spawn; F6 nav mesh visible green; input assets committed.

**Phase 2 — Downtown vertical slice ("M2").** Facade materials hooked into `BuildingMaterials[]` (≥3 archetypes); textured road/sidewalk/roof materials from the CC0 set; `build_vehicle_library()` with ≥1 real skeletal vehicle mesh; HUD v1 (speed, current objective stub); `RDGameInstance` quality preset persists across runs; settings UI polish on the Low/Med/High presets.
*Completion criteria:* drive a textured car loop around the downtown tile; 60 fps @1080p Low on a 4 GB VRAM GPU; no runtime JSON on the boot critical path (baked asset); zero PIE crashes in a 10-minute soak; PR merged to `main` with before/after screenshots.

**Phase 3 — Content integration ("M3").** All 12 vehicle specs populated with imported meshes; wheel bones matched per skeleton; traffic AI with signal awareness (313-signal records drive stop lines) + pedestrian navmesh crowd (target ≥ 50 walkers); weather presets wired to `URDWeatherSubsystem` (rain/fog/night); ambience assets imported; audio mixed.
*Completion criteria:* traffic stops at red signals (observed); ≥12 drivable spec'd vehicles spawn; nav mesh coverage > 90% of sidewalks; audio audible in PIE; asset audit re-run (§7 regenerated) committed.

**Phase 4 — Full-city scope + story ("M4").** Generate `Import/GeoMetro/` (author's `gen_metro_geo.py`) and `Import/GeoWide/`; World Partition + HLOD; port the JS preview's story mode into UE (3 chapters, objectives, wanted system, police); LOD/streaming budgets for the 57×36 km set; metro HUD.
*Completion criteria:* `?geo=metro`-equivalent UE boot renders the metro bounds; 1 GB VRAM streaming budget respected; story chapter 1 playable end-to-end; memory snapshots committed.

**Phase 5 — Ship prep ("M5").** Licensing gate cleared (§8.11); packaging (Win64) from a clean clone per the runbook; performance certification (Low/Med/High); QA pass; store assets; release notes; tag `v0.9.0-m5`.
*Completion criteria:* packaged build boots on a clean PC; install docs accurate; all licenses filed; no PIE-crashers open.

Effort honesty: on a competent UE team, Phase 1 = days, Phase 2 = 2–4 weeks, Phase 3 = 4–8 weeks, Phase 4 = 8–12 weeks, Phase 5 = 3–6 weeks. Solo, multiply by 2–3×.

---

## 10. Exact next development milestone

**Milestone M1 — "The project opens, compiles, and you can stand and drive in downtown Denver."**
(This is the only milestone this session should have produced; it is blocked on a UE 5.9 PC, not on more code.)

**Prerequisites:** Windows PC with Unreal Engine **5.9** installed via Epic Launcher; Visual Studio 2022 (17.x) with *Game development with C++* + *.NET desktop* workloads; this repo cloned; ~40 GB free disk (engine + intermediates); a GPU that meets UE5 minimums (any DX12/Vulkan card; integrated GPU = Low preset only).

**Checklist (in order):**
1. `git clone` this repo; checkout `arena/e0d412f1-denvers-most-wanted` (or its PR to `main`). `git-lfs pull` is a no-op today (no LFS objects yet).
2. Right-click `RealDenver.uproject` → *Generate Visual Studio project files* (VS2022). If generation fails on missing plugins, reinstall UE 5.9 with the **ChaosVehicles, PCG, GeometryScripting, PythonScript, EditorScriptingUtilities, Modeling Tools** optional components selected.
3. Build `RealDenverEditor` in **Development Editor / Win64**. Capture the full log to `docs/build/phase1_compile_log.txt`. Fix the (expected minor) importer/API-drift errors. Commit fixes on a milestone branch — do not rewrite history.
4. Open the project. Create `Content/Maps/L_Downtown.umap` (empty map with basic sky/light/fog is fine for M1). World Settings → GameMode Override = `RDGameMode`. Save + set as Editor Startup Map & Game Default Map.
5. In the Content Browser: create `IA_Move` (Axis2D), `IA_Look` (Axis2D), `IA_Jump` (Digital bool), `IA_EnterVehicle` (Digital bool), and `IMC_Default` mapping WASD/mouse/Space/E. Assign IMC + IAs on `BP_Pedestrian`-equivalent defaults (or on the C++ class defaults) and on the PlayerController.
6. Open the Python console (`Window → Developer Tools → Python`): `import rd_setup; rd_setup.build_downtown()` then `rd_setup.build_vehicle_library()` (latter is a no-op until meshes exist — log it).
7. `Build → Build Navigation` (F6). Save all.
8. Press **Play**. Verify: player spawns on terrain; WASD moves; Space jumps; terrain height under feet ≈ DEM; E enters the nearest drivable (invisible is OK for M1 — expect this); drive along a real downtown street 100 m; stop. Open `Window → Output Log`, confirm zero `Error:` lines.
9. Commit `L_Downtown.umap`, input assets, and the compile log. Open a PR using this checklist as the acceptance body; check items off with evidence (PIE screenshot, log excerpt).

**Acceptance criteria (all required):** clean compile (0 errors); PIE boots to walkable downtown; vehicle enter/exit works; DEM spot-check within 5 cm; compile log committed; no new warnings that mask errors; all files committed on the milestone branch.

**Explicitly out of scope for M1:** facades, vehicle meshes, story, metro, audio, menus. Do not start M2 until M1's PR is merged.

**If M1 fails:** the failure mode is almost always (a) UE version mismatch → install exactly 5.9; (b) importer Python drift → fix in `Source/RealDenverEditor/Import/*.py` on the milestone branch with the error pasted into the PR; (c) DX11-only GPU → `-D3D12` or Low preset + remove Lumen lines from `DefaultEngine.ini` as a local, documented override (never commit that override).

---

## Appendix A — This session's actions, corrections, and open verification log

**Actions (in order):** enumerated the shared Drive `RealDenver/` tree (11 items; excluded `.conda`, `.mamba`, `pptr-probe/`, `Unselected files/`) → inventoried every file (330) → downloaded all files via the Drive connector (curl blocked: Google hosts 000) → placed them at repo-relative paths identical to the Drive layout → committed verbatim (`6ecd68a`) → discovered and fixed the Cloudflare Rocket Loader obfuscation (`e3d9ad7`) → served the repo root on `0.0.0.0:8080` and confirmed **all 22 files the preview fetches return HTTP 200**, `index.html` → 200 with the redirect, inline game JS passes `node --check` → wrote this audit.

**Corrections made vs. prior session notes:** the data lives at repo root `Import/…` (not `Content/…`); `Content/` holds only `Python/rd_setup.py`; the earlier `google_drive/index.html` (root redirect) was accidentally deleted mid-session and re-fetched (verified 676 B); `preview/index.html` is 891,334 B on disk though Drive's API size field reports 891,096 B (metadata discrepancy; content sanity-checked: valid head/tail, single 468,223-char inline script, `node --check` clean).

**Verification log (what was actually run):**
- `find`/`du`/`wc` over the imported tree — 330 files, ~211 MB, no zero-byte files ✓
- JSON counts (all 13 Geo layers) — match author docs ✓ (9,386 / 1,891 / 21,971 / 24,881 / 313 / 154 / 33 / 19 / 14,177 / 220 / 170 / 4,201)
- `terrain_2m.json` cell math: 2200·1650·2 = 7,260,000 B ✓
- HTTP serving smoke test — all preview-referenced URLs 200 ✓ (via `python3 -m http.server 8080 --bind 0.0.0.0`)
- `node --check` on the extracted inline script ✓
- **Not done (impossible here):** UE compile, PIE, GPU render, screenshot of the running preview, re-running the author's node test suites, git-lfs install/migration, MD5 verification of all `manifest.json` entries (spot-check only), Metro/Wide data generation.

**Known deltas vs. author claims:** author reports node suites all passing on 2026-12-22; those suites are not in the repo and were not re-run; author reports the C++ "compiles cleanly against UE 5.9" — plausible, unverified here; author's screenshots are of the JS preview only, never of UE.

**Live preview (this session):** `http://localhost:8080/preview/index.html` is being served by a background `python3 -m http.server` (repo root as docroot, so `../Import/Geo/…` resolves). It will render the default **downtown full-city** scene on any DX12/Vulkan-less browser with WebGL — no plugins — but it has not been rendered in this sandbox, and `?geo=metro` / `?geo=wide` will not load (datasets not present).

---

## Appendix B — 2026-12-26 gameplay/graphics pass (this session, part 2)

Goal: cars sit on the ground/road, never inside walls; driving feels like driving; preview at production feel without UE.

**Fixes (preview/index.html only; UE untouched):**
1. `sampleElev()` now samples the *actual terrain triangles* (cell split `tx+ty<=1` / else), not bilinear — the renderer tears each cell the same way. Ends vehicles intersecting the ground on folded cells (verified numerically: DEM nodes reproduce exactly, diagonal continuity holds).
2. `placeVehicleMesh()` off-road fallback no longer adds the phantom `ROAD_Y` lift (vehicles hovered ~0.5 m off-road).
3. Parked cars skip any spawn slot whose center is inside a building footprint polygon (`isParkSpotClear`, 1.35 m clearance) — ends "parked in the wall".
4. Driving model: replaced the constant turn-rate formula with a **lateral grip limit** (`aLat/v`, capped, handbrake lowers the limit) — understeer at speed instead of twitch; throttle/brake now smoothstepped (6.5/8 Hz); coast drag 0.02→0.034; grass/dirt scrub drag off-road (roads fast, shoulders scrub).
5. Body language: body-roll from lateral load (≤4.9°) and accel/brake pitch (≤3.2°) layered over terrain slope, smoothed.
6. Camera: chase FOV widens with speed (up to ~+17°, both chase modes); **crash shake** (decaying positional jolt) on heavy impacts; FOV hysteresis from previous pass retained.
7. Audio: synthesized **engine hum + skid** (sawtooth/square + noise→bandpass, no assets), gain follows speed, gated by `muted`; starts on first user gesture (autoplay-safe).
8. Impact feedback: wall/parked/traffic scrub above 5 m/s → spark burst + budgeted camera shake + throttled thud SFX.
9. Steering parity for stolen/current vehicles (`driveEntity` uses the same grip model; `_latA` tracked for FOV/skid/lean).

**Verified here:** inline game script (475,997 chars) passes `node --check`; 8080 static server serves the updated page + 2K assets (HTTP 200); triangle math re-implemented in node and checked on a synthetic grid (exact at nodes, continuous on the shared diagonal).
**Not verified here (impossible in this sandbox):** actual frame times, visual on a display, audio quality, collision feel. Signs of strain (e.g., lean sign mirroring, aLat tuning) are marked in-code as constants to tune after a real 5-minute drive.
**Unchanged:** input bindings, Chaos-style substepping, collision SAT vs buildings/parked/traffic, story/police/wanted/save systems (already present and untouched), UE project.

---

## Appendix C — 2026-12-26 streets / input / steering / graphics (this session, part 3)

**Streets made smooth (physics, ride, and ribbon all consistent):**
- `_segSurfInfo()` and both ribbon builders (`corner()`, `mPoint()`) retain **0.15** of shoulder-relative raw lidar (was 0.35). The road centerline profile was already spline-smoothed; the retained per-vertex terrain noise was the residual "rumble strip" the driver felt. Mesh and physics share the formula, so no clipping introduced.
- `placeCar()` body pitch/roll now samples the **road ribbon** (`roadSurfaceElev`, falling back to smooth terrain off-road) instead of the raw 1 m lidar — kills high-frequency body bob at speed.

**Input / pedal correctness:**
- **Focus loss clears all keys** (`blur` + `visibilitychange`) — previously, alt-tabbing with W held left the throttle pinned forever ("gas with no pedal").
- **Typing gate**: with focus in an input/textarea/select/contentEditable, gameplay input is ignored entirely.
- **Trigger auto-calibration**: RT/LT rest baseline captured per pad id on first poll after connect; subsequent reads are normalized `Math.max(0,(v-base)/(1-base))` with a 0.08 floor — a pedal that rests hot can never floor the throttle, and full travel still reaches 100 %.
- Steering: asymmetric smoothing (turn-in 8 Hz, self-centre 13 Hz) both vehicles; parking-speed authority raised (`min(1,(v+0.8)/4.5)`).

**Gameplay optimization:** blur-safety, typing gate, off-road scrub (previous commit), adaptive pixel ratio step-up/step-down, snapshot-driven HUD writes — all retained.

**Graphics fine-tuning:** road asphalt now PBR (roughness 0.72, env sheen 0.5 off the sky envmap + normal detail), lane markings keep a whisper of emissive for night visibility, building walls/facades take env sheen (0.32/0.22) — ground reads asphalt-wet-dry sensible, glass pops at noon and dusk. Terrain detail map (already present) confirmed wired.

**Verified:** inline game script passes `node --check`; page + 2K assets serve HTTP 200. **Not verified (no browser/GPU here):** ride feel, pedal deadzones on the actual PowerA pad, frame times. If the trigger still reads non-zero at rest, the fallback is `resetTrigBase(pad.id)` from the console after connecting the pad.

---

## Appendix D — 2026-12-26 steering sensitivity + mission-start sequence (this session, part 4)

**Steering (hero + driven vehicles):**
- Lateral grip limit raised (8.4→**10.4** m/s² hero, 8.2→**9.6** driven), yaw-rate cap raised 1.9→**2.15** rad/s, handbrake grip 5.2→6.2 — sharper lane changes, real direction change at speed, no snap-oversteer cliff.
- Turn-in smoothing 8→7 Hz (self-centre unchanged at 13 Hz so wheels return to centre harder than they turn in).

**Mission start (story "feels like starting a mission"):**
- On entering the game: synthesized **phone ring** (440/480 Hz dual-tone, two bursts), **cinematic letterbox bars** slide in (9 vh, 0.55 s), world narrows to the call.
- Three-beat voiced-style briefing (text cards + radio squelch between beats): (1) "📞 INCOMING CALL — MARIA" — the job; (2) "DENVER — 6:47 PM" — your price/the catch (Pueblo joke); (3) "CHAPTER 1 — THE PICKUP" — the marker and the rules ("You were never here."). Bars slide out ~15 s in.
- Story voice punched up: Chapter 2 handoff card rewritten as Maria speaking from the car; Chapter 3 card is her send-off. Map marker is live during the whole briefing.

**Gameplay/function optimization retained from earlier passes:** adaptive pixel-ratio step-up/step-down, blur stuck-key fix, trigger auto-calibration, typing gate, off-road scrub, speed-FOV, crash shake, engine/skid audio.

**Verified:** inline game script passes `node --check`; page serves HTTP 200 (904,124 B); all new strings are UTF-8-clean. **Not verified (no browser here):** perceived briefing pacing, letterbox feel, steering balance on the actual pad. Steering constants (`_aLat`, cap `2.15`, 7 Hz) are the documented tunables.

---

## Appendix E — 2026-12-26 steering +50 % + damage/totaling system (this session, part 5)

**Steering:** grip limit 10.4→**15.6** m/s² (hero) / 9.6→**14.4** (driven), yaw-rate cap 2.15→**3.2** rad/s, handbrake grip 6.2→7.6. Turn-in 7 Hz kept; self-centre 13 Hz.

**Damage / totaling (believability pass):**
- `carState.carHp` (hero) and `ent.carHp` (driven): every impact >4.5 m/s costs 1.4× the speed lost; impacts >9 m/s cost 4.2× that plus the camera shake/sparks/player-damage already present; **impacts >24 m/s (~54 mph) are an instant write-off**.
- Engine sag before the end: `carEngineMul()` — full power ≥65 %, 0.70× at 35–65 %, 0.40× under 35 % — the car gets heavy and unresponsive as it dies. Warnings toast at 50 % and 25 %.
- **Totaled (hero):** engine input dead, strong drag to a stop, steering locked to centre, `TOTALED` centre-screen message, heavy spark/smoke, **car can never be driven again** (`enterOwnCar` refuses). Story can't soft-lock: on foot for 6 s → insurance delivers a replacement sedan at your feet (−$300 deductible).
- **Totaled (driven/jacked/police):** same write-off, player **auto-ejects** to the street, entity flagged `wrecked` — wheels/smoke trail, **not enterable ever again**.
- HUD: `vehLabel` now shows live condition (`Sedan · 82% · OK / DAMAGED / DYING / TOTALED`).

**Verified:** inline game script passes `node --check`; page serves HTTP 200 (907,989 B). **Not verified here:** how brutal 54 mph feels vs. your expectation, wreck balance, smoke rate — tune `_imp*4.2`, `>24`, `carEngineMul` if it's too forgiving/harsh. No browser/GPU in this sandbox.

---

## Appendix F — 2026-12-26 pass 6: steering +40 %, stunt combo economy, neon signage, brake glow

**Steering (again):** grip 15.6→**22** m/s² hero / 14.4→**20** m/s² driven, yaw cap 3.2→**4.0** rad/s, turn-in 7→**9.5** Hz (self-centre stays 13 Hz), handbrake grip 7.6→**9**. Cars now rotate decisively even in the wet-feel desktop build.

**More fun — stunt combo system:**
- **CLOSE CALL** — skim a traffic car within 3.35 m at 19+ m/s: +$20 × combo.
- **DRIFT** — handbrake + committed lock + 13+ m/s, banked 0.9 s after the slide ends: 1.6 × drift points × combo.
- **Combo chain** — every stunt chains (resets after 4.5 s); multiplier = 1 + chain/3, capped at x5. New gold `#stuntBox` popup ("💵 DRIFT +$128  x3") with a rising chime. Hidden in photo mode. Cash lands straight in `player.cash` (HUD counter picks it up).

**Graphics/assets, more detailed:**
- **Neon signage:** up to ~30 glowing signs ("DENVER", "LIQUOR", "TACOS 24HR", …) placed on the longest wall of tall downtown/LoDo/Capitol/RiNo buildings, additive-blended canvas textures, per-sign buzz flicker with occasional dropouts. Built by `guard('neon signs')` right after buildings — a sign failure can't kill the city load.
- **Brake glow:** two additive red sprites at the hero car's tail fade in/out with actual brake input (they read from the chase cams).
- Glow texture `TEX.glowRed`, stunt UI element `#stuntBox`.

**Verified:** inline script (490,315 chars) passes `node --check`; page serves HTTP 200 (914,394 B). **Not verified here (no browser/GPU):** neon sign legibility/placement at real frame rates, stunt payout balance, steering feel. Tune `stuntReward` bases, ` perp>3.35` window, `speed>19` threshold.

---

## Appendix G — 2026-12-26 pass 7: exact cross streets (top-left) + GTA-style radar/objective arrow

**Top-left — exact cross streets, always on:** `#streetName` is now a two-line sign — tiny amber `YOU ARE ON` caption over the live cross street, e.g. **`Blake St × 15th St`**. Resolver (`streetNameAt`): if within 44 m of a named OSM intersection node (`intersections[]`, precomputed from segment endpoints) it prints the two widest named streets meeting there — that's the literal crossroads. Otherwise it scans the 3×3 road-hash neighbourhood, takes the nearest named segment as primary and the nearest segment running ≥ 34° off its axis within 60 m as the cross street. Falls back to a single street name, then to "Open ground — off the street grid". OSM names are HTML-escaped; element now hides in photo mode; allows wrapping instead of ellipsis-clipping.

**Bottom-left — GTA-style radar, actually useful now:**
- Radar **default zoom 1 → 7** (≈ 630 m span) so street-level navigation reads instantly; **heading-up rotation on by default** (🧭 HEADING), toggleable to NORTH. ⌂ RESET still returns to the whole-city view; scrolling still zooms; Tab still toggles full map; teleport-by-click unchanged.
- **Radar follows the player** whenever zoomed in (mapViewRect: cache bypassed under follow, `_mvCache` no longer serves stale frames); whole-city view still centres the city at zoom 1.
- Objective chevron (`#navWidget`) now tracks in priority order: **★ story/mission destination → $ nearest cash or medkit pickup ≤ 500 m → ◆ nearest shop ≤ 650 m**, with the tag shown ahead of the distance readout ("★ 320m"). Gold arrow rotates off camera heading; radar story pin remains edge-clamped with an amber direction arrow when off-screen.

**Verified:** inline script (492,582 chars) passes `node --check`; page serves HTTP 200 (916,869 B). **Not verified here (no browser/GPU):** radar rotation feel, cross-street accuracy at segment-grid edges (intersection snap radius 44 m, perpendicular test 0.6 rad), 44×44 nearest-intersection scan cost per 0.3 s tick (intersections ≈ a few thousand — should be trivial).

---

## Appendix H — 2026-12-26 pass 8: the "full optimization directive", honestly scoped

The 2026-12-26 directive (AAA graphics/gameplay/performance overhaul) was executed as an incremental pass, **not** a one-shot AAA transformation — single-file Three.js (r128 via vendored `three.min.js`), no post-processing chain, no browser/GPU in this sandbox. Prior passes already had a lot of the directive's ground covered (inventoried below). What changed in this pass:

1. **Cinematic vignette** (`#vignette`): zero-cost CSS radial grade — corners fall to ~50 % black at the edges, hidden in photo mode. First taste of "film look" without any GPU cost or new dependencies.
2. **Wind-rush ambience** (`ensureWind`/`windUpdate`): looped, lowpassed noise whose gain follows vehicle speed (audible ~27 mph, full hiss by ~85 mph). Sits under the existing synthesized engine hum + slip-gated skid chain. Starts on first user gesture like all audio; silent until then.
3. **Fourth graphics preset — Low**: 0.75× pixel ratio, shadows off, traffic + streetlights hidden, 90 NPCs. Ultra / High / Balanced / **Low** now. Auto-degrade at runtime (steps pixel ratio down, disables shadows under 42 FPS; steps back up with hysteresis ≥ 58 FPS) was already in place and is unchanged.

**Directive coverage — what was ALREADY there before this pass (verified by re-reading the code):**
- §2/§10: Ultra/High/Balanced presets that really change rendering (pixel ratio, 4096/2048/0 shadowmap, traffic visibility, NPC counts); adaptive resolution + dynamic shadow drop under low FPS; ACES Filmic tone mapping; sRGB output; PCFSoft shadows; anisotropic filtering on all textures at load; baked gradient sky, exponential-style fog + altitude haze; district-tinted PBR-ish building materials with env-map; per-building parapets, storefront bands, awnings, murals, HVAC/tanks/antennas/billboards/chimneys (batched buckets = low draw calls); canvas-generated asphalt with wear/patching, procedural brick/stone/glass/roof/parking/terrain textures; PCFSoft sun with bounded shadow extent around the player.
- §4: substepped car physics, slip-gated skid audio, handbrake drift model, collision (SAT/obb) with impact-scaled sparks/shake/HP damage/totaling (pass 5), steering 7→9.5 Hz turn-in + 22 m/s² grip (pass 6), deck pitch/roll alignment in `placeVehicleMesh`.
- §6: police spawn 120–215 m from the player (never on top of you), `stuckT`/`recoverT` unstick timers, wanted→heat→stars escalation with federals/helicopters, traffic lane-following with wrecked-car bypass (pass 5), NPCs capped by preset.
- §7: circular GTA radar with follow/zoom/rotate/full-map, objective chevron with distance, exact cross-street sign (pass 7), wanted stars, stat bars, weapon/ammo/reload, toasts, prompts.
- §9: merged bucket geometry (one mesh per kind per 600 m cell), spatial-hash collisions, throttled minimap (10 Hz) & readout (3 Hz), object pools (smoke/sparks/casings/skids), guarded async loaders with per-step failure isolation.

**Explicitly NOT done / unverified (honesty over hype):**
- No SSAO/bloom/DoF/motion-blur: would require an EffectComposer post chain; the vendored three.js has no examples/js here, and a blind composer port is a stability risk — the vignette is the safe 80%. If we ever vendor three's post-processing files, bloom+AO is the next pass.
- No measurable FPS/frame-time numbers: no GPU in this sandbox; all perf claims are static (draw calls, pooled effects, bucket merging). User must judge on hardware; "auto quality" steps itself live.
- Building photogrammetry / real Denver facade scans: impossible from OSM footprints + heights alone; current materials are procedural-but-honest, not replicas (and Denver architecture was never claimed to be 1:1).
- Pedestrian walk cycles/obstacle avoidance: NPCs are instanced crowd meshes, not articulated rigs — upgrading that is a new system, not a patch.
- Audio: synthesized only; no voice/ambient asset pipeline (radio exists, wind exists, skid exists — but no sampled ambience).
- Remaining known weak spots: `placeVehicleMesh` deck pitch/roll heuristic on steep grades; `roadHash` single-cell neighborhood; `frustumCulled=false` on city-spanning merged meshes (required — bounding sphere covers whole city; culling them gains nothing); LFS migration unconfirmed.

**Verification (this pass):** inline script (494,094 chars) passes `node --check`; page serves HTTP 200 (918,769 B). No browser/GPU here — vignette/wind/Low preset unverified visually and audibly.

---

## Appendix I — 2026-12-26 pass 9: vehicle physics overhaul (sideslip drift model)

**Honest status up front:** this sandbox has no browser/GPU, so nothing here is driven — only statically verified (`node --check`, HTTP 200). Per the directive's own rule, completion requires in-preview testing; that is the user's step, checklist at the bottom. What follows is a real velocity-vs-heading model, not a visual fake.

**Steering (progressive + speed-sensitive):**
- Turn-in now scales with input size: `9.5 Hz` at full lock, `7 Hz` for small corrections (self-centre stays 13 Hz).
- **Progressive falloff at pace** multiplies effective lock: `0.34 + 0.66/(1+(v/38)^1.6)` — 1.0× at crawl, ≈0.79× at 54 mph, ≈0.66× at 90 mph, ≈0.57× at 128 mph. High speed no longer snaps; low speed is as tight as pass 6/8 made it.
- Front wheels still rotate visually (unchanged), yaw-rate cap 4.0 rad/s kept.

**Braking (actually slows the car, ABS-style):**
- Full-brake decel pulses at ~6.7 Hz between 27 and 34 m/s² above 18 mph with pedal >85 % — arcade ABS: no lock, steering stays live, stop remains progressive.
- Engine braking when coasting (1.35 m/s², 4:30-1 split front reverse), handbrake unchanged, reverse unchanged. The car now comes to a genuine complete stop.

**Engine / gearing / launch:**
- Power curve punchier in mid-range: `1 − (v/vTop)^1.35 × 0.85` instead of linear.
- **Launch control:** slamming throttle from standstill spins the rear tires for ~1.1 s (0.74× power + rear smoke), resets above 12 m/s.
- **Burnouts:** throttle + handbrake under 9 m/s = 0.8× power + continuous rear smoke (pairs with the slip-gated skid audio).

**Tires / drift model (the core change):**
- New state `carState.latVel` — velocity component along the car's right axis; heading and velocity are no longer glued together. Position integrates `F·v + R·latVel`.
- Dry asphalt lateral ceiling 15.5 m/s²; lateral slide bleeds at `grip×(0.8+0.5·min(1,v/28))` (12–20 m/s² — ordinary driving never slides; oversteer is handbrake-only).
- **Handbrake = rear axle loses ~70 % of lateral grip** (0.30× ceiling, 0.30× bleed) → the car rotates (yaw boost 1.35 kept) while slide persists ~1.5–2 s → releases grip smoothly, self-recovers.
- Outward slide builds **only when cornering demand exceeds the tire ceiling** (`excess×0.62`, cap 9 m/s per second) and only above 6 m/s; `latVel` hard-clamped at ±24 m/s. No sideways teleportation, ever — instability feedback is impossible by construction (every term is a bounded pull toward grip).
- **Surfaces:** off-road 0.62× grip, rain 0.72×, storm 0.6× (applies to longitudinal reuse of the same probe — one `roadDistInfo` call per frame, reused for the scrub line).
- Impacts scrub `latVel ×0.4/0.45`; jacked/police/driven vehicles (`driveEntity`) got the same model, plus their grip scales with the same surface factor.
- Chase camera **biases toward the velocity vector during a slide** (`slip×0.55`, clamp ±0.62 rad) — you can see where the car is actually going mid-drift; skid audio gates on `|latVel|>4.2`.

**Verified:** inline script (499,236 chars) passes `node --check`; page serves HTTP 200 (923,911 B). **NOT verified:** feel, balance, snappiness, whether drift angle is fun — everything below needs your hands on the preview build (`http://localhost:8080/preview/index.html`):

- TEST A straight-line @ 60 mph: should track straight with zero sawing
- TEST B brake from 60→0: progressive, pulsating, complete stop, no pull
- TEST C moderate cornering: crisp turn-in, visible body roll/dive
- TEST D handbrake + full lock mid-corner: rear should step out within ~1 s
- TEST E throttle + countersteer mid-drift: angle should hold and grow/shrink smoothly
- TEST F release handbrake, straighten: grip should recover in 1–2 s, no spin
- TEST G straight @ 110+ mph: steering should feel calmer than 60 mph, not twitchier
- TEST H reverse: symmetric braking/stop behavior
- TEST I consistency: handling identical at 30/60/144 FPS (physics is substepped)

**Tuning knobs (if it slides too much/little):** `_latGripBase 15.5`, handbrake `0.30`, `_bleed` coefficient `0.8+0.5·min(1,v/28)`, outward build cap `min(excess*0.62, 9)`, clamp `±24`, cam slip bias `0.55` (camera), speed falloff `0.34+0.66/(1+(v/38)^1.6)` (steering).

---

## Appendix J — 2026-12-26 pass 10: chop shops are now drive-in accessible

**The bug:** the buildChopShop "site" collision pad (`siteBox(...11×12, 5, 'site')`) sealed the whole structure — the car stopped at an invisible wall ~8.3 m from the site center, which sat just outside/at the 8.5 m auto-service radius. Players could never nose into the bay, so the chop shop read as "does nothing."

**The fix:**
- **Open vehicle bay** — the single pad is gone. Collision now comes from the actual structure only: back wall (11.4×1.0 m), two side walls (1.0×6.2 m), two mouth pillars (0.9×0.9 m). The entire front opening is drivable; you physically sit inside the garage.
- **Mouth rotated to face the road** — the site yaw was the road tangent (building paralleled the street, forcing an awkward sideways entry and hiding the mouth). Now the bay faces the road head-on: `yaw = atan2(-tn·side, -tx·side)` from `siteOnRoad`'s tangent — pull straight off the street into the garage.
- **Clear usage signage** — a second world-space sprite under the main sign: `PULL IN & STOP · $200`.
- **Auto-service radius** 8.5 → **9.5 m**, still requires <3 m/s. Pristine behavior otherwise: respray, repair, wanted cleared (stars+heat, hostile units demobbed), $200 deducted, 5 s cooldown, gold hint at ≤34 m when rolling.
- **Chop shop now fully repairs the hero car** — sets `carHp=100`, clears `dead` and the 50 %/25 % damage warnings — previously it resurrected `carState.hp` but left your pass-5 damage state (and its TOTALED lockout) untouched, i.e. "repaired" on the HUD but not in the physics. Jacked cars get `veh.carHp=100` too.

**Verified:** inline script (500,460 chars) passes `node --check`; page serves HTTP 200 (925,140 B). **Not verified here (no browser/GPU):** the rotated bay's visual fit against its own pad/walls, mouth orientation on both road sides (`si%2` parity), pillar alignment with the meshes — hard-refresh and pull into any of the six sites; if the mouth faces away from the road on either side, the one-line side factor flips it.
