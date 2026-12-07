"""
Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Fuzz every number widget through real key events under four locales.
"""
import math
import os
import random
import time
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import QEvent, QLocale, QObject, QPointF, Qt, QUrl
from PySide6.QtGui import QGuiApplication, QKeyEvent
from PySide6.QtQml import QQmlComponent, QQmlProperty
from PySide6.QtQuick import QQuickView
from PySide6.QtTest import QTest

from ..forms.fields import IntFormField, NumFormField, NumListFormField
from ..models.fields import IntField, NumField, NumListField
from ..gallery.stubs import ensure_config

HYGU_ROOT = Path(__file__).resolve().parents[1]
PARAMS = HYGU_ROOT / 'ui' / 'parameters'
SEED = 20260904
ROUNDS = 60

LOCALES = {
    'fr_FR': QLocale(QLocale.Language.French, QLocale.Country.France),
    'de_DE': QLocale(QLocale.Language.German, QLocale.Country.Germany),
    'en_US': QLocale(QLocale.Language.English, QLocale.Country.UnitedStates),
    'C': QLocale(QLocale.Language.C),
}

HOST_QML = """
import QtQuick
Rectangle {
    width: 600; height: 400
    TextInput { id: sink; objectName: "sink"; x: 10; y: 350; width: 100; height: 30 }
}
"""

_KEEP = []


def texts(locale, rng):
    """Fixed edge cases, then random strings from this locale's pieces."""
    dec = locale.decimalPoint()
    other = ',' if dec == '.' else '.'
    grp = locale.groupSeparator()
    fixed = ['', ' ', '3' + dec + '5', '3' + other + '5', '1' + grp + '234' + dec + '5',
             '-2' + dec + '5', '1' + dec + '5e-3', '1e400', '1,2,3', '1.2.3', '12abc',
             '0' + dec, dec + '5', '-', '+', 'e5', '١٢', '50', '100', '101', '-1']
    pieces = ['0', '1', '7', '12', '345', dec, other, grp, 'e', 'E', '-', '+', ' ', 'e-5', 'x', 'inf']
    return fixed + [''.join(rng.choice(pieces) for _ in range(rng.randint(1, 6)))
                    for _ in range(ROUNDS)]


def qt_parse(locale, text):
    value, ok = locale.toDouble(text.strip())
    return value if ok else None


class Window:
    def __init__(self, tmp_path, locale):
        ensure_config(tmp_path)
        self.locale = locale
        QLocale.setDefault(locale)
        self.app = QGuiApplication.instance() or QGuiApplication([])
        host = tmp_path / 'Host.qml'
        host.write_text(HOST_QML)
        self.view = QQuickView()
        self.view.engine().addImportPath(str(HYGU_ROOT.parent))
        self.view.setSource(QUrl.fromLocalFile(str(host)))
        self.view.show()
        assert self.view.status() != QQuickView.Error, [e.toString() for e in self.view.errors()]
        self.root = self.view.rootObject()
        self.sink = self.root.findChild(object, 'sink')
        self.count = 0
        self.settle()

    def place(self, qml_name, props):
        component = QQmlComponent(self.view.engine(), QUrl.fromLocalFile(str(PARAMS / qml_name)))
        item = component.createWithInitialProperties(props)
        assert item is not None, [e.toString() for e in component.errors()]
        item.setParentItem(self.root)
        item.setX(10)
        item.setY(10 + 50 * self.count)
        item.setWidth(150)
        self.count += 1
        _KEEP.append(component)
        self.settle()
        return item

    def settle(self):
        for _ in range(5):
            self.app.processEvents()

    def wait(self, seconds, until=lambda: False):
        end = time.time() + seconds
        while time.time() < end and not until():
            self.settle()
            time.sleep(0.02)

    def type_and_leave(self, item, text):
        item.forceActiveFocus()
        self.settle()
        QTest.keyClick(self.view, Qt.Key_A, Qt.ControlModifier)
        QTest.keyClick(self.view, Qt.Key_Delete)
        # Key events carrying text, so any character the generator makes can be typed.
        for ch in text:
            for kind in (QEvent.Type.KeyPress, QEvent.Type.KeyRelease):
                self.app.sendEvent(self.view, QKeyEvent(kind, Qt.Key_unknown, Qt.NoModifier, ch))
        held = item.property('text')  # a validator drops keystrokes, so this is not `text`
        self.sink.forceActiveFocus()
        self.settle()
        return held

    def close(self):
        self.view.close()
        self.view.deleteLater()
        self.settle()
        QLocale.setDefault(QLocale.c())


