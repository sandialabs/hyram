# Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with HELPR.

"""Expose editable rows without replacing delegates when a value changes.

Controllers retain ownership of validation and history. This adapter reports
value changes and contiguous insertions/removals to QML so focus and expansion
state survive edits to existing rows.
"""

from copy import deepcopy

from PySide6.QtCore import QAbstractListModel, QModelIndex, Qt


class RowListModel(QAbstractListModel):
    RowRole = Qt.ItemDataRole.UserRole + 1

    def __init__(self, rows=(), parent=None):
        super().__init__(parent)
        self._rows = deepcopy(list(rows))

    def roleNames(self):
        return {self.RowRole: b'rowData'}

    def rowCount(self, parent=QModelIndex()):
        return 0 if parent.isValid() else len(self._rows)

    def data(self, index, role=RowRole):
        if role == self.RowRole and index.isValid() and 0 <= index.row() < len(self._rows):
            row = self._rows[index.row()]
            return deepcopy(list(row) if isinstance(row, tuple) else row)
        return None

    def sync(self, rows):
        rows = deepcopy(list(rows))
        if len(rows) == len(self._rows):
            for position, row in enumerate(rows):
                if row != self._rows[position]:
                    self._rows[position] = row
                    index = self.index(position)
                    self.dataChanged.emit(index, index, [self.RowRole])
            return

        prefix = 0
        limit = min(len(rows), len(self._rows))
        while prefix < limit and rows[prefix] == self._rows[prefix]:
            prefix += 1
        suffix = 0
        while suffix < limit - prefix and rows[-suffix - 1] == self._rows[-suffix - 1]:
            suffix += 1
        old_end = len(self._rows) - suffix
        new_end = len(rows) - suffix
        if old_end > prefix:
            self.beginRemoveRows(QModelIndex(), prefix, old_end - 1)
            del self._rows[prefix:old_end]
            self.endRemoveRows()
        if new_end > prefix:
            self.beginInsertRows(QModelIndex(), prefix, new_end - 1)
            self._rows[prefix:prefix] = rows[prefix:new_end]
            self.endInsertRows()
