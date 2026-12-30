"""
AI Minecraft Architect — Classic 1:1 Exterior-Only Voxel WorldBuilder Library (v6)
Features:
- Classic 1:1 Minecraft scale profiles (building 64x64x64, landmark 96x80x96,
  street 160x64x80, district 192x80x192)
- Solid exterior-only architecture (zero interiors, zero interactive doors)
- Per-corner baked Voxel Ambient Occlusion (AO) + 2D greedy meshing (MCAB v6)
- Horizon metadata ("ocean" | "land" | "none", sea_level) & cinematic camera framing
- Organic coastal cliff terrain, material weathering & asymmetric villa cluster helpers
- Exterior-only Pillow self-check previews & packed-binary standalone Three.js .html export
"""

from __future__ import annotations

import base64
import gzip
import html as html_lib
import json
import math
import os
import struct
from collections import defaultdict
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

from PIL import Image, ImageDraw

# ---------------------------------------------------------------------------
# Classic 1:1 Minecraft Scale Profiles (1 voxel = 1 real-world meter)
# ---------------------------------------------------------------------------
SCALE_PROFILES: Dict[str, Tuple[int, int, int]] = {
    "building": (80, 64, 80),
    "landmark": (128, 88, 128),
    "street": (240, 72, 160),
    "district": (320, 96, 320),
}

SHAPES: List[str] = [
    "cube",
    "slab_bottom",
    "slab_top",
    "stair",
    "post",
    "fence",
    "pane",
    "carpet",
    "sign_plate",
    "clock_face",
    "lantern",
    "flower",
]
SHAPE_TO_IDX: Dict[str, int] = {s: i for i, s in enumerate(SHAPES)}
SHAPE_ALIASES: Dict[str, str] = {
    "solid": "cube",
    "pillar": "cube",
    "grass": "cube",
    "leaves": "cube",
    "water": "cube",
    "glass": "pane",
    "slab": "slab_bottom",
    "stairs": "stair",
    "pole": "post",
    "railing": "fence",
}

# ---------------------------------------------------------------------------
# Refined Exterior Block Palette (Sunlit, Natural Mediterranean & Urban Tones)
# ---------------------------------------------------------------------------
BLOCK_DEFS: Dict[str, dict] = {
    # Sunlit Whitewash, Limestone & Weathered Plasters
    "lime_plaster": {"color": (240, 236, 228), "shape": "cube"},
    "lime_plaster_warm": {"color": (232, 225, 212), "shape": "cube"},
    "lime_plaster_cool": {"color": (234, 237, 240), "shape": "cube"},
    "quartz_block": {"color": (236, 232, 224), "shape": "cube"},
    "quartz_pillar": {"color": (230, 225, 216), "shape": "cube"},
    "chiseled_quartz_block": {"color": (222, 216, 206), "shape": "cube"},
    "quartz_stairs": {"color": (234, 229, 220), "shape": "stair"},
    "quartz_slab": {"color": (232, 227, 218), "shape": "slab_bottom"},
    "limestone": {"color": (220, 206, 178), "shape": "cube"},
    "limestone_slab": {"color": (216, 202, 174), "shape": "slab_bottom"},
    "limestone_stairs": {"color": (214, 200, 172), "shape": "stair"},
    "cream_plaster": {"color": (228, 218, 200), "shape": "cube"},
    "warm_plaster": {"color": (212, 184, 134), "shape": "cube"},
    "sandstone_ochre": {"color": (208, 178, 126), "shape": "cube"},
    "carved_stone": {"color": (198, 172, 124), "shape": "cube"},
    "terracotta": {"color": (176, 98, 66), "shape": "cube"},
    "terracotta_stairs": {"color": (172, 94, 62), "shape": "stair"},
    "terracotta_dome": {"color": (180, 102, 68), "shape": "cube"},
    "terracotta_pot": {"color": (182, 94, 58), "shape": "cube"},
    # Concretes & Mediterranean Blues
    "white_concrete": {"color": (236, 236, 234), "shape": "cube"},
    "light_gray_concrete": {"color": (166, 168, 166), "shape": "cube"},
    "gray_concrete": {"color": (86, 90, 96), "shape": "cube"},
    "black_concrete": {"color": (34, 36, 40), "shape": "cube"},
    "asphalt": {"color": (64, 68, 74), "shape": "cube"},
    "road_marking": {"color": (238, 240, 242), "shape": "cube"},
    "blue_concrete": {"color": (42, 74, 154), "shape": "cube"},
    "cobalt_blue": {"color": (26, 94, 178), "shape": "cube"},
    "cerulean_blue": {"color": (46, 126, 198), "shape": "cube"},
    "blue_slab": {"color": (26, 94, 178), "shape": "slab_bottom"},
    "blue_stairs": {"color": (26, 94, 178), "shape": "stair"},
    "blue_fence": {"color": (26, 94, 178), "shape": "fence", "transparent": True},
    "cyan_concrete": {"color": (38, 124, 152), "shape": "cube"},
    "red_concrete": {"color": (170, 46, 42), "shape": "cube"},
    "yellow_concrete": {"color": (232, 186, 44), "shape": "cube"},
    "green_concrete": {"color": (58, 114, 64), "shape": "cube"},
    # Cliffs, Stone & Weathered Paving (Deepened Coastal Rock & Earth Tones)
    "cliff_limestone": {"color": (194, 182, 160), "shape": "cube"},
    "cliff_rock": {"color": (74, 57, 42), "shape": "cube"},
    "cliff_dark": {"color": (51, 39, 28), "shape": "cube"},
    "cliff_umber": {"color": (62, 48, 35), "shape": "cube"},
    "dark_earth": {"color": (69, 52, 37), "shape": "cube"},
    "wet_rock": {"color": (47, 37, 28), "shape": "cube"},
    "beige_street": {"color": (216, 202, 176), "shape": "cube"},
    "beige_street_warm": {"color": (207, 192, 164), "shape": "cube"},
    "beige_street_light": {"color": (224, 211, 188), "shape": "cube"},
    "stone_bricks": {"color": (138, 136, 134), "shape": "cube"},
    "stone_brick_stairs": {"color": (134, 132, 130), "shape": "stair"},
    "stone_brick_slab": {"color": (136, 134, 132), "shape": "slab_bottom"},
    "smooth_stone": {"color": (166, 164, 162), "shape": "cube"},
    "smooth_stone_slab": {"color": (170, 168, 166), "shape": "slab_bottom"},
    "promenade_tile": {"color": (208, 202, 192), "shape": "cube"},
    "flagstone": {"color": (162, 156, 146), "shape": "cube"},
    "cobblestone": {"color": (134, 130, 124), "shape": "cube"},
    "cobblestone_light": {"color": (158, 152, 142), "shape": "cube"},
    "stone": {"color": (140, 138, 136), "shape": "cube"},
    "polished_andesite": {"color": (148, 150, 146), "shape": "cube"},
    "polished_diorite": {"color": (208, 208, 208), "shape": "cube"},
    "brick_block": {"color": (156, 88, 68), "shape": "cube"},
    "brick_stairs": {"color": (150, 84, 64), "shape": "stair"},
    "gravel": {"color": (146, 142, 136), "shape": "cube"},
    "sand": {"color": (216, 204, 164), "shape": "cube"},
    "zellige_tile": {"color": (36, 118, 178), "shape": "cube"},
    # Wood & Iron
    "oak_planks": {"color": (170, 136, 86), "shape": "cube"},
    "spruce_planks": {"color": (118, 86, 54), "shape": "cube"},
    "dark_oak_planks": {"color": (74, 48, 28), "shape": "cube"},
    "timber_beam": {"color": (84, 56, 34), "shape": "cube"},
    "oak_log": {"color": (108, 82, 52), "shape": "cube"},
    "bark_dark": {"color": (74, 54, 36), "shape": "cube"},
    "oak_stairs": {"color": (164, 130, 82), "shape": "stair"},
    "dark_oak_stairs": {"color": (72, 46, 26), "shape": "stair"},
    "oak_slab": {"color": (168, 134, 84), "shape": "slab_bottom"},
    "oak_fence": {"color": (160, 126, 78), "shape": "fence", "transparent": True},
    "iron_bars": {"color": (68, 76, 86), "shape": "fence", "transparent": True},
    "wrought_iron": {"color": (46, 52, 60), "shape": "post", "transparent": True},
    "gold_block": {"color": (236, 198, 68), "shape": "cube"},
    # Static Exterior Doors (non-interactive facade detail)
    "dark_oak_door": {"color": (72, 44, 24), "shape": "cube"},
    "oak_door": {"color": (150, 112, 66), "shape": "cube"},
    "studded_door_blue": {"color": (26, 98, 186), "shape": "cube"},
    "studded_door_teal": {"color": (32, 142, 152), "shape": "cube"},
    "studded_door_cedar": {"color": (122, 74, 40), "shape": "cube"},
    # Glass & Lattice
    "glass_pane": {"color": (176, 212, 232), "shape": "pane", "transparent": True},
    "glass": {"color": (182, 220, 238), "shape": "cube", "transparent": True},
    "shop_glass": {"color": (234, 214, 166), "shape": "pane", "transparent": True, "emissive": True},
    "mashrabiya": {"color": (28, 100, 184), "shape": "pane", "transparent": True},
    "mashrabiya_cedar": {"color": (118, 78, 44), "shape": "pane", "transparent": True},
    # Mounted Details
    "clock_face": {"color": (248, 244, 226), "shape": "clock_face", "transparent": True, "emissive": True},
    "sign_plate": {"color": (36, 74, 136), "shape": "sign_plate", "transparent": True},
    # Outdoor Tablecloths, Wool & Awnings
    "white_carpet": {"color": (238, 238, 236), "shape": "carpet", "transparent": True},
    "blue_carpet": {"color": (28, 98, 182), "shape": "carpet", "transparent": True},
    "red_carpet": {"color": (166, 40, 38), "shape": "carpet", "transparent": True},
    "white_wool": {"color": (244, 242, 238), "shape": "cube"},
    "red_wool": {"color": (174, 42, 40), "shape": "cube"},
    "blue_wool": {"color": (32, 90, 178), "shape": "cube"},
    "awning_red": {"color": (178, 46, 44), "shape": "slab_top"},
    "awning_white": {"color": (242, 240, 234), "shape": "slab_top"},
    "awning_blue": {"color": (28, 98, 184), "shape": "slab_top"},
    "awning_green": {"color": (48, 114, 68), "shape": "slab_top"},
    "reed_awning": {"color": (192, 166, 114), "shape": "slab_top"},
    # Exterior Lighting
    "lantern": {"color": (255, 206, 98), "shape": "lantern", "transparent": True, "emissive": True},
    "brass_lantern": {"color": (255, 212, 108), "shape": "lantern", "transparent": True, "emissive": True},
    "torch": {"color": (255, 196, 76), "shape": "lantern", "transparent": True, "emissive": True},
    "glowstone": {"color": (246, 214, 124), "shape": "cube", "emissive": True},
    "glass_light": {"color": (255, 236, 178), "shape": "cube", "emissive": True},
    # Muted Natural Foliage, Bougainvillea & Mediterranean Water
    "grass_block": {"color": (54, 73, 35), "shape": "cube"},
    "scrub_grass": {"color": (65, 85, 43), "shape": "cube"},
    "dark_herbal_grass": {"color": (46, 63, 30), "shape": "cube"},
    "dirt": {"color": (132, 98, 70), "shape": "cube"},
    "oak_leaves": {"color": (72, 114, 54), "shape": "cube", "transparent": True},
    "spruce_leaves": {"color": (46, 78, 48), "shape": "cube", "transparent": True},
    "cypress_leaves": {"color": (44, 74, 46), "shape": "cube", "transparent": True},
    "olive_leaves": {"color": (98, 120, 70), "shape": "cube", "transparent": True},
    "foliage_dark": {"color": (48, 86, 44), "shape": "cube", "transparent": True},
    "foliage_light": {"color": (92, 132, 66), "shape": "cube", "transparent": True},
    "palm_leaves": {"color": (76, 124, 54), "shape": "cube", "transparent": True},
    "bougainvillea": {"color": (198, 36, 118), "shape": "cube", "transparent": True},
    "bougainvillea_light": {"color": (228, 76, 148), "shape": "cube", "transparent": True},
    "water": {"color": (42, 126, 196), "shape": "cube", "transparent": True},
    "turquoise_water": {"color": (30, 148, 172), "shape": "cube", "transparent": True},
    "deep_water": {"color": (18, 78, 142), "shape": "cube", "transparent": True},
    "flower": {"color": (218, 56, 56), "shape": "flower", "transparent": True},
    "flower_yellow": {"color": (238, 206, 54), "shape": "flower", "transparent": True},
    "flower_blue": {"color": (68, 112, 214), "shape": "flower", "transparent": True},
    # Souk / Market Wares
    "woven_rug_red": {"color": (172, 46, 48), "shape": "cube"},
    "woven_rug_blue": {"color": (34, 94, 172), "shape": "cube"},
    "woven_rug_gold": {"color": (210, 154, 48), "shape": "cube"},
    "spice_saffron": {"color": (224, 126, 32), "shape": "cube"},
    "spice_paprika": {"color": (184, 44, 34), "shape": "cube"},
    "spice_turmeric": {"color": (232, 192, 40), "shape": "cube"},
    "spice_indigo": {"color": (90, 56, 154), "shape": "cube"},
}

ALIASES = {
    "stairs": "oak_stairs",
    "slabs": "smooth_stone_slab",
    "flower_red": "flower",
    "air": None,
}
FACING_MAP = {"north": 0, "east": 1, "south": 2, "west": 3}


def weathered_pick(options: Sequence[str], x: int, y: int, z: int) -> str:
    """Deterministic spatial hash picking among subtle weathered block variants."""
    h = ((x * 73856093) ^ (y * 19349663) ^ (z * 83492791)) & 0x7FFFFFFF
    return options[h % len(options)]


def _vertex_ao(s1: bool, s2: bool, c: bool) -> int:
    """Standard Minecraft 4-level vertex ambient occlusion (0=bright, 3=dark corner)."""
    if s1 and s2:
        return 3
    return (1 if s1 else 0) + (1 if s2 else 0) + (1 if c else 0)


# ---------------------------------------------------------------------------
# Unified Deterministic Terrain Model (Identical Math in Python & JS!)
# ---------------------------------------------------------------------------
def terrain_coast_z(x: float, spec: dict) -> float:
    """Evaluates the continuous curving shoreline Z for coastal archetypes."""
    p = spec.get("terrain_params", spec)
    return (
        float(p.get("coast_z", 170.0))
        + float(p.get("coast_amp1", 18.0)) * math.sin(x * float(p.get("coast_freq1", 0.0085)) + float(p.get("coast_phase1", 0.2)))
        + float(p.get("coast_amp2", 10.0)) * math.cos(x * float(p.get("coast_freq2", 0.022)) + float(p.get("coast_phase2", -0.6)))
        + float(p.get("coast_amp3", 4.5)) * math.sin(x * float(p.get("coast_freq3", 0.055)))
    )


def terrain_inland_dist(x: float, z: float, spec: dict) -> float:
    """Returns signed distance inland from the curving coastline (positive = land, negative = sea)."""
    p = spec.get("terrain_params", spec)
    cz = terrain_coast_z(x, spec)
    inland = cz - z
    for cove in p.get("coves", []):
        cvx, cvz, crx, crz, cdep = cove[0], cove[1], cove[2], cove[3], cove[4]
        d = math.hypot((x - cvx) / max(1.0, crx), (z - cvz) / max(1.0, crz))
        if d < 1.0:
            inland -= ((1.0 - d) ** 1.6) * cdep
    return inland


