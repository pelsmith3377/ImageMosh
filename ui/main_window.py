from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Tuple

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from engine.params import BLEND_MODES, EFFECT_CATEGORIES, MoshParams
from ui.canvas_widget import MoshCanvasWidget
from ui.controls import EffectCard, FloatSlider


class MainWindow(QMainWindow):
    """Main dark desktop window for ImageMosh."""

    TAB_SPECS: List[Tuple[str, str]] = [
        ("glitch", "Glitch"),
        ("geometry", "Geometry"),
        ("color", "Color"),
        ("atmosphere", "Atmos"),
    ]

    def __init__(self, app_root: Path) -> None:
        super().__init__()
        self.app_root = app_root
        self.shaders_dir = app_root / "Shaders"
        self.configs_dir = app_root / "Configs"
        self.output_dir = app_root / "Output"

        self.configs_dir.mkdir(parents=True, exist_ok=True)
        self.output_dir.mkdir(parents=True, exist_ok=True)

        self.params = MoshParams()
        self._sliders: Dict[str, FloatSlider] = {}
        self._cards: Dict[str, EffectCard] = {}

        self.setWindowTitle("ImageMosh — Real-Time GLSL Glitch & Feedback Toy")
        self.resize(1420, 880)

        self._build_ui()
        self._bind_shortcuts()
        self._refresh_tab_badges()

        # Refresh recording frame counter in UI while recording
        self._rec_timer = QTimer(self)
        self._rec_timer.timeout.connect(self._update_rec_label)
        self._rec_timer.start(200)

    def _make_tab_page(self) -> Tuple[QWidget, QVBoxLayout]:
        page = QWidget()
        page.setStyleSheet("background-color: #10131A;")
        lay = QVBoxLayout(page)
        lay.setContentsMargins(2, 4, 2, 4)
        lay.setSpacing(6)
        return page, lay

    def _toggle_effect(self, attr_name: str, enabled: bool) -> None:
        setattr(getattr(self.params, attr_name), "enabled", enabled)
        self._refresh_tab_badges()

    def _refresh_tab_badges(self) -> None:
        for idx, (cat_key, label) in enumerate(self.TAB_SPECS):
            names = EFFECT_CATEGORIES[cat_key]
            count = sum(1 for n in names if getattr(self.params, n).enabled)
            title = f"{label} ({count})" if count > 0 else label
            self.effect_tabs.setTabText(idx, title)

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root_layout = QVBoxLayout(central)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # --- Top Toolbar ---
        top_bar = QFrame()
        top_bar.setObjectName("TopBar")
        top_layout = QHBoxLayout(top_bar)
        top_layout.setContentsMargins(14, 8, 14, 8)
        top_layout.setSpacing(8)

        title = QLabel("IMAGEMOSH")
        title.setObjectName("AppTitle")
        top_layout.addWidget(title)

        btn_load_img = QPushButton("Load Image")
        btn_load_img.clicked.connect(self._on_load_image_dialog)
        top_layout.addWidget(btn_load_img)

        btn_random = QPushButton("Randomize")
        btn_random.setObjectName("AccentButton")
        btn_random.setToolTip("Generate a fresh visually pleasing cross-category effect stack")
        btn_random.clicked.connect(self._on_randomize)
        top_layout.addWidget(btn_random)

        btn_mutate = QPushButton("Mutate")
        btn_mutate.setObjectName("MutateButton")
        btn_mutate.setToolTip("Subtly evolve the current settings")
        btn_mutate.clicked.connect(self._on_mutate)
        top_layout.addWidget(btn_mutate)

        top_layout.addStretch(1)

        btn_load_preset = QPushButton("Load Preset")
        btn_load_preset.clicked.connect(self._on_load_preset)
        top_layout.addWidget(btn_load_preset)

        btn_save_preset = QPushButton("Save Preset")
        btn_save_preset.clicked.connect(self._on_save_preset)
        top_layout.addWidget(btn_save_preset)

        btn_snapshot = QPushButton("Snapshot (PNG)")
        btn_snapshot.clicked.connect(self._on_snapshot)
        top_layout.addWidget(btn_snapshot)

        self.btn_record = QPushButton("Record (MP4)")
        self.btn_record.setObjectName("RecordButton")
        self.btn_record.setProperty("recording", "false")
        self.btn_record.clicked.connect(self._on_toggle_record)
        top_layout.addWidget(self.btn_record)

        root_layout.addWidget(top_bar)

        # --- Main Workspace (Canvas + Right Inspector) ---
        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 0)
        body_layout.setSpacing(0)

        # Left column: Canvas + Transport Bar
        left_col = QVBoxLayout()
        left_col.setContentsMargins(0, 0, 0, 0)
        left_col.setSpacing(0)

        self.canvas = MoshCanvasWidget(
            self.shaders_dir, self.output_dir, self.params, self
        )
        self.canvas.imageLoaded.connect(self._on_image_loaded)
        self.canvas.fpsUpdated.connect(self._on_fps_updated)
        self.canvas.snapshotSaved.connect(self._on_snapshot_saved)
        self.canvas.recordingStateChanged.connect(self._on_recording_state)
        self.canvas.errorOccurred.connect(self._on_error)
        left_col.addWidget(self.canvas, 1)

        # Transport bar below canvas
        transport = QFrame()
        transport.setObjectName("TransportBar")
        t_layout = QHBoxLayout(transport)
        t_layout.setContentsMargins(14, 8, 14, 8)
        t_layout.setSpacing(12)

        self.btn_play = QPushButton("Pause")
        self.btn_play.setFixedWidth(76)
        self.btn_play.setObjectName("AccentButton")
        self.btn_play.clicked.connect(self._on_toggle_play)
        t_layout.addWidget(self.btn_play)

        btn_reset = QPushButton("Reset")
        btn_reset.setFixedWidth(70)
        btn_reset.clicked.connect(self._on_reset)
        t_layout.addWidget(btn_reset)

        self.feedback_slider = FloatSlider(
            "Feedback Mix", 0.0, 1.0, self.params.feedback_mix, decimals=3
        )
        self.feedback_slider.setMinimumWidth(260)
        self.feedback_slider.valueChanged.connect(self._set_feedback_mix)
        self._sliders["feedback_mix"] = self.feedback_slider
        t_layout.addWidget(self.feedback_slider, 1)

        self.status_label = QLabel("Drop PNG/JPG onto canvas · Left-drag to swirl & smudge")
        self.status_label.setObjectName("StatusLabel")
        t_layout.addWidget(self.status_label)

        self.fps_label = QLabel("60.0 FPS")
        self.fps_label.setObjectName("ValueLabel")
        t_layout.addWidget(self.fps_label)

        left_col.addWidget(transport)
        body_layout.addLayout(left_col, 1)

        # Right scrollable inspector sidebar
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFixedWidth(368)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        sidebar = QWidget()
        sidebar.setStyleSheet("background-color: #10131A;")
        sb = QVBoxLayout(sidebar)
        sb.setContentsMargins(10, 8, 10, 14)
        sb.setSpacing(8)

        # 1. Modular Shader Effects (Categorized Tabs)
        lbl_fx = QLabel("MODULAR SHADER STACK (15 EFFECTS)")
        lbl_fx.setObjectName("SectionHeader")
        sb.addWidget(lbl_fx)

        self.effect_tabs = QTabWidget()
        self.effect_tabs.setObjectName("EffectTabs")
        self.effect_tabs.tabBar().setExpanding(True)

        # --- Tab 1: Glitch ---
        pg_glitch, ly_glitch = self._make_tab_page()

        c_mb = EffectCard(
            "Macroblock Glitch", toggleable=True, checked=self.params.macroblock.enabled, expanded=True
        )
        c_mb.toggled.connect(lambda v: self._toggle_effect("macroblock", v))
        self._sliders["mb_intensity"] = c_mb.add_slider(
            "Intensity", 0.0, 1.0, self.params.macroblock.intensity,
            lambda v: setattr(self.params.macroblock, "intensity", v)
        )
        self._sliders["mb_block_size"] = c_mb.add_slider(
            "Block Grid", 4.0, 64.0, self.params.macroblock.block_size,
            lambda v: setattr(self.params.macroblock, "block_size", v), decimals=1
        )
        self._sliders["mb_repeat"] = c_mb.add_slider(
            "Tile Repeat", 0.0, 1.0, self.params.macroblock.repeat_prob,
            lambda v: setattr(self.params.macroblock, "repeat_prob", v)
        )
        self._sliders["mb_color"] = c_mb.add_slider(
            "Hue / Invert", 0.0, 1.0, self.params.macroblock.color_glitch,
            lambda v: setattr(self.params.macroblock, "color_glitch", v)
        )
        self._sliders["mb_speed"] = c_mb.add_slider(
            "Glitch Rate", 0.5, 16.0, self.params.macroblock.speed,
            lambda v: setattr(self.params.macroblock, "speed", v), decimals=1
        )
        self._cards["macroblock"] = c_mb
        ly_glitch.addWidget(c_mb)

        c_se = EffectCard(
            "Scanline Echo", toggleable=True, checked=self.params.scanline_echo.enabled, expanded=False
        )
        c_se.toggled.connect(lambda v: self._toggle_effect("scanline_echo", v))
        self._sliders["se_tear"] = c_se.add_slider(
            "Slice Tear", 0.0, 1.0, self.params.scanline_echo.tear,
            lambda v: setattr(self.params.scanline_echo, "tear", v)
        )
        self._sliders["se_echo"] = c_se.add_slider(
            "Ghost Trails", 0.0, 1.0, self.params.scanline_echo.echo,
            lambda v: setattr(self.params.scanline_echo, "echo", v)
        )
        self._sliders["se_slices"] = c_se.add_slider(
            "Slice Density", 8.0, 180.0, self.params.scanline_echo.slices,
            lambda v: setattr(self.params.scanline_echo, "slices", v), decimals=0
        )
        self._sliders["se_speed"] = c_se.add_slider(
            "Drift Speed", 0.0, 10.0, self.params.scanline_echo.speed,
            lambda v: setattr(self.params.scanline_echo, "speed", v), decimals=1
        )
        self._cards["scanline_echo"] = c_se
        ly_glitch.addWidget(c_se)

        c_pm = EffectCard(
            "Pixel Melt", toggleable=True, checked=self.params.pixel_melt.enabled, expanded=False
        )
        c_pm.toggled.connect(lambda v: self._toggle_effect("pixel_melt", v))
        self._sliders["pm_strength"] = c_pm.add_slider(
            "Melt Smear", 0.0, 1.0, self.params.pixel_melt.strength,
            lambda v: setattr(self.params.pixel_melt, "strength", v)
        )
        self._sliders["pm_angle"] = c_pm.add_slider(
            "Direction", 0.0, 360.0, self.params.pixel_melt.angle,
            lambda v: setattr(self.params.pixel_melt, "angle", v), decimals=0, suffix="°"
        )
        self._sliders["pm_thresh"] = c_pm.add_slider(
            "Luma Thresh", 0.0, 1.0, self.params.pixel_melt.threshold,
            lambda v: setattr(self.params.pixel_melt, "threshold", v)
        )
        self._sliders["pm_streak"] = c_pm.add_slider(
            "Streak Trail", 0.0, 1.0, self.params.pixel_melt.streak,
            lambda v: setattr(self.params.pixel_melt, "streak", v)
        )
        self._cards["pixel_melt"] = c_pm
        ly_glitch.addWidget(c_pm)
        ly_glitch.addStretch(1)

        # --- Tab 2: Geometry & Warp ---
        pg_geo, ly_geo = self._make_tab_page()

        c_lv = EffectCard(
            "Liquid Vortex", toggleable=True, checked=self.params.liquid_vortex.enabled, expanded=True
        )
        c_lv.toggled.connect(lambda v: self._toggle_effect("liquid_vortex", v))
        self._sliders["lv_swirl"] = c_lv.add_slider(
            "Polar Swirl", -2.0, 2.0, self.params.liquid_vortex.swirl,
            lambda v: setattr(self.params.liquid_vortex, "swirl", v)
        )
        self._sliders["lv_flow"] = c_lv.add_slider(
            "Simplex Flow", 0.0, 1.2, self.params.liquid_vortex.flow_amp,
            lambda v: setattr(self.params.liquid_vortex, "flow_amp", v)
        )
        self._sliders["lv_scale"] = c_lv.add_slider(
            "Noise Scale", 1.0, 12.0, self.params.liquid_vortex.noise_scale,
            lambda v: setattr(self.params.liquid_vortex, "noise_scale", v), decimals=1
        )
        self._sliders["lv_speed"] = c_lv.add_slider(
            "Flow Speed", 0.0, 4.0, self.params.liquid_vortex.speed,
            lambda v: setattr(self.params.liquid_vortex, "speed", v)
        )
        self._cards["liquid_vortex"] = c_lv
        ly_geo.addWidget(c_lv)

        c_dt = EffectCard(
            "Droste Tunnel", toggleable=True, checked=self.params.droste_tunnel.enabled, expanded=False
        )
        c_dt.toggled.connect(lambda v: self._toggle_effect("droste_tunnel", v))
        self._sliders["dt_zoom"] = c_dt.add_slider(
            "Zoom Speed", -2.0, 2.0, self.params.droste_tunnel.zoom_speed,
            lambda v: setattr(self.params.droste_tunnel, "zoom_speed", v)
        )
        self._sliders["dt_twist"] = c_dt.add_slider(
            "Spiral Twist", -2.0, 2.0, self.params.droste_tunnel.spiral_twist,
            lambda v: setattr(self.params.droste_tunnel, "spiral_twist", v)
        )
        self._sliders["dt_scale"] = c_dt.add_slider(
            "Repeat Scale", 0.5, 3.0, self.params.droste_tunnel.repeat_scale,
            lambda v: setattr(self.params.droste_tunnel, "repeat_scale", v)
        )
        self._cards["droste_tunnel"] = c_dt
        ly_geo.addWidget(c_dt)

        c_sg = EffectCard(
            "Singularity", toggleable=True, checked=self.params.singularity.enabled, expanded=False
        )
        c_sg.toggled.connect(lambda v: self._toggle_effect("singularity", v))
        self._sliders["sg_gravity"] = c_sg.add_slider(
            "Gravity Pull", 0.0, 1.5, self.params.singularity.gravity,
            lambda v: setattr(self.params.singularity, "gravity", v)
        )
        self._sliders["sg_swirl"] = c_sg.add_slider(
            "Swirl", -2.5, 2.5, self.params.singularity.swirl,
            lambda v: setattr(self.params.singularity, "swirl", v)
        )
        self._sliders["sg_wander"] = c_sg.add_slider(
            "Wander Speed", 0.0, 3.0, self.params.singularity.wander_speed,
            lambda v: setattr(self.params.singularity, "wander_speed", v)
        )
        self._cards["singularity"] = c_sg
        ly_geo.addWidget(c_sg)

        c_mn = EffectCard(
            "Mandala / Kaleidoscope", toggleable=True, checked=self.params.mandala.enabled, expanded=False
        )
        c_mn.toggled.connect(lambda v: self._toggle_effect("mandala", v))
        self._sliders["mn_segments"] = c_mn.add_slider(
            "Segments", 3.0, 16.0, self.params.mandala.segments,
            lambda v: setattr(self.params.mandala, "segments", v), decimals=0
        )
        self._sliders["mn_rot"] = c_mn.add_slider(
            "Rot Speed", -2.0, 2.0, self.params.mandala.rot_speed,
            lambda v: setattr(self.params.mandala, "rot_speed", v)
        )
        self._sliders["mn_zoom"] = c_mn.add_slider(
            "Zoom", 0.4, 2.2, self.params.mandala.zoom,
            lambda v: setattr(self.params.mandala, "zoom", v)
        )
        self._cards["mandala"] = c_mn
        ly_geo.addWidget(c_mn)

        c_if = EffectCard(
            "Ink Flow", toggleable=True, checked=self.params.ink_flow.enabled, expanded=False
        )
        c_if.toggled.connect(lambda v: self._toggle_effect("ink_flow", v))
        self._sliders["if_strength"] = c_if.add_slider(
            "Flow Strength", 0.0, 1.5, self.params.ink_flow.flow_strength,
            lambda v: setattr(self.params.ink_flow, "flow_strength", v)
        )
        self._sliders["if_scale"] = c_if.add_slider(
            "Curl Scale", 1.0, 12.0, self.params.ink_flow.curl_scale,
            lambda v: setattr(self.params.ink_flow, "curl_scale", v), decimals=1
        )
        self._sliders["if_speed"] = c_if.add_slider(
            "Speed", 0.0, 3.0, self.params.ink_flow.speed,
            lambda v: setattr(self.params.ink_flow, "speed", v)
        )
        self._cards["ink_flow"] = c_if
        ly_geo.addWidget(c_if)

        c_hv = EffectCard(
            "Hex / Voronoi Mosaic", toggleable=True, checked=self.params.hex_voronoi.enabled, expanded=False
        )
        c_hv.toggled.connect(lambda v: self._toggle_effect("hex_voronoi", v))
        self._sliders["hv_scale"] = c_hv.add_slider(
            "Cell Density", 6.0, 90.0, self.params.hex_voronoi.scale,
            lambda v: setattr(self.params.hex_voronoi, "scale", v), decimals=1
        )
        self._sliders["hv_jitter"] = c_hv.add_slider(
            "Hex ↔ Voronoi", 0.0, 1.0, self.params.hex_voronoi.jitter,
            lambda v: setattr(self.params.hex_voronoi, "jitter", v)
        )
        self._sliders["hv_warp"] = c_hv.add_slider(
            "Flow Warp", 0.0, 1.0, self.params.hex_voronoi.flow_warp,
            lambda v: setattr(self.params.hex_voronoi, "flow_warp", v)
        )
        self._sliders["hv_edge"] = c_hv.add_slider(
            "Cell Edge", 0.0, 1.0, self.params.hex_voronoi.edge_glow,
            lambda v: setattr(self.params.hex_voronoi, "edge_glow", v)
        )
        self._sliders["hv_mix"] = c_hv.add_slider(
            "Mosaic Mix", 0.0, 1.0, self.params.hex_voronoi.mix,
            lambda v: setattr(self.params.hex_voronoi, "mix", v)
        )
        self._cards["hex_voronoi"] = c_hv
        ly_geo.addWidget(c_hv)
        ly_geo.addStretch(1)

        # --- Tab 3: Color & Surface ---
        pg_color, ly_color = self._make_tab_page()

        c_os = EffectCard(
            "Oil Slick", toggleable=True, checked=self.params.oil_slick.enabled, expanded=True
        )
        c_os.toggled.connect(lambda v: self._toggle_effect("oil_slick", v))
        self._sliders["os_intensity"] = c_os.add_slider(
            "Intensity", 0.0, 1.0, self.params.oil_slick.intensity,
            lambda v: setattr(self.params.oil_slick, "intensity", v)
        )
        self._sliders["os_thickness"] = c_os.add_slider(
            "Film Thick", 0.5, 6.0, self.params.oil_slick.thickness,
            lambda v: setattr(self.params.oil_slick, "thickness", v)
        )
        self._sliders["os_speed"] = c_os.add_slider(
            "Color Speed", 0.0, 3.0, self.params.oil_slick.color_speed,
            lambda v: setattr(self.params.oil_slick, "color_speed", v)
        )
        self._cards["oil_slick"] = c_os
        ly_color.addWidget(c_os)

        c_lc = EffectCard(
            "Liquid Chrome", toggleable=True, checked=self.params.liquid_chrome.enabled, expanded=False
        )
        c_lc.toggled.connect(lambda v: self._toggle_effect("liquid_chrome", v))
        self._sliders["lc_mix"] = c_lc.add_slider(
            "Metallic Mix", 0.0, 1.0, self.params.liquid_chrome.metallic_mix,
            lambda v: setattr(self.params.liquid_chrome, "metallic_mix", v)
        )
        self._sliders["lc_relief"] = c_lc.add_slider(
            "Surface Relief", 0.2, 5.0, self.params.liquid_chrome.relief,
            lambda v: setattr(self.params.liquid_chrome, "relief", v)
        )
        self._sliders["lc_shine"] = c_lc.add_slider(
            "Shininess", 0.2, 2.5, self.params.liquid_chrome.shininess,
            lambda v: setattr(self.params.liquid_chrome, "shininess", v)
        )
        self._cards["liquid_chrome"] = c_lc
        ly_color.addWidget(c_lc)

        c_tp = EffectCard(
            "Topographic", toggleable=True, checked=self.params.topographic.enabled, expanded=False
        )
        c_tp.toggled.connect(lambda v: self._toggle_effect("topographic", v))
        self._sliders["tp_bands"] = c_tp.add_slider(
            "Band Count", 4.0, 32.0, self.params.topographic.bands,
            lambda v: setattr(self.params.topographic, "bands", v), decimals=0
        )
        self._sliders["tp_width"] = c_tp.add_slider(
            "Line Width", 0.05, 0.50, self.params.topographic.line_width,
            lambda v: setattr(self.params.topographic, "line_width", v)
        )
        self._sliders["tp_scroll"] = c_tp.add_slider(
            "Scroll Speed", -3.0, 3.0, self.params.topographic.scroll_speed,
            lambda v: setattr(self.params.topographic, "scroll_speed", v)
        )
        self._cards["topographic"] = c_tp
        ly_color.addWidget(c_tp)

        c_nc = EffectCard(
            "Neon Contour", toggleable=True, checked=self.params.neon_contour.enabled, expanded=False
        )
        c_nc.toggled.connect(lambda v: self._toggle_effect("neon_contour", v))
        self._sliders["nc_sens"] = c_nc.add_slider(
            "Edge Sens", 0.5, 5.0, self.params.neon_contour.sensitivity,
            lambda v: setattr(self.params.neon_contour, "sensitivity", v)
        )
        self._sliders["nc_glow"] = c_nc.add_slider(
            "Glow Intensity", 0.0, 2.0, self.params.neon_contour.glow,
            lambda v: setattr(self.params.neon_contour, "glow", v)
        )
        self._sliders["nc_hue"] = c_nc.add_slider(
            "Hue Speed", 0.0, 3.0, self.params.neon_contour.hue_speed,
            lambda v: setattr(self.params.neon_contour, "hue_speed", v)
        )
        self._cards["neon_contour"] = c_nc
        ly_color.addWidget(c_nc)
        ly_color.addStretch(1)

        # --- Tab 4: Atmosphere & Growth ---
        pg_atm, ly_atm = self._make_tab_page()

        c_rb = EffectCard(
            "Reaction Bloom", toggleable=True, checked=self.params.reaction_bloom.enabled, expanded=True
        )
        c_rb.toggled.connect(lambda v: self._toggle_effect("reaction_bloom", v))
        self._sliders["rb_rate"] = c_rb.add_slider(
            "Growth Rate", 0.0, 1.0, self.params.reaction_bloom.growth_rate,
            lambda v: setattr(self.params.reaction_bloom, "growth_rate", v)
        )
        self._sliders["rb_thresh"] = c_rb.add_slider(
            "Threshold", 0.1, 0.95, self.params.reaction_bloom.threshold,
            lambda v: setattr(self.params.reaction_bloom, "threshold", v)
        )
        self._sliders["rb_scale"] = c_rb.add_slider(
            "Organic Scale", 0.5, 3.5, self.params.reaction_bloom.organic_scale,
            lambda v: setattr(self.params.reaction_bloom, "organic_scale", v)
        )
        self._cards["reaction_bloom"] = c_rb
        ly_atm.addWidget(c_rb)

        c_cs = EffectCard(
            "Caustics", toggleable=True, checked=self.params.caustics.enabled, expanded=True
        )
        c_cs.toggled.connect(lambda v: self._toggle_effect("caustics", v))
        self._sliders["cs_intensity"] = c_cs.add_slider(
            "Intensity", 0.0, 1.5, self.params.caustics.intensity,
            lambda v: setattr(self.params.caustics, "intensity", v)
        )
        self._sliders["cs_scale"] = c_cs.add_slider(
            "Scale", 1.0, 12.0, self.params.caustics.scale,
            lambda v: setattr(self.params.caustics, "scale", v), decimals=1
        )
        self._sliders["cs_speed"] = c_cs.add_slider(
            "Speed", 0.0, 3.0, self.params.caustics.speed,
            lambda v: setattr(self.params.caustics, "speed", v)
        )
        self._cards["caustics"] = c_cs
        ly_atm.addWidget(c_cs)
        ly_atm.addStretch(1)

        self.effect_tabs.addTab(pg_glitch, "Glitch")
        self.effect_tabs.addTab(pg_geo, "Geometry")
        self.effect_tabs.addTab(pg_color, "Color")
        self.effect_tabs.addTab(pg_atm, "Atmos")
        # Start on Geometry tab where Liquid Vortex is active by default
        self.effect_tabs.setCurrentIndex(1)
        sb.addWidget(self.effect_tabs)

        # 2. Post-Processing Pass
        lbl_post = QLabel("POST-PROCESSING")
        lbl_post.setObjectName("SectionHeader")
        sb.addWidget(lbl_post)

        c_post = EffectCard("Glow · Aberration · Color · Blend", toggleable=False, expanded=True)
        self._sliders["pp_bloom"] = c_post.add_slider(
            "Bloom / Glow", 0.0, 1.8, self.params.post.bloom_amount,
            lambda v: setattr(self.params.post, "bloom_amount", v)
        )
        self._sliders["pp_bloom_thr"] = c_post.add_slider(
            "Bloom Thresh", 0.2, 0.98, self.params.post.bloom_threshold,
            lambda v: setattr(self.params.post, "bloom_threshold", v)
        )
        self._sliders["pp_ca"] = c_post.add_slider(
            "RGB Aberration", 0.0, 1.0, self.params.post.chromatic,
            lambda v: setattr(self.params.post, "chromatic", v)
        )
        self._sliders["pp_hue"] = c_post.add_slider(
            "Hue Shift", 0.0, 1.0, self.params.post.hue_shift,
            lambda v: setattr(self.params.post, "hue_shift", v)
        )
        self._sliders["pp_hue_cyc"] = c_post.add_slider(
            "Hue Cycle", 0.0, 2.0, self.params.post.hue_cycle,
            lambda v: setattr(self.params.post, "hue_cycle", v)
        )
        self._sliders["pp_sat"] = c_post.add_slider(
            "Saturation", 0.0, 2.5, self.params.post.saturation,
            lambda v: setattr(self.params.post, "saturation", v)
        )

        # Blend mode selector row
        bm_row = QHBoxLayout()
        bm_lbl = QLabel("Blend Mode")
        bm_lbl.setMinimumWidth(92)
        bm_lbl.setStyleSheet("color: #B0BACD;")
        self.blend_combo = QComboBox()
        self.blend_combo.addItems(BLEND_MODES)
        self.blend_combo.setCurrentText(self.params.post.blend_mode)
        self.blend_combo.currentTextChanged.connect(
            lambda m: setattr(self.params.post, "blend_mode", m)
        )
        bm_row.addWidget(bm_lbl)
        bm_row.addWidget(self.blend_combo, 1)
        c_post.body_layout.addLayout(bm_row)

        self._sliders["pp_blend_op"] = c_post.add_slider(
            "Blend Amount", 0.0, 1.0, self.params.post.blend_opacity,
            lambda v: setattr(self.params.post, "blend_opacity", v)
        )
        sb.addWidget(c_post)

        # 3. Interactive Canvas Brush
        lbl_brush = QLabel("INTERACTIVE BRUSH (LEFT-DRAG)")
        lbl_brush.setObjectName("SectionHeader")
        sb.addWidget(lbl_brush)

        c_brush = EffectCard("Swirl / Smudge Force", toggleable=False, expanded=False)
        self._sliders["br_radius"] = c_brush.add_slider(
            "Radius", 0.04, 0.45, self.params.brush.radius,
            lambda v: setattr(self.params.brush, "radius", v)
        )
        self._sliders["br_strength"] = c_brush.add_slider(
            "Smudge Force", 0.1, 2.0, self.params.brush.strength,
            lambda v: setattr(self.params.brush, "strength", v)
        )
        self._sliders["br_swirl"] = c_brush.add_slider(
            "Swirl Twist", -3.0, 3.0, self.params.brush.swirl,
            lambda v: setattr(self.params.brush, "swirl", v)
        )
        sb.addWidget(c_brush)

        sb.addStretch(1)
        scroll.setWidget(sidebar)
        body_layout.addWidget(scroll)

        root_layout.addLayout(body_layout, 1)

    def _bind_shortcuts(self) -> None:
        QShortcut(QKeySequence(Qt.Key.Key_Space), self, activated=self._on_toggle_play)
        QShortcut(QKeySequence("R"), self, activated=self._on_reset)
        QShortcut(QKeySequence("S"), self, activated=self._on_snapshot)

    def _sync_ui_from_params(self) -> None:
        p = self.params
        self.canvas.params = p

        self._sliders["feedback_mix"].set_value(p.feedback_mix)

        # Existing 5
        self._cards["macroblock"].set_checked(p.macroblock.enabled)
        self._sliders["mb_intensity"].set_value(p.macroblock.intensity)
        self._sliders["mb_block_size"].set_value(p.macroblock.block_size)
        self._sliders["mb_repeat"].set_value(p.macroblock.repeat_prob)
        self._sliders["mb_color"].set_value(p.macroblock.color_glitch)
        self._sliders["mb_speed"].set_value(p.macroblock.speed)

        self._cards["liquid_vortex"].set_checked(p.liquid_vortex.enabled)
        self._sliders["lv_swirl"].set_value(p.liquid_vortex.swirl)
        self._sliders["lv_flow"].set_value(p.liquid_vortex.flow_amp)
        self._sliders["lv_scale"].set_value(p.liquid_vortex.noise_scale)
        self._sliders["lv_speed"].set_value(p.liquid_vortex.speed)

        self._cards["scanline_echo"].set_checked(p.scanline_echo.enabled)
        self._sliders["se_tear"].set_value(p.scanline_echo.tear)
        self._sliders["se_echo"].set_value(p.scanline_echo.echo)
        self._sliders["se_slices"].set_value(p.scanline_echo.slices)
        self._sliders["se_speed"].set_value(p.scanline_echo.speed)

        self._cards["pixel_melt"].set_checked(p.pixel_melt.enabled)
        self._sliders["pm_strength"].set_value(p.pixel_melt.strength)
        self._sliders["pm_angle"].set_value(p.pixel_melt.angle)
        self._sliders["pm_thresh"].set_value(p.pixel_melt.threshold)
        self._sliders["pm_streak"].set_value(p.pixel_melt.streak)

        self._cards["hex_voronoi"].set_checked(p.hex_voronoi.enabled)
        self._sliders["hv_scale"].set_value(p.hex_voronoi.scale)
        self._sliders["hv_jitter"].set_value(p.hex_voronoi.jitter)
        self._sliders["hv_warp"].set_value(p.hex_voronoi.flow_warp)
        self._sliders["hv_edge"].set_value(p.hex_voronoi.edge_glow)
        self._sliders["hv_mix"].set_value(p.hex_voronoi.mix)

        # New 10
        self._cards["droste_tunnel"].set_checked(p.droste_tunnel.enabled)
        self._sliders["dt_zoom"].set_value(p.droste_tunnel.zoom_speed)
        self._sliders["dt_twist"].set_value(p.droste_tunnel.spiral_twist)
        self._sliders["dt_scale"].set_value(p.droste_tunnel.repeat_scale)

        self._cards["singularity"].set_checked(p.singularity.enabled)
        self._sliders["sg_gravity"].set_value(p.singularity.gravity)
        self._sliders["sg_swirl"].set_value(p.singularity.swirl)
        self._sliders["sg_wander"].set_value(p.singularity.wander_speed)

        self._cards["mandala"].set_checked(p.mandala.enabled)
        self._sliders["mn_segments"].set_value(p.mandala.segments)
        self._sliders["mn_rot"].set_value(p.mandala.rot_speed)
        self._sliders["mn_zoom"].set_value(p.mandala.zoom)

        self._cards["ink_flow"].set_checked(p.ink_flow.enabled)
        self._sliders["if_strength"].set_value(p.ink_flow.flow_strength)
        self._sliders["if_scale"].set_value(p.ink_flow.curl_scale)
        self._sliders["if_speed"].set_value(p.ink_flow.speed)

        self._cards["oil_slick"].set_checked(p.oil_slick.enabled)
        self._sliders["os_intensity"].set_value(p.oil_slick.intensity)
        self._sliders["os_thickness"].set_value(p.oil_slick.thickness)
        self._sliders["os_speed"].set_value(p.oil_slick.color_speed)

        self._cards["liquid_chrome"].set_checked(p.liquid_chrome.enabled)
        self._sliders["lc_mix"].set_value(p.liquid_chrome.metallic_mix)
        self._sliders["lc_relief"].set_value(p.liquid_chrome.relief)
        self._sliders["lc_shine"].set_value(p.liquid_chrome.shininess)

        self._cards["topographic"].set_checked(p.topographic.enabled)
        self._sliders["tp_bands"].set_value(p.topographic.bands)
        self._sliders["tp_width"].set_value(p.topographic.line_width)
        self._sliders["tp_scroll"].set_value(p.topographic.scroll_speed)

        self._cards["neon_contour"].set_checked(p.neon_contour.enabled)
        self._sliders["nc_sens"].set_value(p.neon_contour.sensitivity)
        self._sliders["nc_glow"].set_value(p.neon_contour.glow)
        self._sliders["nc_hue"].set_value(p.neon_contour.hue_speed)

        self._cards["reaction_bloom"].set_checked(p.reaction_bloom.enabled)
        self._sliders["rb_rate"].set_value(p.reaction_bloom.growth_rate)
        self._sliders["rb_thresh"].set_value(p.reaction_bloom.threshold)
        self._sliders["rb_scale"].set_value(p.reaction_bloom.organic_scale)

        self._cards["caustics"].set_checked(p.caustics.enabled)
        self._sliders["cs_intensity"].set_value(p.caustics.intensity)
        self._sliders["cs_scale"].set_value(p.caustics.scale)
        self._sliders["cs_speed"].set_value(p.caustics.speed)

        # Post-processing & brush
        self._sliders["pp_bloom"].set_value(p.post.bloom_amount)
        self._sliders["pp_bloom_thr"].set_value(p.post.bloom_threshold)
        self._sliders["pp_ca"].set_value(p.post.chromatic)
        self._sliders["pp_hue"].set_value(p.post.hue_shift)
        self._sliders["pp_hue_cyc"].set_value(p.post.hue_cycle)
        self._sliders["pp_sat"].set_value(p.post.saturation)
        self.blend_combo.blockSignals(True)
        self.blend_combo.setCurrentText(p.post.blend_mode)
        self.blend_combo.blockSignals(False)
        self._sliders["pp_blend_op"].set_value(p.post.blend_opacity)

        self._sliders["br_radius"].set_value(p.brush.radius)
        self._sliders["br_strength"].set_value(p.brush.strength)
        self._sliders["br_swirl"].set_value(p.brush.swirl)

        self._refresh_tab_badges()

    # --- Slots ---
    def _set_feedback_mix(self, val: float) -> None:
        self.params.feedback_mix = val

    def _on_toggle_play(self) -> None:
        new_state = not self.canvas.playing
        self.canvas.set_playing(new_state)
        self.btn_play.setText("Pause" if new_state else "Play")

    def _on_reset(self) -> None:
        self.canvas.reset_feedback()
        self.status_label.setText("Feedback buffer reset to source image")

    def _on_randomize(self) -> None:
        self.params = MoshParams.generate_pleasing_random()
        self._sync_ui_from_params()
        self.status_label.setText("Randomized cross-category shader stack")

    def _on_mutate(self) -> None:
        self.params = self.params.mutate(0.24)
        self._sync_ui_from_params()
        self.status_label.setText("Mutated current parameters")

    def _on_load_image_dialog(self) -> None:
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Image",
            str(self.app_root),
            "Images (*.png *.jpg *.jpeg *.bmp *.webp)",
        )
        if file_path:
            self.canvas.load_image(Path(file_path))

    def _on_save_preset(self) -> None:
        self.configs_dir.mkdir(parents=True, exist_ok=True)
        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Preset (stored in ./Configs)",
            str(self.configs_dir / "my_preset.json"),
            "JSON Presets (*.json)",
        )
        if not file_path:
            return
        # Always enforce storing presets inside ./Configs
        chosen = Path(file_path)
        name = chosen.name if chosen.suffix.lower() == ".json" else f"{chosen.name}.json"
        target = self.configs_dir / name
        try:
            self.params.save_json(target)
            self.status_label.setText(f"Saved preset: Configs/{target.name}")
        except Exception as exc:
            self._on_error(f"Could not save preset: {exc}")

    def _on_load_preset(self) -> None:
        self.configs_dir.mkdir(parents=True, exist_ok=True)
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Load Preset from ./Configs",
            str(self.configs_dir),
            "JSON Presets (*.json)",
        )
        if not file_path:
            return
        try:
            self.params = MoshParams.load_json(Path(file_path))
            self._sync_ui_from_params()
            self.status_label.setText(f"Loaded preset: {Path(file_path).name}")
        except Exception as exc:
            self._on_error(f"Could not load preset: {exc}")

    def _on_snapshot(self) -> None:
        self.canvas.request_snapshot()

    def _on_toggle_record(self) -> None:
        if self.canvas.is_recording:
            self.canvas.stop_recording()
        else:
            self.canvas.start_recording()

    def _update_rec_label(self) -> None:
        if self.canvas.is_recording:
            sec = self.canvas.recorded_frames / 60.0
            self.btn_record.setText(f"Stop REC ({sec:0.1f}s)")

    def _on_recording_state(self, active: bool, msg: str) -> None:
        self.btn_record.setProperty("recording", "true" if active else "false")
        self.btn_record.style().unpolish(self.btn_record)
        self.btn_record.style().polish(self.btn_record)
        if not active:
            self.btn_record.setText("Record (MP4)")
        self.status_label.setText(msg)

    def _on_image_loaded(self, name: str, w: int, h: int) -> None:
        self.status_label.setText(f"{name} ({w}×{h}) · Left-drag to swirl & smudge")

    def _on_fps_updated(self, fps: float) -> None:
        self.fps_label.setText(f"{fps:4.1f} FPS")

    def _on_snapshot_saved(self, path_str: str) -> None:
        self.status_label.setText(f"Snapshot saved: Output/{Path(path_str).name}")

    def _on_error(self, msg: str) -> None:
        self.status_label.setText(f"Error: {msg}")
        QMessageBox.warning(self, "ImageMosh", msg)

    def closeEvent(self, event) -> None:
        self.canvas.cleanup()
        super().closeEvent(event)
