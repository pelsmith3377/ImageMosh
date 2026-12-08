from __future__ import annotations

import json
import random
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Dict

BLEND_MODES = ["Normal", "Screen", "Difference", "Add"]

EFFECT_CATEGORIES = {
    "glitch": ["macroblock", "scanline_echo", "pixel_melt"],
    "geometry": [
        "liquid_vortex",
        "hex_voronoi",
        "droste_tunnel",
        "singularity",
        "mandala",
        "ink_flow",
    ],
    "color": ["oil_slick", "liquid_chrome", "topographic", "neon_contour"],
    "atmosphere": ["reaction_bloom", "caustics"],
}


@dataclass
class MacroblockParams:
    enabled: bool = False
    intensity: float = 0.35
    block_size: float = 18.0
    repeat_prob: float = 0.35
    color_glitch: float = 0.30
    speed: float = 4.5


@dataclass
class LiquidVortexParams:
    enabled: bool = True
    swirl: float = 0.45
    flow_amp: float = 0.40
    noise_scale: float = 3.2
    speed: float = 0.85


@dataclass
class ScanlineEchoParams:
    enabled: bool = False
    tear: float = 0.30
    echo: float = 0.45
    slices: float = 55.0
    speed: float = 2.2


@dataclass
class PixelMeltParams:
    enabled: bool = False
    strength: float = 0.42
    angle: float = 270.0
    threshold: float = 0.30
    streak: float = 0.45


@dataclass
class HexVoronoiParams:
    enabled: bool = False
    scale: float = 24.0
    jitter: float = 0.65
    flow_warp: float = 0.35
    edge_glow: float = 0.25
    mix: float = 0.45


# --- New Geometry & Warp Shaders ---
@dataclass
class DrosteTunnelParams:
    enabled: bool = False
    zoom_speed: float = 0.55
    spiral_twist: float = 0.65
    repeat_scale: float = 1.35


@dataclass
class SingularityParams:
    enabled: bool = False
    gravity: float = 0.65
    swirl: float = 1.15
    wander_speed: float = 0.70


@dataclass
class MandalaParams:
    enabled: bool = False
    segments: float = 8.0
    rot_speed: float = 0.45
    zoom: float = 1.0


@dataclass
class InkFlowParams:
    enabled: bool = False
    flow_strength: float = 0.65
    curl_scale: float = 3.5
    speed: float = 0.85


# --- New Color & Surface Shaders ---
@dataclass
class OilSlickParams:
    enabled: bool = False
    intensity: float = 0.55
    thickness: float = 2.4
    color_speed: float = 0.85


@dataclass
class LiquidChromeParams:
    enabled: bool = False
    metallic_mix: float = 0.65
    relief: float = 1.8
    shininess: float = 1.25


@dataclass
class TopographicParams:
    enabled: bool = False
    bands: float = 12.0
    line_width: float = 0.20
    scroll_speed: float = 0.75


@dataclass
class NeonContourParams:
    enabled: bool = False
    sensitivity: float = 2.1
    glow: float = 0.95
    hue_speed: float = 0.85


# --- New Atmosphere & Growth Shaders ---
@dataclass
class ReactionBloomParams:
    enabled: bool = False
    growth_rate: float = 0.48
    threshold: float = 0.38
    organic_scale: float = 1.5


@dataclass
class CausticsParams:
    enabled: bool = False
    intensity: float = 0.55
    scale: float = 4.2
    speed: float = 0.95


@dataclass
class PostProcessParams:
    bloom_amount: float = 0.35
    bloom_threshold: float = 0.68
    chromatic: float = 0.18
    hue_shift: float = 0.0
    hue_cycle: float = 0.08
    saturation: float = 1.15
    blend_mode: str = "Normal"
    blend_opacity: float = 0.75


@dataclass
class BrushParams:
    radius: float = 0.16
    strength: float = 1.1
    swirl: float = 1.25