@pytest.fixture(params=list(LOCALES), ids=list(LOCALES))
def window(request, tmp_path):
    win = Window(tmp_path, LOCALES[request.param])
    yield win
    win.close()


def expected(old, parsed, lo, hi, as_int=False, nullable_blank=False, blank=False):
    """The set of values the model may hold after the entry."""
    allowed = [old]
    if nullable_blank and blank:
        allowed.append(None)
    if parsed is not None and lo <= parsed <= hi:
        allowed.append(math.trunc(parsed) if as_int else parsed)
    return allowed


def matches(actual, allowed):
    for want in allowed:
        if want is None:
            if actual is None:
                return True
        elif actual is not None and actual == pytest.approx(want, rel=1e-6, abs=1e-9):
            return True
    return False


def check(window, item, text, read, lo, hi, **kw):
    old = read()
    held = window.type_and_leave(item, text)
    new = read()
    allowed = expected(old, qt_parse(window.locale, held), lo, hi, blank=(held.strip() == ''), **kw)
    stored = None if matches(new, allowed) else ('stored', text, held, old, new, allowed)
    shown = item.property('text')
    agrees = shown.strip() == '' if new is None else matches(qt_parse(window.locale, shown), [new])
    return stored, (None if agrees else ('shown', text, held, new, shown))


def run(window, item, read, lo, hi, **kw):
    rng = random.Random(SEED)
    results = [check(window, item, t, read, lo, hi, **kw) for t in texts(window.locale, rng)]
    violations = [v for pair in results for v in pair if v]
    assert not violations, violations


def num_form(value, lo, hi):
    field = NumFormField(param=NumField(label='x', value=value, min_value=lo, max_value=hi))
    _KEEP.append(field)
    return field


def read_num(field):
    return lambda: None if field.is_null else field.value


def test_a_grouped_number_commits_as_typed(window):
    """A pasted "1,234.5" must not be rewritten on the way in."""
    loc = window.locale
    field = num_form(50, 0, 1e6)
    item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': 'value', 'min': 0, 'max': 1e6})
    window.type_and_leave(item, '1' + loc.groupSeparator() + '234' + loc.decimalPoint() + '5')
    assert field.value == pytest.approx(1234.5)


def test_a_refused_entry_reverts_and_flashes_red_with_its_tip(window):
    field = num_form(50, 0, 100)
    item = window.place('DoubleTextInput.qml',
                        {'paramRef': field, 'field': 'value', 'min': 0, 'max': 100, 'nullable': True})
    window.type_and_leave(item, 'abc')
    assert field.value == 50
    assert item.property('rejected') is True
    window.wait(0.6)  # the tip opens after Globals.tooltipDelay
    assert QQmlProperty.read(item, 'tooltip.visible') is True
    window.wait(2.0, until=lambda: not item.property('rejected'))
    assert item.property('rejected') is False
    window.wait(1.0, until=lambda: not QQmlProperty.read(item, 'tooltip.visible'))  # exit transition
    assert QQmlProperty.read(item, 'tooltip.visible') is False


def test_a_blank_in_a_required_box_reverts_quietly(window):
    field = num_form(50, 0, 100)
    item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': 'value', 'min': 0, 'max': 100})
    window.type_and_leave(item, '')
    assert field.value == 50
    assert item.property('rejected') is False


def test_double_input(window):
    field = num_form(50, 0, 100)
    item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': 'value', 'min': 0, 'max': 100})
    run(window, item, read_num(field), 0, 100)


def test_double_input_nullable(window):
    field = num_form(50, 0, 100)
    item = window.place('DoubleTextInput.qml',
                        {'paramRef': field, 'field': 'value', 'min': 0, 'max': 100, 'nullable': True})
    run(window, item, read_num(field), 0, 100, nullable_blank=True)


def test_int_input_nullable(window):
    field = IntFormField(param=IntField(label='n', value=5, min_value=0, max_value=1000))
    _KEEP.append(field)
    item = window.place('IntNullableParamInput.qml', {'paramRef': field, 'min': 0, 'max': 1000})
    run(window, item, read_num(field), 0, 1000, as_int=True, nullable_blank=True)


