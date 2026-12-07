"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.validation import InputStatus, ValidationResponse
from . import _tooltips
from .base import DistributionBehavior


class DeterministicDistributionBehavior(DistributionBehavior):
    key = 'det'
    display_name = 'Deterministic'
    params = []  # NOMINAL is handled uniformly by UncertainField

    def validate_param(self, param_name, val, field):
        msg = ''
        # Deterministic fields always expose their nominal value.
        if param_name == DP.NOMINAL and field.is_param_visible(DP.NOMINAL):
            val_str = field._format_val_str(val)
            if val is None:
                msg = 'Value cannot be blank - enter a valid number'
            elif val < field._min_value:
                msg = f'Value below minimum ({val_str} < {field.min_value_str})'
            elif val > field._max_value:
                msg = f'Value above maximum ({val_str} > {field.max_value_str})'
        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if param_name == DP.NOMINAL:
            return _tooltips.simple_min_max_tooltip(field)
        return ''
