from __future__ import annotations

import queue
import shutil
import subprocess
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Optional

import numpy as np
from PIL import Image


def unique_output_path(output_dir: Path, prefix: str, ext: str) -> Path:
    """Return a guaranteed-unique file path inside output_dir."""
    output_dir.mkdir(parents=True, exist_ok=True)
    ext = ext.lstrip(".")
    while True:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")[:-3]
        token = uuid.uuid4().hex[:6]
        candidate = output_dir / f"{prefix}_{stamp}_{token}.{ext}"
        if not candidate.exists():
            return candidate


def save_snapshot_png(
    rgb_bytes: bytes, width: int, height: int, output_dir: Path
) -> Path:
    """Save an OpenGL bottom-left RGB8 framebuffer capture as a PNG in output_dir."""
    arr = np.frombuffer(rgb_bytes, dtype=np.uint8).reshape((height, width, 3))
    arr = np.flipud(arr)
    out_path = unique_output_path(output_dir, "snapshot", "png")
    Image.fromarray(arr, mode="RGB").save(out_path, format="PNG")
    return out_path


class ClipRecorder:
    """Asynchronous 60fps MP4 clip recorder using FFmpeg (H.264) with OpenCV fallback."""

    def __init__(self, width: int, height: int, fps: int, output_dir: Path) -> None:
        # Ensure even dimensions for YUV420p MP4 compatibility
        self.width = max(2, width - (width % 2))
        self.height = max(2, height - (height % 2))
        self.src_width = width
        self.src_height = height
        self.fps = fps
        self.output_path = unique_output_path(output_dir, "clip", "mp4")

        self._queue: queue.Queue[Optional[bytes]] = queue.Queue(maxsize=90)
        self._thread: Optional[threading.Thread] = None
        self._active = False
        self._frame_count = 0
        self._backend = "none"
        self._error: Optional[str] = None

        self._proc: Optional[subprocess.Popen] = None
        self._cv_writer = None

    @property
    def is_recording(self) -> bool:
        return self._active

    @property
    def frame_count(self) -> int:
        return self._frame_count

    @property
    def backend(self) -> str:
        return self._backend

    @property
    def error(self) -> Optional[str]:
        return self._error

    def start(self) -> None:
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            try:
                cmd = [
                    ffmpeg_bin,
                    "-y",
                    "-loglevel", "error",
                    "-f", "rawvideo",
                    "-vcodec", "rawvideo",
                    "-pix_fmt", "rgb24",
                    "-s", f"{self.width}x{self.height}",
                    "-r", str(self.fps),
                    "-i", "-",
                    "-an",
                    "-vcodec", "libx264",
                    "-profile:v", "high",
                    "-pix_fmt", "yuv420p",
                    "-preset", "veryfast",
                    "-crf", "18",
                    "-movflags", "+faststart",
                    str(self.output_path),
                ]
                creation_flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
                self._proc = subprocess.Popen(
                    cmd,
                    stdin=subprocess.PIPE,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=creation_flags,
                )
                self._backend = "ffmpeg"
            except Exception as exc:
                self._proc = None
                self._error = f"FFmpeg start failed ({exc}); trying OpenCV..."

        if self._proc is None:
            import cv2

            fourcc = cv2.VideoWriter_fourcc(*"mp4v")
            writer = cv2.VideoWriter(
                str(self.output_path), fourcc, float(self.fps), (self.width, self.height)
            )
            if not writer.isOpened():
                raise RuntimeError("Neither FFmpeg nor OpenCV could open MP4 writer.")
            self._cv_writer = writer
            self._backend = "opencv"
            self._error = None

        self._active = True
        self._thread = threading.Thread(target=self._worker, daemon=True)
        self._thread.start()

    def push_frame(self, rgb_bytes: bytes) -> None:
        if not self._active:
            return
        try:
            self._queue.put_nowait(rgb_bytes)
        except queue.Full:
            # Drop frame rather than stalling the 60fps OpenGL render loop
            pass

    def _worker(self) -> None:
        try:
            while True:
                raw = self._queue.get()
                if raw is None:
                    break
                arr = np.frombuffer(raw, dtype=np.uint8).reshape(
                    (self.src_height, self.src_width, 3)
                )
                arr = np.flipud(arr)[: self.height, : self.width, :]
                if self._proc is not None and self._proc.stdin is not None:
                    self._proc.stdin.write(np.ascontiguousarray(arr).tobytes())
                elif self._cv_writer is not None:
                    # OpenCV expects BGR
                    bgr = np.ascontiguousarray(arr[:, :, ::-1])
                    self._cv_writer.write(bgr)
                self._frame_count += 1
        except Exception as exc:
            self._error = str(exc)
        finally:
            if self._proc is not None:
                try:
                    if self._proc.stdin:
                        self._proc.stdin.flush()
                        self._proc.stdin.close()
                    self._proc.wait(timeout=60)
                except Exception:
                    self._proc.kill()
                self._proc = None
            if self._cv_writer is not None:
                self._cv_writer.release()
                self._cv_writer = None

    def stop(self) -> Path:
        if self._active:
            self._active = False
            self._queue.put(None)
            if self._thread is not None:
                self._thread.join(timeout=65)
        return self.output_path
