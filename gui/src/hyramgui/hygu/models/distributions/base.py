"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Distribution behavior interface.

Behavior (validation, visibility, tooltips, serialization) lives here;
storage stays on ``UncertainField``. That split is what lets the user
swap distribution at runtime without nulling already-entered values —
the field just consults a different behavior object.
"""
from __future__ import annotations

from typing import TYPE_CHECKING, Any, List

from ...utils.validation import ValidationResponse, InputStatus

if TYPE_CHECKING:  # pragma: no cover - typing-only import to avoid cycles
    from ..fields_probabilistic import UncertainField


def num_or_none(val: Any) -> Any:
    """Coerce a stored sub-parameter to float for serialization, preserving an
    unset (``None``) parameter rather than turning it into a number."""
    return None if val is None else float(val)


class DistributionBehavior:
    """Stateless singleton consulted by ``UncertainField`` for the
    currently-selected distribution. All per-field storage lives on the
    field, not here.
    """

    #: Short key matching ``Distributions.{key}`` (e.g. ``'nor'``).
    key: str = ''

    #: Human-readable label used in dropdowns.
    display_name: str = ''

    #: Sub-parameters validated and shown in the UI for this distribution.
    #: Excludes ``DP.NOMINAL`` — gated uniformly by ``field.use_nominal``.
    params: List[str] = []

    #: Sub-parameters of ``params`` this distribution can do without. Everything
    #: else in ``params`` must be provided before the distribution is usable; see
    #: ``UncertainField.is_incomplete``. Truncated distributions read an empty upper
    #: bound as infinity, so they list it here; a uniform needs both bounds and does not.
    optional_params: List[str] = []

    def validate_param(self, param_name: str, value: Any,
                       field: 'UncertainField') -> ValidationResponse:
        """Validate ``value`` (in standard units) for ``param_name``.
        Default accepts anything; subclasses impose the real rules."""
        return ValidationResponse(InputStatus.GOOD, '')

    def get_tooltip(self, param_name: str, field: 'UncertainField') -> str:
        """Validation-context suffix appended to the base tooltip
        (e.g. ``\\nMust be ≥ ...``)."""
        return ''

    def to_dict_extra(self, field: 'UncertainField') -> dict:
        """Distribution-specific keys to merge into ``to_dict``."""
        return {}

    def from_dict_extra(self, data: dict, field: 'UncertainField') -> None:
        """Apply distribution-specific keys from ``data`` onto ``field``."""
        return None

    def format_summary(self, field: 'UncertainField',
                       value_str: str, unit_str: str,
                       ascii_only: bool = False) -> str:
        """Per-distribution summary used by ``str_display`` /
        ``str_display_dev``. ``ascii_only`` swaps Greek and capitalised
        labels for ASCII so output is safe on a Windows dev console.
        """
        return f"{field.label}: {value_str} {unit_str}"

    def apply_kwargs(self, field: 'UncertainField', **kwargs) -> None:
        """Re-apply sub-parameter values from ``kwargs`` after a unit
        change, with the same conversions the constructor uses."""
        return None

    def collect_display_values(self, field: 'UncertainField') -> dict:
        """Snapshot of current display-unit sub-parameter values, used
        by ``set_unit_from_display`` to round-trip through a unit change.
        """
        return {}
