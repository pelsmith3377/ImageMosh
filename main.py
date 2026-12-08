from __future__ import annotations

import sys
from pathlib import Path

from PySide6.QtGui import QSurfaceFormat
from PySide6.QtWidgets import QApplication

from ui.main_window import MainWindow
from ui.theme import DARK_STYLESHEET


def main() -> int:
    # Request OpenGL 3.3 Core Profile before creating QApplication
    fmt = QSurfaceFormat()
    fmt.setRenderableType(QSurfaceFormat.RenderableType.OpenGL)
    fmt.setProfile(QSurfaceFormat.OpenGLContextProfile.CoreProfile)
    fmt.setVersion(3, 3)
    fmt.setSwapBehavior(QSurfaceFormat.SwapBehavior.DoubleBuffer)
    fmt.setSwapInterval(1)
    QSurfaceFormat.setDefaultFormat(fmt)

    app = QApplication(sys.argv)
    app.setApplicationName("ImageMosh")
    app.setStyle("Fusion")
    app.setStyleSheet(DARK_STYLESHEET)

    app_root = Path(__file__).resolve().parent
    window = MainWindow(app_root)
    window.show()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
