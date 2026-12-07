"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Generic component smoke test: instantiates every hygu QML component offscreen and asserts it
creates a non-null object with zero QML warnings.

Components read style tokens (color_primary, paramLabelWidth, ...) as bare identifiers that
resolve up the QML scope chain to the host app's root window, so each component is created in
an engine whose root context stubs the full token contract plus the app-level names
(app_form, queue, appDir) — see gallery/stubs.py. Components that require typed Python form
fields (property NumFormField param, ...) receive fresh stub fields as initial properties.

The message-handler + known-issues-baseline technique is generalized from hyram's
tests/gui/test_qml_load.py. A failure here means a component references an undefined name,
binds against a null/missing property at creation, or otherwise warns - the classes of bug
that are invisible to the model/form-layer tests.
"""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QObject, QCoreApplication, QEvent, QUrl, qInstallMessageHandler, QtMsgType
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine
from PySide6.QtQuick import QQuickItem

# Importing these modules registers the hygu.classes QML types as a side effect (the field
# and results types come in via gallery.stubs).
from ..displays import QueueDisplay  # noqa: F401
from ..forms import forms as _forms  # noqa: F401
from ..forms.row_list import RowListModel
from ..gallery.stubs import (bool_field, choice_field, ensure_config, int_field, num_field,
                             num_list_field, results_form, string_field,
                             uncertain_field)

UI_DIR = Path(__file__).resolve().parents[1] / 'ui'

# Directories scanned for instantiable components. Every shipped UI file must instantiate
# from its own location; there is no non-instantiable scaffold tree (the old ui/templates
# copy-into-app scaffolds were deleted - a host app composes the real FormPage/ResultPage
# bases plus the gallery instead).
COMPONENT_DIRS = ('components', 'components/buttons', 'parameters', 'pages')

# Non-component files within the scanned directories.
EXCLUDED_FILES = {
    'Globals.qml',  # pragma Singleton - not directly instantiable
}

# Substrings that mark a captured Qt message as a real QML problem (vs offscreen-platform noise).
_ERROR_HINTS = ('.qml', 'cannot ', 'unable to', 'is not defined', 'non-existent',
                'referenceerror', 'typeerror', 'binding loop', 'isn\'t', 'no such')

# Pre-existing issues, baselined so the test guards against NEW ones; SHRINK this as they are
# fixed. Maps component filename -> tuple of issues, each a tuple of substrings that must ALL
# appear in a message for it to be considered known.
_KNOWN_ISSUES = {}

_messages = []


def _handler(mode, ctx, message):
    if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        _messages.append(message)


def _qml_problems(messages, component_name):
    known = _KNOWN_ISSUES.get(component_name, ())
    return [m for m in messages
            if any(h in m.lower() for h in _ERROR_HINTS)
            and not any(all(s in m for s in issue) for issue in known)]


def _component_files():
    files = []
    for d in COMPONENT_DIRS:
        files.extend(f for f in sorted((UI_DIR / d).glob('*.qml'))
                     if f.name not in EXCLUDED_FILES)
    return files


# Typed initial properties per component (filename stem). Components not listed are created
# with no initial properties beyond `parent`.
def position_rows(keep):
    model = RowListModel([[0.0, 1.0, 2.0]])
    keep.append(model)
    return model


COMPONENT_PROPS = {
    'FloatParamField': lambda keep: {'param': num_field(keep)},
    'NumPairParamField': lambda keep: {'param1': num_field(keep), 'param2': num_field(keep)},
    'NumListParamField': lambda keep: {'param': num_list_field(keep)},
    'NumListEntriesParamField': lambda keep: {'param': num_list_field(keep)},
    'PositionRows': lambda keep: {'rows': position_rows(keep)},
    'IntParamField': lambda keep: {'param': int_field(keep)},
    'BoolParamField': lambda keep: {'param': bool_field(keep)},
    'ChoiceParamField': lambda keep: {'param': choice_field(keep)},
    'StringParamField': lambda keep: {'param': string_field(keep)},
    'UncertainParamField': lambda keep: {'param': uncertain_field(keep)},
    'ReadOnlyParamField': lambda keep: {'param': uncertain_field(keep)},
    'FileSelector': lambda keep: {'param': string_field(keep, value='/path/to/data.csv')},
    'DirectorySelector': lambda keep: {'param': string_field(keep, value='/path/to/output')},
    # Inner inputs read `paramRef[field]`; hosts always set `field` alongside them.
    'DoubleTextInput': lambda keep: {'field': 'value'},
    'StringTextField': lambda keep: {'field': 'value'},
    'ReadOnlyText': lambda keep: {'field': 'value'},
    # QueueItem binds fm.<attr> unguarded at creation; hosts always hand it a live form.
    'QueueItem': lambda keep: {'fm': results_form(keep)},
}


# ==================== Fixtures ====================

class _QmlEnv:
    def __init__(self, app, engine, host):
        self.app = app
        self.engine = engine
        self.host = host
        self.keep = []


@pytest.fixture(scope='module')
def qml_env(tmp_path_factory):
    # ModelBase (needed for the QueueItem stub) requires a configured working directory.
    ensure_config(tmp_path_factory.mktemp('smoke_cwd'))

    app = QCoreApplication.instance() or QGuiApplication([])
    qInstallMessageHandler(_handler)

    engine = QQmlEngine()
    env = _QmlEnv(app, engine, None)
    ctx = engine.rootContext()
    # App-level names some components reference bare (guarded with ?. or only used in
    # handlers); null is enough for them to resolve.
    ctx.setContextProperty('app_form', None)
    ctx.setContextProperty('queue', None)
    ctx.setContextProperty('appDir', '')
    # Inner inputs (DoubleTextInput, ...) resolve `param` from the enclosing form's scope;
    # standalone they get it from the root context. Components with their own typed `param`
    # property shadow this.
    ctx.setContextProperty('param', num_field(env.keep))

    # Host item so parent-relative bindings (Popup x/y, width: parent.width) resolve.
    # The base URL must be file-like; exotic schemes leave the component stuck in Loading.
    host_comp = QQmlComponent(engine)
    host_comp.setData(b'import QtQuick\nItem { width: 1400; height: 1000 }',
                      QUrl.fromLocalFile(str(Path(__file__).parent / '_smoke_host.qml')))
    env.host = host_comp.create()
    assert env.host is not None, 'failed to create host item: ' + \
        '; '.join(e.toString() for e in host_comp.errors())

    yield env

    # Destroy the engine deterministically while the QGuiApplication is still alive; leaving
    # it to interpreter-exit GC destroys it after Qt teardown has begun, which segfaults.
    import gc
    from shiboken6 import Shiboken
    env.host = None
    if Shiboken.isValid(engine):
        engine.clearComponentCache()
        Shiboken.delete(engine)
    env.keep.clear()
    qInstallMessageHandler(None)
    gc.collect()


# ==================== Tests ====================

@pytest.mark.parametrize('qml_file', _component_files(),
                         ids=lambda p: str(p.relative_to(UI_DIR)))
def test_component_instantiates_cleanly(qml_file, qml_env):
    _messages.clear()
    keep = []
    component = QQmlComponent(qml_env.engine, QUrl.fromLocalFile(str(qml_file)))
    assert component.status() == QQmlComponent.Status.Ready, \
        f'{qml_file.name} failed to compile:\n  ' + \
        '\n  '.join(e.toString() for e in component.errors())

    props = COMPONENT_PROPS.get(qml_file.stem, lambda keep: {})(keep)
    props.setdefault('parent', qml_env.host)
    obj = component.createWithInitialProperties(props)
    try:
        qml_env.app.processEvents()
        qml_env.app.processEvents()
        assert obj is not None, \
            f'{qml_file.name} failed to instantiate:\n  ' + \
            '\n  '.join(e.toString() for e in component.errors())
        problems = _qml_problems(_messages, qml_file.name)
        assert problems == [], \
            f'QML warnings while instantiating {qml_file.name}:\n  ' + '\n  '.join(problems)
    finally:
        if obj is not None:
            if isinstance(obj, QQuickItem):
                obj.setParentItem(None)
            obj.deleteLater()
            qml_env.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qml_env.app.processEvents()


def test_all_component_dirs_scanned():
    """Guard the glob: every scanned directory exists and yields components."""
    for d in COMPONENT_DIRS:
        assert (UI_DIR / d).is_dir(), f'missing component directory: {d}'
    names = [f.name for f in _component_files()]
    assert len(names) == len(set(names)) and len(names) > 30, \
        f'unexpected component census ({len(names)}): {names}'


def test_numeric_entry_list_caps_long_lists_and_aligns_its_editor(qml_env):
    """Long numeric lists scroll in place with their editor in the input column."""
    _messages.clear()
    keep = []
    field = num_list_field(keep, value=range(30), max_value=100)
    qml_file = UI_DIR / 'parameters' / 'NumListEntriesParamField.qml'
    component = QQmlComponent(qml_env.engine, QUrl.fromLocalFile(str(qml_file)))
    obj = component.createWithInitialProperties({
        'parent': qml_env.host,
        'param': field,
        'afterText': 's',
    })
    try:
        qml_env.app.processEvents()
        assert obj is not None
        row_height = obj.property('rowHeight')
        entry_list = obj.findChild(QObject, '.list')
        heading = obj.findChild(QObject, '.heading')
        unit = obj.findChild(QObject, '.unit')
        editor = obj.findChild(QObject, '.editor')
        assert entry_list.property('height') == 8 * row_height
        assert heading.property('font').weight() > 400
        assert unit.property('text') == '(s)'
        assert obj.property('labelWidth') == 120
        assert editor.property('x') > heading.property('x')
        assert _qml_problems(_messages, qml_file.name) == []
    finally:
        if obj is not None:
            obj.setParentItem(None)
            obj.deleteLater()
            qml_env.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qml_env.app.processEvents()
        qml_env.keep.extend(keep)


def test_height_driven_image_accepts_an_explicit_width_without_a_binding_loop(qml_env):
    _messages.clear()
    qml_file = UI_DIR / 'components' / 'SimImage.qml'
    component = QQmlComponent(qml_env.engine, QUrl.fromLocalFile(str(qml_file)))
    obj = component.createWithInitialProperties({
        'parent': qml_env.host,
        'w': 320,
        'useHeight': True,
    })
    try:
        qml_env.app.processEvents()
        assert obj is not None
        assert obj.property('width') == 320
        assert obj.property('height') == 450
        assert _qml_problems(_messages, qml_file.name) == []
    finally:
        if obj is not None:
            obj.setParentItem(None)
            obj.deleteLater()
            qml_env.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
            qml_env.app.processEvents()
