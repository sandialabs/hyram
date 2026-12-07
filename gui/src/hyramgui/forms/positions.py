#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Display physics coordinates in selected units while state remains in meters.

Unit selection reinterprets entered numbers, matching the QRA position table.
State owns the selected units and meter coordinates together for history and saves.
"""

from collections.abc import Callable

from PySide6.QtCore import QObject, Property, Signal, Slot

from ..hygu.forms.row_list import RowListModel
from ..models.utils import OCCUPANT_UNITS


class PositionTableForm(QObject):
    unitsChanged = Signal()

    def __init__(self, read_points: Callable[[], list],
                 write_point: Callable[[int, list], None],
                 read_units: Callable[[], int], write_units: Callable[[int], None],
                 parent: QObject) -> None:
        super().__init__(parent)
        self._read_points = read_points
        self._write_point = write_point
        self._read_units = read_units
        self._write_units = write_units
        self._units = read_units()
        self._rows = RowListModel(parent=self)
        self.refresh()

    @Property(QObject, constant=True)
    def rows(self) -> QObject:
        return self._rows

    @Property(list, constant=True)
    def unit_names(self) -> list:
        return [name for name, _, _ in OCCUPANT_UNITS]

    @Property(str, notify=unitsChanged)
    def unit_abbrev(self) -> str:
        return OCCUPANT_UNITS[self._units][1]

    @Property(int, notify=unitsChanged)
    def units(self) -> int:
        return self._units

    @Slot(int)
    def set_units(self, index: int) -> None:
        if not 0 <= index < len(OCCUPANT_UNITS) or index == self._units:
            return
        self._write_units(index)

    def refresh(self) -> None:
        units = self._read_units()
        changed = units != self._units
        self._units = units
        factor = OCCUPANT_UNITS[self._units][2]
        self._rows.sync([[float(value / factor) for value in point]
                         for point in self._read_points()])
        if changed:
            self.unitsChanged.emit()

    @Slot(int, int, float)
    def edit_coordinate(self, row: int, axis: int, value: float) -> None:
        points = self._read_points()
        if not 0 <= row < len(points) or not 0 <= axis < 3:
            return
        point = list(points[row])
        point[axis] = value * OCCUPANT_UNITS[self._units][2]
        self._write_point(row, point)
