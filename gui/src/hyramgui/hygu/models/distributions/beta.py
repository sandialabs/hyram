"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.helpers import MathSymbol
from ...utils.validation import InputStatus, ValidationResponse
from . import _tooltips
from .base import DistributionBehavior


class BetaDistributionBehavior(DistributionBehavior):
    key = 'beta'
    display_name = 'Beta'
    params = [DP.ALPHA, DP.BETA]

    def validate_param(self, param_name, val, field):
        msg = ''

        if param_name == DP.NOMINAL and field.use_nominal:
            val_str = field._format_val_str(val)
            if val < field._min_value:
                msg = f'Nominal value below minimum ({val_str} < {field.min_value_str})'
            elif val > field._max_value:
                msg = f'Nominal value above maximum ({val_str} > {field.max_value_str})'

        elif param_name == DP.ALPHA:
            if val <= 0:
                msg = 'Alpha must be positive (> 0)'

        elif param_name == DP.BETA:
            if val <= 0:
                msg = 'Beta must be positive (> 0)'

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if param_name == DP.NOMINAL and field.use_nominal:
            return _tooltips.simple_min_max_tooltip(field)
        if param_name in [DP.ALPHA, DP.BETA]:
            return "\nMust be positive (> 0)"
        return ''

    def to_dict_extra(self, field):
        return {DP.ALPHA: float(field._alpha), DP.BETA: float(field._beta)}

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._alpha = data.get(DP.ALPHA, defaults[DP.ALPHA])
        field._beta = data.get(DP.BETA, defaults[DP.BETA])

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        alpha_sym = "alpha" if ascii_only else MathSymbol.ALPHA
        beta_sym = "beta" if ascii_only else MathSymbol.BETA
        return (f"{field.label}: Beta ({value_str} {unit_str}, "
                f"{alpha_sym} {field.alpha}, {beta_sym} {field.beta})")

    def apply_kwargs(self, field, **kwargs):
        # alpha/beta: dimensionless shape params, no conversion
        if DP.ALPHA in kwargs:
            field._alpha = field._dtype(kwargs[DP.ALPHA])
        if DP.BETA in kwargs:
            field._beta = field._dtype(kwargs[DP.BETA])

    def collect_display_values(self, field):
        return {DP.ALPHA: field.alpha, DP.BETA: field.beta}
