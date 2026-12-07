"""
Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the GNU General Public License along with HyRAM+.
If not, see https://www.gnu.org/licenses/.

GUI test-suite configuration scoped to repo/tests/gui.

Forces headless-safe defaults before PySide6 / matplotlib are imported so the GUI
analysis tests can run without a display (e.g. on WSL or CI). Both settings honor
existing values in the environment so dev can override them.
"""
import os
import sys
from collections.abc import Iterator
from pathlib import Path

import pytest

# Render Qt off-screen (no windows pop up; works on headless hosts).
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
# Use the non-interactive matplotlib backend for plot generation during analyses.
os.environ.setdefault("MPLBACKEND", "Agg")

# Match the application bootstrap before any QML controls are loaded. Windows
# otherwise selects its native style, which does not permit the custom backgrounds
# and content items used by the application's Material controls.
from PySide6.QtQuickControls2 import QQuickStyle  # noqa: E402

QQuickStyle.setStyle("Material")

# Pin the app's directories to the test tree before any test imports the app.
# app_settings.init() treats pre-set values as deliberate pins, so this one
# assignment (rather than one per test class) keeps a standalone run of any single
# file from reading the user's real config.ini or writing analysis output into
# their real HyRAM+ data directory.
from hyramgui import app_settings  # noqa: E402  (env vars above must come first)

app_settings.BASE_DIR = Path(__file__).parent
app_settings.DATA_DIR = app_settings.BASE_DIR / 'out'
app_settings.SESSION_DIR = app_settings.BASE_DIR / 'out'
app_settings.SESSION_DIR.mkdir(exist_ok=True)


@pytest.fixture(scope="session", autouse=True)
def installed_offscreen_font() -> Iterator[None]:
    """Resolve macOS's offscreen font alias before QML diagnostics are captured."""
    if sys.platform != "darwin" or os.environ["QT_QPA_PLATFORM"] != "offscreen":
        yield
        return

    from PySide6.QtGui import QFontInfo, QGuiApplication

    app = QGuiApplication.instance() or QGuiApplication([])
    font = app.font()
    font.setFamily(QFontInfo(font).family())
    app.setFont(font)
    yield
