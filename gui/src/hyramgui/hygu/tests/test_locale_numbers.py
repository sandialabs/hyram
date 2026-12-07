"""
Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Test number entry and display against Qt's locale data.
"""
import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QCoreApplication, QLocale, QUrl
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlComponent, QQmlEngine

from ..models.fields import NumField, NumListField

HYGU_ROOT = Path(__file__).resolve().parents[1]
PROBE = Path(__file__).resolve().parent / 'qml' / 'LocaleNumberProbe.qml'

# Each pairs the decimal and group separators differently.
FRENCH = QLocale(QLocale.Language.French, QLocale.Country.France)
GERMAN = QLocale(QLocale.Language.German, QLocale.Country.Germany)
US = QLocale(QLocale.Language.English, QLocale.Country.UnitedStates)
C_LOCALE = QLocale(QLocale.Language.C)
ALL = [FRENCH, GERMAN, US, C_LOCALE]
ALL_IDS = ['fr_FR', 'de_DE', 'en_US', 'C']
COMMA_DECIMAL = [FRENCH, GERMAN]
COMMA_IDS = ['fr_FR', 'de_DE']


@pytest.fixture
def probe_in():
    """Builds the probe under a locale; the engine reads the default locale as it builds."""
    app = QCoreApplication.instance() or QGuiApplication([])  # noqa: F841 - keep alive
    saved = QLocale()
    created = []

    def build(locale):
        QLocale.setDefault(locale)
        engine = QQmlEngine()
        engine.addImportPath(str(HYGU_ROOT.parent))
        component = QQmlComponent(engine, QUrl.fromLocalFile(str(PROBE)))
        obj = component.create()
        assert obj is not None, [e.toString() for e in component.errors()]
        created.append((engine, component, obj))
        return obj

    yield build
    QLocale.setDefault(saved)


def is_nan(value):
    return value != value


def test_the_probe_sees_the_locale_it_was_built_in(probe_in):
    assert probe_in(FRENCH).decimalPoint() == ','
    assert probe_in(C_LOCALE).decimalPoint() == '.'


@pytest.mark.parametrize('locale', COMMA_DECIMAL, ids=COMMA_IDS)
def test_a_comma_decimal_is_read_as_a_decimal(locale, probe_in):
    probe = probe_in(locale)
    assert probe.parse('3,0') == pytest.approx(3.0)
    assert probe.parse('-2,5') == pytest.approx(-2.5)


def test_c_notation_still_reads_under_c(probe_in):
    probe = probe_in(C_LOCALE)
    assert probe.parse('3.0') == pytest.approx(3.0)
    assert probe.parse('1.234e-11') == pytest.approx(1.234e-11)


@pytest.mark.parametrize('locale', ALL, ids=ALL_IDS)
def test_unreadable_text_is_not_a_number(locale, probe_in):
    """Anything that is not NaN here reaches the model."""
    probe = probe_in(locale)
    for text in ('abc', '', '   ', '12abc', '1,2,3', '1,2,3.4.5'):
        assert is_nan(probe.parse(text)), text


@pytest.mark.parametrize('locale, text', [(GERMAN, '1.5'), (US, '1,5')], ids=['de_DE', 'en_US'])
def test_the_other_locales_decimal_mark_is_not_read_as_grouping(locale, text, probe_in):
    assert is_nan(probe_in(locale).parse(text))


@pytest.mark.parametrize('locale', COMMA_DECIMAL, ids=COMMA_IDS)
def test_the_box_shows_the_mark_the_box_accepts(locale, probe_in):
    assert probe_in(locale).display(3.5) == '3,5'


@pytest.mark.parametrize('locale', COMMA_DECIMAL, ids=COMMA_IDS)
def test_preformatted_text_keeps_everything_but_the_decimal_mark(locale, probe_in):
    probe = probe_in(locale)
    assert probe.localize('3.500e-05 kg/s.') == '3,500e-05 kg/s.'
    assert probe.localize('Sec. 2') == 'Sec. 2'


def test_preformatted_text_is_unchanged_under_c(probe_in):
    assert probe_in(C_LOCALE).localize('3.500e-05') == '3.500e-05'


def test_numeric_field_serialization_stays_in_c_notation():
    saved = QLocale()
    try:
        QLocale.setDefault(FRENCH)
        fields = [
            NumField(label='x', value=1.25, min_value=0.5, max_value=2.5),
            NumListField(label='xs', value=[1.25], min_value=0.5, max_value=2.5),
        ]
        for field in fields:
            data = field.to_dict()
            assert data['min_value'] == '0.500'
            assert data['max_value'] == '2.5'
            clone = type(field)(label='clone', value=data['value'])
            clone.from_dict(data)
            assert clone.value_raw == field.value_raw
    finally:
        QLocale.setDefault(saved)


@pytest.mark.parametrize('locale', COMMA_DECIMAL, ids=COMMA_IDS)
def test_chart_ticks_are_localized(locale, probe_in):
    assert probe_in(locale).tickLabel(1.5) == '1,5 m'


@pytest.mark.parametrize('locale', ALL, ids=ALL_IDS)
def test_display_is_not_grouped(locale, probe_in):
    assert probe_in(locale).display(1234567) == '1234567'


@pytest.mark.parametrize('locale', ALL, ids=ALL_IDS)
@pytest.mark.parametrize('value', [3.5, 0.0, -2.5, 1234.5, 1.234e-11, 9.87e-5],
                         ids=['simple', 'zero', 'negative', 'thousands', 'tiny', 'small'])
def test_a_value_survives_being_displayed_and_read_back(locale, value, probe_in):
    assert probe_in(locale).roundTrip(value) == pytest.approx(value, rel=1e-3)


@pytest.mark.parametrize('locale', ALL, ids=ALL_IDS)
@pytest.mark.parametrize('value, expected', [
    (19.999999999999996, '20'),
    (789.9999999999999, '790'),
    (909.9999999999999, '910'),
    (-789.9999999999999, '-790'),
    (0.1 + 0.2, '0.3'),
    (1.23456789012345, '1.23456789012345'),
    (1234567.89012345, '1234567.89012345'),
    (1.23456789012345e-11, '1.23456789012345e-11'),
    (-1.23456789012345e-11, '-1.23456789012345e-11'),
    (1e-300, '1e-300'),
    (5e-324, '5e-324'),
    (9007199254740991, '9007199254740991'),
    (0.0, '0'),
    (None, ''),
])
def test_editor_text_removes_conversion_noise_without_fixed_decimal_rounding(
        locale: QLocale, value: float | None, expected: str, probe_in) -> None:
    assert probe_in(locale).editorText(value) == expected.replace('.', locale.decimalPoint())
