PALETTES = {
    "Dark": {
        "bg": "#0B0D12",
        "sidebar": "#12141C",
        "panel": "#171A23",
        "text": "#F8FAFC",
        "muted": "#9CA3AF",
        "border": "#343646",
        "hover": "#252735",
        "primary": "#8B5CF6",
        "accent": "#A78BFA",
    },
    "Light": {
        "bg": "#F4F5F9",
        "sidebar": "#FFFFFF",
        "panel": "#FFFFFF",
        "text": "#161827",
        "muted": "#687085",
        "border": "#DDE0E8",
        "hover": "#EDE9FE",
        "primary": "#7C3AED",
        "accent": "#6D28D9",
    },
    "OLED": {
        "bg": "#000000",
        "sidebar": "#080808",
        "panel": "#101010",
        "text": "#FFFFFF",
        "muted": "#A1A1AA",
        "border": "#262626",
        "hover": "#1C1C1C",
        "primary": "#8B5CF6",
        "accent": "#A78BFA",
    },
}


def stylesheet(theme="Dark"):
    c = PALETTES.get(
        theme,
        PALETTES["Dark"]
    )

    return f"""
    QWidget {{
        background: {c['bg']};
        color: {c['text']};
        font-family: "Segoe UI";
        font-size: 14px;
    }}

    QFrame#sidebar {{
        background: {c['sidebar']};
        border-right: 1px solid {c['border']};
    }}

    QFrame#panel {{
        background: {c['panel']};
        border: 1px solid {c['border']};
        border-radius: 16px;
    }}

    QLabel, QCheckBox {{
        background: transparent;
    }}

    QLabel#brand {{
        color: {c['accent']};
        font-size: 28px;
        font-weight: 800;
    }}

    QLabel#heading {{
        font-size: 28px;
        font-weight: 700;
    }}

    QLabel#section {{
        font-size: 17px;
        font-weight: 600;
    }}

    QLabel#muted {{
        color: {c['muted']};
        font-size: 12px;
    }}

    QLabel#preview {{
        background: {c['bg']};
        border-radius: 12px;
        color: {c['muted']};
    }}

    QLabel#toast {{
        background: {c['panel']};
        border: 1px solid {c['accent']};
        border-radius: 10px;
        padding: 10px;
    }}

    QPushButton {{
        background: {c['panel']};
        border: 1px solid {c['border']};
        border-radius: 9px;
        padding: 10px 14px;
        font-weight: 600;
    }}

    QPushButton:hover {{
        background: {c['hover']};
        border-color: {c['accent']};
    }}

    QPushButton:pressed {{
        background: {c['hover']};
    }}

    QPushButton:disabled {{
        color: {c['muted']};
        border-color: {c['border']};
    }}

    QPushButton#primary {{
        background: {c['primary']};
        color: white;
        border: none;
    }}

    QPushButton#primary:hover {{
        background: #7C3AED;
    }}

    QPushButton#download {{
        background: #22C55E;
        color: #052E16;
        border: none;
        font-size: 16px;
    }}

    QPushButton#download:hover {{
        background: #16A34A;
    }}

    QPushButton#download:disabled,
    QPushButton#primary:disabled {{
        background: {c['hover']};
        color: {c['muted']};
    }}

    QPushButton#danger {{
        color: #EF4444;
    }}

    QPushButton#nav {{
        text-align: left;
        background: transparent;
        border: none;
        padding: 13px;
        font-weight: 500;
    }}

    QPushButton#nav:hover {{
        background: {c['hover']};
    }}

    QPushButton#nav:checked {{
        background: {c['hover']};
        color: {c['accent']};
        border-left: 3px solid {c['primary']};
    }}

    QLineEdit, QComboBox, QPlainTextEdit {{
        background: {c['bg']};
        border: 1px solid {c['border']};
        border-radius: 9px;
        padding: 9px;
        selection-background-color: {c['primary']};
    }}

    QLineEdit:focus,
    QComboBox:focus,
    QPlainTextEdit:focus {{
        border: 1px solid {c['accent']};
    }}

    QComboBox QAbstractItemView {{
        background: {c['panel']};
        selection-background-color: {c['primary']};
    }}

    QTableWidget {{
        background: {c['panel']};
        alternate-background-color: {c['bg']};
        border: 1px solid {c['border']};
        border-radius: 10px;
        gridline-color: {c['border']};
        selection-background-color: {c['hover']};
        selection-color: {c['text']};
    }}

    QHeaderView::section {{
        background: {c['sidebar']};
        color: {c['muted']};
        border: none;
        padding: 10px;
        font-weight: 600;
    }}

    QProgressBar {{
        background: {c['border']};
        border: none;
        border-radius: 6px;
        min-height: 10px;
        max-height: 10px;
    }}

    QProgressBar::chunk {{
        background: {c['primary']};
        border-radius: 6px;
    }}

    QSlider::groove:horizontal {{
        height: 5px;
        background: {c['border']};
        border-radius: 3px;
    }}

    QSlider::handle:horizontal {{
        width: 14px;
        margin: -5px 0;
        background: {c['accent']};
        border-radius: 7px;
    }}

    QScrollBar:vertical {{
        background: {c['bg']};
        width: 9px;
        margin: 0;
    }}

    QScrollBar::handle:vertical {{
        background: {c['border']};
        min-height: 30px;
        border-radius: 4px;
    }}

    QScrollBar::add-line:vertical,
    QScrollBar::sub-line:vertical {{
        height: 0;
    }}

    QToolTip {{
        background: {c['panel']};
        color: {c['text']};
        border: 1px solid {c['border']};
    }}
    """