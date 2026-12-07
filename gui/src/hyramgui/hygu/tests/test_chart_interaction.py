"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Exercise Chart.js event subscriptions through actual QML pointer events.
"""
import json
import os
from pathlib import Path
from typing import Any

os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')

from PySide6.QtCore import QPoint, Qt, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlExpression
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QSignalSpy, QTest
from shiboken6 import Shiboken


def test_legend_pointer_click_toggles_once(tmp_path: Path) -> None:
    app = QGuiApplication.instance() or QGuiApplication([])
    source = tmp_path / 'ChartHost.qml'
    source.write_text('''
import QtQuick
import hygu.ui.charts
Chart {
    width: 640; height: 480
    chartType: "scatter"
    animationDuration: 0
    chartData: ({datasets: [
        {label: "First", data: [{x: 1, y: 2}]},
        {label: "Second", data: [{x: 2, y: 3}]}
    ]})
    chartOptions: ({animation: {duration: 0}, legend: {position: "right"}})
}
''')
    view = QQuickView()
    view.engine().addImportPath(str(Path(__file__).resolve().parents[2]))
    view.setSource(QUrl.fromLocalFile(str(source)))
    assert not view.errors(), view.errors()
    chart = view.rootObject()
    painted = QSignalSpy(chart.painted)
    view.show()
    assert painted.count() or painted.wait(2000)

    def evaluate(expression: str) -> Any:
        expr = QQmlExpression(view.engine().rootContext(), chart, expression)
        value, undefined = expr.evaluate()
        assert not expr.hasError(), expr.error().toString()
        assert not undefined
        return value

    try:
        for visible in (False, True):
            box = json.loads(evaluate('JSON.stringify(jsChart.legend.legendHitBoxes[0])'))
            point = QPoint(round(box['left'] + box['width'] / 2),
                           round(box['top'] + box['height'] / 2))
            QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, point)
            app.processEvents()
            assert evaluate('jsChart.isDatasetVisible(0)') == visible
            assert evaluate('jsChart.isDatasetVisible(1)')
            assert evaluate('jsChart.legend.legendItems[0].hidden') != visible
        # A chart that disables click events must keep its dataset visible.
        evaluate('jsChart.options.events = ["mousemove", "mouseout"]')
        QTest.mouseClick(view, Qt.LeftButton, Qt.NoModifier, point)
        assert evaluate('jsChart.isDatasetVisible(0)')
    finally:
        view.hide()
        Shiboken.delete(view)
