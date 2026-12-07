"""
Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.
"""
import pytest

from ..models.fields import NumListField
from ..utils.units_of_measurement import Pressure


def test_changing_the_unit_keeps_the_displayed_numbers():
    """As for a single value: the numbers in the box stay, and now mean the new unit."""
    field = NumListField(label='p', value=[13.8, 15.0], unit=Pressure.mpa, min_value=0, max_value=1e9)
    field.set_unit_from_display('bar')
    assert field.unit == Pressure.bar
    assert [float(v) for v in field.value] == pytest.approx([13.8, 15.0])
    assert field.value_raw == pytest.approx([1.38, 1.5])  # stored in MPa


@pytest.mark.parametrize('locale_name', ['en_US', 'de_DE', 'fr_FR'])
def test_list_entry_is_atomic_and_can_be_cleared(locale_name):
    from PySide6.QtCore import QLocale
    from ..forms.fields import NumListFormField

    previous = QLocale()
    locale = QLocale(locale_name)
    QLocale.setDefault(locale)
    try:
        field = NumListField(label='xs', value=[1.25, 2.5], min_value=0, max_value=2000)
        form = NumListFormField(param=field)
        decimal = locale.decimalPoint()
        for entry in [f'1{decimal}5 -1', f'1{decimal}5 2001', '1 inf', '1 nan', '1 1e400', '1 abc']:
            form.value = entry
            assert field.value_raw == [1.25, 2.5], entry
        form.value = locale.toString(1234.5, 'f', 1) + f' 2{decimal}5'
        assert field.value_raw == [1234.5, 2.5]
        form.value = ''
        assert field.value_raw == []
    finally:
        QLocale.setDefault(previous)


@pytest.mark.parametrize('values', [[0.125, 0.025], [1.234567e-11, 1234.567]])
def test_fresh_and_reloaded_lists_display_all_stored_digits(values):
    field = NumListField(label='xs', value=values)
    assert [float(v) for v in field.value] == pytest.approx(values, rel=1e-12, abs=1e-25)
    clone = NumListField(label='xs', value=[])
    clone.from_dict(field.to_dict())
    assert [float(v) for v in clone.value] == pytest.approx(values, rel=1e-12, abs=1e-25)


def test_individual_entries_keep_other_raw_values_and_refresh_on_model_load():
    from ..forms.fields import NumListFormField
    field = NumListField(label='p', value=[0.123456789123, 2.5], unit=Pressure.bar)
    form = NumListFormField(param=field)
    original = field.value_raw[0]
    form.set_entry(1, 4.75)
    assert field.value_raw[0] == original
    assert float(field.value[1]) == pytest.approx(4.75)
    for value in (-1, float('nan'), float('inf')):
        form.set_entry(1, value)
        assert float(field.value[1]) == pytest.approx(4.75)
    form.remove_entry(0)
    assert form.entries.rowCount() == 1
    form.remove_entry(0)
    assert field.value_raw == [] and form.entries.rowCount() == 0
    assert form.add_entry(1.25)
    assert form.entries.rowCount() == 1
    field.set_from_model([1.25, 2.5])
    assert form.entries.rowCount() == 2
    assert form.entries.data(form.entries.index(0)) == pytest.approx(12.5)


def test_added_list_entry_uses_explicit_value_and_preserves_existing_precision() -> None:
    from ..forms.fields import NumListFormField
    field = NumListField(label='p', value=[0.123456789123, 4.732], unit=Pressure.bar,
                         min_value=0, max_value=100)
    form = NumListFormField(param=field)
    original = list(field.value_raw)
    assert form.add_entry(7.5)
    assert field.value_raw[:-1] == original
    assert float(field.value[-1]) == pytest.approx(7.5)
    assert field.value_raw[-1] == pytest.approx(0.75)
    before = list(field.value_raw)
    for value in (-1, 1001, float('nan'), float('inf')):
        assert not form.add_entry(value)
        assert field.value_raw == before
