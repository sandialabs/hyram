# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Guard: a section title renders larger than the body text beneath it.

Section headings shipped a third too small on Windows and Linux once, because a
pixel token was quoted on `font.pointSize` (see test_font_units for the mechanism).
The load gate and the no-QML-warnings gate never saw it -- the scene loaded fine,
the type was just the wrong size. So this measures the *rendered* title against
rendered body text, checking the size relationship rather than merely that things
instantiate.

The whole type scale is `font.pixelSize` (test_font_units enforces that, and that
Globals never branches a font token on the platform), and pixels are DPI-invariant.
So one measurement holds on every platform, i.e. at "both DPI classes": a level-1
title larger than body here is larger everywhere.
"""
import os
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest
from PySide6.QtCore import QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine

HYGU_ROOT = Path(__file__).resolve().parents[1]

# A level-1 section header and a plain body Text, side by side, so their rendered
# font sizes can be compared against the real Globals tokens.
_QML = b'''
import QtQuick
import hygu.ui
import hygu.ui.components

Item {
    property int titlePx: header.titleRef.font.pixelSize
    property int subPx: sub.titleRef.font.pixelSize
    property int bodyPx: body.font.pixelSize

    SectionHeader { id: header; level: 1; title: "Section title" }
    SectionHeader { id: sub; level: 2; title: "Subsection" }
    Text { id: body; text: "body text"; font.pixelSize: Globals.fontBody }
}
'''


@pytest.fixture(scope='module')
def probe():
    app = QGuiApplication.instance() or QGuiApplication([])  # noqa: F841 - keep alive
    engine = QQmlEngine()
    # `import hygu.ui[.components]` resolves from the directory that CONTAINS hygu/.
    engine.addImportPath(str(HYGU_ROOT.parent))
    component = QQmlComponent(engine)
    component.setData(_QML, QUrl())
    obj = component.create()
    assert obj is not None, [e.toString() for e in component.errors()]
    yield obj
    del obj
    del engine


def test_level1_title_larger_than_body(probe):
    title = probe.property('titlePx')
    body = probe.property('bodyPx')
    assert title > body, (
        f'A level-1 section title renders at {title}px, not larger than body text at '
        f'{body}px. A heading must outrank its body copy; check fontH1 and how '
        f'SectionHeader wires it (this is the regression class of the point/pixel bug).')


def test_headings_descend_by_level(probe):
    """Level 1 outranks level 2, which outranks body -- a real hierarchy, not a flat scale."""
    title, sub, body = (probe.property(k) for k in ('titlePx', 'subPx', 'bodyPx'))
    assert title >= sub >= body, (
        f'section heading sizes do not descend by level: '
        f'level-1 {title}px, level-2 {sub}px, body {body}px.')
