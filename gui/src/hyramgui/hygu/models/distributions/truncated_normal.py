"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.validation import InputStatus, ValidationResponse
from . import _bounds, _tooltips
from .base import DistributionBehavior, num_or_none


class TruncatedNormalDistributionBehavior(DistributionBehavior):
    key = 'tnor'
    display_name = 'Normal (truncated)'
    params = [DP.MEAN, DP.STD, DP.LOWER, DP.UPPER]
    optional_params = [DP.UPPER]  # empty upper bound means infinity

    def validate_param(self, param_name, val, field):
        msg = ''

        if val is None and param_name != DP.UPPER:
            # Empty means "not provided"; the owning model decides whether that is
            # acceptable. An empty upper bound keeps its established "infinity" meaning.
            return ValidationResponse(InputStatus.GOOD, msg)

        val_str = field._format_val_str(val)

        if param_name == DP.NOMINAL and field.use_nominal:
            msg = _bounds.validate_nominal_with_bounds(val, val_str, field)
        elif param_name == DP.MEAN:
            msg = _bounds.validate_mean_with_bounds(val, val_str, field)
        elif param_name == DP.STD:
            if val <= 0:
                msg = 'Standard deviation must be positive (> 0)'
        elif param_name == DP.LOWER:
            msg = _bounds.validate_lower(val, val_str, field)
        elif param_name == DP.UPPER:
            msg = _bounds.validate_upper(val, val_str, field)

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if (param_name == DP.NOMINAL and field.use_nominal) or param_name == DP.MEAN:
            return _tooltips.nominal_or_mean_with_bounds_tooltip(field)
        if param_name == DP.STD:
            return "\nMust be positive (> 0)"
        if param_name == DP.LOWER:
            return _tooltips.lower_bound_tooltip(field)
        if param_name == DP.UPPER:
            return _tooltips.upper_bound_tooltip(field)
        return ''

    def to_dict_extra(self, field):
        return {
            DP.MEAN: float(field._mean),
            DP.STD: float(field._std),
            DP.LOWER: num_or_none(field._lower),
            DP.UPPER: 'inf' if field._upper is None else float(field._upper),
        }

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._mean = data.get(DP.MEAN, defaults[DP.MEAN])
        field._std = data.get(DP.STD, defaults[DP.STD])
        field._lower = data.get(DP.LOWER, defaults[DP.LOWER])
        u_val = data.get(DP.UPPER, defaults[DP.UPPER])
        field._upper = None if u_val == 'inf' else u_val

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        mean_lbl = "mean" if ascii_only else "Mean"
        std_lbl = "std" if ascii_only else "Std"
        ustr = "inf" if field.upper is None else str(field.upper)
        lstr = "-inf" if field.lower is None else str(field.lower)
        return (f"{field.label}: Truncated Normal ({value_str} {unit_str}, "
                f"{mean_lbl} {field.mean}, {std_lbl} {field.std}, "
                f"bounds [{lstr}, {ustr}])")

    def apply_kwargs(self, field, **kwargs):
        if DP.MEAN in kwargs:
            field._mean = field._dtype(field.unit_type.convert(kwargs[DP.MEAN], old=field.unit))
        if DP.STD in kwargs:
            field._std = field._dtype(field.unit_type.convert_difference(kwargs[DP.STD], old=field.unit))
        if DP.LOWER in kwargs:
            lower_val = kwargs[DP.LOWER]
            field._lower = (None if lower_val is None
                            else field._dtype(field.unit_type.convert(lower_val, old=field.unit)))
        if DP.UPPER in kwargs:
            upper_val = kwargs.get(DP.UPPER)
            field._upper = (None if upper_val is None
                            else field._dtype(field.unit_type.convert(upper_val, old=field.unit)))

    def collect_display_values(self, field):
        return {DP.MEAN: field.mean, DP.STD: field.std,
                DP.LOWER: field.lower, DP.UPPER: field.upper}
