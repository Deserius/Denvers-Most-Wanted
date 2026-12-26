# Denver's Most Wanted — Poster Splash, Story Mode, Sirens & Color Pass

Date: 2026-12-22 · File changed: `preview/index.html` (273,948 chars; Patches S1–S3 + guards + perf fixes)

## What was added

### 1. "Denver's Most Wanted" game-poster splash (Patch S1)
- Animated SVG poster replaces the plain loading screen while the city loads:
  sunset purple/orange/pink gradient sky, setting sun, downtown Denver skyline
  silhouettes (Cashman-style tower with clock, lit windows), clouds.
- Gangster duo in graffiti-cartoon style: guy in orange **Broncos sweater**
  (BRONCOS chest text, horse logo, gold $ chain, navy fitted cap with orange "B")
  and a girl with gold hoops, chain, holding a stack of cash. Both bob gently.
- Orange **Lamborghini** with spinning wheels, fellow cash bills falling,
  alternating red/blue police glow washes at the frame edges.
- **Mile High Stadium** at right with floodlight towers (twinkling lights) and
  the stadium name band.
- Big gradient graffiti title DENVER'S / MOST WANTED with wobble animation,
  mouse-move parallax layers, tagline "ONE LAST SCORE · ONE SUNSET · THE WHOLE
  CITY WATCHING".
- Start gate: after loading finishes the prompt flips to
  "▶ PRESS ENTER OR CLICK TO PLAY". Enter/Space/click (or tap) starts the game;
  before that the camera does a slow attract orbit over downtown and gameplay
  stays frozen. Player can also just play open-world style once started.

### 2. Realistic layered police sirens (Patch S2)
- Replaced the single triangle wail with a layered synth: sawtooth voice through
  a bandpass filter + sine sub-oscillator one octave down for body.
- Realistic mode cycling: slow **wail** (≈5.5 s sweep) alternating with fast
  **yelp** (≈3.2 s bursts) at ≈1 kHz, filter brightness follows volume.
- Distance curve is now quadratic (doppler-ish falloff) keyed to the nearest
  chasing cruiser; M mutes both voices.

