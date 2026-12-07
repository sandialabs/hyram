# Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the GNU General Public License along with HyRAM+.
# If not, see https://www.gnu.org/licenses/.

"""Physics unit selection reinterprets entered numbers and survives history and saves."""
from collections.abc import Iterator
from copy import deepcopy

import pytest
from PySide6.QtGui import QGuiApplication

from hyramgui import app_settings
from hyramgui.forms.app import HyramAppForm
from hyramgui.models.utils import OCCUPANT_UNITS


@pytest.fixture
def position_form() -> Iterator[HyramAppForm]:
    app = QGuiApplication.instance() or QGuiApplication([])
    app_settings.init()
    form = HyramAppForm()
    yield form
    form.shutdown()


@pytest.mark.parametrize('table_name,key', [
    ('flame_positions', 'jet_flame_points'),
    ('overpressure_positions', 'uo_points'),
])
def test_position_units_reinterpret_numbers_and_restore_history(
        position_form: HyramAppForm, table_name: str, key: str) -> None:
    form = position_form
    table = getattr(form, table_name)
    original = deepcopy(getattr(form.db, key))
    for units, (_, abbreviation, factor) in enumerate(OCCUPANT_UNITS):
        table.set_units(units)
        assert table.unit_abbrev == abbreviation
        for row, point in enumerate(original):
            assert table.rows.data(table.rows.index(row)) == pytest.approx(point)
            assert getattr(form.db, key)[row] == pytest.approx(
                [value * factor for value in point])
    table.set_units(0)
    before_units = deepcopy(form.db.to_dict())
    table.set_units(2)
    assert table.units == 2
    form.undo()
    assert table.units == 0
    for row, point in enumerate(original):
        assert table.rows.data(table.rows.index(row)) == pytest.approx(point)
    form.redo()
    assert table.units == 2
    table.edit_coordinate(0, 0, -12.5)
    assert getattr(form.db, key)[0][0] == pytest.approx(-3.81)
    form.undo()
    assert table.rows.data(table.rows.index(0)) == pytest.approx(original[0])
    form.redo()
    assert table.rows.data(table.rows.index(0))[0] == pytest.approx(-12.5)
    saved = deepcopy(form.db.to_dict())
    table.set_units(0)
    assert table.rows.data(table.rows.index(0))[0] == pytest.approx(-12.5)
    assert getattr(form.db, key)[0][0] == pytest.approx(-12.5)
    form.db.load_data_from_dict(saved)
    assert table.units == 2
    assert table.rows.data(table.rows.index(0))[0] == pytest.approx(-12.5)
    assert getattr(form.db, key)[0][0] == pytest.approx(-3.81)
    # Files without unit metadata retain their meter interpretation.
    before_units.pop('jet_flame_points_units')
    before_units.pop('uo_points_units')
    form.db.load_data_from_dict(before_units)
    assert table.units == 0
    assert table.rows.data(table.rows.index(0)) == pytest.approx(original[0])
