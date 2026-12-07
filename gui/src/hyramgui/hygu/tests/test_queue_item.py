"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Queue-row layout, hover, and pointer interaction tests.
"""
import os
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
os.environ.setdefault("QT_QUICK_BACKEND", "software")

from PySide6.QtCore import QObject, QPoint, Qt, QUrl, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent
from PySide6.QtQuick import QQuickView

from ..forms.results import ResultsForm
from ..models.models import ModelBase
from ..gallery.stubs import ensure_config

HYGU_ROOT = Path(__file__).resolve().parents[1]
ROW_WIDTH = 250
WINDOW = (900, 650)

# QueueItem receives its required form as an initial property below.
HOST_QML = """
import QtQuick

Rectangle {
    width: %d; height: %d
    color: "white"
    property var removed: []
    property var canceled: []

    // Minimal ListView callbacks used by the delegate.
    function removeItem(idx) { removed = removed.concat([idx]); }
    function analysisCanceled(idx) { canceled = canceled.concat([idx]); }
}
"""


# Keep Qt dependencies alive through asynchronous view teardown.
_KEEP = []


class _AppFormStub(QObject):
    """Answers the queue's progress poll and records a cancellation."""

    def __init__(self):
        super().__init__()
        self.canceled = []
        self.label = ''
        self.fraction = -1.0

    @Slot(int, result=str)
    def analysis_progress(self, ac_id):
        return self.label

    @Slot(int, result=float)
    def analysis_progress_fraction(self, ac_id):
        return self.fraction

    @Slot(int)
    def cancel_analysis(self, ac_id):
        self.canceled.append(ac_id)


class _ContainerStub(QObject):
    """The results view a click on the row itself opens."""

    def __init__(self):
        super().__init__()
        self.shown = []

    @Slot(QObject, int)
    def show(self, fm, idx):
        self.shown.append(idx)


class _Row:
    """Drive a queue row through a real window."""

    def __init__(self, tmp_path, name='Analysis 1 - QRA (UQ)'):
        from PySide6.QtTest import QTest
        self.QTest = QTest
        ensure_config(tmp_path)
        self.app = QGuiApplication.instance() or QGuiApplication([])
        self.app_form = _AppFormStub()
        self.container = _ContainerStub()

        model = ModelBase()
        model.analysis_name.value = name
        self.form = ResultsForm(1, model)

        qml = tmp_path / 'QueueHost.qml'
        qml.write_text(HOST_QML % WINDOW)

        self.view = QQuickView()
        self.view.engine().addImportPath(str(HYGU_ROOT.parent))
        ctx = self.view.engine().rootContext()
        ctx.setContextProperty('app_form', self.app_form)
        ctx.setContextProperty('resultContainer', self.container)
        ctx.setContextProperty('appDir', str(HYGU_ROOT) + '/')
        self.view.setResizeMode(QQuickView.SizeRootObjectToView)
        self.view.setSource(QUrl.fromLocalFile(str(qml)))
        self.view.resize(*WINDOW)
        self.view.show()
        assert self.view.status() != QQuickView.Error, [
            e.toString() for e in self.view.errors()]
        self.root = self.view.rootObject()
        # The host answers for the ListView the delegate talks to in the app.
        ctx.setContextProperty('queueListView', self.root)

        component = QQmlComponent(
            self.view.engine(),
            QUrl.fromLocalFile(str(HYGU_ROOT / 'ui/components/QueueItem.qml')))
        self.item = component.createWithInitialProperties(
            {'fm': self.form, 'qIndex': 3, 'width': ROW_WIDTH})
        assert self.item is not None, [e.toString() for e in component.errors()]
        self.item.setParentItem(self.root)
        self.item.setX(WINDOW[0] - ROW_WIDTH - 20)
        self.item.setY(WINDOW[1] - 110)
        _KEEP.append(component)
        self.settle()

    def settle(self, ms=350):
        """Process bindings, animations, and progress polling."""
        end = time.time() + ms / 1000
        while time.time() < end:
            self.app.processEvents()
            time.sleep(0.01)

    def close(self):
        # Destroy the row while its bound form is still alive.
        self.item.setParentItem(None)
        self.item.deleteLater()
        self.settle(80)
        self.view.hide()
        self.settle(50)
        _KEEP.append((self.form, self.view, self.app_form, self.container))

    def labels(self):
        """Every visible piece of text in the row, as (text, left, right)."""
        out = []
        for child in self.item.findChildren(QObject):
            if not child.metaObject().className().startswith(('QQuickText', 'QQuickLabel')):
                continue
            text = child.property('text') or ''
            if not child.property('visible') or not text.strip():
                continue
            left = child.property('x')
            out.append((text, left, left + child.property('width')))
        return out

    def button(self, img):
        return next((c for c in self.item.findChildren(QObject)
                     if c.property('img') == img), None)

    def _point(self, item, dx=None, dy=None):
        dx = item.property('width') / 2 if dx is None else dx
        dy = item.property('height') / 2 if dy is None else dy
        pt = item.mapToItem(None, dx, dy)
        return QPoint(int(pt.x()), int(pt.y()))

    def hover(self, item, dx=None, dy=None, ms=350):
        self.QTest.mouseMove(self.view, self._point(item, dx, dy))
        self.settle(ms)

    def click(self, item):
        pt = self._point(item)
        self.QTest.mousePress(self.view, Qt.LeftButton, Qt.NoModifier, pt)
        self.settle(120)
        self.QTest.mouseRelease(self.view, Qt.LeftButton, Qt.NoModifier, pt)
        self.settle()


