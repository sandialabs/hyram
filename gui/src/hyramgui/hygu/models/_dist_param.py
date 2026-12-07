"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Descriptors for converted, validated ``UncertainField`` sub-parameters.

Values remain on the field instance in standard-unit ``_<name>`` attributes;
the descriptors mediate conversion, validation, and change notification.
"""
from typing import Callable, Optional


def _always(field: object, value: float) -> bool:
    """Accept any value (sub-parameters with no range constraint)."""
    return True


def _within_min_max(field: object, value: float) -> bool:
    """Accept values within the field's standard-unit ``[min, max]`` range."""
    return field._min_value <= value <= field._max_value


def _positive_only(field: object, value: float) -> bool:
    """Accept strictly positive values (beta-distribution shape params)."""
    return value > 0


class _DistParam:
    """Storage and conversion descriptor for an ``UncertainField`` parameter.

    Parameters
    ----------
    attr : str
        Private storage attribute on the field, e.g. ``'_mean'``.
    conv : str or None
        Name of the ``unit_type`` conversion method to apply on get/set
        (``'convert'``, ``'convert_difference'``, ``'convert_mu'``), or
        ``None`` for dimensionless params stored as-is.
    allow_none : bool
        If true, ``None`` is a valid value, stored and returned unconverted.
    validator : callable, optional
        ``f(field, value_in_standard_units) -> bool`` gating the write.
        Defaults to :func:`_always` (accept everything).
    emit_on_reject : bool
        Refresh validation and emit a change even when validation rejects the
        write.
    """

    def __init__(self, attr: str, conv: Optional[str] = 'convert',
                 allow_none: bool = False,
                 validator: Optional[Callable[[object, float], bool]] = None,
                 emit_on_reject: bool = False) -> None:
        self.attr = attr
        self.conv = conv
        self.allow_none = allow_none
        self.validator = validator or _always
        self.emit_on_reject = emit_on_reject

    def __get__(self, field: object, owner: Optional[type] = None) -> Optional[float]:
        if field is None:
            return self
        raw = getattr(field, self.attr)
        if raw is None and self.allow_none:
            return None
        if self.conv is None:
            return raw
        return getattr(field.unit_type, self.conv)(raw, new=field.unit)

    def __set__(self, field: object, val: Optional[float]) -> None:
        accepted = True
        if val is None and self.allow_none:
            setattr(field, self.attr, None)
        else:
            nv = val if self.conv is None else getattr(field.unit_type, self.conv)(val, old=field.unit)
            if self.validator(field, nv):
                setattr(field, self.attr, field._dtype(nv))
            else:
                accepted = False

        if accepted or self.emit_on_reject:
            field.update_all_validation_states()
            if field._track_changes:
                field.changed.emit(field)


class _DistParamStr:
    """Format a converted :class:`_DistParam` value for display."""

    def __init__(self, target: str) -> None:
        self.target = target

    def __get__(self, field: object, owner: Optional[type] = None) -> object:
        if field is None:
            return self
        from ..utils.helpers import get_num_str
        return get_num_str(getattr(field, self.target))
