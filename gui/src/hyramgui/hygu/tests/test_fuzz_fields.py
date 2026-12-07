"""
Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Seeded fuzzing of numeric field storage and list parsing.
"""
import math
import random

import pytest

from PySide6.QtCore import QLocale

from ..forms.fields import NumListFormField
from ..models.fields import IntField, NumField, NumListField

SEED = 20260904
ROUNDS = 400


def random_values(rng):
    kinds = (
        lambda: rng.uniform(-200, 200),
        lambda: rng.uniform(-1e12, 1e12),
        lambda: rng.uniform(-1e-9, 1e-9) or 0.0,
        lambda: float(rng.randint(-150, 150)),
        lambda: rng.choice([0.0, -0.0, 100.0, 1e-11, math.inf, -math.inf, math.nan]),
    )
    while True:
        yield rng.choice(kinds)()


@pytest.mark.parametrize('lo, hi', [(0, 100), (-math.inf, math.inf), (0.001, 0.1)],
                         ids=['0..100', 'unbounded', 'small'])
def test_a_float_is_stored_only_when_in_range(lo, hi):
    field = NumField(label='x', value=(0 if lo <= 0 <= hi else lo), min_value=lo, max_value=hi)
    rng = random.Random(SEED)
    gen = random_values(rng)
    for _ in range(ROUNDS):
        before = field.value
        val = next(gen)
        field.value = val
        if lo <= val <= hi:  # false for NaN
            assert field.value == pytest.approx(val, rel=1e-4, abs=1e-12), val
        else:
            assert field.value == before, val


def test_a_float_field_cleared_and_refilled_round_trips():
    field = NumField(label='x', value=5, min_value=0, max_value=100)
    rng = random.Random(SEED)
    for _ in range(ROUNDS):
        field.value = None
        assert field.is_null
        val = rng.uniform(0, 100)
        field.value = val
        assert field.value == pytest.approx(val, rel=1e-4)


def test_an_int_is_stored_only_when_in_range():
    field = IntField(label='n', value=5, min_value=0, max_value=1000)
    rng = random.Random(SEED)
    for _ in range(ROUNDS):
        before = field.value
        val = rng.choice([rng.randint(-50, 1050), rng.uniform(-50, 1050)])
        field.value = val
        if 0 <= val <= 1000:
            assert field.value == int(val), val
        else:
            assert field.value == before, val


def list_texts(rng):
    tokens = ['1', '2.5', '0.001', '1e-3', '-4', '100', '101', '3,5', '1,234.5', 'abc', '1.2.3',
              '', ' ', '  ', 'inf', 'nan', ' ', '\t']
    while True:
        yield ' '.join(rng.choice(tokens) for _ in range(rng.randint(0, 6)))


def test_a_list_box_never_raises_and_keeps_its_values_on_bad_text():
    form = NumListFormField(param=NumListField(label='xs', value=[1.0, 2.0], min_value=0, max_value=100))
    rng = random.Random(SEED)
    gen = list_texts(rng)
    for _ in range(ROUNDS):
        before = list(form._param.value_raw)
        text = next(gen)
        form.value = text
        after = form._param.value_raw
        assert all(0 <= val <= 100 for val in after), (text, after)
        if not all(QLocale().toDouble(t)[1] for t in text.split()):
            assert after == before, (text, before, after)


def test_a_list_reads_and_shows_the_locale_decimal_mark():
    saved = QLocale()
    QLocale.setDefault(QLocale(QLocale.Language.French, QLocale.Country.France))
    try:
        form = NumListFormField(param=NumListField(label='xs', value=[1.0], min_value=0, max_value=100))
        form.value = '1,5 2,25'
        assert form._param.value_raw == pytest.approx([1.5, 2.25])
        assert form.value == '1,5 2,25 '
        form.value = '1.5'
        assert form._param.value_raw == pytest.approx([1.5, 2.25])
    finally:
        QLocale.setDefault(saved)


def test_a_list_of_c_notation_keeps_only_in_range_values():
    field = NumListField(label='xs', value=[1.0, 2.0], min_value=0, max_value=100)
    rng = random.Random(SEED)
    for _ in range(ROUNDS):
        vals = [rng.uniform(-50, 150) for _ in range(rng.randint(0, 6))]
        field.value = ' '.join(repr(v) for v in vals)
        assert field.value_raw == pytest.approx([v for v in vals if 0 <= v <= 100])
