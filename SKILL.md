---
name: minecraft-architect
description: Recreate any real-world building, landmark, street, historic district/medina, or uploaded photo as a classic 1:1 exterior-only Minecraft voxel scene with a unified massive world engine (100% blocky Minecraft voxel terrain everywhere with zero flat/smooth non-voxel ground, 350–600+ houses, 2,000+ fixed static trees, true bounded 3-sided peninsula or 360° island, deep dark coastal cliffs & herbal lower slopes, warm beige upper streets, solid rock columns, optional full-scale 100+ ship Minecraft marina, baked shadows, and shoreline foam), exported as a single clean full-screen standalone Three.js .html file in the current project directory. Use whenever the user asks to build a place, landmark, street, medina, house, or photo in Minecraft or 3D voxels.
---

# Minecraft Architect (Unified 100% Voxel Massive World Engine -> Clean Full-Screen `.html`)

## Architecture
All engine code and the Three.js viewer template are bundled inside this skill folder:
- Builder library: `<SKILL_DIR>/scripts/builder_lib.py` (`MCAB v12`)
- Viewer template: `<SKILL_DIR>/assets/viewer_template.html`

No background server, no `localhost`, no external helper directory, and no HUD overlays are used. Every export combines:
- **ONE Unified 100% Blocky Minecraft Voxel Terrain**: Built in JS with a single unified shader, identical `16×16` `NearestFilter` repeating pixel-art textures, explicit full-delta vertical cliff/step risers, 2D greedy-meshed distant voxel hills fading into horizon fog, and an opaque sub-terrain bedrock backing (ZERO smooth low-poly `PlaneGeometry` ground skirts, ZERO nested rectangles, ZERO hollow cliffs).
- **Handcrafted Hero Landmarks (Python Tier 1)**: Exterior-only solid shells, face-level culling, baked 4-corner Voxel AO, 2D greedy meshing, packed binary + gzip. Places ONLY individual hero buildings, cliffside cafés, stairs, gateways, minarets/domes, alleys/plazas, and optional full-scale marina directly onto the shared terrain (never a rectangular ground box!).
- **Footprint-Masked Procedural World (<25 ms startup, ~10 Draw Calls)**: Replaces rectangular `hero_bounds` exclusion with tight per-structure `footprint_masks`, weaving **350–650+ elevation-zoned instanced Minecraft houses** (deep 16+ block foundations, Night Mode amber windows) and **2,000+ 100% static fixed voxel trees** organically right up to the hero landmarks and across the extended blocky back hills.
- **Optional Full-Scale Minecraft Marina & Living Atmosphere**: `wb.build_marina(harbor_spec, terrain_spec=exp)` is **strictly optional** (default `None`—include whenever the prompt requests a harbor/port). Includes one-time `1024×1024` shoreline depth pass feeding animated white shoreline foam, vivid crystal-turquoise sheltered basin water, baked static shadows (`autoUpdate = false`), clean atmospheric gradient sky dome (ZERO floating cloud squares), selective Golden Hour/Night bloom, idle 24 FPS throttling, and dynamic DPR scaling.

## Mandatory Design Rules
1. **100% Blocky Minecraft Terrain Rule (Zero Flat / Smooth Non-Voxel Ground Forever)**:
   - **NEVER** generate smooth low-poly `PlaneGeometry` ground skirts, interpolated triangle sheets, or non-voxel terrain anywhere on the map.
   - Every single block of land visible anywhere (foreground, village, cliffs, beaches, and distant undeveloped back hills) MUST be rendered as **100% crisp blocky Minecraft voxel cubes** with `16×16` `NearestFilter` textures and stepped vertical block faces, using 2D greedy meshing for distant voxel bands fading into atmospheric sky fog.
2. **Widening Triangular Cape Peninsula Rule (`archetype: "peninsula"`) vs. 360° Island (`archetype: "island"`)**:
   - **`archetype: "peninsula"`**: Form a **natural widening triangular cape / promontory** (`flare_slope ~0.95–1.10`): rounded rocky headland nose in front (`+Z`), with diagonal left and right rocky coasts fanning smoothly outward toward the back (`-Z`) using **100% blocky Minecraft voxel hills** (dark herbal olive-green grass, dark brown rocky ledges, fixed Mediterranean trees) fading into horizon fog — NEVER a parallel rectangular tongue and NEVER flat smooth polygon ground.
   - **`archetype: "island"`**: Reserved strictly for 360° water-surrounded islands when explicitly requested.
