from __future__ import annotations

import time
from pathlib import Path
from typing import Optional, Tuple

import moderngl
from PySide6.QtCore import Qt, QTimer, Signal
from PySide6.QtGui import QDragEnterEvent, QDropEvent, QMouseEvent
from PySide6.QtOpenGLWidgets import QOpenGLWidget

from engine.exporter import ClipRecorder, save_snapshot_png
from engine.gl_engine import ImageMoshEngine
from engine.params import MoshParams

SUPPORTED_IMAGE_EXTS = {".png", ".jpg", ".jpeg", ".bmp", ".webp"}


class MoshCanvasWidget(QOpenGLWidget):
    """Real-time 60fps ModernGL canvas with drag-and-drop image loading and live smudge brush."""

    imageLoaded = Signal(str, int, int)
    fpsUpdated = Signal(float)
    snapshotSaved = Signal(str)
    recordingStateChanged = Signal(bool, str)
    errorOccurred = Signal(str)

    def __init__(
        self,
        shaders_dir: Path,
        output_dir: Path,
        params: MoshParams,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.shaders_dir = shaders_dir
        self.output_dir = output_dir
        self.params = params

        self.ctx: Optional[moderngl.Context] = None
        self.engine: Optional[ImageMoshEngine] = None
        self._qt_fbo: Optional[moderngl.Framebuffer] = None
        self._qt_fbo_id: int = -1
        self.playing = True

        self._last_time = time.perf_counter()
        self._fps_accum = 0.0
        self._fps_frames = 0

        self._dragging = False
        self._last_uv: Optional[Tuple[float, float]] = None

        self._pending_image: Optional[Path] = None
        self._pending_reset = False
        self._pending_snapshot = False
        self._recorder: Optional[ClipRecorder] = None

        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setMinimumSize(480, 360)

        self._timer = QTimer(self)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self.update)
        self._timer.start(16)  # ~60fps

    def initializeGL(self) -> None:
        try:
            self.ctx = moderngl.create_context()
            self.engine = ImageMoshEngine(self.ctx, self.shaders_dir)
            if self._pending_image is not None:
                p = self._pending_image
                self._pending_image = None
                w, h = self.engine.load_image_file(p)
                self.imageLoaded.emit(p.name, w, h)
            else:
                self.imageLoaded.emit(
                    "Default Synthwave Pattern",
                    self.engine.sim_width,
                    self.engine.sim_height,
                )
        except Exception as exc:
            self.errorOccurred.emit(f"OpenGL initialization error: {exc}")

    def resizeGL(self, w: int, h: int) -> None:
        # Invalidate cached Qt FBO wrapper so viewport metadata refreshes after resize
        self._qt_fbo = None
        self._qt_fbo_id = -1

    def paintGL(self) -> None:
        if self.ctx is None or self.engine is None:
            return

        now = time.perf_counter()
        dt = min(max(now - self._last_time, 0.001), 0.05)
        self._last_time = now

        # Handle deferred actions cleanly inside the active GL context
        if self._pending_image is not None:
            p = self._pending_image
            self._pending_image = None
            try:
                if self._recorder is not None:
                    self.stop_recording()
                w, h = self.engine.load_image_file(p)
                self.imageLoaded.emit(p.name, w, h)
            except Exception as exc:
                self.errorOccurred.emit(f"Failed to load image: {exc}")

        if self._pending_reset:
            self._pending_reset = False
            self.engine.reset_feedback()

        # Run feedback + modular effects + post-processing
        self.engine.step(dt, self.params, self.playing)

        # Snapshot or video recording tap directly from final_fbo (exact WYSIWYG)
        if self._pending_snapshot:
            self._pending_snapshot = False
            try:
                rgb = self.engine.read_final_rgb()
                out_path = save_snapshot_png(
                    rgb, self.engine.sim_width, self.engine.sim_height, self.output_dir
                )
                self.snapshotSaved.emit(str(out_path))
            except Exception as exc:
                self.errorOccurred.emit(f"Snapshot failed: {exc}")

        if self._recorder is not None and self._recorder.is_recording:
            rgb = self.engine.read_final_rgb()
            self._recorder.push_frame(rgb)

        # Present onto Qt's internal QOpenGLWidget framebuffer (defaultFramebufferObject)
        dpr = self.devicePixelRatioF()
        vp_w = max(1, int(round(self.width() * dpr)))
        vp_h = max(1, int(round(self.height() * dpr)))
        qt_fbo_id = int(self.defaultFramebufferObject())
        if self._qt_fbo is None or self._qt_fbo_id != qt_fbo_id:
            self._qt_fbo = self.ctx.detect_framebuffer(qt_fbo_id)
            self._qt_fbo_id = qt_fbo_id
        self.engine.render_to_screen(self._qt_fbo, vp_w, vp_h)

        # FPS counter update every ~0.5s
        self._fps_accum += dt
        self._fps_frames += 1
        if self._fps_accum >= 0.5:
            fps = self._fps_frames / self._fps_accum
            self.fpsUpdated.emit(fps)
            self._fps_accum = 0.0
            self._fps_frames = 0

    def load_image(self, path: Path) -> None:
        self._pending_image = path
        self.update()

    def reset_feedback(self) -> None:
        self._pending_reset = True
        self.update()

    def set_playing(self, playing: bool) -> None:
        self.playing = playing

    def request_snapshot(self) -> None:
        self._pending_snapshot = True
        self.update()

    def start_recording(self) -> None:
        if self.engine is None or self._recorder is not None:
            return
        try:
            rec = ClipRecorder(
                self.engine.sim_width,
                self.engine.sim_height,
                fps=60,
                output_dir=self.output_dir,
            )
            rec.start()
            self._recorder = rec
            self.recordingStateChanged.emit(
                True, f"Recording ({rec.backend.upper()}) -> {rec.output_path.name}"
            )
        except Exception as exc:
            self._recorder = None
            self.errorOccurred.emit(f"Failed to start recording: {exc}")

    def stop_recording(self) -> None:
        if self._recorder is None:
            return
        rec = self._recorder
        self._recorder = None
        out_path = rec.stop()
        if rec.error:
            self.errorOccurred.emit(f"Recording finished with warning: {rec.error}")
        self.recordingStateChanged.emit(
            False, f"Saved clip ({rec.frame_count} frames): {out_path.name}"
        )

    @property
    def is_recording(self) -> bool:
        return self._recorder is not None and self._recorder.is_recording

    @property
    def recorded_frames(self) -> int:
        return self._recorder.frame_count if self._recorder is not None else 0

    # --- Coordinate mapping & interactive left-click brush ---
    def _widget_to_image_uv(self, x: float, y: float) -> Optional[Tuple[float, float]]:
        if self.engine is None or self.width() <= 0 or self.height() <= 0:
            return None
        nx = x / float(self.width())
        ny = 1.0 - (y / float(self.height()))
        rx, ry, rw, rh = self.engine.compute_display_rect(self.width(), self.height())
        u = (nx - rx) / max(rw, 1e-6)
        v = (ny - ry) / max(rh, 1e-6)
        if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
            return (u, v)
        return (max(0.0, min(1.0, u)), max(0.0, min(1.0, v)))

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.engine is not None:
            pos = event.position()
            uv = self._widget_to_image_uv(pos.x(), pos.y())
            if uv is not None:
                self._dragging = True
                self._last_uv = uv
                self.engine.set_brush(uv, (0.0, 0.0), True)
                self.setCursor(Qt.CursorShape.ClosedHandCursor)
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self._dragging and self.engine is not None:
            pos = event.position()
            uv = self._widget_to_image_uv(pos.x(), pos.y())
            if uv is not None:
                prev = self._last_uv or uv
                delta = (uv[0] - prev[0], uv[1] - prev[1])
                self._last_uv = uv
                self.engine.set_brush(uv, delta, True)
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self._dragging:
            self._dragging = False
            if self.engine is not None:
                pos = self._last_uv or (0.5, 0.5)
                self.engine.set_brush(pos, (0.0, 0.0), False)
            self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().mouseReleaseEvent(event)

    def enterEvent(self, event) -> None:
        self.setCursor(Qt.CursorShape.OpenHandCursor)
        super().enterEvent(event)

    # --- Drag-and-drop PNG/JPG loader ---
    def _extract_image_path(self, event) -> Optional[Path]:
        mime = event.mimeData()
        if mime.hasUrls():
            for url in mime.urls():
                if url.isLocalFile():
                    p = Path(url.toLocalFile())
                    if p.suffix.lower() in SUPPORTED_IMAGE_EXTS:
                        return p
        return None

    def dragEnterEvent(self, event: QDragEnterEvent) -> None:
        if self._extract_image_path(event) is not None:
            event.acceptProposedAction()
        else:
            event.ignore()

    def dropEvent(self, event: QDropEvent) -> None:
        p = self._extract_image_path(event)
        if p is not None:
            self.load_image(p)
            event.acceptProposedAction()

    def cleanup(self) -> None:
        self._timer.stop()
        if self._recorder is not None:
            self.stop_recording()
