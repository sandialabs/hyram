"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.validation import InputStatus, ValidationResponse
from . import _bounds, _tooltips
from .base import DistributionBehavior, num_or_none


class UniformDistributionBehavior(DistributionBehavior):
    key = 'uni'
    display_name = 'Uniform'
    params = [DP.LOWER, DP.UPPER]

    def validate_param(self, param_name, val, field):
        msg = ''

        if val is None:
            # Empty means "not provided". A uniform needs both bounds, but that is
            # reported through is_incomplete when the model goes to use the field,
            # not as a red field the moment the user selects the distribution.
            return ValidationResponse(InputStatus.GOOD, msg)

        val_str = field._format_val_str(val)

        if param_name == DP.NOMINAL and field.use_nominal:
            msg = _bounds.validate_nominal_with_bounds(val, val_str, field)
        elif param_name == DP.LOWER:
            msg = _bounds.validate_lower(val, val_str, field)
        elif param_name == DP.UPPER:
            msg = _bounds.validate_upper(val, val_str, field)

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if param_name == DP.NOMINAL and field.use_nominal:
            return _tooltips.nominal_or_mean_with_bounds_tooltip(field)
        if param_name == DP.LOWER:
            return _tooltips.lower_bound_tooltip(field)
        if param_name == DP.UPPER:
            return _tooltips.upper_bound_tooltip(field)
        return ''

    def to_dict_extra(self, field):
        return {
            DP.LOWER: num_or_none(field._lower),
            DP.UPPER: 'inf' if field._upper is None else float(field._upper),
        }

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._lower = data.get(DP.LOWER, defaults[DP.LOWER])
        u_val = data.get(DP.UPPER, defaults[DP.UPPER])
        field._upper = None if u_val == 'inf' else u_val

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        ustr = "inf" if field.upper is None else str(field.upper)
        lstr = "-inf" if field.lower is None else str(field.lower)
        return (f"{field.label}: Uniform ({value_str} {unit_str}, "
                f"{lstr} to {ustr})")

    def apply_kwargs(self, field, **kwargs):
        if DP.LOWER in kwargs:
            lower_val = kwargs[DP.LOWER]
            field._lower = (None if lower_val is None
                            else field._dtype(field.unit_type.convert(lower_val, old=field.unit)))
        if DP.UPPER in kwargs:
            upper_val = kwargs.get(DP.UPPER)
            field._upper = (None if upper_val is None
                            else field._dtype(field.unit_type.convert(upper_val, old=field.unit)))

    def collect_display_values(self, field):
        return {DP.LOWER: field.lower, DP.UPPER: field.upper}
