# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Guard: every colour pairing the user actually reads must clear WCAG AA.

Two of these shipped broken for years -- error text at 3.68:1 and warning text at 3.20:1 --
because nobody measured. The pairings live in qml/ContrastProbe.qml so they are evaluated
against the real Globals singleton rather than against a copy of its values.
"""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QCoreApplication, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine

HYGU_ROOT = Path(__file__).resolve().parents[1]
PROBE = Path(__file__).resolve().parent / 'qml' / 'ContrastProbe.qml'


@pytest.fixture(scope='module')
def probe():
    app = QCoreApplication.instance() or QGuiApplication([])  # noqa: F841 - keep alive
    engine = QQmlEngine()
    # `import hygu.ui` resolves from the directory that CONTAINS hygu/.
    engine.addImportPath(str(HYGU_ROOT.parent))
    component = QQmlComponent(engine, QUrl.fromLocalFile(str(PROBE)))
    obj = component.create()
    assert obj is not None, [e.toString() for e in component.errors()]
    yield obj
    del obj
    del engine


def test_no_contrast_failures(probe):
    count = probe.property('failureCount')
    assert count == 0, (
        'Colour pairings below WCAG AA (fix the token in ui/Globals.qml):\n  '
        + probe.property('failureReport'))


def test_probe_actually_evaluated_its_checks(probe):
    """A probe that silently evaluated nothing would pass the test above vacuously."""
    assert probe.property('checksRun') >= 17
