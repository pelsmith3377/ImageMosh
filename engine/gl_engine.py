from __future__ import annotations

from pathlib import Path
from typing import Dict, Optional, Tuple

import moderngl
import numpy as np
from PIL import Image

from .params import BLEND_MODES, MoshParams


class ImageMoshEngine:
    """ModernGL 60fps ping-pong feedback and modular GLSL shader pipeline."""

    MAX_DIM = 1600

    def __init__(self, ctx: moderngl.Context, shaders_dir: Path) -> None:
        self.ctx = ctx
        self.shaders_dir = shaders_dir

        self.sim_width = 1024
        self.sim_height = 768
        self.time = 0.0

        self.programs: Dict[str, moderngl.Program] = {}
        self.vaos: Dict[str, moderngl.VertexArray] = {}

        # Textures and FBOs
        self.source_tex: Optional[moderngl.Texture] = None
        self.ping_tex: Optional[moderngl.Texture] = None
        self.pong_tex: Optional[moderngl.Texture] = None
        self.ping_fbo: Optional[moderngl.Framebuffer] = None
        self.pong_fbo: Optional[moderngl.Framebuffer] = None

        self.scratch_a_tex: Optional[moderngl.Texture] = None
        self.scratch_b_tex: Optional[moderngl.Texture] = None
        self.scratch_a_fbo: Optional[moderngl.Framebuffer] = None
        self.scratch_b_fbo: Optional[moderngl.Framebuffer] = None

        self.bloom_a_tex: Optional[moderngl.Texture] = None
        self.bloom_b_tex: Optional[moderngl.Texture] = None
        self.bloom_a_fbo: Optional[moderngl.Framebuffer] = None
        self.bloom_b_fbo: Optional[moderngl.Framebuffer] = None

        self.final_tex: Optional[moderngl.Texture] = None
        self.final_fbo: Optional[moderngl.Framebuffer] = None

        # Brush state (normalized UV space)
        self.brush_pos = (0.5, 0.5)
        self.brush_delta = (0.0, 0.0)
        self.brush_active = 0.0
        self._brush_dragging = False

        self._load_shaders()
        self.load_default_pattern()

    def _read_shader(self, filename: str) -> str:
        path = self.shaders_dir / filename
        if not path.exists():
            raise FileNotFoundError(f"Missing shader file: {path}")
        return path.read_text(encoding="utf-8")

    def _load_shaders(self) -> None:
        vert_src = self._read_shader("fullscreen.vert")
        shader_map = {
            "feedback_mix": "feedback_mix.frag",
            "brush_force": "brush_force.frag",
            "macroblock": "macroblock_glitch.frag",
            "liquid_vortex": "liquid_vortex.frag",
            "scanline_echo": "scanline_echo.frag",
            "pixel_melt": "pixel_melt.frag",
            "hex_voronoi": "hex_voronoi_mosaic.frag",
            "droste_tunnel": "droste_tunnel.frag",
            "singularity": "singularity.frag",
            "mandala": "mandala.frag",
            "ink_flow": "ink_flow.frag",
            "oil_slick": "oil_slick.frag",
            "liquid_chrome": "liquid_chrome.frag",
            "topographic": "topographic.frag",
            "neon_contour": "neon_contour.frag",
            "reaction_bloom": "reaction_bloom.frag",
            "caustics": "caustics.frag",
            "bloom_extract": "bloom_extract.frag",
            "bloom_blur": "bloom_blur.frag",
            "post_process": "post_process.frag",
            "display": "display.frag",
        }
        for name, frag_file in shader_map.items():
            frag_src = self._read_shader(frag_file)
            prog = self.ctx.program(vertex_shader=vert_src, fragment_shader=frag_src)
            self.programs[name] = prog
            self.vaos[name] = self.ctx.vertex_array(prog, [])

    def _release_buffers(self) -> None:
        for obj in (
            self.source_tex,
            self.ping_tex,
            self.pong_tex,
            self.ping_fbo,
            self.pong_fbo,
            self.scratch_a_tex,
            self.scratch_b_tex,
            self.scratch_a_fbo,
            self.scratch_b_fbo,
            self.bloom_a_tex,
            self.bloom_b_tex,
            self.bloom_a_fbo,
            self.bloom_b_fbo,
            self.final_tex,
            self.final_fbo,
        ):
            if obj is not None:
                obj.release()

    def _allocate_buffers(self, width: int, height: int, rgba_bytes: bytes) -> None:
        self._release_buffers()
        self.sim_width = width
        self.sim_height = height

        def _make_tex(w: int, h: int, dtype: str = "f2", data: Optional[bytes] = None):
            tex = self.ctx.texture((w, h), 4, data=data, dtype=dtype)
            tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
            tex.repeat_x = False
            tex.repeat_y = False
            return tex

        self.source_tex = _make_tex(width, height, dtype="f1", data=rgba_bytes)

        # Use float16 feedback buffers to prevent 8-bit quantization banding during slow melts
        self.ping_tex = _make_tex(width, height, dtype="f2")
        self.pong_tex = _make_tex(width, height, dtype="f2")
        self.ping_fbo = self.ctx.framebuffer(color_attachments=[self.ping_tex])
        self.pong_fbo = self.ctx.framebuffer(color_attachments=[self.pong_tex])

        self.scratch_a_tex = _make_tex(width, height, dtype="f2")
        self.scratch_b_tex = _make_tex(width, height, dtype="f2")
        self.scratch_a_fbo = self.ctx.framebuffer(color_attachments=[self.scratch_a_tex])
        self.scratch_b_fbo = self.ctx.framebuffer(color_attachments=[self.scratch_b_tex])

        bw = max(32, width // 2)
        bh = max(32, height // 2)
        self.bloom_a_tex = _make_tex(bw, bh, dtype="f2")
        self.bloom_b_tex = _make_tex(bw, bh, dtype="f2")
        self.bloom_a_fbo = self.ctx.framebuffer(color_attachments=[self.bloom_a_tex])
        self.bloom_b_fbo = self.ctx.framebuffer(color_attachments=[self.bloom_b_tex])

        # Final output in RGBA8 for fast WYSIWYG readback to PNG/MP4 and display
        self.final_tex = _make_tex(width, height, dtype="f1")
        self.final_fbo = self.ctx.framebuffer(color_attachments=[self.final_tex])

        self.reset_feedback()

    def load_image_file(self, path: Path) -> Tuple[int, int]:
        img = Image.open(path).convert("RGBA")
        w, h = img.size
        # Downscale huge images smoothly so 60fps feedback stays buttery smooth
        longest = max(w, h)
        if longest > self.MAX_DIM:
            scale = self.MAX_DIM / float(longest)
            w = int(round(w * scale))
            h = int(round(h * scale))
            img = img.resize((w, h), Image.Resampling.LANCZOS)

        # Enforce even dimensions (min 64px) for MP4 YUV420p encoding
        w = max(64, w - (w % 2))
        h = max(64, h - (h % 2))
        if img.size != (w, h):
            img = img.resize((w, h), Image.Resampling.LANCZOS)

        # Flip vertically so OpenGL (0,0) bottom-left matches upright image
        img = img.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
        self._allocate_buffers(w, h, img.tobytes())
        return w, h

    def load_default_pattern(self) -> None:
        """Generate a rich synthwave geometric gradient so the toy works immediately on launch."""
        w, h = 1024, 768
        y, x = np.mgrid[0:h, 0:w].astype(np.float32)
        u = x / float(w)
        v = y / float(h)

        # Vibrant sunset-to-cyberpunk gradient + concentric rings + grid lines
        cx, cy = u - 0.5, (v - 0.52) * (h / float(w))
        r = np.sqrt(cx * cx + cy * cy)
        sun = np.clip((0.28 - r) * 28.0, 0.0, 1.0)

        # Background gradient
        r_ch = 0.14 + 0.72 * np.exp(-((v - 0.52) ** 2) * 8.0) + 0.12 * np.sin(u * 12.0 + v * 6.0)
        g_ch = 0.07 + 0.35 * np.exp(-((v - 0.45) ** 2) * 12.0) + 0.22 * np.cos(r * 24.0) * np.exp(-r * 2.5)
        b_ch = 0.24 + 0.62 * (1.0 - v) + 0.18 * np.sin(u * 18.0 - v * 9.0)

        # Sun disc with retro horizon slices
        stripes = ((np.sin(v * 150.0) > -0.35) | (v > 0.52)).astype(np.float32)
        sun_mask = sun * stripes
        r_ch = r_ch * (1.0 - sun_mask) + (1.0) * sun_mask
        g_ch = g_ch * (1.0 - sun_mask) + np.clip(0.25 + (v - 0.32) * 2.1, 0.0, 1.0) * sun_mask
        b_ch = b_ch * (1.0 - sun_mask) + (0.35) * sun_mask

        # Subtle neon grid on lower half
        grid_v = np.abs(np.sin(v * 90.0)) > 0.965
        grid_u = np.abs(np.sin((u - 0.5) / np.maximum(0.55 - v, 0.08) * 9.0)) > 0.96
        grid_mask = ((v < 0.44) & (grid_v | grid_u)).astype(np.float32) * 0.65
        r_ch += grid_mask * 0.2
        g_ch += grid_mask * 0.95
        b_ch += grid_mask * 1.0

        rgba = np.zeros((h, w, 4), dtype=np.uint8)
        rgba[..., 0] = np.clip(r_ch * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 1] = np.clip(g_ch * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 2] = np.clip(b_ch * 255.0, 0, 255).astype(np.uint8)
        rgba[..., 3] = 255

        # Already bottom-left oriented (v=0 at bottom)
        self._allocate_buffers(w, h, rgba.tobytes())

    def reset_feedback(self) -> None:
        """Reset ping/pong buffers back to the clean original source image."""
        if self.source_tex is None or self.ping_fbo is None or self.pong_fbo is None:
            return
        prog = self.programs["feedback_mix"]
        self.source_tex.use(location=0)
        self.source_tex.use(location=1)
        prog["u_prev"].value = 0
        prog["u_source"].value = 1
        prog["u_feedback_mix"].value = 0.0

        for fbo in (self.ping_fbo, self.pong_fbo):
            fbo.use()
            self.ctx.viewport = (0, 0, self.sim_width, self.sim_height)
            self.vaos["feedback_mix"].render(moderngl.TRIANGLES, vertices=3)

        self.time = 0.0
        self.brush_active = 0.0
        self.brush_delta = (0.0, 0.0)

    def set_brush(self, pos: Tuple[float, float], delta: Tuple[float, float], dragging: bool) -> None:
        self.brush_pos = pos
        self.brush_delta = delta
        self._brush_dragging = dragging
        if dragging:
            self.brush_active = 1.0

    def step(self, dt: float, params: MoshParams, playing: bool) -> None:
        """Run one simulation + post-processing step into self.final_fbo."""
        if self.ping_fbo is None or self.source_tex is None:
            return

        self.ctx.disable(moderngl.DEPTH_TEST)
        self.ctx.disable(moderngl.BLEND)

        if not self._brush_dragging and self.brush_active > 0.0:
            self.brush_active = max(0.0, self.brush_active - dt * 6.0)
            self.brush_delta = (self.brush_delta[0] * 0.8, self.brush_delta[1] * 0.8)

        run_feedback = playing or self.brush_active > 0.001
        if playing:
            self.time += dt

        if run_feedback:
            # 1. Feedback Mix: blend previous ping frame with original anchor image
            # If paused and only brushing, hold 100% previous frame so brush strokes stick
            eff_mix = params.feedback_mix if playing else 1.0
            self.scratch_a_fbo.use()
            self.ctx.viewport = (0, 0, self.sim_width, self.sim_height)
            self.ping_tex.use(location=0)
            self.source_tex.use(location=1)
            prog = self.programs["feedback_mix"]
            prog["u_prev"].value = 0
            prog["u_source"].value = 1
            prog["u_feedback_mix"].value = float(eff_mix)
            self.vaos["feedback_mix"].render(moderngl.TRIANGLES, vertices=3)

            read_tex = self.scratch_a_tex
            write_fbo = self.scratch_b_fbo
            write_tex = self.scratch_b_tex

            def _swap():
                nonlocal read_tex, write_fbo, write_tex
                if read_tex is self.scratch_a_tex:
                    read_tex = self.scratch_b_tex
                    write_fbo = self.scratch_a_fbo
                    write_tex = self.scratch_a_tex
                else:
                    read_tex = self.scratch_a_tex
                    write_fbo = self.scratch_b_fbo
                    write_tex = self.scratch_b_tex

            # 2. Interactive left-click drag live swirl/smudge brush
            if self.brush_active > 0.001:
                write_fbo.use()
                read_tex.use(location=0)
                bp = self.programs["brush_force"]
                bp["u_tex"].value = 0
                bp["u_resolution"].value = (float(self.sim_width), float(self.sim_height))
                bp["u_brush_pos"].value = self.brush_pos
                bp["u_brush_delta"].value = self.brush_delta
                bp["u_brush_active"].value = float(self.brush_active)
                bp["u_brush_radius"].value = float(params.brush.radius)
                bp["u_brush_strength"].value = float(params.brush.strength)
                bp["u_brush_swirl"].value = float(params.brush.swirl)
                self.vaos["brush_force"].render(moderngl.TRIANGLES, vertices=3)
                _swap()
                # Reset per-frame delta once consumed
                self.brush_delta = (0.0, 0.0)

            # 3. Modular stacked shader effects (only when playing)
            if playing:
                res = (float(self.sim_width), float(self.sim_height))

                if params.macroblock.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["macroblock"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_intensity"].value = float(params.macroblock.intensity)
                    p["u_block_size"].value = float(params.macroblock.block_size)
                    p["u_repeat_prob"].value = float(params.macroblock.repeat_prob)
                    p["u_color_glitch"].value = float(params.macroblock.color_glitch)
                    p["u_speed"].value = float(params.macroblock.speed)
                    self.vaos["macroblock"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.liquid_vortex.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["liquid_vortex"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_swirl"].value = float(params.liquid_vortex.swirl)
                    p["u_flow_amp"].value = float(params.liquid_vortex.flow_amp)
                    p["u_noise_scale"].value = float(params.liquid_vortex.noise_scale)
                    p["u_speed"].value = float(params.liquid_vortex.speed)
                    self.vaos["liquid_vortex"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.scanline_echo.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["scanline_echo"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_tear"].value = float(params.scanline_echo.tear)
                    p["u_echo"].value = float(params.scanline_echo.echo)
                    p["u_slices"].value = float(params.scanline_echo.slices)
                    p["u_speed"].value = float(params.scanline_echo.speed)
                    self.vaos["scanline_echo"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.pixel_melt.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["pixel_melt"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_strength"].value = float(params.pixel_melt.strength)
                    p["u_angle"].value = float(params.pixel_melt.angle)
                    p["u_threshold"].value = float(params.pixel_melt.threshold)
                    p["u_streak"].value = float(params.pixel_melt.streak)
                    self.vaos["pixel_melt"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.hex_voronoi.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["hex_voronoi"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_scale"].value = float(params.hex_voronoi.scale)
                    p["u_jitter"].value = float(params.hex_voronoi.jitter)
                    p["u_flow_warp"].value = float(params.hex_voronoi.flow_warp)
                    p["u_edge_glow"].value = float(params.hex_voronoi.edge_glow)
                    p["u_mix"].value = float(params.hex_voronoi.mix)
                    self.vaos["hex_voronoi"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                # --- New Geometry & Warp Shaders ---
                if params.droste_tunnel.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["droste_tunnel"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_zoom_speed"].value = float(params.droste_tunnel.zoom_speed)
                    p["u_spiral_twist"].value = float(params.droste_tunnel.spiral_twist)
                    p["u_repeat_scale"].value = float(params.droste_tunnel.repeat_scale)
                    self.vaos["droste_tunnel"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.singularity.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["singularity"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_gravity"].value = float(params.singularity.gravity)
                    p["u_swirl"].value = float(params.singularity.swirl)
                    p["u_wander_speed"].value = float(params.singularity.wander_speed)
                    self.vaos["singularity"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.mandala.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["mandala"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_segments"].value = float(params.mandala.segments)
                    p["u_rot_speed"].value = float(params.mandala.rot_speed)
                    p["u_zoom"].value = float(params.mandala.zoom)
                    self.vaos["mandala"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.ink_flow.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["ink_flow"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_flow_strength"].value = float(params.ink_flow.flow_strength)
                    p["u_curl_scale"].value = float(params.ink_flow.curl_scale)
                    p["u_speed"].value = float(params.ink_flow.speed)
                    self.vaos["ink_flow"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                # --- New Atmosphere & Growth Shaders ---
                if params.reaction_bloom.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["reaction_bloom"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_growth_rate"].value = float(params.reaction_bloom.growth_rate)
                    p["u_threshold"].value = float(params.reaction_bloom.threshold)
                    p["u_organic_scale"].value = float(params.reaction_bloom.organic_scale)
                    self.vaos["reaction_bloom"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.caustics.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["caustics"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_intensity"].value = float(params.caustics.intensity)
                    p["u_scale"].value = float(params.caustics.scale)
                    p["u_speed"].value = float(params.caustics.speed)
                    self.vaos["caustics"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                # --- New Color & Surface Shaders ---
                if params.oil_slick.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["oil_slick"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_intensity"].value = float(params.oil_slick.intensity)
                    p["u_thickness"].value = float(params.oil_slick.thickness)
                    p["u_color_speed"].value = float(params.oil_slick.color_speed)
                    self.vaos["oil_slick"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.liquid_chrome.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["liquid_chrome"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_metallic_mix"].value = float(params.liquid_chrome.metallic_mix)
                    p["u_relief"].value = float(params.liquid_chrome.relief)
                    p["u_shininess"].value = float(params.liquid_chrome.shininess)
                    self.vaos["liquid_chrome"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.topographic.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["topographic"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_bands"].value = float(params.topographic.bands)
                    p["u_line_width"].value = float(params.topographic.line_width)
                    p["u_scroll_speed"].value = float(params.topographic.scroll_speed)
                    self.vaos["topographic"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

                if params.neon_contour.enabled:
                    write_fbo.use()
                    read_tex.use(location=0)
                    p = self.programs["neon_contour"]
                    p["u_tex"].value = 0
                    p["u_resolution"].value = res
                    p["u_time"].value = self.time
                    p["u_sensitivity"].value = float(params.neon_contour.sensitivity)
                    p["u_glow"].value = float(params.neon_contour.glow)
                    p["u_hue_speed"].value = float(params.neon_contour.hue_speed)
                    self.vaos["neon_contour"].render(moderngl.TRIANGLES, vertices=3)
                    _swap()

            # 4. Commit result into pong_fbo, then swap ping <-> pong
            self.pong_fbo.use()
            read_tex.use(location=0)
            self.source_tex.use(location=1)
            cp = self.programs["feedback_mix"]
            cp["u_prev"].value = 0
            cp["u_source"].value = 1
            cp["u_feedback_mix"].value = 1.0
            self.vaos["feedback_mix"].render(moderngl.TRIANGLES, vertices=3)

            self.ping_tex, self.pong_tex = self.pong_tex, self.ping_tex
            self.ping_fbo, self.pong_fbo = self.pong_fbo, self.ping_fbo

        # 5. Post-processing pass (runs even when paused for live look-dev)
        if params.post.bloom_amount > 0.001:
            bw, bh = self.bloom_a_tex.size

            self.bloom_a_fbo.use()
            self.ctx.viewport = (0, 0, bw, bh)
            self.ping_tex.use(location=0)
            be = self.programs["bloom_extract"]
            be["u_tex"].value = 0
            be["u_threshold"].value = float(params.post.bloom_threshold)
            self.vaos["bloom_extract"].render(moderngl.TRIANGLES, vertices=3)

            # 2 iterations of separable Gaussian blur for wide, creamy glow
            bb = self.programs["bloom_blur"]
            bb["u_tex"].value = 0
            for _ in range(2):
                self.bloom_b_fbo.use()
                self.ctx.viewport = (0, 0, bw, bh)
                self.bloom_a_tex.use(location=0)
                bb["u_direction"].value = (1.0 / bw, 0.0)
                self.vaos["bloom_blur"].render(moderngl.TRIANGLES, vertices=3)

                self.bloom_a_fbo.use()
                self.ctx.viewport = (0, 0, bw, bh)
                self.bloom_b_tex.use(location=0)
                bb["u_direction"].value = (0.0, 1.0 / bh)
                self.vaos["bloom_blur"].render(moderngl.TRIANGLES, vertices=3)

        self.final_fbo.use()
        self.ctx.viewport = (0, 0, self.sim_width, self.sim_height)
        self.ping_tex.use(location=0)
        self.source_tex.use(location=1)
        self.bloom_a_tex.use(location=2)
        pp = self.programs["post_process"]
        pp["u_tex"].value = 0
        pp["u_source"].value = 1
        pp["u_bloom"].value = 2
        pp["u_time"].value = self.time
        pp["u_bloom_amount"].value = float(params.post.bloom_amount)
        pp["u_chromatic"].value = float(params.post.chromatic)
        pp["u_hue_shift"].value = float(params.post.hue_shift)
        pp["u_hue_cycle"].value = float(params.post.hue_cycle)
        pp["u_saturation"].value = float(params.post.saturation)
        try:
            bmode = BLEND_MODES.index(params.post.blend_mode)
        except ValueError:
            bmode = 0
        pp["u_blend_mode"].value = bmode
        pp["u_blend_opacity"].value = float(params.post.blend_opacity)
        self.vaos["post_process"].render(moderngl.TRIANGLES, vertices=3)

    def compute_display_rect(self, vp_w: int, vp_h: int) -> Tuple[float, float, float, float]:
        """Compute aspect-ratio-preserving normalized rect (x, y, w, h) in viewport."""
        if vp_w <= 0 or vp_h <= 0:
            return (0.0, 0.0, 1.0, 1.0)
        vp_aspect = vp_w / float(vp_h)
        img_aspect = self.sim_width / float(max(self.sim_height, 1))
        if img_aspect > vp_aspect:
            rw = 1.0
            rh = vp_aspect / img_aspect
            rx = 0.0
            ry = (1.0 - rh) * 0.5
        else:
            rh = 1.0
            rw = img_aspect / vp_aspect
            ry = 0.0
            rx = (1.0 - rw) * 0.5
        return (rx, ry, rw, rh)

    def render_to_screen(self, target_fbo: moderngl.Framebuffer, vp_w: int, vp_h: int) -> None:
        if self.final_tex is None:
            return
        rect = self.compute_display_rect(vp_w, vp_h)
        target_fbo.use()
        self.ctx.viewport = (0, 0, vp_w, vp_h)
        self.final_tex.use(location=0)
        dp = self.programs["display"]
        dp["u_tex"].value = 0
        dp["u_rect"].value = rect
        self.vaos["display"].render(moderngl.TRIANGLES, vertices=3)

    def read_final_rgb(self) -> bytes:
        """Read back RGB8 bytes of the final post-processed frame (bottom-left origin)."""
        if self.final_fbo is None:
            return b""
        return self.final_fbo.read(components=3, alignment=1)