def terrain_y(x: float, z: float, spec: dict) -> int:
    """
    Shared deterministic height function used identically by Python and JS
    for ONE unified continuous terrain pipeline across the entire world.
    Supports: 'terraced_coastal_mountain', 'coastal_headland', 'inland_basin',
    'inland_hills', 'island'.
    """
    arch = spec.get("archetype", "coastal_headland")
    p = spec.get("terrain_params", spec)
    sea = float(spec.get("sea_level", p.get("sea_level", 6.0)))

    if arch == "peninsula":
        # True 3-Sided Peninsula: Water on Front (+Z), Left (-X), Right (+X);
        # Connected seamlessly to rolling dark coastal mainland hills in the Back (-Z)!
        for cut in spec.get("terrain_cutouts", []):
            if cut[0] <= x <= cut[2] and cut[1] <= z <= cut[3]:
                return int(cut[4]) if len(cut) > 4 else 2

        cx = float(p.get("cx", 112.0))
        cz = float(p.get("cz", 76.0))
        rx = float(p.get("rx", 250.0))
        rz = float(p.get("rz", 170.0))
        peak_h = float(p.get("peak_height", 46.0))
        cliff_h = float(p.get("cliff_height", 12.0))
        flare_slope = float(p.get("flare_slope", 1.0))
        k_sh = float(p.get("shoulder_blend", 72.0))
        k_nose = float(p.get("nose_blend", 42.0))

        # Single C-infinity smooth coastline SDF (ZERO piecewise branches, ZERO shoulder notches!)
        back_raw = cz - z
        smooth_back = 0.5 * (back_raw + math.sqrt(back_raw * back_raw + k_sh * k_sh))
        half_w = max(40.0, rx + flare_slope * (smooth_back - 0.5 * k_sh))

        fwd_raw = z - cz
        smooth_fwd = 0.5 * (fwd_raw + math.sqrt(fwd_raw * fwd_raw + k_nose * k_nose))
        nx_s = (x - cx) / half_w
        nz_s = smooth_fwd / max(1.0, rz)
        nz = (z - cz) / max(1.0, rz)

        coast_warp = (
            0.032 * math.sin(x * 0.011 + z * 0.009 + 0.4)
            + 0.022 * math.cos(x * 0.019 - z * 0.017 - 0.7)
            + 0.012 * math.sin(x * 0.037 + z * 0.031 + 1.1)
        )
        r = math.hypot(nx_s, nz_s) - coast_warp

        for cove in p.get("coves", []):
            cvx, cvz, crx, crz, cdep = cove[0], cove[1], cove[2], cove[3], cove[4]
            d = math.hypot((x - cvx) / max(1.0, crx), (z - cvz) / max(1.0, crz))
            if d < 1.0:
                r += ((1.0 - d) ** 1.55) * cdep

        # Seabed taper smoothly below sea_level on Front, Left, and Right coasts ONLY
        if r >= 0.96:
            t_sea = max(0.0, min(1.0, (1.16 - r) / 0.20))
            return int(math.floor(t_sea * t_sea * sea))

        crag = 1.4 * (0.6 * math.sin(x * 0.055 + z * 0.048) + 0.4 * math.cos(x * 0.11 - z * 0.09))
        if r >= 0.82:
            t_c = (0.96 - r) / 0.14
            steep = t_c ** 0.72
            return int(math.floor(sea + steep * cliff_h + crag * (0.3 + 0.7 * t_c)))

        # Headland summit & low natural terraces (front/crest) smoothly transitioning into rolling back mainland hills
        u_radial = max(0.0, min(1.0, (0.82 - r) / 0.62))
        u_smooth = u_radial * u_radial * (3.0 - 2.0 * u_radial)
        ridge = 2.6 * math.sin(x * 0.014 + z * 0.011) + 1.5 * math.cos(x * 0.029 - z * 0.023)
        headland_h = sea + cliff_h + u_smooth * (peak_h - cliff_h) + ridge * (0.25 + 0.75 * u_smooth)

        if nz < -0.22:
            # Smoothly blend from the village summit ridge down into rolling blocky Minecraft coastal hills in the back (-Z)
            bt = max(0.0, min(1.0, (-nz - 0.22) / 0.95))
            bst = bt * bt * (3.0 - 2.0 * bt)
            ridge_profile = max(0.0, min(1.0, (0.82 - r) / 0.62))
            ridge_s = ridge_profile * ridge_profile * (3.0 - 2.0 * ridge_profile)
            back_hills = (
                sea + cliff_h
                + ridge_s * (
                    16.0
                    + 6.5 * math.sin(x * 0.012 + z * 0.0085)
                    + 4.5 * math.cos(x * 0.021 - z * 0.0145)
                    + 2.4 * math.sin(x * 0.036 + z * 0.026)
                )
            )
            raw_h = headland_h * (1.0 - bst) + back_hills * bst
        else:
            raw_h = headland_h

        step_size = float(p.get("terrace_step", 2.0))
        q = raw_h / step_size
        qi = math.floor(q)
        qf = q - qi
        soft_step = qi + (0.0 if qf < 0.35 else min(1.0, (qf - 0.35) / 0.35))
        return int(math.floor(soft_step * step_size))

    if arch == "terraced_coastal_mountain":
        # Check optional localized water cutouts (e.g. carved harbor basin)
        for cut in spec.get("terrain_cutouts", []):
            if cut[0] <= x <= cut[2] and cut[1] <= z <= cut[3]:
                return int(cut[4]) if len(cut) > 4 else 2

        inland = terrain_inland_dist(x, z, spec)
        seabed_span = float(p.get("seabed_span", 34.0))
        if inland <= 0.0:
            t = max(0.0, min(1.0, 1.0 + inland / max(1.0, seabed_span)))
            return int(math.floor(t * t * sea))

        # Coastal cliff rise from shoreline to first terrace shelf
        cliff_w = float(p.get("cliff_width", 22.0))
        cliff_h = float(p.get("cliff_height", 18.0))
        crag = float(p.get("crag_amp", 1.8)) * (
            0.62 * math.sin(x * 0.045 + z * 0.038) + 0.38 * math.cos(x * 0.095 - z * 0.075)
        )
        if inland < cliff_w:
            t = inland / max(1.0, cliff_w)
            steep = t ** 0.72
            return int(math.floor(sea + steep * cliff_h + crag * (0.3 + 0.7 * t)))

        # Tall multi-terraced mountainside stepping up to summit ridge (full left-to-right!)
        crest_inland = float(p.get("crest_inland", 190.0))
        peak_h = float(p.get("peak_height", 84.0))  # height above sea_level (total y ~ 90)
        terrace_count = max(4, int(p.get("terrace_count", 10)))
        # Organic contour modulation so terraces curve naturally along the mountainside
        contour_warp = (
            9.5 * math.sin(x * 0.0082 + 0.4)
            + 5.2 * math.cos(x * 0.0195 - 0.9)
            + 2.4 * math.sin(x * 0.044 + z * 0.012)
        )
        ridge_h_mod = (
            5.0 * math.sin(x * 0.0055 - 0.3)
            + 3.0 * math.cos(x * 0.014 + 0.8)
        )
        eff_inland = inland - cliff_w + contour_warp
        slope_span = max(20.0, crest_inland - cliff_w)

        if eff_inland <= slope_span:
            u = max(0.0, min(1.0, eff_inland / slope_span))
            # Subtle S-curve profile: steeper coastal lower terraces -> broad high summit terraces
            u_prof = u * 0.82 + (u * u * (3.0 - 2.0 * u)) * 0.18
            scaled = u_prof * terrace_count
            idx = math.floor(scaled)
            frac = scaled - idx
            # Crisp retaining wall rise (first 16% of terrace) -> level building/street shelf (remaining 84%)
            wall_t = min(1.0, frac / 0.16)
            wall_s = wall_t * wall_t * (3.0 - 2.0 * wall_t)
            stepped_u = (idx + wall_s) / terrace_count
            rise = peak_h - cliff_h + ridge_h_mod * (0.25 + 0.75 * u)
            return int(math.floor(sea + cliff_h + stepped_u * rise))

        # Back / Inland side ONLY (beyond summit ridge): gentle rolling undeveloped hills
        back_dist = eff_inland - slope_span
        back_plateau = float(p.get("back_plateau", 22.0))
        if back_dist <= back_plateau:
            # Summit ridge cap
            summit_y = sea + peak_h + ridge_h_mod
            return int(math.floor(summit_y + 1.2 * math.sin(x * 0.025 + z * 0.02)))

        bd = back_dist - back_plateau
        valley_drop = float(p.get("back_drop", 42.0))
        valley_span = float(p.get("back_span", 260.0))
        bt = max(0.0, min(1.0, bd / max(1.0, valley_span)))
        bst = bt * bt * (3.0 - 2.0 * bt)
        summit_y = sea + peak_h + ridge_h_mod
        hills = (
            9.5 * math.sin(x * 0.0072 + z * 0.0064)
            + 6.0 * math.cos(x * 0.0155 - z * 0.0132)
            + 3.2 * math.sin(x * 0.031 + z * 0.027)
        ) * (0.25 + 0.75 * bst)
        return int(math.floor(max(sea + 10.0, summit_y - bst * valley_drop + hills)))

    if arch == "coastal_headland":
        inland = terrain_inland_dist(x, z, spec)
        crag_amp = float(p.get("crag_amp", 2.0))
        crag = crag_amp * (0.62 * math.sin(x * 0.045 + z * 0.038) + 0.38 * math.cos(x * 0.095 - z * 0.075))
        seabed_span = float(p.get("seabed_span", 26.0))
        if inland <= 0.0:
            t = max(0.0, min(1.0, 1.0 + inland / max(1.0, seabed_span)))
            return int(math.floor(t * t * sea))

        cliff_w = float(p.get("cliff_width", 22.0))
        cliff_h = float(p.get("cliff_height", 23.0))
        if inland < cliff_w:
            t = inland / max(1.0, cliff_w)
            steep = t ** 0.78
            return int(math.floor(sea + steep * cliff_h + crag * (0.35 + 0.65 * t)))

        inland_span = float(p.get("inland_span", 140.0))
        inland_rise = float(p.get("inland_rise", 15.0))
        hill_amp = float(p.get("inland_hill_amp", 8.0))
        t2 = max(0.0, min(1.0, (inland - cliff_w) / max(1.0, inland_span)))
        st2 = t2 * t2 * (3.0 - 2.0 * t2)
        rolling = hill_amp * (0.55 * math.sin(x * 0.013 + z * 0.010) + 0.45 * math.cos(x * 0.021 - z * 0.017)) * st2
        return int(math.floor(sea + cliff_h + st2 * inland_rise + rolling + crag * 0.3))

    if arch in ("inland_basin", "inland_hills"):
        base_y = float(p.get("base_y", 2.0))
        hill_amp = float(p.get("hill_amp", 0.0 if arch == "inland_basin" else 14.0))
        cx = float(p.get("cx", 104.0))
        cz = float(p.get("cz", 104.0))
        flat_r = float(p.get("flat_radius", 110.0))
        dist = math.hypot(x - cx, z - cz)
        blend = max(0.0, min(1.0, (dist - flat_r) / 90.0))
        blend = blend * blend * (3.0 - 2.0 * blend)
        h = base_y + blend * hill_amp * (
            0.55 + 0.30 * math.sin(x * 0.015 + z * 0.012) + 0.15 * math.cos(x * 0.032 - z * 0.028)
        )
        return int(math.floor(max(0.0, h)))

    # "island" archetype (only when explicitly requested)
    cx = float(p.get("cx", 104.0))
    cz = float(p.get("cz", 104.0))
    rx = float(p.get("rx", 92.0))
    rz = float(p.get("rz", 86.0))
    peak = float(p.get("peak_height", 34.0))
    nx = (x - cx) / max(1.0, rx)
    nz = (z - cz) / max(1.0, rz)
    ang = math.atan2(nz, nx)
    warp = 0.10 * math.sin(ang * 2.0 + 0.5) + 0.06 * math.cos(ang * 3.0 - 0.8)
    r = math.hypot(nx, nz) - warp
    t = max(0.0, min(1.0, (1.12 - r) / 0.65))
    st = t * t * (3.0 - 2.0 * t)
    return int(math.floor(st * peak))


def surface_material(
    x: int,
    z: int,
    y: int,
    slope: float,
    sea_level: int = 6,
    spec: Optional[dict] = None,
) -> str:
    """
    Shared deterministic elevation-zoned surface biome function (identical in Python & JS).
    - Beach / Shore (y <= sea + 2): warm coastal sand & dark coastal rock
    - Coastal Cliff Band (y <= sea + 14) OR Steep Slopes (slope >= 0.48): rich dark brown coastal rock
    - Mid-Lower Herbal Slopes (hNorm < 0.48): coherent patches of rich dark olive/forest green grass
      with dark brown rock outcrops on ledges
    - Mid Transition (0.48 <= hNorm < 0.65): organic warm beige paths emerging into dark herbal grass
    - Upper Terraces & Crest (hNorm >= 0.65): warm sunlit beige limestone/sandstone streets & plazas
    """
    if y <= sea_level + 2:
        return "wet_rock" if ((x * 3 + z * 5) % 4 != 0) else "cliff_dark"

    arch = spec.get("archetype", "coastal_headland") if spec else "coastal_headland"
    is_back_undeveloped = False
    h_norm = 0.25
    if spec and arch == "peninsula":
        p = spec.get("terrain_params", spec)
        base_y = float(sea_level) + float(p.get("cliff_height", 12.0))
        peak_y = float(sea_level) + float(p.get("peak_height", 46.0))
        h_norm = max(0.0, min(1.0, (y - base_y) / max(1.0, peak_y - base_y)))
        cz_p = float(p.get("cz", 76.0))
        rz_p = float(p.get("rz", 170.0))
        back_wave = 16.0 * math.sin(x * 0.022 + 0.5) + 9.0 * math.cos(x * 0.048 - 0.8)
        if z < cz_p - rz_p * 0.45 + back_wave:
            is_back_undeveloped = True
    elif spec and arch == "terraced_coastal_mountain":
        p = spec.get("terrain_params", spec)
        base_y = float(sea_level) + float(p.get("cliff_height", 18.0))
        peak_y = float(sea_level) + float(p.get("peak_height", 84.0))
        h_norm = max(0.0, min(1.0, (y - base_y) / max(1.0, peak_y - base_y)))
        inland = terrain_inland_dist(x, z, spec)
        crest_inland = float(p.get("crest_inland", 190.0)) + float(p.get("back_plateau", 22.0)) * 0.65
        if inland > crest_inland:
            is_back_undeveloped = True

    # Coherent organic low-frequency biome noise (never noisy speckles)
    patch = (
        0.65 * math.sin(x * 0.036 + z * 0.031)
        + 0.45 * math.cos(x * 0.027 - z * 0.044)
        + 0.25 * math.sin(x * 0.082 - z * 0.071)
    )

    # Steep slopes OR lower coastal cliff band -> rich dark brown coastal rock (with tiny dark scrub tufts on ledges)
    if slope >= 1.15:
        return weathered_pick(("cliff_umber", "cliff_rock", "cliff_dark"), x, y, z)
    if y <= sea_level + 13:
        if slope < 0.45 and patch > 0.55:
            return "dark_herbal_grass"
        return weathered_pick(("cliff_umber", "cliff_rock", "dark_earth", "cliff_dark"), x, y, z)

    if not is_back_undeveloped and arch in ("peninsula", "terraced_coastal_mountain"):
        # Upper Terraces & Summit (hNorm >= 0.65): loved warm sunlit beige limestone streets & plazas!
        if h_norm >= 0.65:
            return weathered_pick(("beige_street", "beige_street", "beige_street_warm", "beige_street_light"), x, y, z)
        # Mid Transition (0.48 <= hNorm < 0.65): warm beige paving organically emerging into dark herbal slopes
        if h_norm >= 0.48:
            t_mid = (h_norm - 0.48) / 0.17
            if (patch * 0.38 + 0.5) < t_mid:
                return weathered_pick(("beige_street", "beige_street_warm", "beige_street_light"), x, y, z)

    # Mid-Lower Herbal Slopes: rich dark olive/forest green grass + dark brown rocky outcrops along ridges
    if slope >= 0.55:
        return weathered_pick(("cliff_umber", "cliff_rock", "dark_earth"), x, y, z)
    if patch > 0.35:
        return "scrub_grass"
    if patch > -0.35:
        return "grass_block"
    return "dark_herbal_grass"


# ---------------------------------------------------------------------------
# Standalone Three.js HTML Bundler Helper
# ---------------------------------------------------------------------------
def export_html_from_binary(binary_bytes: bytes, html_path: str, title: Optional[str] = None) -> str:
    """Writes a single, self-contained standalone Three.js .html file with gzip+base64 binary data."""
    out_path = Path(html_path).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    template_path = Path(__file__).resolve().parent.parent / "assets" / "viewer_template.html"
    template_html = template_path.read_text(encoding="utf-8")

    b64_gz = base64.b64encode(gzip.compress(binary_bytes, compresslevel=9)).decode("ascii")
    page_title = html_lib.escape(title or "Minecraft Architect 3D")
    out_html = template_html.replace("<!--__BUILD_TITLE__-->", page_title)
    out_html = out_html.replace("<!--__EMBEDDED_BUILD_DATA__-->", b64_gz)
    out_path.write_text(out_html, encoding="utf-8")
    return str(out_path)


