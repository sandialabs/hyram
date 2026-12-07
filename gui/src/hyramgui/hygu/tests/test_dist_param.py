"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import unittest

from ..utils.events import Event
from ..utils.helpers import get_num_str
from ..models._dist_param import (
    _DistParam, _DistParamStr, _within_min_max, _positive_only, _always,
)


class _RoutingUnit:
    """Spy unit type: each conversion adds a distinct offset so a test can
    tell which conversion the descriptor routed through."""
    @classmethod
    def convert(cls, val, old=None, new=None, do_round=False):
        return val + 100

    @classmethod
    def convert_difference(cls, val, old=None, new=None, do_round=False):
        return val + 200

    @classmethod
    def convert_mu(cls, val, old=None, new=None, do_round=False):
        return val + 300


class _IdentityUnit:
    """Spy unit type with no-op conversions, for range/validator tests."""
    @classmethod
    def convert(cls, val, old=None, new=None, do_round=False):
        return val

    @classmethod
    def convert_difference(cls, val, old=None, new=None, do_round=False):
        return val

    @classmethod
    def convert_mu(cls, val, old=None, new=None, do_round=False):
        return val


def _make_field_cls(unit_type, **descriptors):
    """Build a throwaway field class carrying the given descriptors plus the
    minimal attribute surface the descriptors touch."""
    class _FakeField:
        _dtype = float

        def __init__(self, min_value=0.0, max_value=10.0, track_changes=True):
            self.unit_type = unit_type
            self.unit = 'x'
            self._min_value = min_value
            self._max_value = max_value
            self._track_changes = track_changes
            self.changed = Event()
            self.validation_calls = 0
            # storage slots used by the descriptors under test
            self._a = 1.0
            self._b = 1.0

        def update_all_validation_states(self):
            self.validation_calls += 1

    for name, desc in descriptors.items():
        setattr(_FakeField, name, desc)
    return _FakeField


class DistParamGetTestCase(unittest.TestCase):
    """__get__ routes through the named conversion (or returns raw)."""

    def test_get_routes_convert(self):
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a', conv='convert'))
        f = cls()
        f._a = 5.0
        self.assertEqual(f.a, 105.0)

    def test_get_routes_convert_difference(self):
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a', conv='convert_difference'))
        f = cls()
        f._a = 5.0
        self.assertEqual(f.a, 205.0)

    def test_get_routes_convert_mu(self):
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a', conv='convert_mu'))
        f = cls()
        f._a = 5.0
        self.assertEqual(f.a, 305.0)

    def test_get_no_conversion_when_conv_none(self):
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a', conv=None))
        f = cls()
        f._a = 5.0
        self.assertEqual(f.a, 5.0)

    def test_get_on_class_returns_descriptor(self):
        desc = _DistParam('_a', conv='convert')
        cls = _make_field_cls(_RoutingUnit, a=desc)
        self.assertIs(cls.a, desc)


class DistParamSetTestCase(unittest.TestCase):
    """__set__ converts, coerces with _dtype, and fires side effects."""

    def test_set_converts_stores_and_emits(self):
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a', conv='convert'))
        f = cls()
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = 5.0
        self.assertEqual(f._a, 105.0)
        self.assertIsInstance(f._a, float)
        self.assertEqual(f.validation_calls, 1)
        self.assertEqual(seen, [f])

    def test_set_no_emit_when_tracking_disabled(self):
        cls = _make_field_cls(_IdentityUnit, a=_DistParam('_a', conv='convert'))
        f = cls(track_changes=False)
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = 5.0
        self.assertEqual(f._a, 5.0)
        self.assertEqual(f.validation_calls, 1)   # validation still refreshed
        self.assertEqual(seen, [])                # but no change event

    def test_dtype_coercion(self):
        cls = _make_field_cls(_IdentityUnit, a=_DistParam('_a', conv=None))
        f = cls()
        f.a = 7  # int in
        self.assertIsInstance(f._a, float)


class DistParamValidatorTestCase(unittest.TestCase):
    """Validators gate the store; rejection is silent unless emit_on_reject."""

    def test_within_min_max_accepts_in_range(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_within_min_max))
        f = cls(min_value=0.0, max_value=10.0)
        f.a = 5.0
        self.assertEqual(f._a, 5.0)
        self.assertEqual(f.validation_calls, 1)

    def test_within_min_max_rejects_silently(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_within_min_max))
        f = cls(min_value=0.0, max_value=10.0)
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = 100.0
        self.assertEqual(f._a, 1.0)            # unchanged default
        self.assertEqual(f.validation_calls, 0)  # no validation refresh on reject
        self.assertEqual(seen, [])              # no emit on reject

    def test_emit_on_reject_still_refreshes(self):
        """upper-bound behaviour: out-of-range value is not stored, but
        validation + change event still fire."""
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None,
                                           validator=_within_min_max,
                                           emit_on_reject=True))
        f = cls(min_value=0.0, max_value=10.0)
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = 100.0
        self.assertEqual(f._a, 1.0)            # not stored
        self.assertEqual(f.validation_calls, 1)  # but refreshed
        self.assertEqual(seen, [f])             # and emitted

    def test_positive_only_rejects_nonpositive(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_positive_only))
        f = cls()
        f.a = 0.0
        self.assertEqual(f._a, 1.0)            # 0 rejected
        f.a = -3.0
        self.assertEqual(f._a, 1.0)            # negative rejected
        f.a = 4.0
        self.assertEqual(f._a, 4.0)            # positive accepted

    def test_always_accepts_anything_in_range_or_not(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_always))
        f = cls(min_value=0.0, max_value=10.0)
        f.a = 9999.0
        self.assertEqual(f._a, 9999.0)
        f.a = -9999.0
        self.assertEqual(f._a, -9999.0)

    def test_default_validator_is_always(self):
        """No validator -> accept everything (matches std/mu/sigma setters)."""
        cls = _make_field_cls(_IdentityUnit, a=_DistParam('_a', conv=None))
        f = cls(min_value=0.0, max_value=10.0)
        f.a = 9999.0
        self.assertEqual(f._a, 9999.0)


