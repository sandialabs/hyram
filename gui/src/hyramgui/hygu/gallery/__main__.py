"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Entry point for the hygu component gallery: `python -m hygu.gallery`.
"""
import os
import sys
from pathlib import Path

# Newer Qt (6.11) can fail to create GL drawables on Linux; not a shipping target, so
# default the gallery to the software scenegraph there. Set QT_QUICK_BACKEND to override.
if sys.platform.startswith('linux'):
    os.environ.setdefault('QT_QUICK_BACKEND', 'software')

from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

# Importing these registers the hygu.classes QML types (field types come in via stubs).
from ..displays import QueueDisplay  # noqa: F401
from ..forms import forms as _forms  # noqa: F401
from .stubs import ensure_config, gallery_fields, num_field

GALLERY_QML = Path(__file__).parent / 'gallery.qml'


def build_context(ctx, keep):
    """Install the app-level names and stub fields on a QML context (style comes from Globals)."""
    from PySide6.QtCore import QObject
    # Bare QObjects (not None): enough for `app_form?.x` bindings to resolve, without the
    # per-property "cannot copy-convert NoneType" stderr noise setContextProperty(None) emits.
    for stub_name in ('app_form', 'queue'):
        stub = QObject()
        keep.append(stub)
        ctx.setContextProperty(stub_name, stub)
    ctx.setContextProperty('appDir', '')
    ctx.setContextProperty('param', num_field(keep))
    for name, field in gallery_fields(keep).items():
        ctx.setContextProperty(name, field)


def main():
    ensure_config()
    app = QGuiApplication(sys.argv)
    QQuickStyle.setStyle('Material')

    engine = QQmlApplicationEngine()
    keep = []
    build_context(engine.rootContext(), keep)
    engine.load(str(GALLERY_QML))
    if not engine.rootObjects():
        sys.exit(1)

    exit_code = app.exec()
    # Drop the engine before the app so QML teardown happens while Qt is alive.
    del engine
    sys.exit(exit_code)


if __name__ == '__main__':
    main()
