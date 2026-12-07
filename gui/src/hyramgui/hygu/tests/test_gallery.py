"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Loads the component gallery (python -m hygu.gallery) offscreen and asserts it renders with
zero QML warnings. Complements test_component_smoke.py: the smoke test instantiates each
component in isolation; this loads them all together in one realistic scene, driving every
gallery tab.
"""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, qInstallMessageHandler, QtMsgType
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from ..gallery.__main__ import GALLERY_QML, build_context
from ..gallery.stubs import ensure_config

_ERROR_HINTS = ('.qml', 'cannot ', 'unable to', 'is not defined', 'non-existent',
                'referenceerror', 'typeerror', 'binding loop', 'isn\'t', 'no such')

_messages = []


def _handler(mode, ctx, message):
    if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        _messages.append(message)


def _qml_problems(messages):
    return [m for m in messages if any(h in m.lower() for h in _ERROR_HINTS)]


@pytest.fixture(scope='module')
def gallery_root(tmp_path_factory):
    ensure_config(tmp_path_factory.mktemp('gallery_cwd'))
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle('Material')  # match the hosts; no-op if controls already loaded
    app = QCoreApplication.instance() or QGuiApplication([])
    qInstallMessageHandler(_handler)

    engine = QQmlApplicationEngine()
    keep = []
    build_context(engine.rootContext(), keep)
    _messages.clear()
    engine.load(str(GALLERY_QML))
    roots = engine.rootObjects()
    root = roots[0] if roots else None

    yield app, root

    import gc
    from shiboken6 import Shiboken
    root = None
    if Shiboken.isValid(engine):
        engine.clearComponentCache()
        Shiboken.delete(engine)
    keep.clear()
    qInstallMessageHandler(None)
    gc.collect()


def test_gallery_loads_without_qml_warnings(gallery_root):
    app, root = gallery_root
    assert root is not None, 'gallery.qml failed to load a root object'
    problems = _qml_problems(_messages)
    assert problems == [], 'QML warnings while loading the gallery:\n  ' + '\n  '.join(problems)


def test_every_gallery_tab_renders_cleanly(gallery_root):
    app, root = gallery_root
    assert root is not None
    bar = root.property('header')
    assert bar is not None, 'gallery TabBar not found'
    count = bar.property('count')
    assert count and count >= 4, f'expected at least 4 gallery tabs, found {count}'
    failures = {}
    for i in range(count):
        _messages.clear()
        bar.setProperty('currentIndex', i)
        app.processEvents()
        app.processEvents()
        problems = _qml_problems(_messages)
        if problems:
            failures[i] = problems
    assert failures == {}, 'QML warnings while switching gallery tabs:\n' + \
        '\n'.join(f'  [tab {i}]\n    ' + '\n    '.join(msgs) for i, msgs in failures.items())