class DistParamNoneTestCase(unittest.TestCase):
    """allow_none round-trips None without conversion or validation gating."""

    def test_set_none_stores_none_and_emits(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv='convert', allow_none=True,
                                           validator=_within_min_max))
        f = cls()
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = None
        self.assertIsNone(f._a)
        self.assertEqual(f.validation_calls, 1)
        self.assertEqual(seen, [f])

    def test_get_none_returns_none(self):
        cls = _make_field_cls(_RoutingUnit,
                              a=_DistParam('_a', conv='convert', allow_none=True))
        f = cls()
        f._a = None
        self.assertIsNone(f.a)


class DistParamUpperProfileTestCase(unittest.TestCase):
    """The exact `upper` declaration profile: conv + allow_none +
    emit_on_reject + range validator, all together."""

    def _field(self):
        cls = _make_field_cls(
            _IdentityUnit,
            a=_DistParam('_a', conv='convert', allow_none=True,
                         validator=_within_min_max, emit_on_reject=True))
        return cls(min_value=0.0, max_value=10.0)

    def test_none_write_stores_none_and_emits(self):
        f = self._field()
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = None
        self.assertIsNone(f._a)
        self.assertEqual(f.validation_calls, 1)
        self.assertEqual(seen, [f])

    def test_in_range_write_stores_and_emits(self):
        f = self._field()
        f.a = 5.0
        self.assertEqual(f._a, 5.0)
        self.assertEqual(f.validation_calls, 1)

    def test_out_of_range_not_stored_but_emits(self):
        f = self._field()
        f._a = 3.0
        seen = []
        f.changed += lambda fld: seen.append(fld)
        f.a = 100.0
        self.assertEqual(f._a, 3.0)            # rejected, unchanged
        self.assertEqual(f.validation_calls, 1)  # but refreshed
        self.assertEqual(seen, [f])             # and emitted


class DistParamBoundaryTestCase(unittest.TestCase):
    """_within_min_max is inclusive on both ends."""

    def test_accepts_exact_min_and_max(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_within_min_max))
        f = cls(min_value=2.0, max_value=8.0)
        f.a = 2.0
        self.assertEqual(f._a, 2.0)
        f.a = 8.0
        self.assertEqual(f._a, 8.0)

    def test_rejects_just_outside(self):
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv=None, validator=_within_min_max))
        f = cls(min_value=2.0, max_value=8.0)
        f._a = 5.0
        f.a = 1.999
        self.assertEqual(f._a, 5.0)
        f.a = 8.001
        self.assertEqual(f._a, 5.0)


class DistParamStrTestCase(unittest.TestCase):
    """The *_str sibling formats the converted value via get_num_str."""

    def test_str_formats_converted_value(self):
        cls = _make_field_cls(_RoutingUnit,
                              a=_DistParam('_a', conv='convert'),
                              a_str=_DistParamStr('a'))
        f = cls()
        f._a = 5.0
        self.assertEqual(f.a_str, get_num_str(105.0))

    def test_str_on_class_returns_descriptor(self):
        desc = _DistParamStr('a')
        cls = _make_field_cls(_RoutingUnit, a=_DistParam('_a'), a_str=desc)
        self.assertIs(cls.a_str, desc)

    def test_str_of_none_param(self):
        """upper_str-style: when the underlying value is None, the _str
        sibling formats None (get_num_str(None) -> '')."""
        cls = _make_field_cls(_IdentityUnit,
                              a=_DistParam('_a', conv='convert', allow_none=True),
                              a_str=_DistParamStr('a'))
        f = cls()
        f._a = None
        self.assertEqual(f.a_str, get_num_str(None))


class DistParamStatelessTestCase(unittest.TestCase):
    """One descriptor instance is shared across field instances safely."""

    def test_instances_independent(self):
        cls = _make_field_cls(_IdentityUnit, a=_DistParam('_a', conv=None))
        f1, f2 = cls(), cls()
        f1.a = 3.0
        f2.a = 8.0
        self.assertEqual(f1._a, 3.0)
        self.assertEqual(f2._a, 8.0)


if __name__ == '__main__':
    unittest.main()
