"""Clean dark QSS stylesheet for ImageMosh."""

DARK_STYLESHEET = """
QMainWindow, QWidget {
    background-color: #0E1015;
    color: #E2E8F0;
    font-family: "Segoe UI", "Inter", sans-serif;
    font-size: 12px;
}

QFrame#TopBar, QFrame#TransportBar {
    background-color: #141720;
    border-bottom: 1px solid #232836;
}

QFrame#TransportBar {
    border-bottom: none;
    border-top: 1px solid #232836;
}

QLabel#AppTitle {
    font-size: 15px;
    font-weight: 700;
    letter-spacing: 2px;
    color: #00D4FF;
    padding-right: 10px;
}

QLabel#SectionHeader {
    font-size: 11px;
    font-weight: 700;
    letter-spacing: 1.4px;
    color: #7C879E;
    padding: 8px 4px 4px 4px;
}

QLabel#StatusLabel {
    color: #94A3B8;
    font-size: 11px;
}

QLabel#ValueLabel {
    color: #CBD5E1;
    font-family: "Consolas", "Cascadia Mono", monospace;
    font-size: 11px;
    min-width: 42px;
}

QPushButton {
    background-color: #1D2230;
    color: #E2E8F0;
    border: 1px solid #2B3245;
    border-radius: 6px;
    padding: 6px 12px;
    font-weight: 600;
}

QPushButton:hover {
    background-color: #252C3D;
    border-color: #3E4863;
}

QPushButton:pressed {
    background-color: #171B26;
}

QPushButton#AccentButton {
    background-color: #1A3A4A;
    border: 1px solid #00A8CC;
    color: #E0F7FF;
}

QPushButton#AccentButton:hover {
    background-color: #214B60;
    border-color: #00D4FF;
}

QPushButton#MutateButton {
    background-color: #2D2246;
    border: 1px solid #7C3AED;
    color: #EDE9FE;
}

QPushButton#MutateButton:hover {
    background-color: #3A2C59;
    border-color: #9F67FF;
}

QPushButton#RecordButton {
    background-color: #2A1920;
    border: 1px solid #7F1D1D;
    color: #FECACA;
}

QPushButton#RecordButton:hover {
    background-color: #3E1F27;
    border-color: #DC2626;
}

QPushButton#RecordButton[recording="true"] {
    background-color: #DC2626;
    border: 1px solid #F87171;
    color: #FFFFFF;
}

QFrame#EffectCard {
    background-color: #151923;
    border: 1px solid #242A38;
    border-radius: 8px;
}

QFrame#EffectCard[active="true"] {
    border: 1px solid #00A8CC;
    background-color: #171D29;
}

QCheckBox {
    spacing: 8px;
    font-weight: 600;
    color: #E2E8F0;
}

QCheckBox::indicator {
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid #3B445C;
    background-color: #0E1015;
}

QCheckBox::indicator:checked {
    background-color: #00D4FF;
    border-color: #00D4FF;
}

QSlider::groove:horizontal {
    height: 4px;
    background: #252C3D;
    border-radius: 2px;
}

QSlider::sub-page:horizontal {
    background: #00B8E6;
    border-radius: 2px;
}

QSlider::handle:horizontal {
    background: #E2E8F0;
    border: 1px solid #00D4FF;
    width: 12px;
    height: 12px;
    margin: -4px 0;
    border-radius: 6px;
}

QSlider::handle:horizontal:hover {
    background: #FFFFFF;
    border-color: #38BDF8;
}

QComboBox {
    background-color: #1D2230;
    color: #E2E8F0;
    border: 1px solid #2B3245;
    border-radius: 5px;
    padding: 4px 8px;
}

QComboBox::drop-down {
    border: none;
    width: 20px;
}

QComboBox QAbstractItemView {
    background-color: #181C27;
    color: #E2E8F0;
    border: 1px solid #2B3245;
    selection-background-color: #007799;
}

QScrollArea {
    border: none;
    background-color: #10131A;
}

QScrollBar:vertical {
    background: #10131A;
    width: 8px;
    margin: 0;
}

QScrollBar::handle:vertical {
    background: #2B3245;
    border-radius: 4px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #3F4A66;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QTabWidget#EffectTabs::pane {
    border: 1px solid #232836;
    border-radius: 6px;
    background-color: #10131A;
    padding: 6px;
    margin-top: -1px;
}

QTabWidget#EffectTabs QTabBar::tab {
    background-color: #161A24;
    color: #8B95AA;
    border: 1px solid #232836;
    border-bottom: none;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    padding: 6px 9px;
    margin-right: 2px;
    font-size: 11px;
    font-weight: 600;
}

QTabWidget#EffectTabs QTabBar::tab:hover {
    background-color: #1D2332;
    color: #CBD5E1;
}

QTabWidget#EffectTabs QTabBar::tab:selected {
    background-color: #1A2433;
    color: #00D4FF;
    border-color: #00A8CC;
}
"""
