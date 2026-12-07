"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

DataTable interaction tests driven through the gallery's real delegates.
"""
import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import (QCoreApplication, QItemSelectionModel, QObject,
                            qInstallMessageHandler, QtMsgType)
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

from ..gallery.__main__ import GALLERY_QML, build_context
from ..gallery.stubs import ensure_config

_messages = []


def _handler(mode, ctx, message):
    if mode in (QtMsgType.QtWarningMsg, QtMsgType.QtCriticalMsg, QtMsgType.QtFatalMsg):
        _messages.append(message)


@pytest.fixture(scope='module')
def table(tmp_path_factory):
    """The gallery's DataTable, in a loaded scene."""
    ensure_config(tmp_path_factory.mktemp('data_table_cwd'))
    from PySide6.QtQuickControls2 import QQuickStyle
    QQuickStyle.setStyle('Material')  # match the hosts; no-op if controls already loaded
    app = QCoreApplication.instance() or QGuiApplication([])
    qInstallMessageHandler(_handler)

    engine = QQmlApplicationEngine()
    keep = []
    build_context(engine.rootContext(), keep)
    engine.load(str(GALLERY_QML))
    roots = engine.rootObjects()
    assert roots, 'the gallery scene did not load'

    widget = roots[0].findChild(QObject, 'galleryDataTable')
    assert widget is not None, 'the gallery has no DataTable named galleryDataTable'
    app.processEvents()

    yield app, widget

    import gc
    from shiboken6 import Shiboken
    widget = None
    if Shiboken.isValid(engine):
        engine.clearComponentCache()
        Shiboken.delete(engine)
    keep.clear()
    qInstallMessageHandler(None)
    gc.collect()


def _selection_rectangles(widget):
    return [child for child in widget.findChildren(QObject)
            if 'SelectionRectangle' in child.metaObject().className()]


def _table_view(widget):
    """Find the inner view without converting its QQuickTableView pointer property."""
    views = [child for child in widget.findChildren(QObject)
             if child.metaObject().className() == 'QQuickTableView']
    assert len(views) == 1, f'expected exactly one TableView inside the table, found {len(views)}'
    return views[0]


def test_table_survives_selecting_then_sorting(table):
    """Sorting clears selection before rebuilding transient cell delegates."""
    app, widget = table
    _messages.clear()

    # Selection state belongs to the stable table, not its cell delegates.
    rectangles = _selection_rectangles(widget)
    assert len(rectangles) == 1, \
        f'expected one SelectionRectangle on the table, found {len(rectangles)}'

    view = _table_view(widget)
    model = view.property('model')
    selection = view.property('selectionModel')
    assert selection is not None, 'the table has no selection model'
    rows = widget.property('nRows')
    assert rows > 1, 'need at least two rows to select a range and sort'

    select = QItemSelectionModel.SelectionFlag.Select
    for column_key in ('a', 'b', 'c'):
        # Select the range covered by a two-row, two-column drag.
        selection.select(model.index(0, 0), select)
        selection.select(model.index(1, 1), select)
        selection.setCurrentIndex(model.index(0, 0),
                                  QItemSelectionModel.SelectionFlag.Current)
        app.processEvents()
        assert selection.hasSelection(), 'the range did not select'

        widget.updateTable(column_key)
        app.processEvents()

        # Reordered rows invalidate the old selection indexes.
        assert not selection.hasSelection(), \
            f'the selection outlived the rows it pointed at (sorted by {column_key})'
        assert widget.property('nRows') == rows, 'sorting changed how many rows the table holds'
        assert len(_selection_rectangles(widget)) == 1, \
            'the rebuild left extra selection rectangles behind'

    # TableModel defines its own integer for the display role.
    display_role = next((role for role, name in model.roleNames().items()
                         if bytes(name) == b'display'), None)
    assert display_role is not None, 'the table model exposes no display role'
    values = [model.data(model.index(row, 2), display_role) for row in range(rows)]
    assert values == sorted(values), "sorting by the third column did not order the rows"


def test_columns_track_the_table_width(table):
    """Column width remains bound to table width across refreshes."""
    app, widget = table

    n_cols = widget.property('nCols')
    before = widget.property('colW')
    assert before > 0, 'the table has no column width'
    assert abs(before - widget.property('tableW') / n_cols) <= 1, \
        'columns do not split the table evenly'

    original_w = widget.property('tableW')
    try:
        widget.setProperty('tableW', original_w * 2)
        app.processEvents()
        widened = widget.property('colW')
        assert widened > before, 'widening the table did not widen its columns'

        widget.updateTable(None)
        app.processEvents()
        assert widget.property('colW') == widened, 'a refresh froze the column width again'
    finally:
        widget.setProperty('tableW', original_w)
        app.processEvents()


