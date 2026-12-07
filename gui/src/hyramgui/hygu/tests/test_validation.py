"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import unittest

from ..utils.validation import (
    InputStatus, ValidationResponse, ValidationRule, FieldValidator,
    min_value_rule, max_value_rule, range_rules,
    non_negative_rule, positive_rule,
)


class _StubField:
    """Minimal field-like object exposing the attributes default rule
    messages read off (label, value_str, min_value, min_value_str,
    max_value, max_value_str)."""

    def __init__(self, label='Field', min_value=0.0, max_value=100.0,
                 value_str='', min_value_str='', max_value_str=''):
        self.label = label
        self.min_value = min_value
        self.max_value = max_value
        self.value_str = value_str
        self.min_value_str = min_value_str or str(min_value)
        self.max_value_str = max_value_str or str(max_value)


class HelpersReExportTestCase(unittest.TestCase):
    """InputStatus and ValidationResponse must remain importable from helpers
    after the move to validation.py — existing call sites depend on it."""

    def test_helpers_reexport(self):
        from ..utils import helpers
        self.assertIs(helpers.InputStatus, InputStatus)
        self.assertIs(helpers.ValidationResponse, ValidationResponse)


class MinValueRuleTestCase(unittest.TestCase):

    def setUp(self):
        self.field = _StubField(label='Width', min_value=0.0, max_value=10.0,
                                min_value_str='0.0', max_value_str='10.0')
        self.rule = min_value_rule()

    def test_above_minimum_passes(self):
        self.assertTrue(self.rule.check(5.0, self.field))

    def test_at_boundary_passes(self):
        self.assertTrue(self.rule.check(0.0, self.field))

    def test_below_minimum_fails(self):
        self.assertFalse(self.rule.check(-0.0001, self.field))

    def test_none_passes(self):
        # None is the "no value yet" case; range checks don't apply.
        self.assertTrue(self.rule.check(None, self.field))

    def test_default_message_format(self):
        self.field.value_str = '-1.0'
        msg = self.rule.message(-1.0, self.field)
        self.assertIn('Width', msg)
        self.assertIn('below minimum', msg)
        self.assertIn('-1.0', msg)
        self.assertIn('0.0', msg)


class MaxValueRuleTestCase(unittest.TestCase):

    def setUp(self):
        self.field = _StubField(label='Width', min_value=0.0, max_value=10.0,
                                min_value_str='0.0', max_value_str='10.0')
        self.rule = max_value_rule()

    def test_below_maximum_passes(self):
        self.assertTrue(self.rule.check(5.0, self.field))

    def test_at_boundary_passes(self):
        self.assertTrue(self.rule.check(10.0, self.field))

    def test_above_maximum_fails(self):
        self.assertFalse(self.rule.check(10.0001, self.field))

    def test_none_passes(self):
        self.assertTrue(self.rule.check(None, self.field))

    def test_default_message_format(self):
        self.field.value_str = '11.0'
        msg = self.rule.message(11.0, self.field)
        self.assertIn('Width', msg)
        self.assertIn('above maximum', msg)
        self.assertIn('11.0', msg)
        self.assertIn('10.0', msg)


class NonNegativeRuleTestCase(unittest.TestCase):

    def setUp(self):
        self.field = _StubField()

    def test_zero_passes(self):
        self.assertTrue(non_negative_rule().check(0, self.field))

    def test_positive_passes(self):
        self.assertTrue(non_negative_rule().check(1.5, self.field))

    def test_negative_fails(self):
        self.assertFalse(non_negative_rule().check(-0.0001, self.field))

    def test_none_passes(self):
        self.assertTrue(non_negative_rule().check(None, self.field))


class PositiveRuleTestCase(unittest.TestCase):

    def setUp(self):
        self.field = _StubField()

    def test_zero_fails(self):
        self.assertFalse(positive_rule().check(0, self.field))

    def test_positive_passes(self):
        self.assertTrue(positive_rule().check(0.0001, self.field))

    def test_negative_fails(self):
        self.assertFalse(positive_rule().check(-1, self.field))

    def test_none_passes(self):
        self.assertTrue(positive_rule().check(None, self.field))


class FieldValidatorTestCase(unittest.TestCase):
    """Tests for the collect-all aggregation logic."""

    def setUp(self):
        self.field = _StubField(label='Width', min_value=0.0, max_value=10.0,
                                min_value_str='0.0', max_value_str='10.0')

    def test_no_rules_returns_good(self):
        resp = FieldValidator().validate(5.0, self.field)
        self.assertEqual(resp.status, InputStatus.GOOD)
        self.assertEqual(resp.message, '')

    def test_all_rules_pass_returns_good(self):
        v = FieldValidator().add_rules(min_value_rule(), max_value_rule())
        resp = v.validate(5.0, self.field)
        self.assertEqual(resp.status, InputStatus.GOOD)

    def test_single_rule_failure(self):
        self.field.value_str = '-1.0'
        v = FieldValidator().add_rules(min_value_rule(), max_value_rule())
        resp = v.validate(-1.0, self.field)
        self.assertEqual(resp.status, InputStatus.ERROR)
        self.assertIn('below minimum', resp.message)

    def test_collect_all_joins_messages(self):
        # Rule that always fails to verify aggregation when more than one
        # rule reports a problem at once.
        always_fail_a = ValidationRule(
            check=lambda v, f: False,
            message=lambda v, f: 'rule A failed',
        )
        always_fail_b = ValidationRule(
            check=lambda v, f: False,
            message=lambda v, f: 'rule B failed',
            status=InputStatus.WARN,
        )
        v = FieldValidator().add_rules(always_fail_a, always_fail_b)
        resp = v.validate(0, self.field)
        self.assertIn('rule A failed', resp.message)
        self.assertIn('rule B failed', resp.message)

    def test_aggregated_status_is_most_severe(self):
        warn_rule = ValidationRule(
            check=lambda v, f: False,
            message=lambda v, f: 'warn',
            status=InputStatus.WARN,
        )
        error_rule = ValidationRule(
            check=lambda v, f: False,
            message=lambda v, f: 'error',
            status=InputStatus.ERROR,
        )
        v = FieldValidator().add_rules(warn_rule, error_rule)
        self.assertEqual(v.validate(0, self.field).status, InputStatus.ERROR)

    def test_passing_rule_does_not_contribute_message(self):
        v = FieldValidator().add_rules(
            min_value_rule(),
            max_value_rule(),
        )
        self.field.value_str = '11.0'
        resp = v.validate(11.0, self.field)
        # Only the max rule should fire for an over-max value.
        self.assertIn('above maximum', resp.message)
        self.assertNotIn('below minimum', resp.message)


class RangeRulesTestCase(unittest.TestCase):

    def test_returns_min_and_max(self):
        rules = range_rules()
        self.assertEqual(len(rules), 2)
        field = _StubField(label='F', min_value=0.0, max_value=1.0,
                           min_value_str='0.0', max_value_str='1.0')
        # rules[0] = min, rules[1] = max
        self.assertTrue(rules[0].check(0.5, field))
        self.assertFalse(rules[0].check(-0.1, field))
        self.assertTrue(rules[1].check(0.5, field))
        self.assertFalse(rules[1].check(1.1, field))


if __name__ == '__main__':
    unittest.main()
