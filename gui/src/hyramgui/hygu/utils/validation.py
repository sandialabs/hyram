"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Composable validation framework for hygu fields.

Defines ``InputStatus`` / ``ValidationResponse`` and a rule-based engine
that collects *every* failing rule for a value (not just the first),
then folds them into one response with the worst status and joined
message. ``hygu.utils.helpers`` re-exports the primitives for back-compat.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass
from typing import Any, Callable, Optional


class InputStatus(enum.IntEnum):
    ERROR = 0
    GOOD = 1
    INFO = 2
    WARN = 3


# Severity ordering, least-severe first; worst-of wins when aggregating.
_SEVERITY_ORDER = (InputStatus.GOOD, InputStatus.INFO, InputStatus.WARN, InputStatus.ERROR)


def _max_severity(statuses) -> InputStatus:
    return max(statuses, key=_SEVERITY_ORDER.index)


class ValidationResponse:
    status: InputStatus
    message: str = ""

    def __init__(self, stat: InputStatus = InputStatus.GOOD, msg: str = ''):
        self.status = stat
        self.message = msg

    def __str__(self):
        return f"status: {self.status}, message: {self.message}"

    def __repr__(self):
        return f"status: {self.status}, message: {self.message}"


# Predicate/message callables get (value, field) so messages can read
# pre-formatted attributes (label, value_str, min_value_str, ...) off the field.
RuleCheck = Callable[[Any, Any], bool]
RuleMessage = Callable[[Any, Any], str]


@dataclass
class ValidationRule:
    """``check`` returns True when the value is acceptable; on False,
    ``message`` is called for the error string."""
    check: RuleCheck
    message: RuleMessage
    status: InputStatus = InputStatus.ERROR


class FieldValidator:
    """Collect-all validator. Rules run in registration order; every
    failing rule contributes a message and the response carries the
    worst status seen.
    """

    def __init__(self):
        self.rules: list[ValidationRule] = []

    def add_rule(self, rule: ValidationRule) -> 'FieldValidator':
        self.rules.append(rule)
        return self

    def add_rules(self, *rules: ValidationRule) -> 'FieldValidator':
        for rule in rules:
            self.rules.append(rule)
        return self

    def validate(self, value: Any, field: Any = None) -> ValidationResponse:
        failures: list[ValidationResponse] = []
        for rule in self.rules:
            if not rule.check(value, field):
                failures.append(ValidationResponse(rule.status, rule.message(value, field)))

        if not failures:
            return ValidationResponse(InputStatus.GOOD, '')

        worst = _max_severity([f.status for f in failures])
        joined = '; '.join(f.message for f in failures if f.message)
        return ValidationResponse(worst, joined)


# ---------------------------------------------------------------------------
# Pre-built rule builders. Default messages assume NumField-shaped attrs
# (``label``, ``value_str``, ``min_value_str``, ``max_value_str``); callers
# with a different shape (e.g. NumListField) pass their own ``message``.
# ---------------------------------------------------------------------------


def _skip_if_none(check: RuleCheck) -> RuleCheck:
    """Pass silently when value is None."""
    def wrapped(value, field):
        if value is None:
            return True
        return check(value, field)
    return wrapped


def _default_min_message(value, field) -> str:
    return (f'{field.label} value below minimum '
            f'({field.value_str} < {field.min_value_str})')


def _default_max_message(value, field) -> str:
    return (f'{field.label} value above maximum '
            f'({field.value_str} > {field.max_value_str})')


def min_value_rule(message: Optional[RuleMessage] = None,
                   status: InputStatus = InputStatus.ERROR) -> ValidationRule:
    """Rule: value >= field.min_value (None passes)."""
    return ValidationRule(
        check=_skip_if_none(lambda v, f: v >= f.min_value),
        message=message or _default_min_message,
        status=status,
    )


def max_value_rule(message: Optional[RuleMessage] = None,
                   status: InputStatus = InputStatus.ERROR) -> ValidationRule:
    """Rule: value <= field.max_value (None passes)."""
    return ValidationRule(
        check=_skip_if_none(lambda v, f: v <= f.max_value),
        message=message or _default_max_message,
        status=status,
    )


def range_rules(min_message: Optional[RuleMessage] = None,
                max_message: Optional[RuleMessage] = None,
                status: InputStatus = InputStatus.ERROR) -> tuple:
    """Convenience: returns (min_value_rule, max_value_rule) as a 2-tuple."""
    return (
        min_value_rule(message=min_message, status=status),
        max_value_rule(message=max_message, status=status),
    )


def non_negative_rule(message: Optional[RuleMessage] = None,
                      status: InputStatus = InputStatus.ERROR) -> ValidationRule:
    """Rule: value >= 0 (None passes). Field-independent threshold."""
    default_msg = lambda v, f: f'{getattr(f, "label", "Value")} must be non-negative'
    return ValidationRule(
        check=_skip_if_none(lambda v, f: v >= 0),
        message=message or default_msg,
        status=status,
    )


def positive_rule(message: Optional[RuleMessage] = None,
                  status: InputStatus = InputStatus.ERROR) -> ValidationRule:
    """Rule: value > 0 (None passes). Field-independent threshold."""
    default_msg = lambda v, f: f'{getattr(f, "label", "Value")} must be positive'
    return ValidationRule(
        check=_skip_if_none(lambda v, f: v > 0),
        message=message or default_msg,
        status=status,
    )