def test_num_input(window):
    item = window.place('NumInput.qml', {'val': 5.0, 'min': 0, 'max': 100})
    run(window, item, lambda: item.property('val'), 0, 100)


def test_num_input_int(window):
    item = window.place('NumInput.qml', {'val': 5.0, 'isInt': True, 'min': 0, 'max': 1000})
    run(window, item, lambda: item.property('val'), 0, 1000, as_int=True)


def test_num_input_nullable(window):
    item = window.place('NumInput.qml', {'value': 5.0, 'isNull': False, 'nullable': True, 'min': 0, 'max': 100})

    def read():
        return None if item.property('isNull') else item.property('value')

    run(window, item, read, 0, 100, nullable_blank=True)


@pytest.mark.parametrize('value', [1234.5, 12.34567, -1234.567, 1.234567e-11])
def test_editable_precision_survives_focus_without_an_edit(window, value):
    field = num_form(value, -1e6, 1e6)
    item = window.place('DoubleTextInput.qml',
                        {'paramRef': field, 'field': 'value', 'min': -1e6, 'max': 1e6})
    before = field.value
    assert before == pytest.approx(value, rel=1e-4, abs=1e-25)
    assert qt_parse(window.locale, item.property('text')) == pytest.approx(before, rel=1e-12)
    for _ in range(3):
        item.forceActiveFocus()
        window.settle()
        window.sink.forceActiveFocus()
        window.settle()
        assert field.value == pytest.approx(before, rel=1e-12)


@pytest.mark.parametrize('entry', ['inf', '-inf', 'nan', '1e400'])
def test_unbounded_nullable_input_refuses_nonfinite_values(window, entry):
    field = num_form(12.5, -math.inf, math.inf)
    item = window.place('DoubleTextInput.qml',
                        {'paramRef': field, 'field': 'value', 'nullable': True})
    window.type_and_leave(item, entry)
    assert field.value == 12.5
    assert item.property('rejected')
    assert qt_parse(window.locale, item.property('text')) == 12.5


def test_nullable_integer_refuses_fractional_input(window):
    field = IntFormField(param=IntField(label='n', value=5, min_value=0, max_value=1000))
    _KEEP.append(field)
    item = window.place('IntNullableParamInput.qml', {'paramRef': field, 'min': 0, 'max': 1000})
    window.type_and_leave(item, '12' + window.locale.decimalPoint() + '5')
    assert field.value == 5
    assert item.property('rejected')


def test_enter_reverts_intermediate_text_without_losing_focus(window):
    field = num_form(12.5, 0, 100)
    item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': 'value'})
    item.forceActiveFocus()
    QTest.keyClick(window.view, Qt.Key_A, Qt.ControlModifier)
    QTest.keyClick(window.view, Qt.Key_Backspace)
    for ch in '1e':
        window.app.sendEvent(window.view, QKeyEvent(QEvent.KeyPress, Qt.Key_unknown, Qt.NoModifier, ch))
    assert item.property('text') == '1e'
    QTest.keyClick(window.view, Qt.Key_Return)
    window.settle()
    assert field.value == 12.5
    assert item.property('rejected')
    assert qt_parse(window.locale, item.property('text')) == 12.5


def test_nullable_scalar_row_enforces_its_model_limits(window):
    field = num_form(50, 0, 100)
    row = window.place('FloatParamField.qml', {'param': field, 'nullable': True})
    assert QQmlProperty.write(row, 'input.objectName', 'boundedNullableInput')
    item = row.findChild(object, 'boundedNullableInput')
    assert item is not None
    for entry in ('-1', '101'):
        item.setProperty('rejected', False)
        window.type_and_leave(item, entry)
        assert field.value == 50
        assert item.property('rejected')
        assert qt_parse(window.locale, item.property('text')) == 50


def test_focus_does_not_store_a_rounded_unit_conversion(window):
    model = NumField(label='p', value=1.234567e-11, unit='mpa')
    field = NumFormField(param=model)
    _KEEP.append(field)
    item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': 'value'})
    before = model.value_raw
    for _ in range(3):
        item.forceActiveFocus()
        window.settle()
        window.sink.forceActiveFocus()
        window.settle()
        assert model.value_raw == before


