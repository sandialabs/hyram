# Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the GNU General Public License along with HyRAM+.
# If not, see https://www.gnu.org/licenses/.

"""Reading a flame results table must not change the numeric analysis snapshot."""
from copy import deepcopy
import json

import pytest
from PySide6.QtCore import QLocale

from hyramgui import app_settings
from hyramgui.forms.results import AnalysisResultsForm
from hyramgui.models.models import State


@pytest.mark.parametrize('locale_name', ['en_US', 'de_DE', 'fr_FR'])
def test_flame_flux_table_repeated_reads_preserve_numeric_results(locale_name: str) -> None:
    app_settings.init()
    previous_locale = QLocale()
    try:
        QLocale.setDefault(QLocale(locale_name))
        state = State()
        state.jet_flux_data = [
            {'x': 1.0, 'y': 2.0, 'z': 3.0, 'flux': 1234.567},
            {'x': 0.0, 'y': 0.0, 'z': 0.0, 'flux': 0.0},
        ]
        original = deepcopy(state.jet_flux_data)
        form = AnalysisResultsForm(1, 'flame', State())
        form.update_from_state_object(state)
        first = form.jet_flux_data
        assert form.jet_flux_data == first
        assert form.property('jet_flux_data') == first
        assert state.jet_flux_data == original
        for rendered, source in zip(json.loads(first), original):
            value, valid = QLocale().toDouble(rendered['flux'])
            assert valid
            assert value == pytest.approx(source['flux'], rel=0.001)
            for axis in ('x', 'y', 'z'):
                assert rendered[axis] == source[axis]
    finally:
        QLocale.setDefault(previous_locale)