@pytest.fixture
def row(tmp_path):
    r = _Row(tmp_path)
    yield r
    r.close()


class TestRowLayout:
    """A queue row is narrow, and everything on it has to fit side by side."""

    def test_a_long_name_does_not_run_over_the_readouts(self, row):
        row.form.started = True
        row.app_form.label, row.app_form.fraction = '6 / 13', 6 / 13
        row.settle(1300)   # the row polls its progress once a second

        shown = row.labels()
        name = next((t for t in shown if 'Analysis 1' in t[0]), None)
        assert name is not None, f'the name is not drawn: {shown}'
        for text, left, _right in shown:
            if text == name[0]:
                continue
            assert name[2] <= left + 0.5, (
                f'the name runs to {name[2]:.0f}, over {text!r} which starts at {left:.0f}')

    def test_a_finished_run_keeps_no_leftover_step_count(self, row):
        row.form.started = True
        row.app_form.label, row.app_form.fraction = '6 / 13', 6 / 13
        row.settle(1300)
        row.form.finish_state_update()
        row.settle(1300)
        assert not any('/' in text for text, _l, _r in row.labels()), row.labels()

    def test_removing_the_result_form_clears_dependent_bindings(self, row):
        """A ListView may release its QObject before the delegate finishes teardown."""
        assert row.item.setProperty('fm', None)
        row.settle()

        assert row.item.property('a_id') == 0
        assert not row.item.property('_running')
        assert not any('Analysis 1' in text for text, _l, _r in row.labels())


class TestReachingTheButtons:
    """The drawer that carries Cancel and Delete has to survive the trip to them."""

    def _drawer_stays_open(self, row, img):
        button = row.button(img)
        assert button is not None, f'no {img} button'
        drawer = button.parent()
        row.hover(row.item, dx=30)
        assert drawer.property('visible'), 'hovering the row did not open the drawer'
        row.hover(button, ms=900)   # long enough for the button's own tooltip
        assert drawer.property('visible'), (
            'the drawer closed as the pointer arrived on its button')
        return button

    def test_cancel_can_be_reached_and_pressed(self, row):
        row.form.started = True
        row.settle()
        button = self._drawer_stays_open(row, 'xmark-solid')
        row.click(button)
        assert row.app_form.canceled == [1], 'the analysis was not canceled'
        assert list(row.root.property('canceled').toVariant()) == [3]

    def test_delete_can_be_reached_and_pressed(self, row):
        row.form.started = True
        row.form.finish_state_update()
        row.settle()
        button = self._drawer_stays_open(row, 'trash-solid')
        row.click(button)
        assert list(row.root.property('removed').toVariant()) == [3]

    def test_pressing_a_button_does_not_also_open_the_results(self, row):
        row.form.started = True
        row.form.finish_state_update()
        row.settle()
        button = self._drawer_stays_open(row, 'trash-solid')
        row.click(button)
        assert row.container.shown == [], (
            'the press fell through to the row and opened the results')
