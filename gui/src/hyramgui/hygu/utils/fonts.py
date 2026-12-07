# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Pixel-sized default application font, set on the QGuiApplication before the QML engine
loads so every control Qt draws for us inherits it.

Qt's default app font is point-sized, and Qt scales point sizes by logical DPI (reported as
72 on macOS vs 96 elsewhere), so a point size renders a third smaller on macOS. QML controls
name a pixel size to avoid this; the controls Qt draws itself can only be reached here.
"""
from PySide6.QtGui import QFont

# Must equal Globals.fontSizeSm in ui/Globals.qml; tests/test_font_units.py enforces it.
CONTROL_FONT_PX = 12


def apply_app_font(app):
    """Give `app` a pixel-sized default font, so no control inherits a point size.

    Call once, on the QGuiApplication, before the QML engine loads.
    """
    font = app.font()
    font.setPixelSize(CONTROL_FONT_PX)
    app.setFont(font)
    return font