def _column(app, widget, index):
    """The visible values of one column, in the order the table currently holds them."""
    view = _table_view(widget)
    model = view.property('model')
    display_role = next((role for role, name in model.roleNames().items()
                         if bytes(name) == b'display'), None)
    assert display_role is not None, 'the table model exposes no display role'
    return [model.data(model.index(row, index), display_role)
            for row in range(widget.property('nRows'))]


def test_a_second_click_on_a_header_reverses_the_order(table):
    """A second click on the active header reverses its order."""
    app, widget = table

    widget.sortBy('a')
    app.processEvents()
    ascending = _column(app, widget, 0)
    assert ascending == sorted(ascending), 'the first click did not sort ascending'
    assert widget.property('sortDescending') is False

    widget.sortBy('a')
    app.processEvents()
    descending = _column(app, widget, 0)
    assert descending == sorted(descending, reverse=True), \
        'the second click on the same header did not reverse the order'
    assert widget.property('sortDescending') is True


def test_moving_to_another_column_starts_ascending_again(table):
    """A newly selected column starts in ascending order."""
    app, widget = table

    widget.sortBy('a')
    widget.sortBy('a')          # now descending
    app.processEvents()
    assert widget.property('sortDescending') is True

    widget.sortBy('b')
    app.processEvents()
    assert widget.property('sortDescending') is False
    assert widget.property('sortKey') == 'b'
    values = _column(app, widget, 1)
    assert values == sorted(values), 'the new column did not sort ascending'


def test_sorting_does_not_go_back_to_the_source(table):
    """Sorting cached rows does not re-read their source."""
    app, widget = table

    widget.refresh()
    app.processEvents()
    reads = widget.property('sourceReads')

    for key in ('a', 'a', 'b', 'c'):
        widget.sortBy(key)
        app.processEvents()
    assert widget.property('sourceReads') == reads, \
        'sorting re-read the table source'

    widget.refresh()
    app.processEvents()
    assert widget.property('sourceReads') == reads + 1, 'refresh did not re-read the source'


def test_a_refresh_keeps_the_order_the_table_is_in(table):
    """Refreshing source data preserves the active sort."""
    app, widget = table

    widget.sortBy('c')
    widget.sortBy('c')          # descending
    app.processEvents()
    before = _column(app, widget, 2)

    widget.refresh()
    app.processEvents()
    assert _column(app, widget, 2) == before, 'the refresh threw away the sort'


def test_numbers_written_by_the_locale_sort_numerically(table):
    """Result tables carry text like "10,25" under fr_FR; it must not sort as text."""
    from PySide6.QtCore import QLocale
    app, widget = table
    rows = [{"a": "10,25", "b": 0, "c": 0},
            {"a": "2", "b": 0, "c": 0},
            {"a": "1,5", "b": 0, "c": 0}]
    saved = QLocale()
    QLocale.setDefault(QLocale(QLocale.Language.French, QLocale.Country.France))
    try:
        widget.setProperty('sourceRowsJson', json.dumps(rows))
        widget.setProperty('sortKey', '')
        widget.setProperty('sortDescending', False)
        widget.refresh()
        widget.sortBy('a')
        app.processEvents()

        assert _column(app, widget, 0) == ['1,5', '2', '10,25']
    finally:
        QLocale.setDefault(saved)
        widget.setProperty('sourceRowsJson', '')
        widget.setProperty('sortKey', '')
        widget.setProperty('sortDescending', False)
        widget.refresh()
        app.processEvents()


def test_partially_numeric_text_uses_text_sorting(table):
    """A numeric prefix does not make an otherwise textual value numeric."""
    app, widget = table
    rows = [{"a": "2", "b": 0, "c": 0},
            {"a": "10x", "b": 0, "c": 0},
            {"a": "3", "b": 0, "c": 0}]
    try:
        widget.setProperty('sourceRowsJson', json.dumps(rows))
        widget.setProperty('sortKey', '')
        widget.setProperty('sortDescending', False)
        widget.refresh()
        widget.sortBy('a')
        app.processEvents()

        assert _column(app, widget, 0) == ['10x', '2', '3']
    finally:
        widget.setProperty('sourceRowsJson', '')
        widget.setProperty('sortKey', '')
        widget.setProperty('sortDescending', False)
        widget.refresh()
        app.processEvents()
