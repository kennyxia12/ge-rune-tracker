"""Colors and the Qt style sheet."""

RUNE_COLORS = {"gold": "#ffd75e", "purple": "#b48cff", "blue": "#6cb4ff"}

STYLE_SHEET = """
* { font-family: "Segoe UI"; font-size: 12px; color: #d8d4cc; }
#panel { background: rgba(20, 18, 22, 235); border: 1px solid #5a4a2a; border-radius: 6px; }
#settings { background: #1c191f; }
QLineEdit { background: #2a262e; border: 1px solid #45404c; border-radius: 4px; padding: 4px; }
QLineEdit:focus { border-color: #e0b34a; }
QCheckBox::indicator {
    width: 12px; height: 12px; background: #2a262e; border: 1px solid #6b6670; border-radius: 3px;
}
QCheckBox::indicator:checked { background: #e0b34a; border-color: #e0b34a; }
QCheckBox:focus { color: #ffffff; }
QToolTip { background: #141216; color: #d8d4cc; border: 1px solid #5a4a2a; padding: 4px; }
QPushButton {
    background: #2a262e; border: 1px solid #45404c; border-radius: 4px; padding: 4px 8px;
}
QPushButton:hover { background: #37323d; }
QPushButton:disabled { color: #6b6670; }
QPushButton[rune="true"]:checked { background: #6b5320; border: 1px solid #e0b34a; color: #fff3d0; }
#pill { background: #1c191f; border: 1px solid #e0b34a; font-weight: bold; padding: 6px 10px; }
#section { background: transparent; border: none; text-align: left; padding: 2px 0; }
#section:hover { color: #ffffff; }
#title { font-weight: bold; color: #e0b34a; }
#muted { color: #9a95a0; }
#warning { color: #ff9d7a; }
"""
