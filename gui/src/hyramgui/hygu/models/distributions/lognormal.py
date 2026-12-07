"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.helpers import MathSymbol
from ...utils.validation import InputStatus, ValidationResponse
from . import _tooltips
from .base import DistributionBehavior, num_or_none


class LognormalDistributionBehavior(DistributionBehavior):
    key = 'log'
    display_name = 'Lognormal'
    params = [DP.MU, DP.SIGMA]

    def validate_param(self, param_name, val, field):
        msg = ''

        if val is None:
            # Empty means "not provided". Whether that is acceptable depends on how
            # the owning model uses the field, so it decides; see UncertainField.mu.
            return ValidationResponse(InputStatus.GOOD, msg)

        if param_name == DP.NOMINAL and field.use_nominal:
            val_str = field._format_val_str(val)
            if val < field._min_value:
                msg = f'Nominal value below minimum ({val_str} < {field.min_value_str})'
            elif val > field._max_value:
                msg = f'Nominal value above maximum ({val_str} > {field.max_value_str})'

        elif param_name == DP.MU:
            # mu lives in log-space (mean of ln(X)); min/max bound X, not mu.
            pass

        elif param_name == DP.SIGMA:
            if val <= 0:
                msg = f'{MathSymbol.SIGMA} must be positive (> 0)'

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if param_name == DP.NOMINAL and field.use_nominal:
            return _tooltips.simple_min_max_tooltip(field)
        # mu is in log-space and unbounded
        if param_name == DP.SIGMA:
            return "\nMust be positive (> 0)"
        return ''

    def to_dict_extra(self, field):
        return {DP.MU: num_or_none(field._mu), DP.SIGMA: num_or_none(field._sigma)}

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._mu = data.get(DP.MU, defaults[DP.MU])
        field._sigma = data.get(DP.SIGMA, defaults[DP.SIGMA])

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        mu_sym = "mu" if ascii_only else MathSymbol.MU
        sigma_sym = "sigma" if ascii_only else MathSymbol.SIGMA
        return (f"{field.label}: Lognormal ({value_str} {unit_str}, "
                f"{mu_sym} {field.mu}, {sigma_sym} {field.sigma})")

    def apply_kwargs(self, field, **kwargs):
        # mu via convert_mu (log-space, matches ctor + setter); sigma dimensionless
        if DP.MU in kwargs:
            mu_val = kwargs[DP.MU]
            field._mu = (None if mu_val is None
                         else field._dtype(field.unit_type.convert_mu(mu_val, old=field.unit)))
        if DP.SIGMA in kwargs:
            sigma_val = kwargs[DP.SIGMA]
            field._sigma = None if sigma_val is None else field._dtype(sigma_val)

    def collect_display_values(self, field):
        return {DP.MU: field.mu, DP.SIGMA: field.sigma}