# ---------------------------------------------------------------------------
# WorldBuilder (Exterior-Only + Baked Voxel AO + Horizon Metadata)
# ---------------------------------------------------------------------------
class WorldBuilder:
    def __init__(
        self,
        width: int = 64,
        height: int = 64,
        depth: int = 64,
        profile: Optional[str] = None,
        horizon: str = "land",
        sea_level: int = 0,
    ) -> None:
        if profile is not None:
            if profile not in SCALE_PROFILES:
                raise ValueError(f"Unknown profile '{profile}'. Choose from {list(SCALE_PROFILES.keys())}")
            width, height, depth = SCALE_PROFILES[profile]
        self.width = int(width)
        self.height = int(height)
        self.depth = int(depth)
        self.profile = profile or "custom"
        self.horizon = horizon
        self.sea_level = int(sea_level)
        self.camera_pos: Optional[List[float]] = None
        self.camera_target: Optional[List[float]] = None
        self.world_expansion: Optional[dict] = None
        self.harbor_spec: Optional[dict] = None
        self.footprint_masks: List[List[float]] = []
        self.terrain_cutouts: List[List[int]] = []
        self.animated_props: List[dict] = []
        self.lantern_positions: List[List[float]] = []
        self.flyover_waypoints: List[List[float]] = []
        self.camera_bookmarks: List[List[float]] = []
        # Sparse dict: (x, y, z) -> (block_name, facing_int, shape_str)
        self.blocks: Dict[Tuple[int, int, int], Tuple[str, int, str]] = {}

    @classmethod
    def from_profile(cls, profile: str, horizon: str = "land", sea_level: int = 0) -> "WorldBuilder":
        return cls(profile=profile, horizon=horizon, sea_level=sea_level)

    def set_horizon(self, mode: str = "land", sea_level: int = 0) -> None:
        """Sets infinite horizon mode: 'ocean', 'land', or 'none'."""
        if mode not in ("ocean", "land", "none"):
            raise ValueError("horizon must be 'ocean', 'land', or 'none'")
        self.horizon = mode
        self.sea_level = int(sea_level)

    def set_camera(self, pos: Sequence[float], target: Sequence[float]) -> None:
        """Sets the cinematic opening camera position and look-at target."""
        self.camera_pos = [float(pos[0]), float(pos[1]), float(pos[2])]
        self.camera_target = [float(target[0]), float(target[1]), float(target[2])]

    def add_footprint_rect(self, x1: float, z1: float, x2: float, z2: float, pad: float = 2.0) -> None:
        """Registers an individual hero structure's tight footprint so procedural buildings weave right up to it."""
        self.footprint_masks.append([
            round(min(x1, x2) - pad, 1),
            round(min(z1, z2) - pad, 1),
            round(max(x1, x2) + pad, 1),
            round(max(z1, z2) + pad, 1),
        ])

    def add_terrain_cutout(self, x1: int, z1: int, x2: int, z2: int, floor_y: int = 2) -> None:
        """Lowers the unified terrain locally (e.g., for a carved harbor basin) without creating a rectangular border."""
        self.terrain_cutouts.append([min(int(x1), int(x2)), min(int(z1), int(z2)), max(int(x1), int(x2)), max(int(z1), int(z2)), int(floor_y)])

    def set_expansion(self, expansion_spec: dict) -> None:
        """Configures unified terrain, footprint-based procedural city/foliage, and distant horizon."""
        spec = dict(expansion_spec)
        spec.setdefault("unified_terrain", True)
        spec.setdefault("hero_bounds", [0, self.width - 1, 0, self.depth - 1])
        spec.setdefault("sea_level", self.sea_level)
        spec.setdefault("world_extent", 1040 if spec.get("archetype") == "terraced_coastal_mountain" else (760 if self.profile == "district" else 560))
        if self.footprint_masks:
            existing = list(spec.get("footprint_masks", []))
            existing.extend(self.footprint_masks)
            spec["footprint_masks"] = existing
        if self.terrain_cutouts:
            existing_c = list(spec.get("terrain_cutouts", []))
            existing_c.extend(self.terrain_cutouts)
            spec["terrain_cutouts"] = existing_c
        self.world_expansion = spec

    def add_animated_prop(self, prop: dict) -> None:
        """Adds a lightweight dynamic prop ('boat', 'moving_boat', 'beacon')."""
        self.animated_props.append(dict(prop))

    def add_lantern(
        self,
        x: float,
        y: float,
        z: float,
        rgb: Tuple[int, int, int] = (255, 198, 96),
        size: float = 3.2,
        blink: float = 0.0,
    ) -> None:
        """Adds a Night Mode glowing lantern/beacon sprite (zero PointLight cost)."""
        self.lantern_positions.append([
            round(float(x), 2), round(float(y), 2), round(float(z), 2),
            int(rgb[0]), int(rgb[1]), int(rgb[2]),
            round(float(size), 2), round(float(blink), 2),
        ])

    def set_flyover(self, waypoints: Sequence[Sequence[float]]) -> None:
        """Sets smooth Cinematic Flyover keyframes: [[x,y,z, lookX,lookY,lookZ], ...]."""
        self.flyover_waypoints = [[round(float(v), 2) for v in wp] for wp in waypoints]

    def set_bookmarks(self, bookmarks: Sequence[Sequence[float]]) -> None:
        """Sets up to 6 silent camera bookmark presets (keys 1-6): [[x,y,z, lx,ly,lz], ...]."""
        self.camera_bookmarks = [[round(float(v), 2) for v in bm] for bm in bookmarks[:6]]

    def _resolve(self, block: Optional[str]) -> Optional[str]:
        if block is None or block == "air":
            return None
        if block in ALIASES:
            return ALIASES[block]
        if block not in BLOCK_DEFS:
            raise ValueError(f"Unknown block '{block}'.")
        return block

    def _resolve_shape(self, bname: str, shape: Optional[str]) -> str:
        s = shape or BLOCK_DEFS[bname].get("shape", "cube")
        s = SHAPE_ALIASES.get(s, s)
        if s not in SHAPE_TO_IDX:
            return "cube"
        return s

    def in_bounds(self, x: int, y: int, z: int) -> bool:
        return 0 <= x < self.width and 0 <= y < self.height and 0 <= z < self.depth

    def set(
        self,
        x: int,
        y: int,
        z: int,
        block: Optional[str],
        facing: int | str = 0,
        shape: Optional[str] = None,
    ) -> None:
        xi, yi, zi = int(round(x)), int(round(y)), int(round(z))
        if not self.in_bounds(xi, yi, zi):
            return
        resolved = self._resolve(block)
        if resolved is None:
            self.blocks.pop((xi, yi, zi), None)
            return
        f = FACING_MAP.get(facing, facing) if isinstance(facing, str) else int(facing)
        sh = self._resolve_shape(resolved, shape)
        self.blocks[(xi, yi, zi)] = (resolved, f & 3, sh)

    def clear(self, x: int, y: int, z: int) -> None:
        self.blocks.pop((int(x), int(y), int(z)), None)

    def get(self, x: int, y: int, z: int) -> Optional[str]:
        item = self.blocks.get((int(x), int(y), int(z)))
        return item[0] if item else None

    # ---- Core Exterior Architectural Primitives ---------------------------

    def fill(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        block: Optional[str],
        facing: int | str = 0,
        shape: Optional[str] = None,
    ) -> None:
        xa, xb = min(int(x1), int(x2)), max(int(x1), int(x2))
        ya, yb = min(int(y1), int(y2)), max(int(y1), int(y2))
        za, zb = min(int(z1), int(z2)), max(int(z1), int(z2))
        for x in range(xa, xb + 1):
            for y in range(ya, yb + 1):
                for z in range(za, zb + 1):
                    self.set(x, y, z, block, facing, shape=shape)

    def fill_weathered(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        blocks: Sequence[str],
        facing: int | str = 0,
        shape: Optional[str] = None,
    ) -> None:
        """Fills a volume with deterministic weathered tone variation across blocks."""
        xa, xb = min(int(x1), int(x2)), max(int(x1), int(x2))
        ya, yb = min(int(y1), int(y2)), max(int(y1), int(y2))
        za, zb = min(int(z1), int(z2)), max(int(z1), int(z2))
        for x in range(xa, xb + 1):
            for y in range(ya, yb + 1):
                for z in range(za, zb + 1):
                    self.set(x, y, z, weathered_pick(blocks, x, y, z), facing, shape=shape)

    def solid_box(
        self,
        x1: int,
        y1: int,
        z1: int,
        x2: int,
        y2: int,
        z2: int,
        block: str | Sequence[str],
        roof_block: Optional[str] = None,
    ) -> None:
        """Solid sealed exterior mass (100% of internal faces culled by greedy meshing)."""
        xa, xb = min(int(x1), int(x2)), max(int(x1), int(x2))
        ya, yb = min(int(y1), int(y2)), max(int(y1), int(y2))
        za, zb = min(int(z1), int(z2)), max(int(z1), int(z2))
        if isinstance(block, str):
            self.fill(xa, ya, za, xb, yb, zb, block)
        else:
            # Fill interior uniformly for max greedy compression, weather only outer shell
            primary = block[0]
            self.fill(xa, ya, za, xb, yb, zb, primary)
            for y in range(ya, yb + 1):
                for x in range(xa, xb + 1):
                    self.set(x, y, za, weathered_pick(block, x, y, za))
                    self.set(x, y, zb, weathered_pick(block, x, y, zb))
                for z in range(za, zb + 1):
                    self.set(xa, y, z, weathered_pick(block, xa, y, z))
                    self.set(xb, y, z, weathered_pick(block, xb, y, z))
        if roof_block is not None:
            self.fill(xa, yb, za, xb, yb, zb, roof_block)

    def wall(self, x1: int, y1: int, z1: int, x2: int, y2: int, z2: int, block: str) -> None:
        self.fill(x1, y1, z1, x2, y2, z2, block)

    def cylinder(
        self,
        cx: float,
        cz: float,
        y1: int,
        y2: int,
        radius: float,
        block: str,
        hollow: bool = False,
        shape: Optional[str] = None,
    ) -> None:
        r_int = int(math.ceil(radius))
        r2 = radius * radius
        inner_r2 = max(0.0, (radius - 1.15) ** 2)
        for y in range(min(y1, y2), max(y1, y2) + 1):
            for dx in range(-r_int, r_int + 1):
                for dz in range(-r_int, r_int + 1):
                    d2 = dx * dx + dz * dz
                    if d2 <= r2 and (not hollow or d2 >= inner_r2):
                        self.set(int(round(cx + dx)), y, int(round(cz + dz)), block, shape=shape)

    def column(
        self,
        x: int,
        z: int,
        y1: int,
        y2: int,
        block: str = "quartz_pillar",
        cap_block: Optional[str] = "chiseled_quartz_block",
    ) -> None:
        ya, yb = min(y1, y2), max(y1, y2)
        for y in range(ya, yb + 1):
            b = cap_block if (cap_block and (y == ya or y == yb)) else block
            self.set(x, y, z, b)

    def pitched_roof(
        self,
        x1: int,
        z1: int,
        x2: int,
        z2: int,
        y_base: int,
        block: str = "terracotta_stairs",
        gable_block: str = "limestone",
        axis: str = "x",
        overhang: int = 1,
    ) -> None:
        xa, xb = min(x1, x2) - overhang, max(x1, x2) + overhang
        za, zb = min(z1, z2) - overhang, max(z1, z2) + overhang
        if axis == "x":
            steps = (zb - za) // 2 + 1
            for s in range(steps):
                y = y_base + s
                z_lo, z_hi = za + s, zb - s
                if z_lo > z_hi:
                    break
                for x in range(xa, xb + 1):
                    self.set(x, y, z_lo, block, facing=2, shape="stair")
                    self.set(x, y, z_hi, block, facing=0, shape="stair")
                    if gable_block and z_lo + 1 <= z_hi - 1:
                        for z_in in range(z_lo + 1, z_hi):
                            self.set(x, y, z_in, gable_block)
        else:
            steps = (xb - xa) // 2 + 1
            for s in range(steps):
                y = y_base + s
                x_lo, x_hi = xa + s, xb - s
                if x_lo > x_hi:
                    break
                for z in range(za, zb + 1):
                    self.set(x_lo, y, z, block, facing=1, shape="stair")
                    self.set(x_hi, y, z, block, facing=3, shape="stair")
                    if gable_block and x_lo + 1 <= x_hi - 1:
                        for x_in in range(x_lo + 1, x_hi):
                            self.set(x_in, y, z, gable_block)

    def window(
        self,
        x: int,
        y: int,
        z: int,
        w: int = 2,
        h: int = 3,
        axis: str = "x",
        frame_block: Optional[str] = None,
        glass_block: str = "glass_pane",
    ) -> None:
        for dy in range(h):
            for dw in range(w):
                wx = x + (dw if axis == "x" else 0)
                wz = z + (dw if axis == "z" else 0)
                self.set(wx, y + dy, wz, glass_block, facing=0 if axis == "x" else 1)
        if frame_block:
            for dw in range(-1, w + 1):
                wx = x + (dw if axis == "x" else 0)
                wz = z + (dw if axis == "z" else 0)
                self.set(wx, y - 1, wz, frame_block)
                self.set(wx, y + h, wz, frame_block)

    def tree(self, x: int, y: int, z: int, height: int = 6, log_block: str = "oak_log", leaf_block: str = "oak_leaves", style: str = "oak") -> None:
        self.tree_detailed(x, y, z, species=style, height=height, log_block=log_block, leaf_block=leaf_block)

    def fountain(self, cx: int, y: int, cz: int, radius: int = 4, rim_block: str = "quartz_block", water_block: str = "water", center_height: int = 3) -> None:
        self.fountain_detailed(cx, y, cz, radius=radius, rim_block=rim_block, tiers=2)

    # ---- Organic Coastal & Inland Edge Falloff Helpers --------------------

    def organic_coastal_mask(
        self,
        x: int,
        z: int,
        cx: Optional[float] = None,
        cz: Optional[float] = None,
        rx: Optional[float] = None,
        rz: Optional[float] = None,
    ) -> float:
        """
        Smooth organic coastal landmass mask in [0.0, 1.0].
        Returns 1.0 in the headland/island interior and tapers organically to 0.0
        well before the bounding box edges so cliffs/hills never end in a straight wall.
        """
        cx = self.width * 0.5 if cx is None else cx
        cz = self.depth * 0.48 if cz is None else cz
        rx = self.width * 0.40 if rx is None else rx
        rz = self.depth * 0.38 if rz is None else rz

        nx = (x - cx) / max(1.0, rx)
        nz = (z - cz) / max(1.0, rz)
        ang = math.atan2(nz, nx)
        # Multi-frequency organic coastline distortion (coves & headlands)
        warp = (
            0.11 * math.sin(ang * 2.0 + 0.6)
            + 0.07 * math.cos(ang * 3.0 - 0.9)
            + 0.04 * math.sin(ang * 5.0 + 1.4)
            + 0.03 * math.cos(x * 0.045 - z * 0.038)
        )
        r = math.hypot(nx, nz) - warp
        # Hard safety taper inside outer 18-block border so zero land touches grid edges
        edge_dist = min(x, self.width - 1 - x, z, self.depth - 1 - z)
        edge_t = max(0.0, min(1.0, (edge_dist - 8.0) / 22.0))
        edge_smooth = edge_t * edge_t * (3.0 - 2.0 * edge_t)

        # Smoothstep from r=0.58 (full plateau) to r=1.08 (below sea level)
        t = max(0.0, min(1.0, (1.08 - r) / 0.50))
        radial_smooth = t * t * (3.0 - 2.0 * t)
        return radial_smooth * edge_smooth

    def organic_edge_taper(self, x: int, z: int, margin: int = 28) -> float:
        """
        Smoothly tapers inland terrain height to 0 over a `margin`-block border
        so inland cities blend seamlessly into the infinite ground plane.
        """
        d = min(x, self.width - 1 - x, z, self.depth - 1 - z)
        t = max(0.0, min(1.0, d / max(1.0, float(margin))))
        return t * t * (3.0 - 2.0 * t)

    def rocky_cliff_terrain(
        self,
        height_fn: Callable[[int, int], int],
        coastline_fn: Optional[Callable[[int], float]] = None,
        sea_level: int = 5,
        village_mask_fn: Optional[Callable[[int, int], bool]] = None,
        emit_voxel_water: bool = False,
    ) -> List[List[int]]:
        """
        Generates natural Mediterranean coastal cliffs with pale limestone strata,
        dark rock crevices, muted scrub/olive grass, and a sculpted underwater sandy/rocky
        seabed (no rectangular voxel water slab when `emit_voxel_water=False` so the
        viewer's translucent infinite ocean shader blends with zero seam).
        Uses a sealed surface/cliff shell so 320x96x320 builds stay fast & compact.
        """
        W, D = self.width, self.depth
        hmap = [[height_fn(x, z) for z in range(D)] for x in range(W)]
        rock_tones = ("cliff_limestone", "cliff_limestone", "cliff_rock", "cliff_rock", "cliff_dark")
        scrub_tones = ("scrub_grass", "scrub_grass", "grass_block", "cliff_limestone")
        pave_tones = ("flagstone", "flagstone", "cobblestone_light")

        for x in range(W):
            cz = coastline_fn(x) if coastline_fn else None
            for z in range(D):
                th = hmap[x][z]
                is_sea = (th <= sea_level) or (cz is not None and z > cz)
                if is_sea:
                    # Sculpt sandy shallows & rocky seabed sloping smoothly to y=0
                    if th >= 1:
                        depth_below = sea_level - th
                        bed_blk = "sand" if depth_below <= 3 else weathered_pick(("sand", "cliff_rock", "cliff_dark"), x, th, z)
                        self.fill(x, 0, z, x, th, z, bed_blk)
                    if emit_voxel_water and th < sea_level:
                        w_blk = "turquoise_water" if (sea_level - th) <= 3 else "deep_water"
                        self.fill(x, max(1, th + 1), z, x, sea_level, z, w_blk)
                else:
                    h_s = hmap[x][min(D - 1, z + 1)]
                    h_n = hmap[x][max(0, z - 1)]
                    h_e = hmap[min(W - 1, x + 1)][z]
                    h_w = hmap[max(0, x - 1)][z]
                    min_nb = min(h_s, h_n, h_e, h_w)
                    slope = max(abs(th - h_s), abs(th - h_n), abs(th - h_e), abs(th - h_w))

                    # Sealed watertight shell down to min_nb - 2 (exact AO + 10x faster on 320x320)
                    y_bot = max(0, min(th - 2, min_nb - 2))
                    if th > y_bot:
                        for cy in range(y_bot, th):
                            if cy >= min_nb:
                                strata = "cliff_limestone" if (cy % 5 in (0, 1)) else weathered_pick(rock_tones, x, cy, z)
                                self.set(x, cy, z, strata)
                            else:
                                self.set(x, cy, z, "cliff_rock")

                    if th <= sea_level + 2:
                        surf = surface_material(x, z, th, slope, sea_level)
                    elif slope >= 2:
                        surf = surface_material(x, z, th, slope, sea_level)
                    elif village_mask_fn and village_mask_fn(x, z):
                        surf = weathered_pick(pave_tones, x, th, z)
                    else:
                        surf = surface_material(x, z, th, slope, sea_level)
                    self.set(x, th, z, surf)
        return hmap

    # ---- General Full-Scale Minecraft Marina / Port Generator -------------

    def build_marina(
        self,
        spec: dict,
        hmap: Optional[List[List[int]]] = None,
        terrain_spec: Optional[dict] = None,
    ) -> dict:
        """
        General, data-driven Seaward-Only Compact Minecraft Marina / Port generator (~88-104 x 56-68 blocks).
        HARD RULES:
        - NEVER carves, flattens, or clears land above sea_level + 1 (zero add_terrain_cutout!).
        - Follows the natural curving sea_level shoreline contour of the cove: builds only a narrow
          4-5 block wide curved stone quay right at water level (sea_level + 1) tucked seamlessly
          against the existing solid dark-brown cliff rocks (zero hollow gaps, zero sliced houses!).
        - Projects strictly OUTWARD into the sea (~56-68 blocks) with gracefully curved/angled
          armored stone breakwaters, slim striped entrance beacons, 1 central wooden spine pier +
          2-3 short wooden finger pontoons, a few tiny waterfront kiosks, a compact corner boat apron
          (3-4 dry-docked boats), crystal-turquoise shallow basin water, and 28-38 proportional
          Minecraft boats (5-9 blocks long, 1:1 scaled to surrounding houses).
        """
        sea = int(spec.get("sea_level", self.sea_level))
        x0 = int(spec.get("x0", 248))
        x1 = int(spec.get("x1", 344))
        proj_depth = int(spec.get("projection", 62))  # Seaward projection (~56-68 blocks)
        pontoon_count = int(spec.get("pontoon_count", 3))
        wall_tones = tuple(spec.get("wall_tones", ("lime_plaster", "lime_plaster_warm", "lime_plaster_cool")))
        awning_colors = tuple(spec.get("awning_colors", ("awning_blue", "awning_white")))

        bw_w = x1 - x0

        def sample_ty(x: int, z: int) -> int:
            if terrain_spec is not None:
                return terrain_y(x, z, terrain_spec)
            if hmap is not None and 0 <= x < len(hmap) and 0 <= z < len(hmap[0]):
                return hmap[x][z]
            return 0

        # 1. Trace the EXACT natural curving sea_level shoreline z_shore(x) across [x0 .. x1]
        #    Scan seaward (+Z) from land until terrain_y(x, z) <= sea_level (NEVER cuts into hillside!)
        z_shore: Dict[int, int] = {}
        z_scan_start = int(spec.get("z_scan_start", 110))
        for x in range(x0 - 4, x1 + 5):
            zs = z_scan_start
            for z in range(z_scan_start, self.depth - 4):
                if sample_ty(x, z) <= sea:
                    zs = z
                    break
            z_shore[x] = zs

        # Smooth z_shore slightly for a clean architectural quay curve without cutting inland
        z_quay_map: Dict[int, int] = {}
        for x in range(x0, x1 + 1):
            # Take max (most seaward) in local 3-block window so quay NEVER cuts into land!
            z_quay_map[x] = max(z_shore[x - 1], z_shore[x], z_shore[x + 1])

        mean_shore_z = int(round(sum(z_quay_map.values()) / max(1, len(z_quay_map))))
        cx_marina = (x0 + x1) // 2
        z_outer_tip = min(self.depth - 12, mean_shore_z + proj_depth)
        basin_cz = (mean_shore_z + z_outer_tip) * 0.5
        basin_rx = bw_w * 0.48
        basin_rz = max(24.0, (z_outer_tip - mean_shore_z) * 0.52)

        # 2. Build ONLY a narrow 4-5 block curved stone waterfront quay hugging the natural shore at y = sea + 1
        #    and register tight per-segment footprint masks STRICTLY on the quay (zero hillside exclusion!)
        for x in range(x0, x1 + 1):
            zq = z_quay_map[x]
            for dz in range(0, 5):
                zz = zq + dz
                if not (0 <= x < self.width and 0 <= zz < self.depth):
                    continue
                # Never overwrite natural cliff rock above sea + 1!
                if sample_ty(x, zz) > sea + 1:
                    continue
                blk = "stone_bricks" if dz == 4 else weathered_pick(("promenade_tile", "flagstone", "beige_street"), x, sea + 1, zz)
                self.fill(x, 0, zz, x, sea + 1, zz, blk)
            if zq + 4 < self.depth:
                self.set(x, sea + 2, zq + 4, "smooth_stone_slab", shape="slab_bottom")
            # Warm quay lamps along the curved waterfront edge
            if (x - x0) % 16 == 8 and zq + 3 < self.depth:
                self.lamppost(x, sea + 2, zq + 3, height=3)
                self.add_lantern(x + 0.5, sea + 5.3, zq + 3.5, rgb=(255, 204, 112), size=2.8)
            # Tight footprint strictly on the water-level quay (zero hillside moat!)
            if (x - x0) % 12 == 0:
                self.add_footprint_rect(x, zq, min(x1, x + 12), zq + 5, pad=1.0)

        # Tiny, proportional whitewashed harbor kiosks with blue-and-white awnings tucked along the curved quay
        for kx in range(x0 + 12, x1 - 24, 24):
            kz = z_quay_map[kx]
            if kz + 3 < self.depth and sample_ty(kx, kz) <= sea + 1:
                self.solid_box(kx, sea + 2, kz, kx + 4, sea + 4, kz + 2, wall_tones[0])
                self.fill(kx + 1, sea + 3, kz + 2, kx + 3, sea + 3, kz + 2, "shop_glass")
                for dx in range(-1, 6):
                    col = awning_colors[0] if dx % 2 == 0 else awning_colors[1]
                    self.set(kx + dx, sea + 5, kz + 2, col, shape="slab_top")
                    self.set(kx + dx, sea + 5, kz + 3, col, shape="slab_top")
                self.set(kx + 2, sea + 4, kz + 3, "brass_lantern")

        # 3. Compact Stone Corner Apron on the right shore edge (12x10 blocks at water level) with 3 dry-docked boats
        apron_x0 = x1 - 14
        apron_x1 = x1 - 2
        apron_z0 = z_quay_map[apron_x0] + 2
        apron_z1 = apron_z0 + 10
        for x in range(apron_x0, apron_x1 + 1):
            for z in range(apron_z0, min(self.depth - 4, apron_z1 + 1)):
                if sample_ty(x, z) > sea + 1:
                    continue
                blk = "stone_bricks" if (x == apron_x0 or z == apron_z1) else weathered_pick(("smooth_stone", "promenade_tile"), x, sea + 1, z)
                self.fill(x, 0, z, x, sea + 1, z, blk)
        # 3 compact dry-docked boats propped on timber cradles
        for di in range(3):
            dx0 = apron_x0 + 2 + di * 4
            dz0 = apron_z0 + 2
            if dx0 + 2 <= apron_x1:
                self.set(dx0 + 1, sea + 2, dz0 + 1, "dark_oak_planks")
                self.set(dx0 + 1, sea + 2, dz0 + 5, "dark_oak_planks")
                trim_b = "cobalt_blue" if di == 0 else ("red_concrete" if di == 1 else "sandstone_ochre")
                self.fill(dx0, sea + 3, dz0 + 1, dx0 + 1, sea + 3, dz0 + 6, "white_concrete")
                self.fill(dx0, sea + 4, dz0 + 1, dx0 + 1, sea + 4, dz0 + 6, trim_b, shape="slab_bottom")
                if di % 2 == 0:
                    for my in range(sea + 4, sea + 10):
                        self.set(dx0, my, dz0 + 3, "wrought_iron", shape="post")

        # 4. Sculpt bright pale-sand shallow seabed STRICTLY inside the curved water basin (y <= sea)
        bed_y = max(1, sea - 4)
        for x in range(max(1, x0 - 2), min(self.width - 1, x1 + 3)):
            zq = z_quay_map.get(x, mean_shore_z) + 5
            for z in range(zq, min(self.depth - 2, z_outer_tip + 2)):
                # Only inside the elliptical curved basin AND strictly in existing water!
                ex = (x - cx_marina) / max(1.0, basin_rx)
                ez = (z - basin_cz) / max(1.0, basin_rz)
                if ex * ex + ez * ez <= 1.05 and sample_ty(x, z) <= sea:
                    self.fill(x, 0, z, x, bed_y, z, "sand")

        # 5. GRACEFULLY CURVED / ANGLED DUAL BREAKWATERS (NOT a rigid square box!)
        #    Supports entrance_side = "left" (default) or "right", leaving a clean ~18-block open entrance channel!
        entrance_side = spec.get("entrance_side", "left")
        boulder_tones = ("cliff_umber", "cliff_dark", "stone", "cobblestone", "wet_rock")
        bw_set: set = set()
        left_arm_pts: List[Tuple[float, float]] = []
        right_arm_pts: List[Tuple[float, float]] = []

        def stamp_curved_breakwater(pts: List[Tuple[float, float]], half_w: int = 2) -> None:
            n_pts = len(pts)
            for idx_p, (px, pz) in enumerate(pts):
                ox = px - cx_marina
                oz = pz - basin_cz
                ol = max(1.0, math.hypot(ox, oz))
                nx, nz = ox / ol, oz / ol
                ix, iz = int(round(px)), int(round(pz))
                for dx in range(-half_w, half_w + 1):
                    for dz in range(-half_w, half_w + 1):
                        if dx * dx + dz * dz <= half_w * half_w + 1:
                            bx, bz = ix + dx, iz + dz
                            if 1 <= bx < self.width - 1 and 1 <= bz < self.depth - 1:
                                if sample_ty(bx, bz) > sea + 1:
                                    continue
                                is_edge = (dx * dx + dz * dz) >= half_w * half_w
                                blk = "stone_bricks" if is_edge else weathered_pick(("sandstone_ochre", "promenade_tile", "polished_andesite"), bx, sea + 2, bz)
                                self.fill(bx, 0, bz, bx, sea + 2, bz, blk)
                                bw_set.add((bx, bz))
                if idx_p > 6 and idx_p < n_pts - 4 and idx_p % 18 == 9:
                    self.lamppost(ix, sea + 3, iz, height=3)
                    self.add_lantern(ix + 0.5, sea + 6.3, iz + 0.5, rgb=(255, 206, 118), size=2.8)
                if idx_p % 2 == 0:
                    for dist_b in (half_w + 1, half_w + 2):
                        bx = int(round(px + nx * dist_b))
                        bz = int(round(pz + nz * dist_b))
                        if 1 <= bx < self.width - 1 and 1 <= bz < self.depth - 1 and (bx, bz) not in bw_set:
                            if sample_ty(bx, bz) > sea + 1:
                                continue
                            bh = sea + (1 if dist_b == half_w + 1 else 0) + ((bx * 7 + bz * 11) % 2 - 1)
                            b_blk = "wet_rock" if bh <= sea else weathered_pick(boulder_tones, bx, bh, bz)
                            self.fill(bx, 0, bz, bx, max(1, bh), bz, b_blk)

        z_start_l = z_quay_map[x0] + 2
        z_start_r = z_quay_map[x1] + 2
        if entrance_side == "left":
            # Main LONG curved breakwater arm anchored on the RIGHT shore, wrapping smoothly around bottom toward LEFT!
            steps_r = 95
            for i in range(steps_r + 1):
                t = i / float(steps_r)
                ang = t * (math.pi * 0.62)  # 0 (east) -> 0.62*pi (south-southwest)
                px = cx_marina + math.cos(ang) * basin_rx
                pz = z_start_r + math.sin(ang) * (z_outer_tip - z_start_r)
                right_arm_pts.append((px, pz))
            # Shorter curved LEFT breakwater stub leaving ~18-block open entrance channel on the LEFT side!
            steps_l = 55
            for i in range(steps_l + 1):
                t = i / float(steps_l)
                ang = math.pi - t * (math.pi * 0.19)  # pi (west) -> 0.81*pi (southwest)
                px = cx_marina + math.cos(ang) * basin_rx
                pz = z_start_l + math.sin(ang) * (z_outer_tip - z_start_l)
                left_arm_pts.append((px, pz))
            main_arm_pts = right_arm_pts
        else:
            # Right-side entrance: main long arm on left, shorter stub on right
            steps_l = 95
            for i in range(steps_l + 1):
                t = i / float(steps_l)
                ang = math.pi - t * (math.pi * 0.62)
                px = cx_marina + math.cos(ang) * basin_rx
                pz = z_start_l + math.sin(ang) * (z_outer_tip - z_start_l)
                left_arm_pts.append((px, pz))
            steps_r = 55
            for i in range(steps_r + 1):
                t = i / float(steps_r)
                ang = t * (math.pi * 0.19)
                px = cx_marina + math.cos(ang) * basin_rx
                pz = z_start_r + math.sin(ang) * (z_outer_tip - z_start_r)
                right_arm_pts.append((px, pz))
            main_arm_pts = left_arm_pts

        stamp_curved_breakwater(left_arm_pts, half_w=2)
        stamp_curved_breakwater(right_arm_pts, half_w=2)

        # 6. Slim Striped Harbor Entrance Beacons (Green-and-White on Left Tip, Red-and-White on Right Tip!)
        lx_tip, lz_tip = int(round(left_arm_pts[-1][0])), int(round(left_arm_pts[-1][1]))
        rx_tip, rz_tip = int(round(right_arm_pts[-1][0])), int(round(right_arm_pts[-1][1]))

        self.cylinder(lx_tip, lz_tip, sea + 3, sea + 9, 1.4, "lime_plaster", hollow=False)
        for by in (sea + 4, sea + 7):
            self.cylinder(lx_tip, lz_tip, by, by, 1.5, "green_concrete", hollow=False)
        self.set(lx_tip, sea + 10, lz_tip, "glass_light")
        self.set(lx_tip, sea + 11, lz_tip, "green_concrete", shape="slab_bottom")
        self.add_lantern(lx_tip + 0.5, sea + 10.5, lz_tip + 0.5, rgb=(80, 255, 130), size=5.6, blink=2.2)

        self.cylinder(rx_tip, rz_tip, sea + 3, sea + 9, 1.4, "lime_plaster", hollow=False)
        for by in (sea + 4, sea + 7):
            self.cylinder(rx_tip, rz_tip, by, by, 1.5, "red_concrete", hollow=False)
        self.set(rx_tip, sea + 10, rz_tip, "glass_light")
        self.set(rx_tip, sea + 11, rz_tip, "red_concrete", shape="slab_bottom")
        self.add_lantern(rx_tip + 0.5, sea + 10.5, rz_tip + 0.5, rgb=(255, 84, 84), size=5.6, blink=1.9)

        # 7. Compact Central Wooden Spine Pier + 2-3 Short Perpendicular Wooden Finger Pontoons
        #    + 28-38 Proportional Minecraft Boats (5-9 blocks long, 2-3 blocks wide)!
        spine_x = cx_marina - 4
        spine_z0 = z_quay_map[spine_x] + 5
        spine_z1 = min(z_outer_tip - 12, spine_z0 + int(proj_depth * 0.68))

        for pz in range(spine_z0, spine_z1 + 1):
            for dx in (-1, 0, 1):
                blk = "spruce_planks" if abs(dx) == 1 else "oak_planks"
                self.set(spine_x + dx, sea + 1, pz, blk)
            if (pz - spine_z0) % 6 == 0:
                self.fill(spine_x - 1, 0, pz, spine_x - 1, sea, pz, "bark_dark")
                self.fill(spine_x + 1, 0, pz, spine_x + 1, sea, pz, "bark_dark")
                self.set(spine_x - 1, sea + 2, pz, "oak_fence", shape="post")
                self.set(spine_x + 1, sea + 2, pz, "oak_fence", shape="post")
        self.lamppost(spine_x, sea + 2, spine_z1, height=3)
        self.add_lantern(spine_x + 0.5, sea + 5.3, spine_z1 + 0.5, rgb=(255, 204, 112), size=2.4)

        moored_boats: List[dict] = []
        hull_colors = [0xf6f4ee, 0xfaf9f5, 0xeee9dc, 0xf2f4f8]
        trim_colors = [0x1a5eb2, 0x163868, 0xd86c2c, 0xb83830, 0x2674a8]

        b_seed = 4242026
        def b_rng() -> float:
            nonlocal b_seed
            b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
            return b_seed / 4294967296.0

        def add_moored_boat(bx: float, bz: float, rot_y: float, arch_id: int) -> None:
            if arch_id == 0:  # Proportional Sailing Yacht (6.2-8.4 blocks)
                length = round(6.2 + b_rng() * 2.2, 2)
                width = round(2.1 + b_rng() * 0.45, 2)
            elif arch_id == 1:  # Proportional Motor Cruiser (7.0-8.8 blocks)
                length = round(7.0 + b_rng() * 1.8, 2)
                width = round(2.4 + b_rng() * 0.45, 2)
            elif arch_id == 2:  # Mid Cabin Boat (5.6-7.2 blocks)
                length = round(5.6 + b_rng() * 1.6, 2)
                width = round(2.0 + b_rng() * 0.35, 2)
            else:  # Traditional Tunisian Fishing Boat (5.0-6.2 blocks)
                length = round(5.0 + b_rng() * 1.2, 2)
                width = round(1.8 + b_rng() * 0.3, 2)
            moored_boats.append({
                "x": round(bx, 2),
                "z": round(bz, 2),
                "len": length,
                "w": width,
                "rotY": round(rot_y, 3),
                "hull": 0x2462a8 if (arch_id == 3 and b_rng() < 0.45) else hull_colors[int(b_rng() * len(hull_colors))],
                "trim": trim_colors[int(b_rng() * len(trim_colors))],
                "arch": arch_id,
                "sail": arch_id == 0,
                "phase": round(b_rng() * 6.28, 2),
            })

        finger_spacing = max(16, (spine_z1 - spine_z0 - 6) // max(1, pontoon_count))
        for fi in range(pontoon_count):
            fz = spine_z0 + 10 + fi * finger_spacing
            if fz >= spine_z1 - 2:
                break
            # Compute safe horizontal finger bounds strictly inside the curved breakwater basin
            rel_z = (fz - basin_cz) / max(1.0, basin_rz)
            half_span = int(basin_rx * math.sqrt(max(0.12, 1.0 - rel_z * rel_z))) - 10
            fx_lo = max(x0 + 10, spine_x - min(28, half_span))
            fx_hi = min(x1 - 14, spine_x + min(28, half_span))
            if fz <= apron_z1 + 5:
                fx_hi = min(fx_hi, apron_x0 - 8)
            for px in range(fx_lo, fx_hi + 1):
                self.set(px, sea + 1, fz, "oak_planks")
                self.set(px, sea + 1, fz + 1, "spruce_planks")
                if (px - fx_lo) % 6 == 0:
                    self.fill(px, 0, fz, px, sea, fz, "bark_dark")
                    self.set(px, sea + 2, fz, "oak_fence", shape="post")

            # Moor proportional boats neatly along BOTH sides of this finger pontoon (28-38 total!)
            for side in (-1, 1):
                bx = fx_lo + 3
                while bx <= fx_hi - 3:
                    if abs(bx - spine_x) < 4:
                        bx += 4
                        continue
                    if b_rng() < 0.78:
                        r_pick = b_rng()
                        arch_id = 0 if r_pick < 0.48 else (1 if r_pick < 0.70 else (2 if r_pick < 0.88 else 3))
                        bz_pos = fz + (0.5 if side < 0 else 1.5) + side * 4.5
                        rot_y = -math.pi * 0.5 if side > 0 else math.pi * 0.5
                        add_moored_boat(bx, bz_pos, rot_y, arch_id)
                        bx += int(5.5 + b_rng() * 1.5)
                    else:
                        bx += 5

        # A few traditional fishing boats tucked along the inner main breakwater wall
        for bi_idx in range(18, len(main_arm_pts) - 18, 16):
            px, pz = main_arm_pts[bi_idx]
            ix_dir = cx_marina - px
            iz_dir = basin_cz - pz
            il = max(1.0, math.hypot(ix_dir, iz_dir))
            bx = px + (ix_dir / il) * 6.5
            bz = pz + (iz_dir / il) * 6.5
            rot_y = math.atan2(-iz_dir, ix_dir)
            add_moored_boat(bx, bz, rot_y, 3 if (bi_idx % 32 == 18) else 0)

        # 8. Add 2-3 small sailboats gliding freely out in the open bay beyond the marina
        mouth_cx = (lx_tip + rx_tip) * 0.5
        self.add_animated_prop({
            "type": "moving_boat",
            "cx": mouth_cx + 12,
            "cz": z_outer_tip + 28,
            "rx": 52,
            "rz": 18,
            "speed": 0.085,
            "trim": 0x1a5eb2,
            "scale": 0.82,
        })
        self.add_animated_prop({
            "type": "moving_boat",
            "cx": x0 - 38,
            "cz": z_outer_tip + 36,
            "rx": 46,
            "rz": 18,
            "speed": -0.072,
            "phase": 2.3,
            "trim": 0xd86c2c,
            "scale": 0.78,
        })

        harbor_data = {
            "basin_bounds": [x0 + 3, mean_shore_z + 4, x1 - 3, z_outer_tip - 2],
            "basin_ellipse": [round(cx_marina, 1), round(basin_cz, 1), round(basin_rx, 1), round(basin_rz, 1)],
            "sea_level": sea,
            "moored_boats": moored_boats,
            "dimensions": [bw_w, z_outer_tip - mean_shore_z],
        }
        self.harbor_spec = harbor_data
        return harbor_data

    # ---- Anti-Repetition Asymmetric Villa Cluster Helper ------------------

    def villa_cluster(
        self,
        x: int,
        z: int,
        w: int,
        d: int,
        base_y: int,
        min_y: int,
        floors: int = 2,
        facing: str = "south",
        variant: int = 0,
        wall_tones: Sequence[str] = ("lime_plaster", "lime_plaster", "lime_plaster_warm", "lime_plaster_cool"),
        accent_blue: str = "cobalt_blue",
        has_dome: bool = False,
        has_bougainvillea: bool = True,
    ) -> int:
        """
        Builds an asymmetric, interlocking Mediterranean villa mass (L-shape, stepped terrace,
        or recessed loggia depending on `variant`) with weathered whitewash, cobalt-blue doors,
        projecting mashrabiya bay windows, shutters, and zero copy-paste dome stamping.
        """
        x1, x2 = max(2, x), min(self.width - 3, x + w - 1)
        z1, z2 = max(2, z), min(self.depth - 3, z + d - 1)
        if x2 - x1 < 7 or z2 - z1 < 7:
            return base_y

        floor_h = 4 + (variant % 2)
        total_h = floors * floor_h
        y_top = base_y + total_h
        mid_x, mid_z = (x1 + x2) // 2, (z1 + z2) // 2

        # Deep solid foundation anchored at least 16 blocks down into the hillside/cliff (ZERO hovering!)
        self.solid_box(x1, max(1, min_y - 16), z1, x2, base_y, z2, ("cliff_limestone", "lime_plaster_warm"))
        self.add_footprint_rect(x1, z1, x2, z2, pad=2.0)
        # Main weathered whitewashed body
        self.solid_box(x1, base_y + 1, z1, x2, y_top, z2, wall_tones, roof_block="lime_plaster_cool")

        # Asymmetric roofline / second-level setback so no two villas share an identical box silhouette
        v_mod = variant % 4
        if v_mod == 0 and (x2 - x1) >= 11 and (z2 - z1) >= 10:
            # L-shaped upper terrace wing on the back-left
            self.solid_box(x1, y_top + 1, z1, mid_x + 1, y_top + 4, mid_z + 1, wall_tones, roof_block="lime_plaster")
            for bx in range(x1, mid_x + 2):
                self.set(bx, y_top + 5, z1, accent_blue if bx % 4 == 0 else "lime_plaster", shape="slab_bottom")
                self.set(bx, y_top + 5, mid_z + 1, accent_blue if bx % 4 == 0 else "lime_plaster", shape="slab_bottom")
            # Terrace pergola with reed shade on the lower front half
            self.set(x2 - 1, y_top + 1, z2 - 1, "wrought_iron", shape="post")
            self.set(x2 - 1, y_top + 2, z2 - 1, "wrought_iron", shape="post")
            self.set(mid_x + 2, y_top + 1, z2 - 1, "wrought_iron", shape="post")
            self.set(mid_x + 2, y_top + 2, z2 - 1, "wrought_iron", shape="post")
            self.fill(mid_x + 2, y_top + 3, mid_z + 2, x2 - 1, y_top + 3, z2 - 1, "reed_awning", shape="slab_top")
        elif v_mod == 1 and (x2 - x1) >= 10:
            # Recessed upper sea-view terrace with blue railings
            self.fill(x1 + 2, y_top - 2, z2 - 2, x2 - 2, y_top, z2, None)
            self.fill(x1 + 2, y_top - 3, z2 - 2, x2 - 2, y_top - 3, z2, "zellige_tile")
            for bx in range(x1 + 2, x2 - 1):
                self.set(bx, y_top - 2, z2, "blue_fence", shape="fence")
        elif v_mod == 2 and (x2 - x1) >= 11:
            # Stepped right-side penthouse + terracotta accent roof strip
            self.solid_box(mid_x, y_top + 1, z1 + 1, x2, y_top + 3, z2 - 2, wall_tones, roof_block="lime_plaster")
            self.fill(x1, y_top + 1, z2, mid_x - 1, y_top + 1, z2, "blue_fence", shape="fence")

        # Subtle whitewashed parapet coping (not noisy blue dots on every block)
        for bx in range(x1, x2 + 1):
            if self.get(bx, y_top + 1, z1) is None:
                self.set(bx, y_top + 1, z1, "lime_plaster_warm", shape="slab_bottom")
            if self.get(bx, y_top + 1, z2) is None:
                self.set(bx, y_top + 1, z2, "lime_plaster_warm", shape="slab_bottom")
        for bz in range(z1, z2 + 1):
            if self.get(x1, y_top + 1, bz) is None:
                self.set(x1, y_top + 1, bz, "lime_plaster_warm", shape="slab_bottom")
            if self.get(x2, y_top + 1, bz) is None:
                self.set(x2, y_top + 1, bz, "lime_plaster_warm", shape="slab_bottom")

        # Static Sidi Bou Said blue studded arched door on facing wall
        door_col = "teal" if (variant % 5 == 0) else "blue"
        if facing == "south":
            self.ornate_door(mid_x - 1, base_y + 1, z2, facing="south", color=door_col, frame_block="carved_stone")
            self.set(mid_x - 2, base_y + 3, z2 + 1, "brass_lantern")
        elif facing == "north":
            self.ornate_door(mid_x - 1, base_y + 1, z1, facing="north", color=door_col, frame_block="carved_stone")
            self.set(mid_x - 2, base_y + 3, z1 - 1, "brass_lantern")
        elif facing == "east":
            self.ornate_door(x2, base_y + 1, mid_z - 1, facing="east", color=door_col, frame_block="carved_stone")
            self.set(x2 + 1, base_y + 3, mid_z - 2, "brass_lantern")
        else:
            self.ornate_door(x1, base_y + 1, mid_z - 1, facing="west", color=door_col, frame_block="carved_stone")
            self.set(x1 - 1, base_y + 3, mid_z - 2, "brass_lantern")

        # Projecting blue mashrabiya bay window + shuttered windows on all visible exterior walls
        for fl in range(1, floors):
            wy = base_y + fl * floor_h + 1
            if wy + 2 <= y_top:
                # South (sea-facing) focal mashrabiya or shuttered pair
                if variant % 2 == 0:
                    self.lattice_window(mid_x - 1, wy, z2, facing="south", color="blue", trim_block=accent_blue)
                else:
                    for wx in (x1 + 2, x2 - 3):
                        if x1 + 1 < wx < x2 - 1:
                            self.set(wx, wy, z2, "mashrabiya", facing=0, shape="pane")
                            self.set(wx, wy + 1, z2, "mashrabiya", facing=0, shape="pane")
                            self.set(wx, wy - 1, z2 + 1, "blue_slab", shape="slab_top")
                # North, East, West windows for 360-degree richness
                if x2 - x1 >= 10:
                    for wx in (x1 + 3, x2 - 4):
                        self.set(wx, wy, z1, "mashrabiya", facing=0, shape="pane")
                        self.set(wx, wy + 1, z1, "mashrabiya", facing=0, shape="pane")
                        self.set(wx, wy - 1, z1 - 1, "blue_slab", shape="slab_top")
                if z2 - z1 >= 10:
                    self.set(x1, wy, mid_z, "mashrabiya", facing=1, shape="pane")
                    self.set(x1, wy + 1, mid_z, "mashrabiya", facing=1, shape="pane")
                    self.set(x2, wy, mid_z, "mashrabiya", facing=1, shape="pane")
                    self.set(x2, wy + 1, mid_z, "mashrabiya", facing=1, shape="pane")

        # Only place a dome when explicitly requested (rare authentic hero accents!)
        if has_dome and (x2 - x1) >= 10 and (z2 - z1) >= 10:
            self.dome(mid_x, y_top + 1, mid_z, radius=3, block="lime_plaster", finial=False, drum_block=accent_blue)

        # Organic bougainvillea spilling over wall corner
        if has_bougainvillea:
            bx = x1 if (variant % 2 == 0) else x2
            for dx in range(-2, 3):
                for dy in range(-1, 3):
                    for dz in range(-1, 2):
                        if abs(dx) + abs(dy) + abs(dz) <= 3 and ((bx + dx + dy * 3 + z2) % 3 != 0):
                            blk = "bougainvillea_light" if (dx + dy) % 2 == 0 else "bougainvillea"
                            self.set(bx + dx, base_y + 4 + dy, z2 + 1 + dz, blk)

        return y_top

    # ---- General Exterior Urban & Architectural Primitives ----------------

    def detailed_facade(
        self,
        x: int,
        y: int,
        z: int,
        length: int,
        floors: int = 3,
        style: str = "haussmann",
        facing: str = "south",
        depth: int = 12,
        wall_block: Optional[str] = None,
        trim_block: Optional[str] = None,
        roof_block: Optional[str] = None,
        awning_colors: Optional[Tuple[str, str]] = None,
        floor_h: int = 5,
    ) -> None:
        """Generates a solid, sealed exterior-only multi-story 1:1 Minecraft urban building."""
        styles = {
            "haussmann": ("limestone", "quartz_block", "gray_concrete"),
            "tunisian": ("cream_plaster", "quartz_block", "terracotta_stairs"),
            "neoclassical": ("quartz_block", "chiseled_quartz_block", "light_gray_concrete"),
            "colonial": ("warm_plaster", "limestone", "terracotta_stairs"),
            "modern": ("white_concrete", "light_gray_concrete", "gray_concrete"),
        }
        w_def, t_def, r_def = styles.get(style, styles["haussmann"])
        wb_mat = wall_block or w_def
        tr_mat = trim_block or t_def
        rf_mat = roof_block or r_def

        x1, x2 = x, x + length - 1
        z1, z2 = z, z + depth - 1
        front_z = z2 if facing == "south" else z1
        out_dz = 1 if facing == "south" else -1
        total_h = floors * floor_h
        y_top = y + total_h

        self.fill(x1, y, z1, x2, y, z2, "smooth_stone")
        self.solid_box(x1, y + 1, z1, x2, y_top, z2, wb_mat, roof_block=tr_mat)

        for cx in (x1, x2):
            self.column(cx, front_z, y + 1, y_top, "quartz_pillar", tr_mat)

        for fl in range(1, floors + 1):
            by = y + fl * floor_h
            for bx in range(x1, x2 + 1):
                if fl < floors:
                    self.set(bx, by, front_z + out_dz, tr_mat, shape="slab_bottom")
                else:
                    self.set(bx, by, front_z + out_dz, tr_mat, shape="slab_top")
                    self.set(bx, by + 1, front_z, tr_mat, shape="slab_bottom" if bx % 2 == 0 else "cube")

        mid_x = (x1 + x2) // 2
        self.fill(mid_x - 1, y + 1, front_z, mid_x, y + 2, front_z, "dark_oak_door")
        self.set(mid_x - 1, y + 3, front_z, "shop_glass", facing=0)
        self.set(mid_x, y + 3, front_z, "shop_glass", facing=0)
        self.set(mid_x - 2, y + 3, front_z + out_dz, "lantern")
        self.set(mid_x + 1, y + 3, front_z + out_dz, "lantern")

        for wx in range(x1 + 2, x2 - 3, 5):
            if abs(wx - mid_x) <= 2 or abs(wx + 2 - mid_x) <= 2:
                continue
            self.window(wx, y + 2, front_z, w=3, h=3, axis="x", frame_block=tr_mat, glass_block="shop_glass")
            if awning_colors:
                c1, c2 = awning_colors
                for ax in range(wx - 1, wx + 4):
                    col = c1 if ax % 2 == 0 else c2
                    self.set(ax, y + 5, front_z + out_dz, col, shape="slab_top")
                    self.set(ax, y + 4, front_z + out_dz * 2, col, shape="slab_top")
                for py in (y + 1, y + 2, y + 3):
                    self.set(wx - 1, py, front_z + out_dz * 2, "wrought_iron", shape="post")
                    self.set(wx + 3, py, front_z + out_dz * 2, "wrought_iron", shape="post")

        back_z = z1 if facing == "south" else z2
        for fl in range(1, floors):
            wy = y + fl * floor_h + 1
            for wx in range(x1 + 2, x2 - 2, 5):
                self.window(wx, wy, front_z, w=2, h=4, axis="x", frame_block=None, glass_block="glass_pane")
                self.window(wx, wy, back_z, w=2, h=3, axis="x", frame_block=None, glass_block="glass_pane")
                for dx in range(-1, 3):
                    self.set(wx + dx, wy - 1, front_z + out_dz, tr_mat, shape="slab_top")
                    self.set(wx + dx, wy + 4, front_z + out_dz, tr_mat, shape="slab_bottom")
                for dx in range(0, 2):
                    self.set(wx + dx, wy, front_z + out_dz, "iron_bars", shape="fence")

        if style == "haussmann":
            for s in range(4):
                self.fill(x1 + s, y_top + 1 + s, z1 + s, x2 - s, y_top + 1 + s, z2 - s, "gray_concrete")
            for wx in range(x1 + 4, x2 - 3, 7):
                self.fill(wx, y_top + 1, front_z, wx + 1, y_top + 3, front_z, "quartz_block")
                self.set(wx, y_top + 2, front_z, "glass_pane", facing=0)
                self.set(wx + 1, y_top + 2, front_z, "glass_pane", facing=0)
        elif rf_mat.endswith("_stairs"):
            self.pitched_roof(x1, z1, x2, z2, y_top + 1, block=rf_mat, gable_block=wb_mat, axis="x", overhang=0)
        else:
            self.fill(x1 + 3, y_top + 1, z1 + 3, x2 - 3, y_top + 1, z2 - 3, "light_gray_concrete")
            self.fill(x1 + 5, y_top + 1, z1 + 5, x2 - 5, y_top + 1, z2 - 5, "glass")

    def street_bench(self, x: int, y: int, z: int, facing: str = "south") -> None:
        f = FACING_MAP.get(facing, 2)
        if facing in ("north", "south"):
            self.set(x, y, z, "oak_fence", shape="post")
            self.set(x + 1, y, z, "oak_stairs", facing=f, shape="stair")
            self.set(x + 2, y, z, "oak_stairs", facing=f, shape="stair")
            self.set(x + 3, y, z, "oak_fence", shape="post")
        else:
            self.set(x, y, z, "oak_fence", shape="post")
            self.set(x, y, z + 1, "oak_stairs", facing=f, shape="stair")
            self.set(x, y, z + 2, "oak_stairs", facing=f, shape="stair")
            self.set(x, y, z + 3, "oak_fence", shape="post")

    def lamppost(self, x: int, y: int, z: int, style: str = "classic", height: int = 5) -> None:
        self.set(x, y, z, "smooth_stone_slab", shape="slab_bottom")
        for dy in range(1, height):
            self.set(x, y + dy, z, "wrought_iron", shape="post")
        self.set(x, y + height, z, "lantern")

    def cafe_set(
        self,
        x: int,
        y: int,
        z: int,
        umbrella_color: str = "awning_blue",
        chair_block: str = "blue_stairs",
        cloth_block: str = "white_carpet",
        with_umbrella: bool = True,
    ) -> None:
        self.set(x, y, z, "oak_fence", shape="post")
        self.set(x, y + 1, z, cloth_block, shape="carpet")
        self.set(x - 1, y, z, chair_block, facing=1, shape="stair")
        self.set(x + 1, y, z, chair_block, facing=3, shape="stair")
        if with_umbrella:
            self.set(x, y + 2, z, "wrought_iron", shape="post")
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    col = "awning_white" if (dx == 0 and dz == 0) else umbrella_color
                    self.set(x + dx, y + 3, z + dz, col, shape="slab_top")

    def kiosk(self, x: int, y: int, z: int, facing: str = "south") -> None:
        self.fill(x, y, z, x + 3, y + 1, z + 2, "green_concrete")
        self.fill(x, y + 2, z, x + 3, y + 3, z + 2, "shop_glass")
        for kx, kz in ((x, z), (x + 3, z), (x, z + 2), (x + 3, z + 2)):
            self.set(kx, y + 2, kz, "wrought_iron", shape="post")
        for dx in range(-1, 5):
            col = "awning_green" if dx % 2 == 0 else "awning_white"
            self.set(x + dx, y + 4, z - 1, col, shape="slab_top")
            self.set(x + dx, y + 4, z + 3, col, shape="slab_top")
        self.fill(x, y + 4, z, x + 3, y + 4, z + 2, "green_concrete")
        self.fill(x + 1, y + 5, z + 1, x + 2, y + 5, z + 1, "gold_block")
        self.set(x + 1, y + 3, z + 1, "lantern")

    def crosswalk(self, x1: int, z1: int, x2: int, z2: int, y: int = 0, axis: str = "z") -> None:
        xa, xb = min(x1, x2), max(x1, x2)
        za, zb = min(z1, z2), max(z1, z2)
        if axis == "z":
            for z in range(za, zb + 1):
                if (z - za) % 3 in (0, 1):
                    for x in range(xa, xb + 1):
                        self.set(x, y, z, "road_marking")
        else:
            for x in range(xa, xb + 1):
                if (x - xa) % 3 in (0, 1):
                    for z in range(za, zb + 1):
                        self.set(x, y, z, "road_marking")

    def fountain_detailed(
        self,
        cx: int,
        y: int,
        cz: int,
        radius: int = 5,
        rim_block: str = "limestone",
        tiers: int = 2,
    ) -> None:
        for dx in range(-radius, radius + 1):
            for dz in range(-radius, radius + 1):
                dist = math.hypot(dx, dz)
                if dist <= radius + 0.35:
                    self.set(cx + dx, y, cz + dz, rim_block)
                    if dist >= radius - 0.75:
                        self.set(cx + dx, y + 1, cz + dz, rim_block)
                        self.set(cx + dx, y + 2, cz + dz, "quartz_slab", shape="slab_bottom")
                    else:
                        self.set(cx + dx, y + 1, cz + dz, "water")
        if tiers >= 2:
            self.cylinder(cx, cz, y + 1, y + 2, max(1, radius // 2 - 1), rim_block, hollow=False)
        self.set(cx, y + 3, cz, rim_block)
        self.set(cx, y + 4, cz, "water")

    def clock_tower_dial(self, cx: int, cy: int, cz: int, radius: int = 2, facing: str = "south") -> None:
        f = FACING_MAP.get(facing, 0)
        if facing in ("north", "south"):
            for dx in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    d = math.hypot(dx, dy)
                    if radius - 0.5 <= d <= radius + 0.25:
                        self.set(cx + dx, cy + dy, cz, "gold_block")
        else:
            for dz in range(-radius, radius + 1):
                for dy in range(-radius, radius + 1):
                    d = math.hypot(dz, dy)
                    if radius - 0.5 <= d <= radius + 0.25:
                        self.set(cx, cy + dy, cz + dz, "gold_block")
        self.set(cx, cy, cz, "clock_face", facing=f, shape="clock_face")

    def tree_detailed(
        self,
        x: int,
        y: int,
        z: int,
        species: str = "ficus",
        height: int = 8,
        log_block: str = "bark_dark",
        leaf_block: str = "oak_leaves",
        planter: bool = True,
    ) -> None:
        """Classic 1:1 Minecraft tree (palm, cypress, olive, or ficus/oak)."""
        if planter:
            for dx in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    if dx == 0 and dz == 0:
                        self.set(x, y - 1, z, "dirt")
                    else:
                        self.set(x + dx, y, z + dz, "smooth_stone_slab", shape="slab_bottom")

        for dy in range(height):
            self.set(x, y + dy, z, log_block)

        top = y + height
        if species == "palm":
            for ang_deg in range(0, 360, 45):
                ang = math.radians(ang_deg)
                for dist in range(1, 5):
                    fx = int(round(x + math.cos(ang) * dist))
                    fz = int(round(z + math.sin(ang) * dist))
                    fy = top + (1 if dist <= 2 else (0 if dist == 3 else -1))
                    self.set(fx, fy, fz, "palm_leaves")
            self.set(x, top + 1, z, "palm_leaves")
        elif species == "cypress":
            for dy in range(2, height + 5):
                r = 1 if dy < height + 2 else 0
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if abs(dx) + abs(dz) <= r + (1 if dy < height - 2 else 0):
                            self.set(x + dx, y + dy, z + dz, "cypress_leaves")
            self.set(x, y + height + 5, z, "cypress_leaves")
        elif species == "olive":
            for dy in range(-2, 2):
                r = 2 if dy in (-1, 0) else 1
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        if math.hypot(dx, dz) <= r + 0.35:
                            tone = "olive_leaves" if (dx + dy + dz) % 2 == 0 else "foliage_dark"
                            self.set(x + dx, top + dy, z + dz, tone)
        else:
            for dy in range(-3, 3):
                r = 3 if dy in (-1, 0) else (2 if dy in (-2, 1) else 1)
                for dx in range(-r, r + 1):
                    for dz in range(-r, r + 1):
                        d = math.hypot(dx, dz)
                        if d <= r + 0.3:
                            if dx == 0 and dz == 0 and dy < 0:
                                continue
                            tone = leaf_block if (dx + dy + dz) % 3 == 0 else ("foliage_light" if dy >= 1 else "foliage_dark")
                            self.set(x + dx, top + dy, z + dz, tone)

    def vehicle(self, x: int, y: int, z: int, color: str = "yellow_concrete", facing: str = "east") -> None:
        is_x = facing in ("east", "west")
        if is_x:
            for wx in (0, 3):
                for wz in (0, 2):
                    self.set(x + wx, y, z + wz, "black_concrete")
            self.fill(x, y, z + 1, x + 3, y, z + 1, color)
            self.fill(x, y + 1, z, x + 3, y + 1, z + 2, color, shape="slab_bottom")
            self.fill(x + 1, y + 1, z, x + 2, y + 1, z + 2, "glass")
            self.fill(x + 1, y + 2, z, x + 2, y + 2, z + 2, color, shape="slab_bottom")
        else:
            for wz in (0, 3):
                for wx in (0, 2):
                    self.set(x + wx, y, z + wz, "black_concrete")
            self.fill(x + 1, y, z, x + 1, y, z + 3, color)
            self.fill(x, y + 1, z, x + 2, y + 1, z + 3, color, shape="slab_bottom")
            self.fill(x, y + 1, z + 1, x + 2, y + 1, z + 2, "glass")
            self.fill(x, y + 2, z + 1, x + 2, y + 2, z + 2, color, shape="slab_bottom")

    # ---- Historic District / Old Town / Medina Primitives -----------------

    def archway(
        self,
        x: int,
        y: int,
        z: int,
        width: int = 6,
        height: int = 8,
        depth: int = 2,
        axis: str = "x",
        block: str = "sandstone_ochre",
        style: str = "horseshoe",
    ) -> None:
        half_w = (width - 1) / 2.0
        spring_y = height - max(2, width // 2)
        for d in range(depth):
            for u in range(width):
                for dy in range(height):
                    wx = x + (u if axis == "x" else d)
                    wz = z + (d if axis == "x" else u)
                    wy = y + dy
                    du = u - half_w
                    is_open = False
                    if dy < spring_y:
                        inset = 1 if (style == "horseshoe" and dy == spring_y - 1 and width >= 6) else 0
                        is_open = abs(du) < (half_w - inset)
                    else:
                        r = max(1.0, half_w - 0.1)
                        vy = dy - spring_y
                        if style == "pointed":
                            is_open = (abs(du) + vy * 0.85) < r
                        else:
                            is_open = math.hypot(du, vy) < r
                    if is_open:
                        self.clear(wx, wy, wz)
                    else:
                        self.set(wx, wy, wz, block)

    def covered_alley(
        self,
        x1: int,
        z1: int,
        x2: int,
        z2: int,
        y: int = 0,
        width: int = 6,
        height: int = 9,
        roof_style: str = "vaulted",
        lantern_spacing: int = 10,
    ) -> None:
        xa, xb = min(x1, x2), max(x1, x2)
        za, zb = min(z1, z2), max(z1, z2)
        along_x = (xb - xa) >= (zb - za)
        half = width // 2

        if along_x:
            cz = (za + zb) // 2
            z_lo, z_hi = cz - half, cz + half
            for x in range(xa, xb + 1):
                for z in range(z_lo, z_hi + 1):
                    self.set(x, y, z, "polished_andesite" if z == cz else "flagstone")
                    for dy in range(1, height + 1):
                        self.clear(x, y + dy, z)
                if roof_style == "vaulted":
                    is_rib = (x - xa) % 6 == 0
                    for z in range(z_lo, z_hi + 1):
                        dist = abs(z - cz)
                        vy = y + height - (1 if dist >= half else 0)
                        self.set(x, vy, z, "carved_stone" if is_rib else "lime_plaster")
                        self.set(x, vy + 1, z, "lime_plaster")
                elif roof_style == "beams":
                    if (x - xa) % 3 == 0:
                        for z in range(z_lo, z_hi + 1):
                            self.set(x, y + height, z, "timber_beam")
                elif roof_style == "awnings":
                    col = "awning_blue" if ((x - xa) // 2) % 2 == 0 else "awning_white"
                    for z in range(z_lo + 1, z_hi):
                        self.set(x, y + height - 1, z, col, shape="slab_top")
                if lantern_spacing > 0 and (x - xa) % lantern_spacing == lantern_spacing // 2:
                    self.set(x, y + height - 2, cz, "brass_lantern")
                    if roof_style != "open":
                        self.set(x, y + height - 1, cz, "wrought_iron", shape="post")
        else:
            cx = (xa + xb) // 2
            x_lo, x_hi = cx - half, cx + half
            for z in range(za, zb + 1):
                for x in range(x_lo, x_hi + 1):
                    self.set(x, y, z, "polished_andesite" if x == cx else "flagstone")
                    for dy in range(1, height + 1):
                        self.clear(x, y + dy, z)
                if roof_style == "vaulted":
                    is_rib = (z - za) % 6 == 0
                    for x in range(x_lo, x_hi + 1):
                        dist = abs(x - cx)
                        vy = y + height - (1 if dist >= half else 0)
                        self.set(x, vy, z, "carved_stone" if is_rib else "lime_plaster")
                        self.set(x, vy + 1, z, "lime_plaster")
                elif roof_style == "beams":
                    if (z - za) % 3 == 0:
                        for x in range(x_lo, x_hi + 1):
                            self.set(x, y + height, z, "timber_beam")
                elif roof_style == "awnings":
                    col = "awning_blue" if ((z - za) // 2) % 2 == 0 else "awning_white"
                    for x in range(x_lo + 1, x_hi):
                        self.set(x, y + height - 1, z, col, shape="slab_top")
                if lantern_spacing > 0 and (z - za) % lantern_spacing == lantern_spacing // 2:
                    self.set(cx, y + height - 2, z, "brass_lantern")
                    if roof_style != "open":
                        self.set(cx, y + height - 1, z, "wrought_iron", shape="post")

    def gatehouse(
        self,
        x: int,
        y: int,
        z: int,
        width: int = 24,
        height: int = 22,
        depth: int = 10,
        facing: str = "south",
        material: str = "sandstone_ochre",
    ) -> None:
        along_x = facing in ("north", "south")
        x2 = x + (width if along_x else depth) - 1
        z2 = z + (depth if along_x else width) - 1
        self.fill(x, y, z, x2, y + height, z2, material)

        for dy in (height - 4, height):
            for bx in range(x - 1, x2 + 2):
                self.set(bx, y + dy, z - 1, "carved_stone", shape="slab_top")
                self.set(bx, y + dy, z2 + 1, "carved_stone", shape="slab_top")
            for bz in range(z - 1, z2 + 2):
                self.set(x - 1, y + dy, bz, "carved_stone", shape="slab_top")
                self.set(x2 + 1, y + dy, bz, "carved_stone", shape="slab_top")
        for bx in range(x, x2 + 1, 2):
            self.set(bx, y + height + 1, z, "carved_stone")
            self.set(bx, y + height + 1, z2, "carved_stone")
            self.set(bx, y + height + 2, z, "limestone_slab", shape="slab_bottom")
            self.set(bx, y + height + 2, z2, "limestone_slab", shape="slab_bottom")
        for bz in range(z, z2 + 1, 2):
            self.set(x, y + height + 1, bz, "carved_stone")
            self.set(x2, y + height + 1, bz, "carved_stone")

        if along_x:
            cx = x + width // 2
            self.archway(cx - 5, y, z, width=10, height=14, depth=depth, axis="x", block="carved_stone", style="horseshoe")
            if width >= 22:
                self.archway(x + 2, y, z, width=4, height=8, depth=depth, axis="x", block="carved_stone", style="round")
                self.archway(x2 - 5, y, z, width=4, height=8, depth=depth, axis="x", block="carved_stone", style="round")
            self.fill(cx - 5, y + 15, z, cx + 5, y + 16, z, "zellige_tile")
            self.fill(cx - 5, y + 15, z2, cx + 5, y + 16, z2, "zellige_tile")
            self.set(cx, y + 12, z + depth // 2, "brass_lantern")
            for lx in (cx - 6, cx + 6):
                self.set(lx, y + 7, z - 1, "brass_lantern")
                self.set(lx, y + 7, z2 + 1, "brass_lantern")
        else:
            cz = z + width // 2
            self.archway(x, y, cz - 5, width=10, height=14, depth=depth, axis="z", block="carved_stone", style="horseshoe")
            if width >= 22:
                self.archway(x, y, z + 2, width=4, height=8, depth=depth, axis="z", block="carved_stone", style="round")
                self.archway(x, y, z2 - 5, width=4, height=8, depth=depth, axis="z", block="carved_stone", style="round")
            self.fill(x, y + 15, cz - 5, x, y + 16, cz + 5, "zellige_tile")
            self.fill(x2, y + 15, cz - 5, x2, y + 16, cz + 5, "zellige_tile")
            self.set(x + depth // 2, y + 12, cz, "brass_lantern")

    def ornate_door(
        self,
        x: int,
        y: int,
        z: int,
        facing: str = "south",
        color: str = "blue",
        frame_block: str = "carved_stone",
    ) -> None:
        """Static, non-interactive exterior studded arched doorway (pure visual facade detail)."""
        door_map = {
            "blue": "studded_door_blue",
            "teal": "studded_door_teal",
            "cedar": "studded_door_cedar",
        }
        d_blk = door_map.get(color, "studded_door_blue")
        axis = "x" if facing in ("north", "south") else "z"
        if axis == "x":
            self.fill(x, y, z, x + 1, y + 2, z, d_blk)
            self.fill(x - 1, y, z, x - 1, y + 3, z, frame_block)
            self.fill(x + 2, y, z, x + 2, y + 3, z, frame_block)
            self.fill(x, y + 3, z, x + 1, y + 3, z, frame_block)
        else:
            self.fill(x, y, z, x, y + 2, z + 1, d_blk)
            self.fill(x, y, z - 1, x, y + 3, z - 1, frame_block)
            self.fill(x, y, z + 2, x, y + 3, z + 2, frame_block)
            self.fill(x, y + 3, z, x, y + 3, z + 1, frame_block)

    def lattice_window(
        self,
        x: int,
        y: int,
        z: int,
        facing: str = "south",
        color: str = "blue",
        trim_block: str = "cobalt_blue",
    ) -> None:
        mat = "mashrabiya" if color in ("blue", "teal") else "mashrabiya_cedar"
        axis = "x" if facing in ("north", "south") else "z"
        f = 0 if axis == "x" else 1
        out_dx = 1 if facing == "east" else (-1 if facing == "west" else 0)
        out_dz = 1 if facing == "south" else (-1 if facing == "north" else 0)
        for dy in range(2):
            for dw in range(2):
                wx = x + (dw if axis == "x" else 0)
                wz = z + (dw if axis == "z" else 0)
                self.set(wx, y + dy, wz, mat, facing=f, shape="pane")
        for dw in range(2):
            wx = x + (dw if axis == "x" else 0) + out_dx
            wz = z + (dw if axis == "z" else 0) + out_dz
            self.set(wx, y - 1, wz, trim_block, shape="slab_top")
            self.set(wx, y + 2, wz, trim_block, shape="slab_bottom")

    def dome(
        self,
        cx: int,
        cy: int,
        cz: int,
        radius: int = 6,
        block: str = "lime_plaster",
        finial: bool = True,
        ribbed: bool = False,
        drum_block: str = "carved_stone",
    ) -> None:
        r = float(radius)
        for dy in range(0, radius + 1):
            for dx in range(-radius, radius + 1):
                for dz in range(-radius, radius + 1):
                    d3 = math.sqrt(dx * dx + (dy * 1.05) ** 2 + dz * dz)
                    if d3 <= r + 0.25:
                        b = block
                        if ribbed and dy < radius and d3 >= r - 1.1 and (dx == 0 or dz == 0 or abs(dx) == abs(dz)):
                            b = drum_block
                        self.set(cx + dx, cy + dy, cz + dz, b)
        self.cylinder(cx, cz, cy - 1, cy, radius + 0.2, drum_block, hollow=False)
        if finial:
            top_y = cy + radius
            self.set(cx, top_y + 1, cz, "gold_block")
            self.set(cx, top_y + 2, cz, "wrought_iron", shape="post")
            self.set(cx, top_y + 3, cz, "gold_block")

    def minaret_or_tower(
        self,
        x: int,
        y: int,
        z: int,
        width: int = 10,
        height: int = 44,
        style: str = "square",
        block: str = "sandstone_ochre",
        accent_block: str = "zellige_tile",
        dome_block: str = "terracotta_dome",
    ) -> None:
        cx = x + width // 2
        cz = z + width // 2
        x2, z2 = x + width - 1, z + width - 1
        shaft_h = int(height * 0.72)

        if style == "square":
            self.solid_box(x, y, z, x2, y + shaft_h, z2, block)
            for band_y in range(y + 8, y + shaft_h - 4, 8):
                self.fill(x, band_y, z, x2, band_y, z2, accent_block)
                self.window(cx - 2, band_y + 2, z, w=2, h=3, axis="x", glass_block="mashrabiya")
                self.window(cx + 1, band_y + 2, z, w=2, h=3, axis="x", glass_block="mashrabiya")
                self.window(cx - 2, band_y + 2, z2, w=2, h=3, axis="x", glass_block="mashrabiya")
                self.window(cx + 1, band_y + 2, z2, w=2, h=3, axis="x", glass_block="mashrabiya")
                self.window(x, band_y + 2, cz - 2, w=2, h=3, axis="z", glass_block="mashrabiya")
                self.window(x, band_y + 2, cz + 1, w=2, h=3, axis="z", glass_block="mashrabiya")
                self.window(x2, band_y + 2, cz - 2, w=2, h=3, axis="z", glass_block="mashrabiya")
                self.window(x2, band_y + 2, cz + 1, w=2, h=3, axis="z", glass_block="mashrabiya")

            gal_y = y + shaft_h
            self.fill(x, gal_y - 2, z, x2, gal_y - 1, z2, accent_block)
            self.fill(x - 1, gal_y, z - 1, x2 + 1, gal_y, z2 + 1, accent_block)
            for bx in range(x - 1, x2 + 2):
                self.set(bx, gal_y + 1, z - 1, block, shape="slab_bottom" if bx % 2 == 0 else "cube")
                self.set(bx, gal_y + 1, z2 + 1, block, shape="slab_bottom" if bx % 2 == 0 else "cube")
            for bz in range(z - 1, z2 + 2):
                self.set(x - 1, gal_y + 1, bz, block, shape="slab_bottom" if bz % 2 == 0 else "cube")
                self.set(x2 + 1, gal_y + 1, bz, block, shape="slab_bottom" if bz % 2 == 0 else "cube")
            for lx, lz in ((x - 1, z - 1), (x2 + 1, z - 1), (x - 1, z2 + 1), (x2 + 1, z2 + 1)):
                self.set(lx, gal_y + 2, lz, "brass_lantern")

            tw = max(4, width - 4)
            tx1, tz1 = cx - tw // 2, cz - tw // 2
            tx2, tz2 = tx1 + tw - 1, tz1 + tw - 1
            tur_h = max(6, height - shaft_h - 4)
            self.solid_box(tx1, gal_y + 1, tz1, tx2, gal_y + tur_h, tz2, block, roof_block=accent_block)
            self.dome(cx, gal_y + tur_h, cz, radius=max(2, tw // 2), block=dome_block, finial=True, drum_block=accent_block)
        else:
            r = width / 2.0
            self.cylinder(cx, cz, y, y + shaft_h, r, block, hollow=False)
            self.cylinder(cx, cz, y + shaft_h, y + shaft_h + 1, r + 1.0, accent_block, hollow=False)
            self.dome(cx, y + shaft_h + 2, cz, radius=max(2, int(r) - 1), block=dome_block, finial=True, drum_block=accent_block)

    def courtyard_house(
        self,
        x: int,
        y: int,
        z: int,
        w: int,
        d: int,
        floors: int = 2,
        wall_block: str = "lime_plaster",
        trim_block: str = "sandstone_ochre",
        door_color: str = "blue",
        has_rooftop_terrace: bool = True,
        facing: str = "south",
    ) -> None:
        floor_h = 5
        total_h = floors * floor_h
        x2, z2 = x + w - 1, z + d - 1

        self.fill(x, y, z, x2, y, z2, "promenade_tile")
        self.solid_box(x, y + 1, z, x2, y + total_h, z2, wall_block, roof_block=wall_block)

        if w >= 12 and d >= 12:
            cw = max(4, w - 8)
            cd = max(4, d - 8)
            cx1 = x + (w - cw) // 2
            cz1 = z + (d - cd) // 2
            cx2, cz2 = cx1 + cw - 1, cz1 + cd - 1
            self.fill(cx1, y + 1, cz1, cx2, y + total_h + 1, cz2, None)
            for ix in range(cx1, cx2 + 1):
                for iz in range(cz1, cz2 + 1):
                    self.set(ix, y, iz, "zellige_tile" if (ix + iz) % 2 == 0 else "quartz_block")
            mcx, mcz = (cx1 + cx2) // 2, (cz1 + cz2) // 2
            self.set(mcx, y + 1, mcz, "water")
            for dx, dz in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                self.set(mcx + dx, y + 1, mcz + dz, "quartz_slab", shape="slab_bottom")

        if has_rooftop_terrace:
            for bx in range(x, x2 + 1):
                self.set(bx, y + total_h + 1, z, wall_block, shape="slab_bottom")
                self.set(bx, y + total_h + 1, z2, wall_block, shape="slab_bottom")
            for bz in range(z, z2 + 1):
                self.set(x, y + total_h + 1, bz, wall_block, shape="slab_bottom")
                self.set(x2, y + total_h + 1, bz, wall_block, shape="slab_bottom")

        mid_x, mid_z = (x + x2) // 2, (z + z2) // 2
        if facing == "south":
            self.ornate_door(mid_x - 1, y + 1, z2, facing="south", color=door_color, frame_block=trim_block)
            if floors >= 2 and w >= 10:
                self.lattice_window(mid_x - 1, y + floor_h + 1, z2, facing="south", color=door_color, trim_block=trim_block)
        elif facing == "north":
            self.ornate_door(mid_x - 1, y + 1, z, facing="north", color=door_color, frame_block=trim_block)
            if floors >= 2 and w >= 10:
                self.lattice_window(mid_x - 1, y + floor_h + 1, z, facing="north", color=door_color, trim_block=trim_block)
        elif facing == "east":
            self.ornate_door(x2, y + 1, mid_z - 1, facing="east", color=door_color, frame_block=trim_block)
            if floors >= 2 and d >= 10:
                self.lattice_window(x2, y + floor_h + 1, mid_z - 1, facing="east", color=door_color, trim_block=trim_block)
        else:
            self.ornate_door(x, y + 1, mid_z - 1, facing="west", color=door_color, frame_block=trim_block)
            if floors >= 2 and d >= 10:
                self.lattice_window(x, y + floor_h + 1, mid_z - 1, facing="west", color=door_color, trim_block=trim_block)

    def market_stall(
        self,
        x: int,
        y: int,
        z: int,
        facing: str = "south",
        awning_colors: Tuple[str, str] = ("awning_blue", "awning_white"),
        ware_type: str = "rugs",
    ) -> None:
        along_x = facing in ("north", "south")
        out_dz = 1 if facing == "south" else (-1 if facing == "north" else 0)
        out_dx = 1 if facing == "east" else (-1 if facing == "west" else 0)
        c1, c2 = awning_colors

        ware_palettes = {
            "rugs": ("woven_rug_red", "woven_rug_blue", "woven_rug_gold", "woven_rug_red"),
            "spices": ("spice_saffron", "spice_paprika", "spice_turmeric", "spice_indigo"),
            "pottery": ("terracotta", "zellige_tile", "sandstone_ochre", "zellige_tile"),
            "lanterns": ("brass_lantern", "gold_block", "brass_lantern", "gold_block"),
            "produce": ("red_concrete", "yellow_concrete", "green_concrete", "spice_saffron"),
        }
        wares = ware_palettes.get(ware_type, ware_palettes["rugs"])

        for i in range(4):
            sx = x + (i if along_x else 0)
            sz = z + (0 if along_x else i)
            self.set(sx, y, sz, "oak_planks")
            w_blk = wares[i % len(wares)]
            if w_blk == "brass_lantern":
                self.set(sx, y + 1, sz, "brass_lantern")
            else:
                self.set(sx, y + 1, sz, w_blk, shape="carpet" if ware_type == "rugs" else "slab_bottom")
            col = c1 if i % 2 == 0 else c2
            self.set(sx, y + 3, sz, col, shape="slab_top")
            self.set(sx + out_dx, y + 3, sz + out_dz, col, shape="slab_top")
        p1x, p1z = x + out_dx, z + out_dz
        p2x, p2z = x + (3 if along_x else 0) + out_dx, z + (0 if along_x else 3) + out_dz
        for dy in range(3):
            self.set(p1x, y + dy, p1z, "wrought_iron", shape="post")
            self.set(p2x, y + dy, p2z, "wrought_iron", shape="post")
        self.set(x + (1 if along_x else 0) + out_dx, y + 2, z + (0 if along_x else 1) + out_dz, "brass_lantern")

    # ---- Exterior-Only Self-Check Preview Renderer (Pillow) ---------------

    def render_previews(
        self,
        out_dir: str = "/tmp/mc_architect/previews",
        prefix: str = "preview",
        closeup_box: Optional[Tuple[int, int, int, int, int, int]] = None,
        extra_boxes: Optional[Dict[str, Tuple[int, int, int, int, int, int]]] = None,
    ) -> Dict[str, str]:
        os.makedirs(out_dir, exist_ok=True)
        paths = {}
        max_dim = max(self.width, self.depth)
        iso_scale = 8 if max_dim <= 80 else (5 if max_dim <= 128 else (3 if max_dim <= 240 else 2))

        iso_path = os.path.join(out_dir, f"{prefix}_iso.png")
        self._render_iso(iso_path, scale=iso_scale, rotate_quadrants=0)
        paths["iso"] = iso_path

        alt_path = os.path.join(out_dir, f"{prefix}_alt.png")
        self._render_iso(alt_path, scale=iso_scale, rotate_quadrants=2)
        paths["alt"] = alt_path

        aerial_path = os.path.join(out_dir, f"{prefix}_aerial.png")
        self._render_aerial(aerial_path)
        paths["aerial"] = aerial_path

        if closeup_box is not None:
            cu_path = os.path.join(out_dir, f"{prefix}_closeup.png")
            self._render_iso(cu_path, scale=6, box=closeup_box, rotate_quadrants=0)
            paths["closeup"] = cu_path

        for name, box in (extra_boxes or {}).items():
            ex_path = os.path.join(out_dir, f"{prefix}_{name}.png")
            self._render_iso(ex_path, scale=5, box=box, rotate_quadrants=0)
            paths[name] = ex_path

        return paths

    def _render_aerial(self, path: str) -> None:
        """Top-down high aerial exterior render (includes full unified terrain span when configured)."""
        top_y: Dict[Tuple[int, int], Tuple[int, str]] = {}
        for (x, y, z), (bname, _f, _sh) in self.blocks.items():
            cur = top_y.get((x, z))
            if cur is None or y > cur[0]:
                top_y[(x, z)] = (y, bname)

        exp = self.world_expansion
        if exp and exp.get("unified_terrain"):
            extent = int(exp.get("world_extent", 760))
            tp = exp.get("terrain_params", {})
            cx = int(tp.get("cx", self.width // 2))
            cz = int(tp.get("cz", self.depth // 2))
            is_pen = exp.get("archetype") == "peninsula"
            step = 6 if is_pen else (4 if extent >= 700 else 2)
            x_half = int(extent * (0.85 if is_pen else 0.5))
            x0, x1 = cx - x_half, cx + x_half
            if is_pen:
                z0, z1 = cz - int(extent * 0.65), cz + int(extent * 0.42)
            else:
                z0, z1 = cz - int(extent * 0.42), cz + int(extent * 0.28)
            gw = (x1 - x0) // step
            gh = (z1 - z0) // step
            cell = 2
            img = Image.new("RGB", (gw * cell, gh * cell), (28, 128, 168))
            draw = ImageDraw.Draw(img)
            sea = int(exp.get("sea_level", self.sea_level))
            bb = self.harbor_spec.get("basin_bounds") if self.harbor_spec else None
            be = self.harbor_spec.get("basin_ellipse") if self.harbor_spec else None
            for gx in range(gw):
                wx = x0 + gx * step
                for gz in range(gh):
                    wz = z0 + gz * step
                    # Check if a Tier 1 hero structure sits here
                    hero = None
                    for ox in range(0, step):
                        for oz in range(0, step):
                            c = top_y.get((wx + ox, wz + oz))
                            if c is not None and (hero is None or c[0] > hero[0]):
                                hero = c
                    ty = terrain_y(wx, wz, exp)
                    if hero is not None and hero[0] >= ty and hero[0] > sea:
                        y, bname = hero
                    elif ty <= sea:
                        in_b = False
                        if be:
                            ex = (wx - be[0]) / max(1.0, be[2])
                            ez = (wz - be[1]) / max(1.0, be[3])
                            in_b = (ex * ex + ez * ez) <= 1.0
                        elif bb:
                            in_b = bb[0] <= wx <= bb[2] and bb[1] <= wz <= bb[3]
                        if in_b:
                            draw.rectangle([gx * cell, gz * cell, gx * cell + cell - 1, gz * cell + cell - 1], fill=(38, 196, 212))
                        continue
                    else:
                        t_e = terrain_y(wx + step, wz, exp)
                        t_s = terrain_y(wx, wz + step, exp)
                        sl = max(abs(ty - t_e), abs(ty - t_s)) / max(1.0, float(step))
                        y = ty
                        bname = surface_material(wx, wz, ty, sl, sea, exp)
                    rgb = BLOCK_DEFS[bname]["color"]
                    sh = 0.80 + min(0.28, y * 0.0032)
                    col = (
                        max(0, min(255, int(rgb[0] * sh))),
                        max(0, min(255, int(rgb[1] * sh))),
                        max(0, min(255, int(rgb[2] * sh))),
                    )
                    draw.rectangle([gx * cell, gz * cell, gx * cell + cell - 1, gz * cell + cell - 1], fill=col)
            # Overlay moored marina boats on aerial preview
            if self.harbor_spec and self.harbor_spec.get("moored_boats"):
                for mb in self.harbor_spec["moored_boats"]:
                    mx = int((mb["x"] - x0) / step * cell)
                    mz = int((mb["z"] - z0) / step * cell)
                    if 0 <= mx < gw * cell and 0 <= mz < gh * cell:
                        draw.rectangle([mx - 1, mz - 1, mx + 1, mz + 1], fill=(248, 246, 240))
            img.save(path)
            return

        cell = 4 if max(self.width, self.depth) <= 220 else 3
        img_w, img_h = self.width * cell, self.depth * cell
        img = Image.new("RGB", (img_w, img_h), (28, 128, 168))
        draw = ImageDraw.Draw(img)
        for (x, z), (y, bname) in top_y.items():
            rgb = BLOCK_DEFS[bname]["color"]
            sh = 0.84 + min(0.24, y * 0.0045)
            col = (
                max(0, min(255, int(rgb[0] * sh))),
                max(0, min(255, int(rgb[1] * sh))),
                max(0, min(255, int(rgb[2] * sh))),
            )
            x0, z0 = x * cell, z * cell
            draw.rectangle([x0, z0, x0 + cell - 1, z0 + cell - 1], fill=col)
        img.save(path)

    def _render_iso(
        self,
        path: str,
        scale: int = 4,
        box: Optional[Tuple[int, int, int, int, int, int]] = None,
        rotate_quadrants: int = 0,
    ) -> None:
        if box:
            bx1, by1, bz1, bx2, by2, bz2 = box
            raw_items = [
                ((x - bx1, y - by1, z - bz1), v)
                for (x, y, z), v in self.blocks.items()
                if bx1 <= x <= bx2 and by1 <= y <= by2 and bz1 <= z <= bz2
            ]
            w_span, h_span, d_span = bx2 - bx1 + 1, by2 - by1 + 1, bz2 - bz1 + 1
        else:
            raw_items = list(self.blocks.items())
            w_span, h_span, d_span = self.width, self.height, self.depth

        q = rotate_quadrants & 3
        if q == 2:
            items = [((w_span - 1 - x, y, d_span - 1 - z), v) for (x, y, z), v in raw_items]
            vis_dx, vis_dz = -1, -1
        else:
            items = raw_items
            vis_dx, vis_dz = 1, 1

        tw = max(2, scale)
        th = max(1, scale // 2)
        vh = max(2, scale)
        img_w = (w_span + d_span) * tw + 60
        img_h = (w_span + d_span) * th + h_span * vh + 60
        ox = d_span * tw + 30
        oy = h_span * vh + 20

        bg = (156, 202, 248)
        img = Image.new("RGB", (img_w, img_h), bg)
        draw = ImageDraw.Draw(img)

        opaque_set = {
            pos
            for pos, (bn, _f, sh) in self.blocks.items()
            if sh == "cube" and not BLOCK_DEFS[bn].get("transparent", False)
        }

        items.sort(key=lambda kv: (kv[0][0] + kv[0][2], kv[0][1], kv[0][0]))

        def shade(rgb: Tuple[int, int, int], factor: float) -> Tuple[int, int, int]:
            return (
                max(0, min(255, int(rgb[0] * factor))),
                max(0, min(255, int(rgb[1] * factor))),
                max(0, min(255, int(rgb[2] * factor))),
            )

        for (x, y, z), (bname, _f, sh) in items:
            if q == 2:
                ox_orig = (w_span - 1 - x) + (box[0] if box else 0)
                oy_orig = y + (box[1] if box else 0)
                oz_orig = (d_span - 1 - z) + (box[2] if box else 0)
            else:
                ox_orig = x + (box[0] if box else 0)
                oy_orig = y + (box[1] if box else 0)
                oz_orig = z + (box[2] if box else 0)

            if sh == "cube" and not BLOCK_DEFS[bname].get("transparent", False):
                if (
                    (ox_orig + vis_dx, oy_orig, oz_orig) in opaque_set
                    and (ox_orig, oy_orig + 1, oz_orig) in opaque_set
                    and (ox_orig, oy_orig, oz_orig + vis_dz) in opaque_set
                ):
                    continue
            rgb = BLOCK_DEFS[bname]["color"]
            h_scale = 0.25 if sh == "carpet" else (0.5 if sh in ("slab_bottom", "slab_top") else 1.0)
            bh = max(2, int(vh * h_scale))

            sx = ox + (x - z) * tw
            sy = oy + (x + z) * th - y * vh

            top_poly = [(sx, sy - bh), (sx + tw, sy + th - bh), (sx, sy + 2 * th - bh), (sx - tw, sy + th - bh)]
            left_poly = [(sx - tw, sy + th - bh), (sx, sy + 2 * th - bh), (sx, sy + 2 * th), (sx - tw, sy + th)]
            right_poly = [(sx, sy + 2 * th - bh), (sx + tw, sy + th - bh), (sx + tw, sy + th), (sx, sy + 2 * th)]

            draw.polygon(top_poly, fill=shade(rgb, 1.05))
            draw.polygon(left_poly, fill=shade(rgb, 0.82))
            draw.polygon(right_poly, fill=shade(rgb, 0.68))

        px = img.load()
        min_x, min_y, max_x, max_y = img_w, img_h, 0, 0
        step = max(2, img_w // 400)
        for yy in range(0, img_h, step):
            for xx in range(0, img_w, step):
                if px[xx, yy] != bg:
                    if xx < min_x:
                        min_x = xx
                    if xx > max_x:
                        max_x = xx
                    if yy < min_y:
                        min_y = yy
                    if yy > max_y:
                        max_y = yy
        if max_x > min_x and max_y > min_y:
            pad = 24
            img = img.crop((max(0, min_x - pad), max(0, min_y - pad), min(img_w, max_x + pad), min(img_h, max_y + pad)))
        img.save(path)

    # ---- Face-Level Culling + Per-Corner Voxel AO + 2D Greedy Meshing -----

    def build_binary_payload(
        self,
        title: str = "Minecraft Structure",
        description: str = "",
    ) -> Tuple[bytes, dict]:
        """
        Extracts exposed faces from full cubes, computes 4-corner Minecraft voxel AO
        packed into `ao_key` (1 byte), runs 2D greedy meshing matching (pidx, ao_key),
        and packs everything into the compact MCAB v6 binary format.
        """
        used_names: List[str] = []
        name_to_idx: Dict[str, int] = {}

        def idx_for(bname: str) -> int:
            idx = name_to_idx.get(bname)
            if idx is None:
                idx = len(used_names)
                name_to_idx[bname] = idx
                used_names.append(bname)
            return idx

        opaque_cubes: Dict[Tuple[int, int, int], int] = {}
        trans_cubes: Dict[Tuple[int, int, int], int] = {}
        non_cubes: List[Tuple[int, int, int, int, int, int]] = []
        lantern_candidates: List[List[int]] = []

        for (x, y, z), (bname, facing, sh) in self.blocks.items():
            bdef = BLOCK_DEFS[bname]
            pidx = idx_for(bname)
            if sh == "cube":
                if bdef.get("transparent", False):
                    trans_cubes[(x, y, z)] = pidx
                else:
                    opaque_cubes[(x, y, z)] = pidx
            else:
                non_cubes.append((x, y, z, pidx, SHAPE_TO_IDX[sh], facing))
                if bdef.get("emissive", False) and sh == "lantern":
                    lantern_candidates.append([x, y, z])

        oc = opaque_cubes  # local alias for tight AO lookup loop

        def ao_py(x: int, y: int, z: int) -> int:
            ny = y + 1
            xm = (x - 1, ny, z) in oc
            xp = (x + 1, ny, z) in oc
            zm = (x, ny, z - 1) in oc
            zp = (x, ny, z + 1) in oc
            a0 = _vertex_ao(xm, zp, (x - 1, ny, z + 1) in oc)
            a1 = _vertex_ao(xp, zp, (x + 1, ny, z + 1) in oc)
            a2 = _vertex_ao(xp, zm, (x + 1, ny, z - 1) in oc)
            a3 = _vertex_ao(xm, zm, (x - 1, ny, z - 1) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        def ao_ny(x: int, y: int, z: int) -> int:
            ny = y - 1
            xm = (x - 1, ny, z) in oc
            xp = (x + 1, ny, z) in oc
            zm = (x, ny, z - 1) in oc
            zp = (x, ny, z + 1) in oc
            a0 = _vertex_ao(xm, zm, (x - 1, ny, z - 1) in oc)
            a1 = _vertex_ao(xp, zm, (x + 1, ny, z - 1) in oc)
            a2 = _vertex_ao(xp, zp, (x + 1, ny, z + 1) in oc)
            a3 = _vertex_ao(xm, zp, (x - 1, ny, z + 1) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        def ao_px(x: int, y: int, z: int) -> int:
            nx = x + 1
            zm = (nx, y, z - 1) in oc
            zp = (nx, y, z + 1) in oc
            ym = (nx, y - 1, z) in oc
            yp = (nx, y + 1, z) in oc
            a0 = _vertex_ao(zp, ym, (nx, y - 1, z + 1) in oc)
            a1 = _vertex_ao(zm, ym, (nx, y - 1, z - 1) in oc)
            a2 = _vertex_ao(zm, yp, (nx, y + 1, z - 1) in oc)
            a3 = _vertex_ao(zp, yp, (nx, y + 1, z + 1) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        def ao_nx(x: int, y: int, z: int) -> int:
            nx = x - 1
            zm = (nx, y, z - 1) in oc
            zp = (nx, y, z + 1) in oc
            ym = (nx, y - 1, z) in oc
            yp = (nx, y + 1, z) in oc
            a0 = _vertex_ao(zm, ym, (nx, y - 1, z - 1) in oc)
            a1 = _vertex_ao(zp, ym, (nx, y - 1, z + 1) in oc)
            a2 = _vertex_ao(zp, yp, (nx, y + 1, z + 1) in oc)
            a3 = _vertex_ao(zm, yp, (nx, y + 1, z - 1) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        def ao_pz(x: int, y: int, z: int) -> int:
            nz = z + 1
            xm = (x - 1, y, nz) in oc
            xp = (x + 1, y, nz) in oc
            ym = (x, y - 1, nz) in oc
            yp = (x, y + 1, nz) in oc
            a0 = _vertex_ao(xm, ym, (x - 1, y - 1, nz) in oc)
            a1 = _vertex_ao(xp, ym, (x + 1, y - 1, nz) in oc)
            a2 = _vertex_ao(xp, yp, (x + 1, y + 1, nz) in oc)
            a3 = _vertex_ao(xm, yp, (x - 1, y + 1, nz) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        def ao_nz(x: int, y: int, z: int) -> int:
            nz = z - 1
            xm = (x - 1, y, nz) in oc
            xp = (x + 1, y, nz) in oc
            ym = (x, y - 1, nz) in oc
            yp = (x, y + 1, nz) in oc
            a0 = _vertex_ao(xp, ym, (x + 1, y - 1, nz) in oc)
            a1 = _vertex_ao(xm, ym, (x - 1, y - 1, nz) in oc)
            a2 = _vertex_ao(xm, yp, (x - 1, y + 1, nz) in oc)
            a3 = _vertex_ao(xp, yp, (x + 1, y + 1, nz) in oc)
            return a0 | (a1 << 2) | (a2 << 4) | (a3 << 6)

        # Step 1: Face-level culling -> store packed key (pidx << 8) | ao_key
        slices: List[Dict[int, Dict[Tuple[int, int], int]]] = [defaultdict(dict) for _ in range(6)]
        exposed_faces = 0

        for (x, y, z), pidx in oc.items():
            p_hi = pidx << 8
            if (x, y + 1, z) not in oc:
                slices[0][y][(x, z)] = p_hi | ao_py(x, y, z)
                exposed_faces += 1
            if y > 0 and (x, y - 1, z) not in oc:
                slices[1][y][(x, z)] = p_hi | ao_ny(x, y, z)
                exposed_faces += 1
            if (x + 1, y, z) not in oc:
                slices[2][x][(z, y)] = p_hi | ao_px(x, y, z)
                exposed_faces += 1
            if (x - 1, y, z) not in oc:
                slices[3][x][(z, y)] = p_hi | ao_nx(x, y, z)
                exposed_faces += 1
            if (x, y, z + 1) not in oc:
                slices[4][z][(x, y)] = p_hi | ao_pz(x, y, z)
                exposed_faces += 1
            if (x, y, z - 1) not in oc:
                slices[5][z][(x, y)] = p_hi | ao_nz(x, y, z)
                exposed_faces += 1

        # Transparent full cubes (water, glass, leaves, bougainvillea) — zero AO darkening
        for (x, y, z), pidx in trans_cubes.items():
            p_hi = pidx << 8
            if (x, y + 1, z) not in oc and trans_cubes.get((x, y + 1, z)) != pidx:
                slices[0][y][(x, z)] = p_hi
                exposed_faces += 1
            if y > 0 and (x, y - 1, z) not in oc and trans_cubes.get((x, y - 1, z)) != pidx:
                slices[1][y][(x, z)] = p_hi
                exposed_faces += 1
            if (x + 1, y, z) not in oc and trans_cubes.get((x + 1, y, z)) != pidx:
                slices[2][x][(z, y)] = p_hi
                exposed_faces += 1
            if (x - 1, y, z) not in oc and trans_cubes.get((x - 1, y, z)) != pidx:
                slices[3][x][(z, y)] = p_hi
                exposed_faces += 1
            if (x, y, z + 1) not in oc and trans_cubes.get((x, y, z + 1)) != pidx:
                slices[4][z][(x, y)] = p_hi
                exposed_faces += 1
            if (x, y, z - 1) not in oc and trans_cubes.get((x, y, z - 1)) != pidx:
                slices[5][z][(x, y)] = p_hi
                exposed_faces += 1

        # Step 2: 2D Greedy Meshing matching both (pidx, ao_key)
        quads_by_group: Dict[Tuple[int, int], List[Tuple[int, int, int, int, int, int]]] = defaultdict(list)
        total_quads = 0

        for d in range(6):
            for s_coord, cell_map in slices[d].items():
                remaining = dict(cell_map)
                by_v: Dict[int, List[int]] = defaultdict(list)
                for (u, v) in remaining:
                    by_v[v].append(u)
                for v in sorted(by_v.keys()):
                    for u in sorted(by_v[v]):
                        cell_key = remaining.get((u, v))
                        if cell_key is None:
                            continue
                        w = 1
                        while w < 255 and remaining.get((u + w, v)) == cell_key:
                            w += 1
                        h = 1
                        while h < 255:
                            nv = v + h
                            ok = True
                            for du in range(w):
                                if remaining.get((u + du, nv)) != cell_key:
                                    ok = False
                                    break
                            if not ok:
                                break
                            h += 1
                        for dv in range(h):
                            nv = v + dv
                            for du in range(w):
                                del remaining[(u + du, nv)]
                        pidx = cell_key >> 8
                        ao_key = cell_key & 0xFF
                        quads_by_group[(pidx, d)].append((s_coord, u, v, w, h, ao_key))
                        total_quads += 1

        # Merge explicit lantern_positions with placed Tier 1 lantern blocks (zero PointLight cost!)
        lantern_sprites: List[List[float]] = list(self.lantern_positions)
        seen_l = {(int(round(lp[0])), int(round(lp[1])), int(round(lp[2]))) for lp in lantern_sprites}
        for lx, ly, lz in lantern_candidates:
            if (lx, ly, lz) not in seen_l:
                seen_l.add((lx, ly, lz))
                lantern_sprites.append([lx + 0.5, ly + 0.5, lz + 0.5, 255, 198, 96, 2.8, 0.0])

        palette = []
        for bname in used_names:
            d_def = BLOCK_DEFS[bname]
            palette.append(
                {
                    "id": bname,
                    "color": list(d_def["color"]),
                    "shape": d_def.get("shape", "cube"),
                    "transparent": bool(d_def.get("transparent", False)),
                    "emissive": bool(d_def.get("emissive", False)),
                }
            )

        # Pack greedy quads: <HHHBBB (9 bytes each: slice, u, v, w, h, ao_key)
        quad_groups_meta = []
        quad_chunks = []
        for (pidx, d) in sorted(quads_by_group.keys()):
            qlist = quads_by_group[(pidx, d)]
            qlist.sort()
            quad_groups_meta.append([pidx, d, len(qlist)])
            buf = bytearray(len(qlist) * 9)
            off = 0
            for s_coord, u, v, w, h, ao_key in qlist:
                struct.pack_into("<HHHBBB", buf, off, s_coord, u, v, w, h, ao_key)
                off += 9
            quad_chunks.append(bytes(buf))

        non_cubes.sort(key=lambda t: (t[3], t[4], t[1], t[0], t[2]))
        nc_buf = bytearray(len(non_cubes) * 9)
        off = 0
        for x, y, z, pidx, sh_id, facing in non_cubes:
            struct.pack_into("<HHHBBB", nc_buf, off, x, y, z, pidx, sh_id, facing)
            off += 9

        stats = {
            "rawBlocks": len(self.blocks),
            "opaqueCubes": len(oc),
            "transCubes": len(trans_cubes),
            "exposedFaces": exposed_faces,
            "greedyQuads": total_quads,
            "nonCubes": len(non_cubes),
            "lanternSprites": len(lantern_sprites),
        }

        header_obj = {
            "v": 12,
            "title": title,
            "description": description,
            "size": [self.width, self.height, self.depth],
            "horizon": self.horizon,
            "seaLevel": self.sea_level,
            "cameraPos": self.camera_pos,
            "cameraTarget": self.camera_target,
            "worldExpansion": self.world_expansion,
            "harborSpec": self.harbor_spec,
            "animatedProps": self.animated_props,
            "lanternPositions": lantern_sprites,
            "flyoverWaypoints": self.flyover_waypoints,
            "cameraBookmarks": self.camera_bookmarks,
            "palette": palette,
            "shapes": SHAPES,
            "quadGroups": quad_groups_meta,
            "nonCubeCount": len(non_cubes),
            "stats": stats,
        }
        header_bytes = json.dumps(header_obj, separators=(",", ":")).encode("utf-8")

        binary_payload = b"".join(
            [
                b"MCAB",
                struct.pack("<I", len(header_bytes)),
                header_bytes,
                *quad_chunks,
                bytes(nc_buf),
            ]
        )
        return binary_payload, stats

    def export_html(
        self,
        path: str,
        title: Optional[str] = None,
        description: str = "",
    ) -> str:
        binary_bytes, _stats = self.build_binary_payload(
            title=title or "Minecraft Structure",
            description=description,
        )
        return export_html_from_binary(binary_bytes, path, title=title)