3. **Harbor / Marina Safeguards (When Requested)**:
   - **Seaward-Only Rule:** A marina MUST attach along the natural `sea_level` shoreline curve (a narrow 4–5 block curved quay tucked against existing cliff rock at `sea_level + 1`) and extend strictly **outward into the sea**—NEVER carve, slice, or flatten a rectangular wedge into the hillside or city (zero `add_terrain_cutout` on land!).
   - **Proportion Cap & Entrance Side:** Keep any coastal marina compact and graceful—no larger than **~20–25% of the village/city footprint** (**`~85–105 × 55–68` blocks** for a district), shaped with gracefully curved armored breakwaters (NOT a rigid square box), configurable **`entrance_side: "left" | "right"`** (default `"left"`), slim striped entrance beacons, 1 central wooden spine + 2–3 short finger pontoons, a few tiny waterfront kiosks, a compact corner apron (3–4 dry-docked boats), crystal-turquoise shallow basin water, and **28–38 proportional boats** sized **`5–9` blocks long** so they stay 1:1 proportional to surrounding houses.
4. **Clean Sky Rule**:
   - **NEVER** generate floating square/rectangular cloud slabs overhead or blocky drifting cloud shadows; use a clean atmospheric gradient sky dome only (Day azure → Golden Hour sunset → Night starry indigo).
4. **Low Natural Terraces & Deepened Dark-Slope Color Distribution**:
   - Keep coastal headland height natural (`~44–52` blocks above `sea_level`) with **low, gentle 1–2 block natural contour steps** (`terrace_step: 2.0`), avoiding tall ruler-straight retaining-wall shelves.
   - **Deepened Coastal Cliff Rock & Earth (`y <= sea_level + 13`, steep slopes, and lower 1–2 block step risers)**: Deep coastal umber (`#3e3023`, `#4a392a`, `#33271c`), dark weathered earth (`#453425`, `#3a2b1f`), and wet dark shoreline rock (`#2f251c`).
   - **Mid-Lower Herbal Slopes (`hNorm 0.00 -> 0.48`)**: Coherent patches of rich dark olive/forest green grass (`#364923`, `#41552b`, `#2e3f1e`) with **widely spaced** garden villas (`gapPad = 7`) and abundant fixed cypresses, olives, palms, and bougainvillea.
   - **Mid Transition (`hNorm 0.48 -> 0.65`)**: Organic blend of warm beige paving emerging into dark herbal slopes, medium spacing.
   - **Upper Terraces & Crest (`hNorm 0.65 -> 1.00`)**: Warm sunlit beige limestone/sandstone streets & plazas (`#d8cab0`, `#cfc0a4`, `#e0d3bc`) packed tightly with close-together houses (`gapPad = 0`) on gentle 1–2 block steps.
5. **Single Unified Terrain, Zero Hollow Voids & 100% Static Fixed Trees**:
   - Always set `unified_terrain: True` in `set_expansion(...)`, place ONLY hero structures in Python anchored onto `terrain_y(x, z, exp)`, and register tight per-structure footprints via `wb.add_footprint_rect(x1, z1, x2, z2, pad=2.0)`.
   - Every cliff step drops solid dark rock skirts down below adjacent elevations, backed by an opaque sub-terrain bedrock slab; every hero structure, cliffside café deck, staircase, and retaining wall extends solidly down to `y = 0` or `16+` blocks below grade.
   - Never animate or sway Minecraft trees; all foliage stays 100% rigid and fixed.
6. **Exterior-Only Zero-HUD Output & No Copy-Paste Grids**:
   - Output ONLY `<PROJECT_DIR>/<slug>.html` with zero UI overlays, zero interiors, zero opening doors, and zero voxel water slabs. Never stamp domes on every roof (keep only 2–3 authentic hero domes).
   - Silent controls: Orbit default, **`F`** WASD Free-Flight (`Shift` boost, `Q`/`E` up/down), **`N`** Day → Golden Hour → Night, **`C`** Cinematic Flyover, **`1`–`6`** Bookmarks, **`R`** Reset.

## Workflow
1. **Write Temporary Generator Script**:
   - Write the build script to `/tmp/mc_architect/<slug>_gen.py` (never clutter the user's project directory with generator scripts, JSONs, or preview PNGs).
   - Add `<SKILL_DIR>/scripts` to `sys.path`, import `WorldBuilder` and `terrain_y`, build ONLY hero structures anchored on `terrain_y(x, z, exp_spec)` with `add_footprint_rect(...)`, call `set_expansion(exp_spec)`, `set_camera`, `set_bookmarks`, `set_flyover`, `render_previews("/tmp/mc_architect/previews/<slug>")`, and `export_html("<PROJECT_DIR>/<slug>.html", title="<TITLE>")`.
2. **Strict Visual Self-Check (4 Angles)**:
   - Inspect high aerial full-map view, dedicated marina/focal overlook, back voxel hills close-up, and front cliff/cafés join close-up in `/tmp/mc_architect/previews/<slug>/`. Refine once if anything looks off.
3. **Clean Up & Report**:
   - Delete `/tmp/mc_architect/` and confirm ONLY `<PROJECT_DIR>/<slug>.html` was written to the project directory.
   - Report the file path, `.html` size, marina dimensions & moored ship count (if applicable), house/tree counts, GPU draw calls, and silent controls (`F`, `N`, `C`, `1`–`6`, `R`).
