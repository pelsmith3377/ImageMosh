# ImageMosh

A local Windows desktop real-time image-moshing, glitch, and psychedelic feedback toy powered by **ModernGL** (GLSL 3.30 fragment shaders) and **PySide6**.

## Core Capabilities

- **Drag-and-Drop Image Loader**: Drop any `.png`, `.jpg`, `.jpeg`, `.bmp`, or `.webp` directly onto the canvas (or click **Load Image**). Launches immediately with a built-in synthwave test pattern.
- **60fps Ping-Pong Feedback Engine**: Float16 ping-pong FBO feedback loop with a **Feedback Mix** slider (`0.0` anchored to original ↔ `1.0` full runaway melt) and **Play / Pause / Reset** transport controls.
- **Interactive Canvas Brush**: Left-click and drag directly on the canvas to inject a live polar swirl and directional smudge force into the feedback buffer (configurable Radius, Smudge Force, and Swirl Twist).
- **Categorized 4-Tab Inspector**: Organizes all 15 stackable shader effects into **Glitch**, **Geometry**, **Color**, and **Atmos** tabs with live active-effect count badges.
- **Smart Randomize & Mutate**:
  - **Randomize** selects 2–3 complementary effects across categories with feedback-safe, non-muddy parameter ranges.
  - **Mutate** smoothly evolves the current active stack.
- **Backwards-Compatible JSON Presets (`./Configs/`)**: Save and load presets in `./Configs/`. Older presets automatically default newer effects to disabled.
- **WYSIWYG Export (`./Output/`)**:
  - **Snapshot (PNG)** with guaranteed unique filenames.
  - **Record (MP4)** capturing 60fps H.264 (`yuv420p`, `+faststart`) via FFmpeg (with automatic OpenCV fallback) on a background thread so playback stays smooth.

## Modular Shader Stack (15 Effects in `./Shaders/`)

### Glitch
- **Macroblock Glitch** (`macroblock_glitch.frag`): Multi-scale blocky UV offsets, tile repeats, and per-block hue shift / invert.
- **Scanline Echo** (`scanline_echo.frag`): Horizontal slice tearing with ghosted multi-tap trails.
- **Pixel Melt** (`pixel_melt.frag`): Directional luminance-driven smearing and viscous streaks.

### Geometry & Warp
- **Liquid Vortex** (`liquid_vortex.frag`): Polar swirl combined with animated 2D simplex curl-noise flow.
- **Droste Tunnel** (`droste_tunnel.frag`): Recursive self-similar log-polar conformal zoom and spiral tunnel.
- **Singularity** (`singularity.frag`): Wandering gravitational black hole with lensing pull, glowing photon ring, event horizon, and accretion swirl.
- **Mandala / Kaleidoscope** (`mandala.frag`): Radial mirror symmetry (3–16 segments) with drifting rotation and zoom.
- **Ink Flow** (`ink_flow.frag`): 2-octave FBM curl-noise RK2 fluid advection that drags pixels like ink in water.
- **Hex / Voronoi Mosaic** (`hex_voronoi_mosaic.frag`): Hexagonal-to-Voronoi cellular tiling warped by an animated flow field with cell edge accents.

### Color & Surface *(feedback-safe, energy-balanced)*
- **Oil Slick** (`oil_slick.frag`): Iridescent thin-film interference mapping luminance and local gradients into shifting rainbow soap-bubble / oil-sheen colors.
- **Liquid Chrome** (`liquid_chrome.frag`): Molten reflective mercury shading from Sobel-derived surface normals, dual specular lights, Fresnel rim, and studio reflections.
- **Topographic** (`topographic.frag`): Animated glowing rainbow luminance elevation contour lines.
- **Neon Contour** (`neon_contour.frag`): Sobel edge detection redrawn as glowing, hue-cycling neon tubing.

### Atmosphere & Growth
- **Reaction Bloom** (`reaction_bloom.frag`): Laplacian activator/inhibitor reaction-diffusion growth creeping outward from bright regions inside the feedback buffer.
- **Caustics** (`caustics.frag`): Animated shimmering underwater light interference with gradient-driven refraction.

### Post-Processing Pass
- Multi-pass half-resolution separable **Bloom / Glow** (`bloom_extract.frag`, `bloom_blur.frag`)
- Radial **RGB Chromatic Aberration**
- **Hue Shift**, **Hue Cycle**, and **Saturation Boost**
- **Blend Mode** selector (`Normal`, `Screen`, `Difference`, `Add`) with adjustable blend opacity (`post_process.frag`)

## Starter Presets (`./Configs/`)

- `liquid_dream.json` — Liquid Vortex + Pixel Melt + Screen bloom
- `macroblock_vhs.json` — Macroblock Glitch + Scanline Echo + chromatic aberration
- `neon_melt.json` — Pixel Melt + Liquid Vortex + Add glow
- `voronoi_prism.json` — Hex / Voronoi Mosaic + Liquid Vortex + Difference blend
- `iridescent_singularity.json` — Singularity + Oil Slick + Ink Flow
- `chrome_droste.json` — Droste Tunnel + Liquid Chrome
- `reaction_neon.json` — Reaction Bloom + Neon Contour + Ink Flow
- `caustic_mandala.json` — Mandala / Kaleidoscope + Caustics + Topographic

## Setup & Running

```powershell
pip install -r requirements.txt
python main.py
```

*(FFmpeg on `PATH` is recommended for H.264 MP4 recording; OpenCV `mp4v` is used automatically as a fallback.)*

## Shortcuts

- `Space` — Play / Pause
- `R` — Reset feedback buffer to original image
- `S` — Save PNG snapshot to `./Output/`
- `Left-Click + Drag` — Live swirl / smudge brush on canvas