@pytest.mark.parametrize('component, property_name', [
    ('NumInput.qml', 'tipText'), ('DoubleTextInput.qml', 'defaultTooltipText'),
])
def test_numeric_tooltip_bounds_use_the_editor_locale(window, component, property_name):
    props = {'nullable': True, 'min': 0.125, 'max': 1.25}
    if component == 'DoubleTextInput.qml':
        props.update(paramRef=num_form(0.5, 0.125, 1.25), field='value')
    item = window.place(component, props)
    tooltip = item.property(property_name)
    assert '0' + window.locale.decimalPoint() + '125' in tooltip
    assert '1' + window.locale.decimalPoint() + '25' in tooltip


@pytest.mark.parametrize('nullable', [False, True])
def test_standalone_editor_refreshes_after_a_commit_and_model_change(window, nullable):
    props = {'nullable': nullable, 'isNull': False, 'value': 5.0, 'val': 5.0}
    item = window.place('NumInput.qml', props)
    window.type_and_leave(item, window.locale.toString(12.5, 'f', 1))
    item.setProperty('value' if nullable else 'val', 3.75)
    window.settle()
    assert qt_parse(window.locale, item.property('text')) == 3.75
    if nullable:
        item.setProperty('isNull', True)
        window.settle()
        assert item.property('text') == ''


@pytest.mark.parametrize('submit', ['enter', 'add', 'blur_then_add'])
@pytest.mark.parametrize('invalid', ['-1', 'nan', '1e400'])
def test_list_add_rejects_an_invalid_replacement_of_a_valid_draft(
        window: Window, submit: str, invalid: str) -> None:
    field = NumListField(label='Output times', value=[1.0])
    form = NumListFormField(field)
    editor = window.place('NumListEntriesParamField.qml',
                          {'param': form, 'objectName': 'listEditor'})
    editor.setWidth(500)
    entry = editor.findChild(QObject, 'listEditor.new')
    add = editor.findChild(QObject, 'listEditor.add')
    window.settle()

    def submit_entry() -> None:
        if submit == 'enter':
            QTest.keyClick(window.view, Qt.Key_Return)
        else:
            if submit == 'blur_then_add':
                window.sink.forceActiveFocus()
                window.settle()
            center = add.mapToScene(QPointF(add.width() / 2, add.height() / 2))
            QTest.mouseClick(window.view, Qt.LeftButton, Qt.NoModifier, center.toPoint())
        window.settle()

    try:
        # Repeat without waiting for the rejection flash to expire.
        for _ in range(2):
            before = list(field.value_raw)
            window.type_and_leave(entry, '10')
            assert field.value_raw == before
            assert entry.property('value') == 10
            entry.forceActiveFocus()
            entry.setProperty('text', invalid)
            submit_entry()
            assert field.value_raw == before
            assert entry.property('isNull')
            assert entry.property('text') == ''

            entry.forceActiveFocus()
            entry.setProperty('text', window.locale.toString(7.5, 'f', 1))
            submit_entry()
            assert field.value_raw == before + [7.5]
    finally:
        # The model must outlive every QML delegate that reads it.
        editor.setParentItem(None)
        editor.deleteLater()
        window.app.sendPostedEvents(None, QEvent.Type.DeferredDelete)
        window.settle()



def test_distribution_editors_hide_conversion_noise_without_changing_storage(window) -> None:
    from ..forms.fields_probabilistic import UncertainFormField
    from ..models.fields_probabilistic import UncertainField
    from ..utils.distributions import Distributions

    model = UncertainField(label='Pressure', unit='psi', distr=Distributions.tnor,
                           value=840, mean=850, std=20, lower=790, upper=910)
    field = UncertainFormField(param=model)
    _KEEP.append(field)
    before = model.to_dict()
    for name, expected_text in [('mean', '850'), ('std', '20'),
                                 ('lower', '790'), ('upper', '910')]:
        item = window.place('DoubleTextInput.qml', {'paramRef': field, 'field': name})
        assert item.property('text') == expected_text
        for _ in range(2):
            item.forceActiveFocus()
            window.settle()
            window.sink.forceActiveFocus()
            window.settle()
        assert model.to_dict() == before

    # An intentional edit is still parsed in the editor's locale and saved.
    window.type_and_leave(item, '910' + window.locale.decimalPoint() + '125')
    assert model.upper == pytest.approx(910.125)
    assert item.property('text') == '910' + window.locale.decimalPoint() + '125'