@dataclass
class MoshParams:
    feedback_mix: float = 0.94
    # Existing 5 modular effects
    macroblock: MacroblockParams = field(default_factory=MacroblockParams)
    liquid_vortex: LiquidVortexParams = field(default_factory=LiquidVortexParams)
    scanline_echo: ScanlineEchoParams = field(default_factory=ScanlineEchoParams)
    pixel_melt: PixelMeltParams = field(default_factory=PixelMeltParams)
    hex_voronoi: HexVoronoiParams = field(default_factory=HexVoronoiParams)
    # New 10 modular effects (all disabled by default for backwards compatibility)
    droste_tunnel: DrosteTunnelParams = field(default_factory=DrosteTunnelParams)
    singularity: SingularityParams = field(default_factory=SingularityParams)
    mandala: MandalaParams = field(default_factory=MandalaParams)
    ink_flow: InkFlowParams = field(default_factory=InkFlowParams)
    oil_slick: OilSlickParams = field(default_factory=OilSlickParams)
    liquid_chrome: LiquidChromeParams = field(default_factory=LiquidChromeParams)
    topographic: TopographicParams = field(default_factory=TopographicParams)
    neon_contour: NeonContourParams = field(default_factory=NeonContourParams)
    reaction_bloom: ReactionBloomParams = field(default_factory=ReactionBloomParams)
    caustics: CausticsParams = field(default_factory=CausticsParams)
    # Post-processing & brush
    post: PostProcessParams = field(default_factory=PostProcessParams)
    brush: BrushParams = field(default_factory=BrushParams)

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "MoshParams":
        def _load_dc(dc_cls, sub: Any):
            if not isinstance(sub, dict):
                return dc_cls()
            valid = {f: sub[f] for f in dc_cls.__dataclass_fields__ if f in sub}
            return dc_cls(**valid)

        p = cls(
            feedback_mix=float(data.get("feedback_mix", 0.94)),
            macroblock=_load_dc(MacroblockParams, data.get("macroblock")),
            liquid_vortex=_load_dc(LiquidVortexParams, data.get("liquid_vortex")),
            scanline_echo=_load_dc(ScanlineEchoParams, data.get("scanline_echo")),
            pixel_melt=_load_dc(PixelMeltParams, data.get("pixel_melt")),
            hex_voronoi=_load_dc(HexVoronoiParams, data.get("hex_voronoi")),
            droste_tunnel=_load_dc(DrosteTunnelParams, data.get("droste_tunnel")),
            singularity=_load_dc(SingularityParams, data.get("singularity")),
            mandala=_load_dc(MandalaParams, data.get("mandala")),
            ink_flow=_load_dc(InkFlowParams, data.get("ink_flow")),
            oil_slick=_load_dc(OilSlickParams, data.get("oil_slick")),
            liquid_chrome=_load_dc(LiquidChromeParams, data.get("liquid_chrome")),
            topographic=_load_dc(TopographicParams, data.get("topographic")),
            neon_contour=_load_dc(NeonContourParams, data.get("neon_contour")),
            reaction_bloom=_load_dc(ReactionBloomParams, data.get("reaction_bloom")),
            caustics=_load_dc(CausticsParams, data.get("caustics")),
            post=_load_dc(PostProcessParams, data.get("post")),
            brush=_load_dc(BrushParams, data.get("brush")),
        )
        if p.post.blend_mode not in BLEND_MODES:
            p.post.blend_mode = "Normal"
        p.feedback_mix = max(0.0, min(1.0, p.feedback_mix))
        return p

    def save_json(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)

    @classmethod
    def load_json(cls, path: Path) -> "MoshParams":
        with path.open("r", encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def all_effects(self):
        return [
            self.macroblock,
            self.liquid_vortex,
            self.scanline_echo,
            self.pixel_melt,
            self.hex_voronoi,
            self.droste_tunnel,
            self.singularity,
            self.mandala,
            self.ink_flow,
            self.oil_slick,
            self.liquid_chrome,
            self.topographic,
            self.neon_contour,
            self.reaction_bloom,
            self.caustics,
        ]

    @classmethod
    def generate_pleasing_random(cls) -> "MoshParams":
        """Pick 2-3 complementary effects across categories with non-muddy ranges."""
        p = cls()
        p.feedback_mix = round(random.uniform(0.84, 0.965), 3)

        # Pick 1 primary warp from Geometry or Glitch
        warp_cat = random.choices(["geometry", "glitch"], weights=[0.65, 0.35], k=1)[0]
        primary_warp = random.choice(EFFECT_CATEGORIES[warp_cat])

        # Pick 1 surface or atmosphere shader from Color or Atmosphere
        surface_cat = random.choices(["color", "atmosphere"], weights=[0.62, 0.38], k=1)[0]
        primary_surface = random.choice(EFFECT_CATEGORIES[surface_cat])

        active = {primary_warp, primary_surface}

        # 45% chance to add a 3rd complementary effect from one of the unused categories
        if random.random() < 0.45:
            unused_cats = [c for c in EFFECT_CATEGORIES if c not in (warp_cat, surface_cat)]
            third_cat = random.choice(unused_cats)
            third_eff = random.choice(EFFECT_CATEGORIES[third_cat])
            # Avoid stacking Droste + Mandala simultaneously (too busy)
            if not ({primary_warp, third_eff} <= {"droste_tunnel", "mandala"}):
                active.add(third_eff)

        p.macroblock = MacroblockParams(
            enabled="macroblock" in active,
            intensity=round(random.uniform(0.16, 0.52), 3),
            block_size=round(random.uniform(12.0, 36.0), 1),
            repeat_prob=round(random.uniform(0.15, 0.55), 3),
            color_glitch=round(random.uniform(0.08, 0.42), 3),
            speed=round(random.uniform(2.0, 8.0), 2),
        )
        p.liquid_vortex = LiquidVortexParams(
            enabled="liquid_vortex" in active,
            swirl=round(random.uniform(-0.95, 0.95), 3),
            flow_amp=round(random.uniform(0.22, 0.68), 3),
            noise_scale=round(random.uniform(1.8, 5.8), 2),
            speed=round(random.uniform(0.35, 1.5), 2),
        )
        p.scanline_echo = ScanlineEchoParams(
            enabled="scanline_echo" in active,
            tear=round(random.uniform(0.12, 0.46), 3),
            echo=round(random.uniform(0.22, 0.62), 3),
            slices=round(random.uniform(28.0, 110.0), 1),
            speed=round(random.uniform(1.0, 4.8), 2),
        )
        p.pixel_melt = PixelMeltParams(
            enabled="pixel_melt" in active,
            strength=round(random.uniform(0.20, 0.58), 3),
            angle=round(random.choice([270.0, 90.0, 0.0, 180.0, random.uniform(0.0, 360.0)]), 1),
            threshold=round(random.uniform(0.18, 0.52), 3),
            streak=round(random.uniform(0.20, 0.65), 3),
        )
        p.hex_voronoi = HexVoronoiParams(
            enabled="hex_voronoi" in active,
            scale=round(random.uniform(14.0, 44.0), 1),
            jitter=round(random.uniform(0.0, 1.0), 3),
            flow_warp=round(random.uniform(0.15, 0.62), 3),
            edge_glow=round(random.uniform(0.08, 0.48), 3),
            mix=round(random.uniform(0.25, 0.58), 3),
        )
        p.droste_tunnel = DrosteTunnelParams(
            enabled="droste_tunnel" in active,
            zoom_speed=round(random.uniform(0.25, 0.95) * random.choice([-1.0, 1.0]), 3),
            spiral_twist=round(random.uniform(-1.1, 1.1), 3),
            repeat_scale=round(random.uniform(0.85, 2.1), 2),
        )
        p.singularity = SingularityParams(
            enabled="singularity" in active,
            gravity=round(random.uniform(0.35, 1.05), 3),
            swirl=round(random.uniform(-1.6, 1.6), 3),
            wander_speed=round(random.uniform(0.35, 1.35), 2),
        )
        p.mandala = MandalaParams(
            enabled="mandala" in active,
            segments=float(random.choice([4, 5, 6, 8, 10, 12])),
            rot_speed=round(random.uniform(-0.85, 0.85), 3),
            zoom=round(random.uniform(0.75, 1.35), 2),
        )
        p.ink_flow = InkFlowParams(
            enabled="ink_flow" in active,
            flow_strength=round(random.uniform(0.32, 0.92), 3),
            curl_scale=round(random.uniform(2.0, 6.5), 2),
            speed=round(random.uniform(0.40, 1.45), 2),
        )
        p.oil_slick = OilSlickParams(
            enabled="oil_slick" in active,
            intensity=round(random.uniform(0.20, 0.55), 3),
            thickness=round(random.uniform(1.0, 3.4), 2),
            color_speed=round(random.uniform(0.30, 1.25), 2),
        )
        p.liquid_chrome = LiquidChromeParams(
            enabled="liquid_chrome" in active,
            metallic_mix=round(random.uniform(0.25, 0.62), 3),
            relief=round(random.uniform(0.8, 2.4), 2),
            shininess=round(random.uniform(0.65, 1.55), 2),
        )
        p.topographic = TopographicParams(
            enabled="topographic" in active,
            bands=round(random.uniform(6.0, 18.0), 1),
            line_width=round(random.uniform(0.10, 0.24), 3),
            scroll_speed=round(random.uniform(-1.2, 1.2), 2),
        )
        p.neon_contour = NeonContourParams(
            enabled="neon_contour" in active,
            sensitivity=round(random.uniform(1.0, 2.4), 2),
            glow=round(random.uniform(0.40, 0.95), 2),
            hue_speed=round(random.uniform(0.25, 1.25), 2),
        )
        p.reaction_bloom = ReactionBloomParams(
            enabled="reaction_bloom" in active,
            growth_rate=round(random.uniform(0.25, 0.62), 3),
            threshold=round(random.uniform(0.28, 0.58), 3),
            organic_scale=round(random.uniform(0.9, 2.2), 2),
        )
        p.caustics = CausticsParams(
            enabled="caustics" in active,
            intensity=round(random.uniform(0.25, 0.68), 3),
            scale=round(random.uniform(2.4, 6.8), 2),
            speed=round(random.uniform(0.40, 1.45), 2),
        )

        # Tasteful post-processing (avoid blowing out highlights with excessive bloom/Add)
        blend_choice = random.choices(
            BLEND_MODES, weights=[0.62, 0.18, 0.14, 0.06], k=1
        )[0]
        p.post = PostProcessParams(
            bloom_amount=round(random.uniform(0.12, 0.52), 3),
            bloom_threshold=round(random.uniform(0.60, 0.86), 3),
            chromatic=round(random.uniform(0.05, 0.36), 3),
            hue_shift=round(random.uniform(0.0, 1.0), 3),
            hue_cycle=round(random.choice([0.0, 0.0, random.uniform(0.04, 0.28)]), 3),
            saturation=round(random.uniform(0.95, 1.42), 3),
            blend_mode=blend_choice,
            blend_opacity=round(random.uniform(0.30, 0.65), 3),
        )
        return p

    def mutate(self, amount: float = 0.22) -> "MoshParams":
        """Create a smoothly mutated variation of the current parameters."""
        def _j(val: float, lo: float, hi: float) -> float:
            span = (hi - lo) * amount
            return round(max(lo, min(hi, val + random.uniform(-span, span))), 3)

        p = MoshParams.from_dict(self.to_dict())
        p.feedback_mix = _j(p.feedback_mix, 0.68, 0.985)

        p.macroblock.intensity = _j(p.macroblock.intensity, 0.05, 0.85)
        p.macroblock.block_size = _j(p.macroblock.block_size, 6.0, 56.0)
        p.macroblock.repeat_prob = _j(p.macroblock.repeat_prob, 0.0, 0.85)
        p.macroblock.color_glitch = _j(p.macroblock.color_glitch, 0.0, 0.80)
        p.macroblock.speed = _j(p.macroblock.speed, 0.5, 14.0)

        p.liquid_vortex.swirl = _j(p.liquid_vortex.swirl, -1.8, 1.8)
        p.liquid_vortex.flow_amp = _j(p.liquid_vortex.flow_amp, 0.05, 0.95)
        p.liquid_vortex.noise_scale = _j(p.liquid_vortex.noise_scale, 1.2, 10.0)
        p.liquid_vortex.speed = _j(p.liquid_vortex.speed, 0.1, 3.0)

        p.scanline_echo.tear = _j(p.scanline_echo.tear, 0.0, 0.85)
        p.scanline_echo.echo = _j(p.scanline_echo.echo, 0.0, 0.9)
        p.scanline_echo.slices = _j(p.scanline_echo.slices, 12.0, 160.0)
        p.scanline_echo.speed = _j(p.scanline_echo.speed, 0.2, 8.0)

        p.pixel_melt.strength = _j(p.pixel_melt.strength, 0.05, 0.85)
        p.pixel_melt.angle = round((p.pixel_melt.angle + random.uniform(-45.0, 45.0)) % 360.0, 1)
        p.pixel_melt.threshold = _j(p.pixel_melt.threshold, 0.05, 0.85)
        p.pixel_melt.streak = _j(p.pixel_melt.streak, 0.0, 0.85)

        p.hex_voronoi.scale = _j(p.hex_voronoi.scale, 8.0, 72.0)
        p.hex_voronoi.jitter = _j(p.hex_voronoi.jitter, 0.0, 1.0)
        p.hex_voronoi.flow_warp = _j(p.hex_voronoi.flow_warp, 0.0, 0.95)
        p.hex_voronoi.edge_glow = _j(p.hex_voronoi.edge_glow, 0.0, 0.85)
        p.hex_voronoi.mix = _j(p.hex_voronoi.mix, 0.1, 0.85)

        p.droste_tunnel.zoom_speed = _j(p.droste_tunnel.zoom_speed, -1.6, 1.6)
        p.droste_tunnel.spiral_twist = _j(p.droste_tunnel.spiral_twist, -1.8, 1.8)
        p.droste_tunnel.repeat_scale = _j(p.droste_tunnel.repeat_scale, 0.5, 2.8)

        p.singularity.gravity = _j(p.singularity.gravity, 0.15, 1.4)
        p.singularity.swirl = _j(p.singularity.swirl, -2.2, 2.2)
        p.singularity.wander_speed = _j(p.singularity.wander_speed, 0.1, 2.5)

        p.mandala.segments = float(max(3, min(16, int(round(p.mandala.segments + random.choice([-2, -1, 0, 1, 2]))))))
        p.mandala.rot_speed = _j(p.mandala.rot_speed, -1.5, 1.5)
        p.mandala.zoom = _j(p.mandala.zoom, 0.5, 2.0)

        p.ink_flow.flow_strength = _j(p.ink_flow.flow_strength, 0.1, 1.35)
        p.ink_flow.curl_scale = _j(p.ink_flow.curl_scale, 1.2, 10.0)
        p.ink_flow.speed = _j(p.ink_flow.speed, 0.15, 2.5)

        p.oil_slick.intensity = _j(p.oil_slick.intensity, 0.1, 0.95)
        p.oil_slick.thickness = _j(p.oil_slick.thickness, 0.6, 5.5)
        p.oil_slick.color_speed = _j(p.oil_slick.color_speed, 0.1, 2.5)

        p.liquid_chrome.metallic_mix = _j(p.liquid_chrome.metallic_mix, 0.15, 0.95)
        p.liquid_chrome.relief = _j(p.liquid_chrome.relief, 0.4, 4.5)
        p.liquid_chrome.shininess = _j(p.liquid_chrome.shininess, 0.3, 2.3)

        p.topographic.bands = _j(p.topographic.bands, 4.0, 28.0)
        p.topographic.line_width = _j(p.topographic.line_width, 0.06, 0.45)
        p.topographic.scroll_speed = _j(p.topographic.scroll_speed, -2.5, 2.5)

        p.neon_contour.sensitivity = _j(p.neon_contour.sensitivity, 0.6, 4.5)
        p.neon_contour.glow = _j(p.neon_contour.glow, 0.2, 1.8)
        p.neon_contour.hue_speed = _j(p.neon_contour.hue_speed, 0.1, 2.5)

        p.reaction_bloom.growth_rate = _j(p.reaction_bloom.growth_rate, 0.1, 0.95)
        p.reaction_bloom.threshold = _j(p.reaction_bloom.threshold, 0.12, 0.85)
        p.reaction_bloom.organic_scale = _j(p.reaction_bloom.organic_scale, 0.6, 3.2)

        p.caustics.intensity = _j(p.caustics.intensity, 0.1, 1.25)
        p.caustics.scale = _j(p.caustics.scale, 1.5, 10.0)
        p.caustics.speed = _j(p.caustics.speed, 0.2, 2.5)

        p.post.bloom_amount = _j(p.post.bloom_amount, 0.0, 1.2)
        p.post.bloom_threshold = _j(p.post.bloom_threshold, 0.35, 0.9)
        p.post.chromatic = _j(p.post.chromatic, 0.0, 0.70)
        p.post.hue_shift = round((p.post.hue_shift + random.uniform(-0.14, 0.14)) % 1.0, 3)
        p.post.saturation = _j(p.post.saturation, 0.8, 1.9)

        # Occasionally flip one effect to keep mutations lively while keeping 1-4 active
        if random.random() < 0.35:
            effs = p.all_effects()
            active_count = sum(1 for e in effs if e.enabled)
            target = random.choice(effs)
            if target.enabled and active_count > 1:
                target.enabled = False
            elif not target.enabled and active_count < 4:
                target.enabled = True

        return p
