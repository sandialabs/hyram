# Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with HELPR.

"""Editable rows preserve indexes across ordinary edits and structural changes."""

from PySide6.QtCore import QPersistentModelIndex

from ..forms.row_list import RowListModel


def test_edit_and_insert_preserve_existing_row_identity():
    model = RowListModel([{'name': 'a'}, {'name': 'b'}])
    second = QPersistentModelIndex(model.index(1))
    changes = []
    model.dataChanged.connect(lambda first, last, roles: changes.append(first.row()))
    model.sync([{'name': 'a'}, {'name': 'edited'}])
    assert second.isValid() and second.data(model.RowRole) == {'name': 'edited'}
    assert changes == [1]
    model.sync([{'name': 'new'}, {'name': 'a'}, {'name': 'edited'}])
    assert second.row() == 2 and second.data(model.RowRole) == {'name': 'edited'}
    model.sync([{'name': 'new'}, {'name': 'edited'}])
    assert second.row() == 1 and second.data(model.RowRole) == {'name': 'edited'}
    model.sync([])
    assert not second.isValid() and model.rowCount() == 0


def test_rows_are_snapshots_and_noop_sync_emits_no_change():
    original = [[1, 2, 3]]
    model = RowListModel(original)
    original[0][0] = 4
    returned = model.data(model.index(0))
    returned[0] = 5
    assert model.data(model.index(0)) == [1, 2, 3]
    changes = []
    model.dataChanged.connect(lambda *args: changes.append(args))
    model.sync([[1, 2, 3]])
    assert changes == []


def test_position_tuples_are_exposed_as_qml_numeric_lists():
    model = RowListModel([(1.25, 2.5, 3.75)])
    assert model.data(model.index(0)) == [1.25, 2.5, 3.75]
