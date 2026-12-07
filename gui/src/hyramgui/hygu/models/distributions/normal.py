"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.validation import InputStatus, ValidationResponse
from . import _tooltips
from .base import DistributionBehavior


class NormalDistributionBehavior(DistributionBehavior):
    key = 'nor'
    display_name = 'Normal'
    params = [DP.MEAN, DP.STD]

    def validate_param(self, param_name, val, field):
        msg = ''
        val_str = field._format_val_str(val)

        if param_name == DP.NOMINAL and field.use_nominal:
            if val < field._min_value:
                msg = f'Nominal value below minimum ({val_str} < {field.min_value_str})'
            elif val > field._max_value:
                msg = f'Nominal value above maximum ({val_str} > {field.max_value_str})'

        elif param_name == DP.MEAN:
            if val < field._min_value:
                msg = f'Mean below minimum ({val_str} < {field.min_value_str})'
            elif val > field._max_value:
                msg = f'Mean above maximum ({val_str} > {field.max_value_str})'

        elif param_name == DP.STD:
            if val <= 0:
                msg = 'Standard deviation must be positive (> 0)'

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if (param_name == DP.NOMINAL and field.use_nominal) or param_name == DP.MEAN:
            return _tooltips.simple_min_max_tooltip(field)
        if param_name == DP.STD:
            return "\nMust be positive (> 0)"
        return ''

    def to_dict_extra(self, field):
        return {DP.MEAN: float(field._mean), DP.STD: float(field._std)}

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._mean = data.get(DP.MEAN, defaults[DP.MEAN])
        field._std = data.get(DP.STD, defaults[DP.STD])

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        mean_lbl = "mean" if ascii_only else "Mean"
        std_lbl = "std" if ascii_only else "Std"
        return (f"{field.label}: Normal ({value_str} {unit_str}, "
                f"{mean_lbl} {field.mean}, {std_lbl} {field.std})")

    def apply_kwargs(self, field, **kwargs):
        if DP.MEAN in kwargs:
            field._mean = field._dtype(field.unit_type.convert(kwargs[DP.MEAN], old=field.unit))
        if DP.STD in kwargs:
            field._std = field._dtype(field.unit_type.convert_difference(kwargs[DP.STD], old=field.unit))

    def collect_display_values(self, field):
        return {DP.MEAN: field.mean, DP.STD: field.std}
