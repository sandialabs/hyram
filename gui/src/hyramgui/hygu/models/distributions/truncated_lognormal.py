"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from ...utils.distributions import DistributionParam as DP
from ...utils.helpers import MathSymbol
from ...utils.validation import InputStatus, ValidationResponse
from . import _bounds, _tooltips
from .base import DistributionBehavior, num_or_none


class TruncatedLognormalDistributionBehavior(DistributionBehavior):
    key = 'tlog'
    display_name = 'Lognormal (truncated)'
    params = [DP.MU, DP.SIGMA, DP.LOWER, DP.UPPER]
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
        elif param_name == DP.MU:
            pass  # log-space, unbounded — see Lognormal
        elif param_name == DP.SIGMA:
            if val <= 0:
                msg = f'{MathSymbol.SIGMA} must be positive (> 0)'
        elif param_name == DP.LOWER:
            # Both bounds are logged to give the truncation its shape, so a non-positive
            # bound is outside the distribution's domain. Say so on the field: unchecked,
            # it becomes a NaN shape parameter that the backend only refuses much later.
            if val <= 0:
                msg = f'Lower bound must be positive (> 0), as it is a lognormal bound ({val_str})'
            else:
                msg = _bounds.validate_lower(val, val_str, field)
        elif param_name == DP.UPPER:
            # An empty upper bound still means infinity here; only a given one is checked.
            if val is not None and val <= 0:
                msg = f'Upper bound must be positive (> 0), as it is a lognormal bound ({val_str})'
            else:
                msg = _bounds.validate_upper(val, val_str, field)

        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_tooltip(self, param_name, field):
        if param_name == DP.NOMINAL and field.use_nominal:
            return _tooltips.nominal_or_mean_with_bounds_tooltip(field)
        # mu is in log-space and unbounded
        if param_name == DP.SIGMA:
            return "\nMust be positive (> 0)"
        if param_name == DP.LOWER:
            return "\nMust be positive (> 0)" + _tooltips.lower_bound_tooltip(field)
        if param_name == DP.UPPER:
            return _tooltips.upper_bound_tooltip(field)
        return ''

    def to_dict_extra(self, field):
        return {
            DP.MU: num_or_none(field._mu),
            DP.SIGMA: num_or_none(field._sigma),
            DP.LOWER: num_or_none(field._lower),
            DP.UPPER: 'inf' if field._upper is None else float(field._upper),
        }

    def from_dict_extra(self, data, field):
        defaults = field._defaults
        field._mu = data.get(DP.MU, defaults[DP.MU])
        field._sigma = data.get(DP.SIGMA, defaults[DP.SIGMA])
        field._lower = data.get(DP.LOWER, defaults[DP.LOWER])
        u_val = data.get(DP.UPPER, defaults[DP.UPPER])
        field._upper = None if u_val == 'inf' else u_val

    def format_summary(self, field, value_str, unit_str, ascii_only=False):
        mu_sym = "mu" if ascii_only else MathSymbol.MU
        sigma_sym = "sigma" if ascii_only else MathSymbol.SIGMA
        ustr = "inf" if field.upper is None else str(field.upper)
        lstr = "-inf" if field.lower is None else str(field.lower)
        return (f"{field.label}: Truncated Lognormal ({value_str} {unit_str}, "
                f"{mu_sym} {field.mu}, {sigma_sym} {field.sigma}, "
                f"bounds [{lstr}, {ustr}])")

    def apply_kwargs(self, field, **kwargs):
        # mu via convert_mu (log-space, matches ctor + setter); sigma dimensionless
        if DP.MU in kwargs:
            mu_val = kwargs[DP.MU]
            field._mu = (None if mu_val is None
                         else field._dtype(field.unit_type.convert_mu(mu_val, old=field.unit)))
        if DP.SIGMA in kwargs:
            sigma_val = kwargs[DP.SIGMA]
            field._sigma = None if sigma_val is None else field._dtype(sigma_val)
        if DP.LOWER in kwargs:
            lower_val = kwargs[DP.LOWER]
            field._lower = (None if lower_val is None
                            else field._dtype(field.unit_type.convert(lower_val, old=field.unit)))
        if DP.UPPER in kwargs:
            upper_val = kwargs.get(DP.UPPER)
            field._upper = (None if upper_val is None
                            else field._dtype(field.unit_type.convert(upper_val, old=field.unit)))

    def collect_display_values(self, field):
        return {DP.MU: field.mu, DP.SIGMA: field.sigma,
                DP.LOWER: field.lower, DP.UPPER: field.upper}
