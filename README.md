# Minecraft Architect (`minecraft-architect`)

Self-contained 3-tier Minecraft 3D architecture & world generator skill producing lightweight, zero-HUD standalone Three.js `.html` visualizations directly in any project directory — no local server, no build step, and no external helper directories required.

## Directory Structure

```text
minecraft-architect/
├── SKILL.md                     # Agent instructions & architectural standards
├── scripts/
│   └── builder_lib.py           # Classic 1:1 voxel WorldBuilder, AO-aware 2D greedy mesher, binary+gzip exporter
└── assets/
    └── viewer_template.html     # Self-contained Three.js renderer (16x16 NearestFilter textures, ocean foam, baked shadows)
```

## Capabilities

- **Classic 1:1 Minecraft Aesthetic**: Authentic `1×1×1` cube proportions (`1 block = 1 meter`), crisp `16×16` `NearestFilter` repeating pixel-art textures, per-corner baked Voxel Ambient Occlusion (AO), and exterior-only solid shells (zero interiors, zero opening doors).
- **Unified 100% Blocky Voxel Terrain**: Zero flat/smooth polygon terrain skirts anywhere — even distant back hills use greedy-meshed blocky Minecraft voxels fading into atmospheric horizon fog.
- **Data-Driven World Archetypes**:
  - `peninsula`: Smooth widening triangular cape (`flare_slope`, `shoulder_blend`, `nose_blend`) with rounded rocky headland and ~45° diagonal widening coasts (zero shoulder kinks).
  - `island`, `terraced_coastal_mountain`, `coastal_headland`, `inland_basin`, `inland_hills`.
- **Seaward-Only Compact Marina Generator**: Optional `build_marina(...)` with `entrance_side: "left" | "right"`, zero hillside carving, gracefully curved armored breakwaters, striped entrance beacons, slim wooden pontoons, crystal-turquoise elliptical basin shader, and 4 instanced boat archetypes.
- **Performance & Atmosphere**: 2D greedy meshing + packed `MCAB v12` binary + gzip (`DecompressionStream`), baked static shadows (`autoUpdate = false`), 100% static fixed voxel trees, animated shoreline foam, clean cloud-free gradient sky dome, selective Golden Hour/Night bloom, idle 24 FPS throttling, and dynamic DPR scaling.
- **Zero-HUD Full-Screen Viewport & Silent Controls**:
  - **Orbit** (default: left-drag rotate, right-drag pan, scroll zoom)
  - **`F`** — Toggle Orbit ↔ WASD Free-Flight (`Shift` boost, `Q`/`E` down/up)
  - **`N`** — Cycle Day → Golden Hour → Starry Night
  - **`C`** — Toggle Cinematic Flyover
  - **`1`–`6`** — Smooth-glide Camera Bookmarks
  - **`R`** — Reset to Opening View

## Installation

Clone this repository into your agent skills directory:

```bash
# Claude Code
git clone git@github.com:mohamedmehdib/minecraft-architect.git ~/.claude/skills/minecraft-architect

# Antigravity / generic agent skills
git clone git@github.com:mohamedmehdib/minecraft-architect.git ~/.agents/skills/minecraft-architect
```