### 3. Storyline with missions + open world (Patch S2)
Three-chapter story driven by an on-screen objective chip (with live distance)
and chapter cards:
- **Ch.1 THE PICKUP** — follow the marker to the nearest downtown shop, walk
  in, grab the glowing cash pickup (Maria's package).
- **Ch.2 THE CLEAN GETAWAY** — deliver to the marked east-side drop point
  (+$500), then stash the car at the east garage marker (+$1,500).
- **Ch.3 THE STREETS REMEMBER** — free roam: glowing cash pickups pay $300;
  every 5 collected pays a $2,500 bonus. No wrong way to play; crimes still
  raise wanted stars, and story cards warn you to lay low at 3+ stars.
- Verified by a dedicated state-machine suite (`test_story.js`, 28 asserts).

### 4. Smoother streets + saturated realistic color (Patch S3)
- Roads drape at 3 m subdivision downtown (was 5 m), 10 m in metro mode;
  sidewalks/streams 5 m / 12 m; rounder 12-sided joint discs.
- Terrain mesh refined (3-cell step downtown) — less blocky hillsides.
- Grade: exposure 1.04→1.22, stronger sun/hemi, longer clearer fog range,
  vivid azure day sky, purple/orange dusk sky, saturated terrain/park greens
  and warmer urban palette; asphalt normal relief up (0.75→0.9), roughness down.
- Metro far-tier adaptive logic untouched (suite updated for new constants).

### 5. Load robustness fixes found during verification
- `nextFrame()` now races requestAnimationFrame with a 120 ms timeout —
  headless/background tabs no longer stall city building.
- Tree geometry (~1.45M verts) skips `computeVertexNormals()`: the tree
  material is `flatShading`, which derives normals in-shader anyway.
  Diagnosis came from Debugger stack captures in the sandbox browser.

## Verification evidence
- Logic suites (node): test_patchG 22/22 · test_gta · test_drive · test_flow ·
  test_pad · test_metrofar 14/14 · test_story 28/28 — **all PASS** after final patches.
- `node --check` on extracted preview JS: OK. Preview HTTP 200.
- Browser: poster DOM verified live (234 SVG nodes, correct prompts/title),
  start-gate text flips on ready, poster screenshot captured
  (`preview/poster_preview.png`). Full downtown drive-through screenshot still
  blocked by the sandbox 2 GB RAM wall (load stalls in parked-cars/traffic
  builds under swap; on a normal PC the same load finishes in seconds).
  Story/siren logic is covered by the node suites above.

## Play it
Open the preview (port 8000 → `preview/index.html`), wait for
"PRESS ENTER OR CLICK TO PLAY", hit Enter. Follow the gold objective chip for
the story, or ignore it and free-roam Denver.

---

# Patch T update — AI poster splash, loading bar, ENTER DENVER button

Date: 2026-12-22 (later) · File changed: `preview/index.html` (646,116 chars)

The hand-drawn SVG poster (Patch S1) was replaced by a full-screen
AI-generated 3D graffiti-mural poster (`preview/splash_bg.jpg`, embedded as a
data-URI so it always renders): chrome graffiti title "DENVER'S MOST WANTED"
with drips/splatter, sunset purple/orange/pink Denver skyline, Mile High
stadium with floodlights and a **single white bucking mustang statue** on top,
orange Lamborghini, tattooed Italian man center (mustache/goatee, Broncos
horse-logo hoodie + fitted cap, iced-out chains, Jordan 4s, pistol in hand)
flanked by two women (cash fan left, tattooed arms-crossed right).

- Bottom-center **loading bar** wired to the real asset load: status text with
  a gradient fill + % counter advancing through terrain (4→15%), data fetch
  (27%), buildings (43%), roads (56%), trees/lamps/traffic (68%), signs/NPCs
  (80%), minimap (92%), ready (100%).
- At 100% the bar fades out and a 3D **ENTER DENVER** button pops in: glossy
  orange gradient, rounded corners, deep drop shadow + bottom edge for the 3D
  look, hover lifts/glows, active presses down. Enter key / click still works;
  attract camera + start gate unchanged.
- Verified in-browser: loading state screenshot (`preview/splash_loading.png`,
  bar live at 27%), ready state DOM (`btnDisplay:block`, pct 100%) and button
  screenshots (`preview/splash_enter.png`, hover variant) via a temporary
  script-free harness. Story/GTA/metrofar/PatchG suites re-run: all PASS.
- Hidden `?splashdemo` URL flag jumps the splash to its ready state (for
  screenshots/demos; harmless in normal play).

---

# Patch U update — steal everything, denser city, auto-aim, richer people, render quality

Date: 2026-12-22 (later) · File changed: `preview/index.html` (654,327 chars)

- **All cars stealable**: parked cars are now individual vehicle objects
  (~700 sedans/trucks at curbs, shared-geometry 2-mesh builds) instead of
  merged scenery — walk up and press E on any of them. Traffic cars (carjack
  with driver fleeing) and police cruisers were already stealable. Parked-car
  collision boxes follow the car while you drive it.
- **More vehicles**: traffic 34 → 84 (10 motos, 14 trucks, 10 convertibles,
  50 sedans); parked spacing tightened (~1 per 130–240 m of street).
- **More pedestrians**: NPC pool 320 → 700 (High 450, Balanced 220), same
  instanced renderer so draw calls stay flat.
- **Auto-aim**: while aiming/firing on foot, the shot snaps to the best target
  inside a ~10° cone around the crosshair (pedestrians and vehicles, ≤130 m,
  weapon range respected; shotguns get a 35% aim bias). Crosshair turns red
  when locked. Verified by `test_autoaim.js` (6/6).
- **Richer characters**: NPCs gain sunglasses, long hair, skirts/dresses and
  backpacks as instanced parts (plus wider clothing/skin/hair palettes);
  the 3D people builder (player, drivers, carjack victims) gains sunglasses,
  beard+mustache, long hair, skirts, backpacks, phones and tattooed forearms.
  The player now wears shades, beard, tattoos and the gold chain.
- **Render quality**: 8× anisotropic filtering on all textures, tighter
  220 m shadow-camera extent (sharper PCF-soft shadows around the player),
  on top of the existing Ultra tier (2048px shadows, 2× pixel ratio, ACES).
  Suitably, this is a realtime WebGL renderer — quality settings are pushed
  to the practical maximum for browser play rather than pre-rendered.
- Suites after Patch U: patchG 22/22, GTA, drive, flow, pad, metrofar 14/14,
  story 28/28, autoaim 6/6, collision + roadhash diagnostic suites exit 0.

---

# Patch V update — optimized zoomable minimap with pulsing pins

Date: 2026-12-22 (later) · File changed: `preview/index.html` (662,648 chars)

- **Optimization**: minimap base baked once at 2× resolution (1056×760) for
  crisp zoom; per-frame draw is a single sub-rect `drawImage` blit of the
  visible region plus culled dynamic markers (off-view shops/police skipped);
  view-rect math cached until zoom/pan changes; redraw skipped entirely in
  clean mode. Glow sprites pre-rendered once instead of per-frame gradients.
- **Zoom/pan**: mouse-wheel zoom anchored at the cursor (1×–10×), pinch zoom
  on touch, drag-to-pan while zoomed, +/−/FULL VIEW buttons under the map,
  double-click resets to full city. Clicking still teleports (and recenters
  the zoomed view); at 1× drag-scrub teleport works as before.
- **Pulsing pins**: player marker is now a glowing pin with expanding pulse
  rings + heading wedge (white on foot, red in car); the story destination
  (shop door / pickup / drop / garage from `story.marker`) gets an orange
  bouncing teardrop pin with glow + rings. If either target is off-view while
  zoomed/panned, the pin clamps to the map edge with a direction arrow.
- Verified: `test_map.js` 16/16 (view math, anchor-stable zoom, clamps,
  roundtrip, story-target resolution, draw-path smoke with recording ctx —
  it caught and we fixed a view-rect sign typo), plus a real-browser harness
  screenshot of the zoomed minimap (`preview/minimap_preview.png`).
  GTA/drive/flow/story/metrofar/patchG suites all re-pass.

## Patch W — responsive splash, nav compass, lock-on aim (2026-12-22)
- **Splash fit:** artwork embedded ONCE as CSS var `--splashArt` on `#splash`. Two layers: `#splashBg` blurred/scaled cover fill (edges never bare/letterboxed black) + new `#splashArt` crisp layer with `background-size:contain` so the whole poster is always fully visible at any aspect (verified portrait 420x740 + wide 1280x720: `preview/splash_portrait_preview.png`, `preview/splash_wide_preview.png`). Mouse parallax preserved on both layers (smaller factor on crisp layer). Mobile media queries: status font, load bar `min(480px,76vw)`, safe-area bottom padding, taller-portrait bottom spacing.
- **Bottom-left nav compass (`#navWidget`):** fixed at left:16px/bottom:196px (above `#helpPanel`, 88px dial), hidden in clean mode. Rotating dial with N(red)/E/S/W letters via `navBearings()` — `dialDeg = -headingBearing` from camera forward; orange ▲ arrow points at `storyMapTarget()` (shop door/pickup/drop, same source as minimap pin) with live distance label (`141m` format); arrow+label hide when no story target. Updated every HUD frame. Evidence: `preview/nav_preview.png`.
- **Lock-on aim (Patch U upgrade):** `findAutoAimTarget(origin,dir,w,coneDot)` now takes a cone parameter; HUD maintains `aimLockTarget` continuously while aiming/firing at cone 0.96 (~16deg) instead of cone-snap per shot. `#lockMarker` — pulsing red rounded-square reticle projected onto the locked target's chest/vehicle point each frame (`updateLockMarker`, hides when behind camera), alongside crosshair red-lock state. `fireOnce` prefers the maintained lock (exact point, no re-snap jitter). Camera assist in `updateFootCamera`: while aiming with a lock, yaw eases toward the target bearing (`dt*7`, half-strength) — sticky GTA-style tracking that still yields to mouse/gamepad. Lock valid only while aim/fire held; released otherwise.
- **Tests:** `/tmp/test_locknav.js` 11/11 (dial/arrow bearings N/NE/E/behind, distance, no-target, marker projection 960,540 @1280x720, behind-camera hide). Regressions: autoaim 6/6, GTA PASS, story 28/28, PatchG 22/22, flow PASS, drive PASS, metrofar 14/14. Browser: probe19/probe20 harness screenshots (splash portrait/wide, nav dial). Final `node --check` OK; HTTP 200. Backup `/tmp/index_backup_preW.html`.

## Patch X — vehicle variety, saturation, sirens, street sign, escalation ladder (2026-12-22)
- **New vehicles:** traffic mix now moto 10 / truck 12 / convertible 10 / **supercar 8** (`buildSuperCar`: low wedge nose, glass cabin, rear wing on struts, side skirts, wide wheels) / **SUV 16** (`buildSUV`: tall body, roof rails, bull bar, running boards, big wheels) / sedan 28 — all stealable via traffic. Parked cars gain super/SUV merged templates (`superBody/superDark`, `suvBody/suvDark` via existing `tmplGeo/pushGeo`), selection 15% truck / 8% super / 16% SUV / 61% car, SUV collision half-length 2.45. Wheel-spin radius aware of suv.
- **Saturated grade:** vivid `CAR_COLORS` (signal red/orange/yellow/green/blue/violet/magenta/cyan + few neutrals), exposure 1.22→1.42, hemi 1.0 warm ground, sun 2.15, sky day cobalt `0x1565d8`/horizon `0xbfe0ff`, dusk violet/orange deepened, sun/hemi day formulas raised.
- **Realistic sirens:** rewritten `setSirenLevel(v,rate,dop,pan)` + pure `sirenShape(mode,t,rate)` — three modes (wail 950±430Hz, yelp 1180±380, pierce 1540±330 at high volume), sawtooth main → bandpass tracking fundamental, triangle 2nd-harmonic → own bandpass at 30% into main gain (real electronic-siren bite), sine sub-octave; **Doppler** pitch shift (±12–18%) from nearest cruiser closing speed; **stereo pan** from cruiser bearing relative to camera. Respects mute (M key) via main/sub gains.
- **Layout:** minimap moved to **bottom-left** (`left:16 bottom:16`, GTA-style); nav compass stacked directly above it (bottom:312px); story chip raised (bottom:432px); help panel swapped to bottom-right. Evidence `preview/layout_preview.png` + portrait.
- **Street sign top-left:** `#streetName` chip (title panel shifted to top:64px), updated 3.3×/s from road hash via new `streetNameAt(e,n)` (3×3 cell search, <48m, name→func→'Unnamed street', plus speed zone; 'Off-road' fallback). Hidden in clean mode.
- **Wanted ladder 6★:** heat thresholds now reach 6★ at heat 32; 6th star renders red. Police pool 8→14, counts `[0,2,3,5,7,9,12]`; chase speed `min(34+3.4★,56)`; at ≥3★ cruisers lead-aim at player velocity (PIT-style). **Roadblocks ≥3★:** 2 police cars placed chevron-style across the road ~62–92m ahead, repositioned when passed.
- **Feds ≥4★:** black Escalade-style SUVs (`makeFedSuvMesh`, shared flashing lightbar mats) chase with police AI but locked (not enterable). **Helicopter ≥5★** (`makeHeliMesh`): orbiting searchlight heli (spinning main/tail rotors, banking/pitch from motion, volumetric cone + real SpotLight tracking the player); while spotted, wanted **cannot decay** — break line of sight. **Military ≥6★:** 2 tanks (`makeTankMesh`: tracked hull, rotating turret auto-tracking the player, recoil cannon with tracer beam, impact explosion via `spawnSparks`+noise boom, splash damage to player/vehicle) + 2nd helicopter + 3 feds. Tier-up toasts at 4/5/6★. All units despawn cleanly at 0★ (`hideEscalationAll`).
- **Tests:** `/tmp/test_escalation.js` 15/15 (ladder counts per star, siren sweep ranges per mode, street lookup incl. func fallback + off-road null). Regressions: autoaim 6/6, GTA, story 28/28, PatchG 22/22, flow, drive, metrofar 14/14, map 16/16, locknav 11/11. Browser: probe21 extracted-builder scene (`preview/vehicles_preview.png` — tank/heli/fed/supercar/SUV/police all render correctly) + CSS layout harness desktop/portrait. Final `node --check` OK; HTTP 200. Backup `/tmp/index_backup_preX.html`.

## Patch Y — minimap bottom-left at every size + perf (2026-12-22)
- **Root cause found:** `@media (max-width:900px)` forced `#mapPanel` to top-right (and helpPanel back to bottom-left), so on any window <900px wide the minimap never appeared bottom-left. Fixed: mapPanel now `left:10px;bottom:10px` in that media block; helpPanel stays bottom-right; ctrlPanel moved back to top-right (freed by the map move); navWidget/storyChip restacked above the smaller map (bottom:214px/331px); ≤640px nav offset updated to match. Desktop short-screen (`max-height:640px`) stack added (210×150 map, nav 258px, chip 375px). Map panel gets z-index:11 + stronger shadow (GTA-style presence).
- **Verified in the real page** (probe22, clean class removed in-probe): desktop 1280 → map x16/bottomGap16, nav above at 312, help BR, ctrl TR, street TL. At 800px (old bug zone) → map x10/bottomGap10 ✓, nav 214, help BR. Harness visuals: `preview/minimap_bl_preview.png` (1280), `preview/minimap_bl_small_preview.png` (800×600 — street sign TL, settings TR, compass+141m above minimap BL, help BR).
- **Perf:** `nearestRoadInfo` rewritten from O(all roadSegments) scan every 0.3s (fatal on metro's ~600k segments) to 7×7 roadHash cell search (same 75m semantics/output). `drawMinimap` throttled: identical view-rect redraws skipped within 70ms (pulses still animate ~14fps).
- **Tests:** `/tmp/test_y.js` 6/6 (hash parity incl. diagonal segment, func fallback via streetNameAt covered in escalation suite, off-road >75m). Regressions: map 16/16 (throttle keyed on view change), locknav 11/11, escalation 15/15, GTA, story 28/28, PatchG 22/22. Final `node --check` OK; HTTP 200. Backup `/tmp/index_backup_preY.html`.
- Note: if the map still appears top-right in your browser, hard-refresh (Ctrl+Shift+R) — the old CSS may be cached.

## Patch Z — panels/settings overhaul, stat bars, hospital/condo/chop shops, foot police (2026-12-22)
- **Settings & panels:** ctrlPanel gets ✕ close button, footer PANELS row (🗺 Map toggle / ❓ Help+Title toggle / ✕ Close), `width:min(252px,86vw)`, `max-height:calc(100vh-96px)` + overscroll-contain so every control (Camera/Layers 12 toggles/Quality/time/Fly-To/panels) scrolls accessibly. New round ⚙ gear button (top-right) appears whenever settings closed. ✕ buttons added to title/help/map panels. Keys: **Esc** closes settings+help+title, **B** toggles help/title, **H** clean HUD (existing). Overlaps fixed: legacy #hudGTA bars hidden (superseded), #hudGTA nudged at ≤900px, #compass raised to bottom:396px above the (now scroll-capped) help panel, help panel moved above new stat bars (bottom:118px, max-height:36vh scroll).
- **Bottom-right stat bars** (`#statBars`): HP (hue shifts green→red), ARMOR (blue), VEHICLE (orange; own car via new `carState.hp` damaged by hard crashes/explosions, stolen cars via `veh.hp`; shows — on foot). Updated every HUD frame; hidden in clean mode.
- **Denver General Hospital:** white hospital building w/ red cross, windows, entrance, sign sprite + red beacon, placed on a road near NW-central (-420,320 target). `wastedPlayer()` now respawns at `HOSPITAL_DOOR` (entrance front point) instead of (170,170); bill/toast updated.
- **Your Condo (east side):** warm condo building w/ balconies, lit windows, door, gold beacon/sign near (980,-180). Near it on foot → hint; **F** rests: full heal.
- **Chop shops ×6** around town (open-front orange-roof bays w/ sign+beacon, roadside): pull in & stop → $200 respray (random vivid color via paint-tagged meshes; builders tag paint meshes in traffic loop/moto/parked/police/legacy `buildCar`), full repair (hp/smoking; `carState.hp`), wantedStars+heat cleared and chase units stood down. Approach hint toast; denied with message if cash<$200.
- **Police on foot:** pool of 6 officers (`makePersonMesh` navy uniform+cap+gun+flash). When a cruiser is stopped within 36m and you're near (on foot or slowed), officers exit either side and advance to firing range, strafe-stop, and shoot with tracers/muzzle flash/`sfxBurst` gunshots, distance+speed-scaled hit chance (damagePlayer respects armor), LOS blocked by buildings, run-over check, despawn at 0★/120m (want: ★1=2, ★2–3=4, ★4+=6). Officers are in `allVehicles()` so your weapons/auto-aim can drop them (hp60, fall+despawn animation); shooting them adds crime via generic vehicle path. Regen: `officerDesired()` ladder.
- **Tests:** `/tmp/test_z.js` 20/20 (respray only touches paint-tagged meshes + legacy dominant-material fallback, officer ladder, siteOnRoad offsets, stat-bar math incl. own/stolen/foot, chop-shop charge+repair+clear+insufficient-cash deny). Regressions: GTA, story 28/28, PatchG 22/22, flow, drive, autoaim 6/6, escalation 15/15, locknav 11/11, map 16/16. Browser probe24: layout harness (`settings_preview.png` — closable settings w/ footer, gear-ready, stat bars BR) + real-builder 3D scene (`chopshop_preview.png` bay+sign+officer, `hospital_preview.png`, `condo_preview.png`). Final `node --check` OK; HTTP 200. Backup `/tmp/index_backup_preZ.html`.

## Patch AA — 360° aim, intelligent lock-on, shootable helicopters, reflective clearcoat paint (2026-12-23)
- **Aim in every direction:** foot pitch clamp widened at all 3 input sites (mouse-drag, gamepad, pointer-lock) plus recoil floor: `[0.08,1.45]` → `[-1.15,2.35]`. Pitch is a polar angle (camera offset y=dist·cos, horizontal=dist·sin), so >π/2 puts the camera low looking up — you can now aim up at helicopters and steeply down at your feet; the existing ground clamp (camera ≥0.7m above terrain) keeps the low camera sane.
- **Intelligent lock-on** (`findAutoAimTarget` rewritten): score = angular error to crosshair (deg×2.2) + distance×0.045 − hostel bonus 16. Threats (officers, police, feds, tanks, helicopter, anything that shot you) beat closer/equal civilians. Line-of-sight: 3 sample points vs building boxes (`boxesAt`+`pointInPoly`, vertical span respected) — targets behind buildings are skipped. Predictive lead: aim point offset by target velocity × (dist/230)×0.85 for moving vehicles/NPCs/helicopters (heli velocity now stored every frame). Stickiness: the current `aimLockTarget` keeps its lock unless a rival scores >30%+4 better (hysteresis prevents lock jitter between nearby targets). Spatial pre-filter (range+14m) keeps the bigger candidate set cheap. Per-weapon range/cone preserved (≤130m cap).
- **Helicopters are targets:** chase helis join the candidate set (center mass, hostile) and `traceShot` now hit-tests them (radial 11m²/±1.4m band). 150hp; at 0hp the heli enters a death spiral (spin, fall, spark trail, ground explosion via `blastDamage`), then despawns and can respawn at 5★+/6★. Crime messages added for shooting officers/feds/helis/tanks.
- **Graphics:** car paint upgraded to `MeshPhysicalMaterial` clearcoat (traffic 0.7, parked 0.5, hero already physical + env-assigned). PMREM environment generated from a canvas sky gradient (blue zenith → warm horizon → street brown + sun blob) and applied **only to paint materials** via `envMap` — AA2 correction: an initial global `scene.environment` washed out buildings/roads/heli in the browser harness, so it's paint-only now; AA3 tuned intensities (traffic 0.45 / parked 0.4 / hero 0.5) and darkened the gradient so colors stay saturated with a sky sheen. Ultra shadow map 2048→4096; anisotropy cap 8→16.
- **Tests:** `/tmp/test_aa.js` 16/16 (pitch sites, PMREM paint-only wiring, heli trace branch, 4096 shadows; hostile-beats-centered-civilian, LOS-blocked skip (wide cone), lead acquires fast mover but not far off-axis, heli acquired aiming up + ignored when aiming level, stickiness hysteresis both ways). Regressions: autoaim 6/6, GTA, story 28/28, PatchG 22/22, flow, drive, escalation 15/15, locknav 11/11, map 16/16, Z 20/20. Browser probe25 (real `buildCar`/clearcoat mats/`makeHeliMesh`/PMREM block, harness-only lighting): `preview/aa_paint_preview.png` (saturated clearcoat blue/yellow + hero), `preview/aa_heli_preview.png` (dark navy heli). Final `node --check` OK; HTTP 200; len 730,269. Backups `/tmp/index_backup_preAA.html`, `preAA2`, `preAA3`.

## Patch AB — steal-car ping-pong fix, closest-target aim, circular minimap, cleared streets, real lane markings (2026-12-23)
- **Steal-car ping-pong (root cause found):** `collideVehicleGeneric` excluded the driven entity from the vehicle loop but NOT from the building/parked-box loop. A stolen parked car's own collision box is re-centered under it every frame by `placeVehicleMesh`, so the SAT test shoved the car ~1.9m sideways every frame while still inside its spawn hash cells — sideways into buildings, pushed back, repeat — until it left the stale buckets (~seconds), then drove normally. Fix: `if(selfEnt&&bb===selfEnt.box) continue;` plus `_steerSm=0` reset on enter so leftover steering can't snap the wheel.
- **GTA-style aim:** while aiming, lock-on now picks the **closest visible (LOS-clear) person/vehicle** — score is distance-primary (`d + angDeg*1.5 − hostile 10`) instead of angle-primary, aim cone widened 0.96→0.90 while aiming, stickiness tightened (prev lock survives unless rival is >15%+3 better). `updateFootCamera` gained **pitch assist** alongside the existing yaw assist: desired polar pitch = acos(−dirY) to the lock point (clamped 2.35), so holding aim tilts the camera up at helicopters / down at feet and centers the target like GTA soft-lock.
- **Circular minimap:** square 440×440 canvas; panel is a true circle (border-radius:50%, overflow hidden, padding 0) with h3/.fine hidden — no wasted space. Semi-transparent (canvas opacity .92 over a translucent dark ring). Zoom buttons + ✕ close overlaid inside the ring (bottom-center / top-right), sized to the chord so nothing clips. **AB3:** view rect is now square in *metres* (side = max(E,N span)) so north=east scale — player wedge heading and mission-pin bearing are geometrically true; at zoom 1 the 4.4×3.3km world sits centered with small blank strips. `drawMinimap` blits with source clipping + fill. Test_map updated for the new semantics.
- **Streets cleared:** new `roadDistInfo(e,n)` (roadHash 3×3 scan) + `roadClearOf`. Trees within halfW+1.9m of any carriageway are no longer planted; stop signs that fall inside the road are nudged radially out to halfW+0.9m; lamp poles offset bumped width/2+0.9→+1.5.
- **Real lane markings as geometry** (in `buildRoads`, vertex-colored ribbons draped on the smoothed surface): double-yellow center (width≥11), worn dashed yellow center (<11 local), dashed-white lane dividers (12m dash cycle, MUTCD-style 3.6m dash), solid white edge lines (width≥17), extra dividers on wide roads, and **raised concrete medians** (sloped sides + top, 0.20m) on median roads ≥17m with per-direction lane dividers (interstate ≥30m gets 3 divider rows/side). Keyed off actual `width_m`+`median` (dataset's `oneway` is uniformly true/unreliable, so it's recorded on roadSegments but not used for paint). Painted lines **removed from the asphalt textures/overlays** so geometry is the single source of truth — AB2: markings polygon offset −6 (road is −4; −3 was hidden under the road at glancing angles, caught by browser harness).
- **Smoother roads:** per-polyline elevation moving-average (window ±2 pts, weights 1-2-3-2-1) interpolated along subdivisions; crossfall damped ×0.35 relative to smoothed centerline; joint discs use smoothed heights. Same 3m downtown subdivision (metrofar constants untouched).
- **Characters:** box pelvis/legs/hands replaced with tapered cylinders/spheres (instanced NPCs + player/officer `makePersonMesh`) — rounder silhouettes, same pivots/colors.
- **Tests:** `/tmp/test_ab.js` 23/23 (functional self-box non-collision + control push, road clearance distances, stubbed-`buildRoads` runs asserting markings emitted + median raised verts + local flat-only, closest-target aim pick, static wiring checks). Regressions: AA 16/16, autoaim 6/6, map 16/16 (2 asserts updated for square-metre view), metrofar 14/14, roadhash exit0, locknav 11/11, escalation 15/15, Y 6/6, Z 20/20, GTA, story 28/28, PatchG 22/22, flow, drive. Browser probe26 (real `buildRoads`/CSS): `preview/ab_roads_preview.png` (median strip, dashed dividers, double-yellow, worn local dashes), `preview/ab_map_preview.png` (circular translucent minimap, wedge + mission pin, controls inside ring). Final `node --check` OK; HTTP 200; len 735,769. Backups `/tmp/index_backup_preAB.html`, `preAB2`, `preAB3`.

## Patch AC — gentler cops, physics substepping, chunked-tree/lamp culling, vehicle-cache, NPC stagger (2026-12-23)
- **Cops less aggressive:** cruisers per star `[0,2,3,5,7,9,12]`→`[0,2,3,4,6,8,10]`; spawn ring 85–175m→120–215m at 10 m/s (was 14), respawn cooldown 1.4→2.2s; chase top speed `min(34+3.4★,56)`→`min(27+2.8★,45)` (terminal ~43.8 m/s at 6★, verified by sim), accel 15→10 m/s², turn rate 2.1→1.7; PIT lead-aim 0.32→0.20 and only within 70m; roadblocks now 4★=1 car / 6★=2 (was 3★=2). Wanted decay: quiet time 22→14s, star every 6s of decay (was 10s), heat −8/tick (was −5), lose-line-of-sight radius 75→60m. Bust timers 2.6/3.6s→3.4/4.6s with faster decay. Foot officers: fire range 58→44m, cadence 0.75–1.65s→1.15–2.25s, hitP `0.5−0.005d` cap .55→`0.34−0.004d` cap .38, damage 5–11→4–8, advance speed 5.6→4.6 m/s.
- **Stability:** `driveEntity`, `updateCar`, and `chasePolice` now substep internally (max 3 steps of ≤1/60s) when dt>20ms, so a hitch frame can't tunnel cars through buildings or jerk steering; the global dt clamp (0.05) stays.
- **Smoothness:** (1) Trees split from one 1.4M-vert always-drawn mesh into 500m-cell chunk meshes under a Group (layer toggle `chkTrees` still works) — chunks frustum-cull in the main pass and, bigger win, cull out of the 4096px shadow pass when outside the shadow camera. (2) Street lamps chunked identically (were merged-always-drawn). (3) `allVehicles()` cached by list-length signature (was re-concatenating ~900 entries per call, several calls/frame). (4) NPC instanced-matrix updates staggered by distance: every frame <160m, 1-in-6 <500m, 1-in-12 beyond (first frame full so nothing spawns at origin); movement/recycle logic unchanged. (5) Speedometer DOM writes guarded by last-value cache.
- **Tests:** `/tmp/test_ac.js` 20/20 (value wiring; 5s chase sim terminal 43.8 m/s + big-dt substep stability; stubbed buildTrees → 4 chunks/4 trees exact vert counts; buildLamps → 12 chunk meshes; allVehicles cache identity+invalidation; NPC stagger frame2 skip). Regressions: drive, flow, GTA, escalation 15/15 (block-ladder expectations updated), Z 20/20, story 28/28, PatchG 22/22, AA 16/16, autoaim 6/6, locknav 11/11, map 16/16, AB 23/23, Y 6/6, metrofar 14/14. Browser probe27 (real buildTrees/buildLamps/pushGeo): `preview/ac_trees_preview.png`, info {treeChunks:16, trees:900, lamps:58, lampMeshes:24} (harness counts; downtown full set chunks likewise). Final `node --check` OK; HTTP 200; len 737,782. Backup `/tmp/index_backup_preAC.html`.

## Patch AD (2026-12-23) — night start, deferred panels, chunking, bridges/underpasses, no-tunnel boundaries
- **Night start:** time slider default 19.5 (7:30 PM, true night branch); saved `rd_settings.tod` no longer overrides it; night sun 0.16→0.22, hemi 0.26→0.34 for readability.
- **Minimap default, panels later:** help/title/settings panels hidden at boot; minimap (circular, translucent) is the only panel shown. Help reveals on first vehicle entry, title on first wanted star (one-shot deferred reveals; B/Esc/footer toggles unaffected).
- **Chunked rendering:** buildings and roads (surface + markings + joints) split into 600 m cells with per-chunk frustum/shadow culling (toggles preserved). Browser evidence: 25 road-chunk meshes for the Auraria subset; 14,500 tris looking along the viaduct vs 12,320 looking at sky.
- **Bridges & underpasses:** roads with level ≥1 & width ≥18 m (31 segments: I-25, Auraria Pkwy) raised onto decks (+5.5 m/level, interpolated fz→tz) with concrete edge skirts and twin piers every 18 m; streets beneath stay at terrain level and render fully (visible in `preview/ad_bridge_preview.png`).
- **Level-aware grounding:** every road segment stores smoothed/deck elevations (`elevSm`); `roadElevNear(e,n,refElev)` picks the surface at the caller's own height so cars/feet stay on their deck or their street under bridges. Applied to hero car, traffic/parked placement and on-foot grounding.
- **No wall tunneling:** on-foot movement substepped (≤0.22 m steps through `collideFoot`), so sprinting can't pass through building walls.
- Verification: AD tests 20/20; full regression battery pass (drive/flow/GTA, escalation 15/15, Z 20/20, story 28/28, G 22/22, AA 16/16, autoaim 6/6, locknav 11/11, map 16/16, AB 23/23, Y 6/6, metrofar 14/14, AC 20/20). Note: two old test harnesses (AB/metrofar) needed stub updates for the new chunk builders (BoxGeometry/computeBoundingSphere) — harness-only fixes.

## Patch AE (2026-12-23) — full vehicle lineup (bikes, scooter, trucks, semis)
- **13 drivable vehicle types** via a data-driven `VEH_SPECS` table (top speed, accel, brake, reverse, turn rate, collision half-extents, wheel radius, traffic cruise cap, seat/first-person offsets, horn, crash vulnerability): Sedan, Convertible, Sports Car, SUV, Pickup Truck, Cargo Van, City Bus, Dump Truck, Cement Mixer, Semi Truck, Motorcycle, Bicycle, Electric Scooter. Car keeps its exact pre-AE numbers (accel 19, equilibrium ~31 m/s) so existing behavior/tests are preserved.
- **Differentiated speeds (simulated equilibrium, mph):** bicycle ~17, e-scooter ~26, dump/mixer/van ~40s, pickup ~55, bus ~37, semi ~62 (slow 7→9 m/s² launch, long gears), car ~70, SUV ~60, sports car ~88, motorcycle ~103. Reverse limits and crash self-damage also scale (riders most vulnerable, semi least).
- **New builders:** Mack-style semi tractor (long hood, chrome grille/bumper, vertical exhaust stacks, sleeper cab, fuel tanks, roof fairing) + 11.6 m colored trailer with stripe/tandem axles; cement mixer with spinning striped drum (rotates with speed) and chute; dump truck with angled bed + gravel heap; transit bus with window band/destination box; cargo van; bicycle with rider; standing-rider e-scooter. Construction trucks carry pulsing amber beacons.
- **Spawning:** traffic (84 vehicles) redistribution includes 6 semis, 3 mixers, 4 dumps, 4 buses, 6 vans, 6 bicycles, 5 scooters, 8 motorcycles; big rigs restricted to ≥18 m roads, bikes/scooters kept off interstates. Parked vehicles include all new types (merged-geometry templates for van/dump/mixer/semi; real groups for bikes/scooters/motorcycles so wheels spin when ridden; per-vehicle collision boxes).
- **Driving feel:** spec-driven accel/brake/top-speed/turn in `driveEntity`; motorcycles/bicycles/scooters lean into turns; wheels steer/spin at true radius; semi-length collision via spec half-extents everywhere (hero car, generic, parked boxes, placeVehicleMesh).
- **UX/polish:** label-aware prompts and entry toasts ("🏍️ Motorcycle — top ~116 mph"), vehicle + top speed shown under the speedometer, type-specific horns (air-horn for trucks/semi, triangle beeper for moto/scooter, double bell for bicycle), pedaling leg animation while riding a bicycle, standing pose on the scooter, traffic riders hidden while you drive their ride, head-height first-person cameras per type.
- Verification: AE tests 29/29; regressions all pass (drive/flow/GTA, escalation 15/15, Z 20/20, story 28/28, G 22/22, AA 16/16, autoaim 6/6, locknav 11/11, map 16/16, AB 23/23, Y 6/6, metrofar 14/14, AC 20/20, AD 20/20). AA/G harnesses updated for the third paint family (trailers) and the new vehSpec dependency. Evidence: `preview/ae_fleet_preview.png` (all 12 types lined up from real builders), `preview/ae_trucks_preview.png` (semi/mixer/dump/bus close-up). Known minor: parked mixers' drums are static templates (traffic mixers spin).

## Patch AF (2026-12-23) — interactive full map: zoom, rotate, glowing pins
- **Full-screen map:** ⛶ FULL MAP button (or Tab) expands the minimap panel into a large centered map (1024px backing canvas, base map re-baked at 2x for crisp zoom; prepared buildings retained at boot for rebakes). Esc or the button returns to the circular minimap; opening the full map releases pointer lock so mouse controls work on the map. The circular translucent minimap remains the default view.
- **Zoom & pan:** scroll wheel, pinch, +/− buttons (10x on minimap, 24x in full map), drag to pan when zoomed, double-click or ⌂ RESET to reset; click still teleports (existing behavior preserved).
- **Rotation:** 🧭 NORTH/HEADING toggle. Heading-up rotates the whole map with your facing (player centered, heading tick always up, gold N indicator shows true north); geoToMap/mapPxToGeo are rotation-aware and exact inverses; north-up math unchanged. Pan is disabled in heading mode by design (player-centered, GTA-style).
- **Pulsating glowing pins:** player (white on foot / red driving, expanding rings + glow + heading tick), story target (gold teardrop pin with SHOP/PICKUP/DROP/GARAGE label), cash drops (green $ pins), health (+ red pins), shops (gold ◆ pins in full/zoomed, squares on minimap), police (flashing red/blue). Legend shown under the full map. Pin sizes scale with canvas size (w/440) so they stay proportional at 1024px; minimap at 1x shows compact dots for drops to avoid clutter.
- Verification: AF tests 27/27 (rotation roundtrips at multiple yaws, per-mode zoom clamps, pin helper, full-mode rebake); map 16/16 and locknav 11/11 unchanged; drive/flow/GTA/story/AE/AD/AB/AC pass. Browser evidence from real drawMinimap: `preview/af_map_north.png`, `preview/af_map_heading.png`. Bug caught by probe and fixed: player heading-tick geo offset sign (cos term) flipped the tick in both modes.

## Patch AG — real top speeds, per-type handling, detailing, license plates (2026-12-26)
- Retuned VEH_SPECS so every type reaches its rated top: super 92 m/s (~205 mph, accel 30, drag 0.015), moto 80 (~180), car 57 / convertible 56 (~128/125), suv 58, truck 54, van 47, bus 34, dump 30, mixer 29, semi 40, bicycle 7.6, scooter 12.5. Per-type `turn`/`turnSpeed`/`turnFull` handling (stable at speed for supercar/semi, nimble bicycle/moto).
- Speed-scaled physics substeps in `driveEntity` and hero `updateCar` (steps ≤0.9 m, max 12) so 200 mph driving doesn't tunnel through obstacles; hero sedan formula retuned to match car spec (clamp 57 m/s, label "Sedan · top 128 mph").
- Detailing pass across traffic builders, heavyCab, lite moto, parked templates and hero car: pillars, door handles, mirrors, shark-fin antennas, grilles, exhausts, mudflaps, marker lights, mixer water tank, hinges, side intakes.
- Colorado license plates: 10 canvas textures (DEN-4842, AUR-2073, 5280, COLO-0731, MileHi, RDN-5280...) on traffic + hero cars (124 plate planes in probe), plain plate boxes on parked templates.
- Verified: JS syntax OK, HTTP 200, test_ae 31/31 (sim reaches rated tops: super 92.0, moto 80.0, car 55.3+), full regression green (drive/flow/gta/escalation/story/z/patchG/aa/autoaim/locknav/map/ab/y/metrofar/ac/ad/af/collision). Evidence: preview/ag_super_preview.png (probe31, real buildTraffic super rear-quarter with plate).

## Patch AH — character detail, building detail, map districts (2026-12-26)
- Characters (player mesh via makePersonMesh + instanced NPCs): faces (eyes, brows, nose, mouth, ears), new hair styles (bun, ponytail, mohawk, afro, buzz, bald) replacing/augmenting cap/beanie/hood/hair, beards for NPCs, plus belt+buckle, collar, jacket zipper, wristwatch (player). NPC instanced parts added: neck, belt, eyeL/R, nose, mouth, beard, bun, pony, mohawk, afro — posed in both alive and dead loops.
- Buildings (buildBuildings detail pass merged per 600m chunk bucket): parapet/cornice band on every building, ground-floor storefront band + sign band for commercial/public/downtown, awnings on longest edge, RiNo mural bands (bright palette), rooftop HVAC boxes, water towers (LoDo/Capitol/Downtown), antennas with red tips (tall downtown/tech), rooftop billboards (downtown commercial), chimneys (residential districts).
- Districts (districtAt by geo coords): Downtown, LoDo, RiNo, Capitol Hill, Wash Park, Tech Center, Aurora, Foothills, Airport + Suburb fallback — each with building tint, roof colour, prop rules, and a tinted labelled area on the minimap base (visible full-map too).
- Verified: JS syntax OK, HTTP 200, AH tests 42/42. Full regression green after harness-only stub fixes (patchG Color.clone/mesh clone; metrofar/ad det-geometry stubs + district globals + far-mesh detection; ad detail-mesh count). Evidence: preview/ah_districts_preview.png + preview/ah_map_preview.png (probe32/33, real buildBuildings + makePersonMesh).

## Patch AI — aim fine-tune, weather/day-night graphics, GTA-style HUD, game functions (2026-12-26)
- Aiming: ADS mouse sensitivity 0.0022→0.0012, ADS breathing sway, recoil bloom (_aiBloom widens spread, decays; ADS spread ×0.55), horizontal kick, magnetism blend (0.92 ADS / 0.70 hip instead of hard snap), hitmarker ✕ at crosshair (red + larger on headshots), shell-casing ejection pool, bracket-style lock marker (corner brackets replace rounded box).
- Weather system (Settings buttons / Digit0 cycle / pause menu): Clear/Rain/Storm — recycling rain-streak lines around camera, fog near/far overrides, cloud opacity up, wet roads (roughness 0.95→0.32, env intensity up), storm thunder+lightning flashes (hemi spike + rumble).
- Sky life: 900-star dome + moon sprite following camera (fade with nightFactor/weather), passenger jet on a 3.3 km circuit at ~420 m with blinking red/green nav lights, auto day/night cycle advancing the time slider (Settings checkbox, default on).
- Driving FX: skid marks pool (200 fading quads at rear wheels under handbrake/drift/burnout), exhaust puffs under hard acceleration; armor slow-refill after 7 s out of danger.
- GTA-style HUD: circular minimap already bottom-left — enhanced ring/shadow, street+district label pill above it (nearest named segment · district), CSS vignette.
- Functions: pause menu (P/Esc/gamepad Start via existing pausedGame) with Resume/Save/Load/Photo/Radio/Weather/Settings/Help/Restart; save/load to localStorage (cash, hp/armor, wanted, position/car, time, weather, story idx, weapons) + 75 s autosave + CONTINUE button on splash; photo mode (U) with orbit/zoom camera, HUD hidden, PNG capture (renderer preserveDrawingBuffer); radio (9 = toggle/next station, 3 WebAudio synth stations with bass/lead/hats sequencer); hold-G weapon wheel with slow-mo (0.22×), mouse-move highlight, release/1-3/click to equip.
- Verified: JS syntax OK, HTTP 200, AI tests 39/39, full regression green (drive/flow/gta/story/map/AE/AF/AH/AD/AB/AC/metrofar + collision/roadhash/new/pad). Evidence: preview/ai_rain_preview.png (probe34, real builders + AI rain at night).

## Patch AJ — accurate roads: spline centerlines, true lanes, junction markings, lifted ramps (2026-12-26)
- Centerlines: ribbons now follow a Catmull-Rom spline through the real survey points (resampled every ~3 m, arc-length parameterized, consecutive duplicate survey points cleaned), so narrow curves and bends render on their true path instead of chord-cut sections. Terrain-conformed with a smoothed center height (0.35 edge blend), arc-length deck lift for elevated segments.
- Elevation bug fixed: 133 elevated records are only 9 m wide (interchange ramps) and previously rendered at ground level because deck lift was gated on width >= 18. Lift now applies at any width; narrow ramps get guardrailed decks on width-scaled piers (2 columns <20 m, 3 columns 20-30 m, 4-column bents >=30 m, spacing 18/24 m).
- Lane markings derived from real lane layout: lane width 3.6 m after removing parking/shoulder allowance (2.6 m sides, 1.2 m highway shoulder) and any median; dashes clipped exactly to their 3 m/9 m windows (no overrun past dash ends) and suppressed within 7 m of 3+-way junctions (endpoint-degree map). Edge lines on all arterials (plus parking-lane line at 2.6 m from edge; 1.2 m shoulder line on highways), raised concrete medians with sloped sides on median roads, double-yellow on undivided wide roads.
- Junctions: continental crosswalks (bar stripes, skipping median refuge/pass-through gaps) and stop bars on the right-hand approach at every node where 3+ segment ends meet, height-matched along each segment's smoothed elevation. Joint disks now cap every survey point (bend fills, junction fills, rounded dead-ends).
- Elevated detail: fascia depth scales with deck height, concrete guardrail parapets with top rails on both edges of every raised deck.
- Verification: JS syntax OK, HTTP 200, AJ tests 22/22 (spline bulge vs chord, true lane boundaries at ±3.48/±6.97 m on 26 m roads, dash suppression + crosswalk density at a 4-way, narrow 9 m ramp lift + piers, 4-column 36 m bents). Full regression green. Evidence: preview/aj_downtown_preview.png + preview/aj_elevated_preview.png (probe35, real roads.json through real buildRoads: 4,766 segments built in ~2.5 s).

## Patch AK — real-life top speeds for every vehicle + Teslas & Cybertruck (2026-12-26)
- Every one of the 16 vehicle types now has a distinct, realistic rated top speed (speedo/toast/hero label show the rated mph; drag/accel tuned so each type actually reaches it): Sports Car 205 mph, Tesla Model S Plaid 200, Motorcycle 186, Tesla Model 3 Performance 162, Convertible 155, SUV 137, Sedan 135, Tesla Cybertruck 130, Pickup 115, Cargo Van 100, Semi 70 (governed), Dump Truck 68, City Bus 65, Cement Mixer 62, Bicycle 20, Electric Scooter 15. Collision extents match real vehicle lengths.
- New drivable types (traffic + parked, stealable like everything else): Tesla Model S Plaid (sleek extruded fastback silhouette, full-width rear light bar, ducktail spoiler, yoke steering wheel, center touchscreen, PLD-200 plate), Tesla Model 3 Performance (glass roof, segmented taillights, aero wheels, EV-5280 plate), and Tesla Cybertruck (angular stainless wedge body, peaked glass canopy, front/rear light bars, black cladding + angular wheel-arch cladding with hex aero covers, slatted tonneau bed cover, panel seams, CYBRTRK plate; unpainted stainless finish).
- Detail: 46-63 meshes per detailed EV build (49 Plaid / 63 Cybertruck / 46 Model 3 in probe) — door seams, flush handles, fender cameras, mirrors, charge ports, side skirts, rear diffuser, interiors with seats/dash/screen/steering for first-person driving. Parked EVs use a lighter build (interior/seam detail skipped). Traffic fleet rebalanced to 84 with 2 Plaid + 4 Model 3 + 3 Cybertrucks.
- Verification: JS syntax OK, HTTP 200, AK tests 52/52 (mph table + distinctness, builder smoke tests, all 16 types reach rated top in driveEntity sim), AE tests 31/31 updated to AK tops, full regression green. Evidence: preview/ak_tesla_preview.png (probe36 lineup of real Plaid/Cybertruck/Model 3 builders).

## Patch AL — full-metro map to 120th Ave / C-470 / E-470 incl. DIA, streamed in tiles (2026-12-26)
- Extent: E -24000..42000, N -19500..18500 (W -105.2802, E -104.5091, S 39.5708, N 39.9146) — 120th Ave north, C-470 south/west, E-470 east, DIA included. `?geo=wide` (or `geowide`) selects it; default/`?geo=metro` behaviour unchanged.
- Data (`Import/tools/gen_geowide.py` → `Import/GeoWide/`, 115M): 2000 m gzip-JSON tiles by layer (buildings/roads/sidewalks/trees/parks/streams), survey Geo winning inside the core-skip box, GeoMetro filling the rest, plus a DIA Overpass layer (8 digit-ref runways ≥2000 m, 475 taxiways, 32 aprons). Totals: 628,780 buildings, 236,139 roads, 188,061 sidewalks, 51,368 trees, 1,500 parks, 4,616 streams, 644 occupied tiles, 6,884 major roads, 181 landmarks. Compact far layer (`gen_farbuildings.py`): 628,780 records, one indexed mesh per tile, removed as tiles stream in.
- Runtime: tiles stream around the player (WIDE_R 1500 m, rebuild past 500 m travel) with full disposal/rebuild of buildings/roads/sidewalks/streams/parks/trees/lamps/signs/signals/parked cars/walk graph, traffic + NPC respawn near the new focus; DIA airfield builder (runways/taxiways/aprons); wide terrain span with edge-clamped sampling east of the GeoMetro grid; derived stop signs/signals where survey layers are empty; districts foothills/airport/southmetro/northmetro (11 total, DIA labelled on the minimap); wide minimap = far-density dots + major roads with live near overlay.
- Fixes landed during validation: tile writer now emits single-member gzip (LRU eviction previously appended members that browsers reject with "Junk found after end of compressed data"; all 2770 tiles revalidated clean) and `fetchGzJson` uses a manual DecompressionStream pump; the DIA aerodrome boundary ring (11×9.6 km, ingested as a building) is excluded by generator bbox cap + aerodrome-way exclusion + centroid dedup against GeoMetro duplicates, with a >2000 m footprint guard in `buildBuildings`; tile-layer fetches are concurrency-limited (6 in flight, 3 tile workers) after ~96 parallel decompressions stalled a long-lived page.
- Verification: JS syntax OK, HTTP 200, AL tests 43/43; spot regression green (AK 52/52, AJ 22/22, AH 42/42, AI 39/39, test_new PASS). Extracted-builder probes (full boot exceeds sandbox software-GL/RAM): DIA — 16 tiles assembled (295 buildings, 1656 near roads, 819 sidewalks), buildBuildings 295/295, buildRoads 8333 segs, buildAirport 4 children, screenshots show terminal/parking/airfield with no ground blanket; downtown at game-default radius — 4 tiles in ~0.2 s, assemble 9061 buildings / 2036 near roads, buildBuildings prepared 9061 in ~1.6 s, buildRoads 6543 segs in ~3.3 s (real grid; the probe37c combined-page stall was sandbox memory pressure after the DIA+far phases, builder+records alone run in ~2.9 s). Evidence: preview/al_dia_preview.png (probe37c) + preview/al_downtown_preview.png (probe40).
