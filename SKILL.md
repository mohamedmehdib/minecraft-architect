---
name: minecraft-architect
description: Build any real-world building, landmark, monument, pyramid, amphitheatre, street, medina, coastal town, or uploaded photo as a standalone interactive 1:1 Minecraft voxel 3D scene directly in the Canvas using pure Three.js. Use whenever the user asks to create a place, landmark, monument, building, street, medina, village, house, or photo in Minecraft or 3D voxels.
---
# Minecraft Architect

Generate lightweight, full-screen, standalone single-file Three.js `.html` Minecraft voxel scenes directly in the **Canvas** (no Python scripts, no GitHub/Composio fetches, no external servers, zero HUD overlays).

## Core Output Rule

  - Always output **one complete, self-contained HTML file** with inline `<style>` and `<script>` directly in the Canvas so the user can preview it immediately in chat.
  - Never fetch files from GitHub, never call Composio/MCP tools, never use external Python scripts (`builder_lib.py`, etc.), and never emit partial diffs.
  - Use CDN Three.js (`three` + `OrbitControls` via ES module importmap from `https://esm.sh/three@0.170.0` or `cdn.jsdelivr.net`), crisp `16x16` procedural pixel-art canvas textures with `NearestFilter`, face culling or instanced/greedy-meshed 1:1 Minecraft cubes, and baked 4-corner Voxel AO with soft directional shadows.

## Scope: Standalone Landmark vs. Full City

  - **Single Building / Landmark / Complex (DEFAULT — e.g., El Jem, Pyramids of Giza, White House, Colosseum, Taj Mahal, Eiffel Tower, a mosque, a villa):**
      - Build **ONLY** the requested subject sitting on a **bounded, finite ground plinth** (\~10–18 block margin around the footprint) with a clean 1–2 block stepped rim underneath, floating over a soft matching gradient backdrop (warm sunlit desert gold `#e8cfa0` to `#c89f68` for pyramids/El Jem, soft sky gradient for others).
      - Do **NOT** generate an infinite floor stretching to the horizon and do **NOT** spawn surrounding cities or villages.
      - Shape the base plinth cleanly to fit the subject (rounded/elliptical for curved monuments like El Jem; rectangular or subtly beveled for geometric complexes like the Pyramids, White House, or temples) and keep the top surface flat, clean, and uniform.
  - **Full City / Village / Street / Medina / Coastal Town (ONLY when explicitly requested):**
      - Build continuous blocky Minecraft voxel terrain with procedural surrounding buildings, static fixed trees, and optional coastal marina.

## Visual & Architectural Quality Rules

1.  **Rich, Cohesive Voxel Palettes (No Zebra Stripes / No Speckles):**
      - Never use periodic `x % n`, `z % n`, or `sin()` patterns that create vertical dark stripes, zebra banding, or checkerboard dots down walls or pyramid faces.
      - Use horizontal stepped masonry courses with subtle hashed pseudo-random per-block variation and gentle 4-corner AO shading.
      - For ancient stone monuments (like El Jem, Colosseum, temples), prefer rich weathered dark brown, ochre, amber-brown, and umber tones over washed-out pale beige.
      - For the Pyramids of Giza, use warm golden sandstone courses with natural subtle weathering—if adding Khafre's surviving top casing, blend it softly into weathered pale cream/tan stone (never stark bright white).
2.  **Real-World Architectural Accuracy & Uncropped Framing:**
      - Match true proportions, spacing, silhouettes, arches, columns, and historical states (e.g., El Jem's jagged stepped breaches and exposed vaults; Giza's three distinct separated pyramids).
      - Size the scene and opening camera so the entire monument and its bounded plinth fit comfortably inside the viewport with zero cropped edges.
3.  **100% Exterior-Only & Zero Clutter:**
      - Solid shells (no interiors), zero floating cloud squares, 100% static fixed trees (no swaying), and zero HUD overlays.
4.  **No Floor Moiré / Tiling Lines:** On flat ground plinth textures (`16x16` sand, stone, earthy brown, grass), use very low-contrast grain with zero dark tile-border pixels. Set `tex.generateMipmaps = true`, `tex.minFilter = THREE.LinearMipmapLinearFilter`, `tex.magFilter = THREE.NearestFilter`, and `tex.anisotropy = renderer.capabilities.getMaxAnisotropy()` so blocks stay crisp up close without wavy interference lines at a distance. Keep `castShadow = false` and `receiveShadow = true` on the flat plinth mesh.

## Silent Viewer Controls

  - Orbit mode active by default (left-drag rotate, right-drag pan, scroll zoom)
  - `F`: Toggle Orbit and WASD Free-Flight (`Shift` boost, `Q`/`E` down/up)
  - `N`: Cycle Day, Golden Hour, and Night lighting
  - `C`: Toggle smooth Cinematic Flyover
  - `1` to `6`: Smoothly glide to curated camera bookmarks
  - `R`: Reset to the opening postcard view