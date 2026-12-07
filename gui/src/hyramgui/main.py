#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import multiprocessing
import os
import sys

from pathlib import Path

from PySide6.QtCore import QLocale
from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle

import logging
from hyramgui import app_settings
from hyramgui.hygu.forms.fields_probabilistic import UncertainFormField
from hyramgui.hygu.models.fields import ChoiceField, IntField, StringField, NumField, NumListField, BoolField
from hyramgui.hygu.forms.fields import StringFormField, IntFormField, BoolFormField, NumFormField, NumListFormField, ChoiceFormField
from hyramgui.hygu.utils.fonts import apply_app_font

from hyramgui.models.fields import DistributionField, HyUncertainField
from hyramgui.forms.fields import DistributionFormField

"""
This file initializes the HyRAM+ GUI and backing data model.

Notes
-----
HyRAM-specific modules are imported below after logging is setup so the logging config can be centralized.

"""


def main():
    app_settings.init()
    log = logging.getLogger(app_settings.APPNAME)
    log.info(f'Initializing {app_settings.APPNAME}...')
    log.info(f"working dir: {app_settings.CWD_DIR}")
    log.info(f"data dir: {app_settings.DATA_DIR}")
    log.info(f"session dir: {app_settings.SESSION_DIR}")
    log.info(f'User set session dir? {app_settings.USER_SET_SESSION_DIR}')

    QLocale.setDefault(QLocale.system())

    # Build matplotlib's font cache once in the main process, before workers spawn for
    # analyses; otherwise every worker rebuilds it concurrently on first launch. With the
    # persistent MPLCONFIGDIR from global_settings the scan then happens once, ever.
    try:
        from matplotlib import font_manager as _fm
        _fm.fontManager  # noqa: B018 - touch to trigger the one-time cache build
    except Exception:
        log.warning("matplotlib font cache pre-warm skipped", exc_info=True)

    from hyramgui.hygu.displays import QueueDisplay
    from hyramgui.forms.app import HyramAppForm

    app_form = HyramAppForm()
    queue = QueueDisplay()
    app_form.set_queue(queue)
    app_form.analysisStarted.connect(queue.handle_new_analysis)

    if app_settings.IS_WINDOWS:
        icon_file = 'icon.ico'
        # support high DPI scaling on windows
        os.environ["QT_AUTO_SCREEN_SCALE_FACTOR"] = "1"
        os.environ["QT_ENABLE_HIGHDPI_SCALING"] = "1"
        os.environ["QT_SCALE_FACTOR"] = "1"
    else:
        icon_file = 'icon.icns'

    app = QGuiApplication(sys.argv)
    app.setApplicationName(app_settings.APPNAME)
    app.setApplicationDisplayName(app_settings.APPNAME)
    # The UI is written against the Material style: without this, Qt picks the
    # platform's native style, every Material property in the QML is ignored, and
    # the bundle has to carry the native style's plugins.
    QQuickStyle.setStyle('Material')
    # Before the engine loads: every control that sets no font of its own inherits this,
    # and Qt's own default would be a point size -- a third smaller on macOS than here.
    apply_app_font(app)
    icon_path = app_settings.CWD_DIR.joinpath('assets/logo/').joinpath(icon_file)
    app.setWindowIcon(QIcon(icon_path.as_posix()))

    engine = QQmlApplicationEngine()
    # Register the app directory as a QML import path so hygu is importable as a module
    # (e.g. import hygu.ui.components) rather than via depth-varying relative paths; it
    # holds both ui/ and hygu/ in dev and in the frozen bundle.
    engine.addImportPath(str(Path(__file__).resolve().parent))
    ctx = engine.rootContext()
    app_form.set_app(app)

    # Create references to fields so they're not GC'd
    session_dir = StringFormField(param=app_form.db.session_dir)

    param_refs = {}
    class_pairs = {ChoiceField: ChoiceFormField,
                   NumField: NumFormField,
                   DistributionField: DistributionFormField,
                   StringField: StringFormField,
                   NumListField: NumListFormField,
                   IntField: IntFormField,
                   BoolField: BoolFormField,
                   HyUncertainField: UncertainFormField,
                   }
    for attr, value in app_form.db.__dict__.items():
        fc = class_pairs.get(type(value), None)
        if fc is not None:
            form_param = fc(param=value)
            param_refs[attr] = form_param
            qml_name = attr + "_c"
            ctx.setContextProperty(qml_name, form_param)

    ctx.setContextProperty("app_form", app_form)
    ctx.setContextProperty("queue", queue)
    ctx.setContextProperty("session_dir_c", session_dir)

    qml_file = Path(__file__).resolve().parent / "ui/main.qml"
    engine.load(qml_file)

    if not engine.rootObjects():
        sys.exit(-1)

    exit_code = app.exec()

    # Drop the engine (and its bound object tree) before the context-property objects it
    # binds are GC'd; otherwise QML bindings can evaluate against freed C++ objects during
    # shutdown and segfault. The engine is Python-owned, so this runs its destructor now.
    del engine
    sys.exit(exit_code)


if __name__ == "__main__":
    multiprocessing.freeze_support()
    main()
