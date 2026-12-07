"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
from typing import List

import numpy as np

from ..utils.distributions import Distributions, Uncertainties, DistributionParam as DP
from ..utils.helpers import InputStatus, ValidationResponse, get_num_str, MathSymbol
from ..utils.events import Event
from ..utils.units_of_measurement import Temperature
from ..models.fields import NumField
from ._dist_param import _DistParam, _DistParamStr, _within_min_max, _positive_only
from .distributions import get_distribution_behavior



class UncertainField(NumField):
    """Analysis parameter with a float value, unit, and an optional
    probability distribution.

    Storage for every sub-parameter (mean, std, mu, sigma, lower, upper,
    alpha, beta) lives on the field; the active distribution's behavior
    (validation, visibility, tooltips, serialization) is delegated to a
    ``DistributionBehavior`` singleton — see ``hygu/models/distributions``.
    Swapping ``distr`` at runtime preserves whatever the user has typed
    into the other slots.

    Sub-parameter values are kept in *standard* units (meters, Pa, K, ...);
    the property accessors convert to/from the active display unit.

    Invalid input is rejected outright (e.g. negative std); incompatible
    but well-formed input (e.g. lower > upper) is accepted but trips the
    sub-parameter into an error state for the UI to surface.
    """
    _uncertainty: str or None
    _dtype = float
    _value: float

    # Probabilistic parameters stored as raw values (standard units) internally
    _distr: str
    _alpha: float
    _beta: float
    _mean: float
    _mu: float
    _std: float
    _sigma: float
    _lower: float
    _upper: float or None
    # Store read-only default values for later use (e.g., loading from file and none given)
    _defaults: dict

    # Restrict available distribution types by specifying allowed keys
    _valid_distributions = Distributions.keys

    use_nominal: bool = True
    use_uncertainty_type: bool = True
    a: float
    b: float

    uncertainty_plot: str = ""  # only set in app.py during analysis post-processing

    # Keep these instance-only to avoid cross-instance event pollution
    subparam_validation_changed: Event
    distr_changed: Event
    uncertainty_changed: Event

    def __init__(self, label, value, slug='', unit_type=None, unit=None,
                 distr=Distributions.det, uncertainty=Uncertainties.ale,
                 mean=0, std=1,
                 mu=0, sigma=1,
                 lower=-np.inf, upper=None,
                 alpha=0.1, beta=0.1,
                 min_value=0, max_value=np.inf,
                 use_nominal=True,
                 use_uncertainty_type=True,
                 tooltip=None, label_rtf=None,
                 tooltip_nominal="Nominal value of the parameter",
                 tooltip_mean="Mean value of the distribution",
                 tooltip_std="Standard deviation of the distribution",
                 tooltip_mu=f"{MathSymbol.MU} of the distribution",
                 tooltip_sigma=f"{MathSymbol.SIGMA} of the distribution",
                 tooltip_lower="Lower bound of the distribution",
                 tooltip_upper="Upper bound of the distribution",
                 tooltip_alpha="Alpha of the distribution",
                 tooltip_beta="Beta of the distribution",
                 unit_choices=None):

        if max_value is None:
            max_value = np.inf
        if min_value is None:
            min_value = -np.inf

        super().__init__(label=label, slug=slug, value=value, label_rtf=label_rtf, tooltip=tooltip,
                         min_value=min_value, max_value=max_value,
                         unit_type=unit_type, unit=unit, unit_choices=unit_choices)
        self._distr = distr
        self._distribution = get_distribution_behavior(distr)
        self._uncertainty = uncertainty

        self.use_nominal = use_nominal
        self.use_uncertainty_type = use_uncertainty_type
        self._mean = 0
        self._mu = 0
        self._std = 1  # must be > 0
        self._sigma = 1  # must be > 0
        self._lower = 0
        self._upper = 0
        self._alpha = 0
        self._beta = 0
        
        self._mean = self.unit_type.convert(mean, old=self.unit)
        self._lower = self.unit_type.convert(lower, old=self.unit)
        self._upper = None if upper is None else self.unit_type.convert(upper, old=self.unit)
        # alpha/beta: dimensionless shape params, no conversion
        self._alpha = float(alpha)
        self._beta = float(beta)

        # mu lives in log-space (ln(X)); sigma is dimensionless
        self._mu = self.unit_type.convert_mu(mu, old=self.unit)
        self._sigma = sigma

        # std is a difference, not an absolute (no temperature offset)
        self._std = self.unit_type.convert_difference(std, old=self.unit)

        # instance-only to avoid cross-instance pollution when form fields subscribe
        self.subparam_validation_changed = Event()
        self.distr_changed = Event()
        self.uncertainty_changed = Event()

        # Store sub-parameter tooltips
        self._sub_tooltips = {
            DP.NOMINAL: tooltip_nominal,
            DP.MEAN: tooltip_mean,
            DP.STD: tooltip_std,
            DP.MU: tooltip_mu,
            DP.SIGMA: tooltip_sigma,
            DP.LOWER: tooltip_lower,
            DP.UPPER: tooltip_upper,
            DP.ALPHA: tooltip_alpha,
            DP.BETA: tooltip_beta
        }
        
        # store validation state for each sub-parameter
        self._validation_states = {
            DP.NOMINAL: ValidationResponse(InputStatus.GOOD, ""),
            DP.MEAN: ValidationResponse(InputStatus.GOOD, ""),
            DP.STD: ValidationResponse(InputStatus.GOOD, ""),
            DP.MU: ValidationResponse(InputStatus.GOOD, ""),
            DP.SIGMA: ValidationResponse(InputStatus.GOOD, ""),
            DP.LOWER: ValidationResponse(InputStatus.GOOD, ""),
            DP.UPPER: ValidationResponse(InputStatus.GOOD, ""),
            DP.ALPHA: ValidationResponse(InputStatus.GOOD, ""),
            DP.BETA: ValidationResponse(InputStatus.GOOD, "")
        }

        # Set read-only values for reference
        self._defaults = {
            DP.NOMINAL: self._value,
            DP.MEAN: self._mean,
            DP.STD: self._std,
            DP.MU: self._mu,
            DP.SIGMA: self._sigma,
            DP.LOWER: self._lower,
            DP.UPPER: self._upper,
            DP.ALPHA: self._alpha,
            DP.BETA: self._beta
        }
        
        self.update_all_validation_states()

    @property
    def distr(self) -> str:
        return self._distr

    @property
    def is_probabilistic(self) -> bool:
        return self._distr != Distributions.det

    @property
    def optional_params(self) -> List[str]:
        """Sub-parameters of the active distribution that may be left empty.

        Applications may override the distribution defaults when their backend requires
        otherwise optional values.
        """
        return self._distribution.optional_params

    @property
    def is_incomplete(self) -> bool:
        """Return whether the active distribution lacks a required parameter."""
        if not self.is_probabilistic or self.use_nominal:
            if self._value is None:
                return True

        return any(getattr(self, param) is None
                   for param in self._distribution.params
                   if param not in self.optional_params)

    def set_distr_from_index(self, index):
        if index < len(self._valid_distributions):
            new_distr = self._valid_distributions[index]
            self.distr = new_distr
        else:
            raise ValueError(f"Index {index} out of range for valid distributions: {self._valid_distributions}")

    @distr.setter
    def distr(self, val: str):
        """Override to update validation states on distribution change"""
        if val in Distributions and val in self._valid_distributions:
            self._distr = val
            self._distribution = get_distribution_behavior(val)

            # Clear all validation states for fresh start with new distribution
            for param in self._validation_states:
                self._validation_states[param] = ValidationResponse(InputStatus.GOOD, "")
            
            self.update_all_validation_states()
            
            # Emit signals
            self.distr_changed.emit(self)
            self.changed.emit(self)
        else:
            raise ValueError(f"Distribution {val} not a valid option")

    @property
    def is_normal(self):
        """Whether parameter using a normal or lognormal distribution. """
        return self._distr in [Distributions.nor, Distributions.log, Distributions.tnor, Distributions.tlog]

    @property
    def is_scale_unit(self):
        """Whether parameter is using scale-based units such as temperature. """
        return self.unit_type in [Temperature]

    def set_values_ignore_lims(self, val: float, **kwargs):
        """Bypass min/max checks when re-applying values after a unit
        change. Nominal handled here; sub-parameters delegated to the
        active ``DistributionBehavior``."""
        self._value = self._dtype(self.unit_type.convert(val, old=self.unit))
        self._distribution.apply_kwargs(self, **kwargs)
        if self._track_changes:
            self.changed.emit(self)


    # ====== DISTRIBUTION SUB-PARAMETERS ======
    # Storage lives in the private _<name> slots (standard units); these
    # descriptors convert to/from the active display unit, gate writes, and
    # fire validation + change events. Per-parameter asymmetries (no range
    # check for std/mu/sigma, emit-on-reject for upper, positivity for
    # alpha/beta) are encoded in the _DistParam args -- see models/_dist_param.py.
    mean = _DistParam('_mean', conv='convert', validator=_within_min_max)
    mean_str = _DistParamStr('mean')

    std = _DistParam('_std', conv='convert_difference')
    std_str = _DistParamStr('std')

    # None means "not provided" — an app may have no data for this parameter and
    # must be able to leave the field empty rather than invent a placeholder value.
    mu = _DistParam('_mu', conv='convert_mu', allow_none=True)
    mu_str = _DistParamStr('mu')

    sigma = _DistParam('_sigma', conv=None, allow_none=True)
    sigma_str = _DistParamStr('sigma')

    lower = _DistParam('_lower', conv='convert', allow_none=True,
                       validator=_within_min_max)
    lower_str = _DistParamStr('lower')

    upper = _DistParam('_upper', conv='convert', allow_none=True,
                       validator=_within_min_max, emit_on_reject=True)
    upper_str = _DistParamStr('upper')

    alpha = _DistParam('_alpha', conv=None, validator=_positive_only)
    alpha_str = _DistParamStr('alpha')

    beta = _DistParam('_beta', conv=None, validator=_positive_only)
    beta_str = _DistParamStr('beta')


    @property
    def uncertainty(self) -> str:
        return self._uncertainty

    @uncertainty.setter
    def uncertainty(self, val):
        """
        Sets uncertainty according to available choices

        Parameters
        ----------
        val : {'ale', 'epi', None}
            new uncertainty value

        """
        if val in Uncertainties:
            self._uncertainty = val
            self.uncertainty_changed.emit(self)
            self.changed.emit(self)
        else:
            raise ValueError(f"Uncertainty {val} not found")

    def _summary_value_unit(self):
        """Return ``(value_str, unit_str)`` for use by str_display variants."""
        if self.unit is None:
            unit_str = ''
        else:
            unit_str = self._display_units[self.get_unit_index()]
        return self.value_str, unit_str

    @property
    def str_display(self):
        """Label + value using unicode math symbols. May raise
        UnicodeEncodeError on a Windows dev console — use
        ``str_display_dev`` there."""
        return self._distribution.format_summary(
            self, *self._summary_value_unit(), ascii_only=False)

    @property
    def str_display_dev(self):
        """ASCII-only ``str_display``, safe for the Windows dev console."""
        return self._distribution.format_summary(
            self, *self._summary_value_unit(), ascii_only=True)


    def set_unit_from_display(self, val: str):
        """Set active unit from a display value (e.g. 'MPa' → 'mpa').

        Snapshot displayed values, swap unit, re-apply — so the numbers
        the user sees stay constant across the change."""
        disp_units = self._display_units
        if len(disp_units) <= 1:
            return
        if val not in disp_units:
            raise ValueError('Display unit not found')

        old_param_val = self.value
        old_values = self._distribution.collect_display_values(self)

        i = disp_units.index(val)
        self.unit = self._unit_choices[i]

        # batch-update raw values to yield a single change event
        tracking = self._track_changes
        self._track_changes = False
        self.set_values_ignore_lims(old_param_val, **old_values)
        self._track_changes = tracking
        self.changed.emit(self)
        
        self.update_all_validation_states()

    def get_distr_index(self) -> int:
        """Returns index of selected distribution. """
        result = self._valid_distributions.index(self._distr)
        return result

    def get_uncertainty_index(self) -> int:
        """Returns index of selected uncertainty option. """
        result = Uncertainties.index(self._uncertainty)
        return result
        
    def update_all_validation_states(self):
        """Update validation state for every sub-parameter."""
        self._update_validation_state(DP.NOMINAL, self._value)
        for param in (DP.MEAN, DP.STD, DP.MU, DP.SIGMA,
                      DP.LOWER, DP.UPPER, DP.ALPHA, DP.BETA):
            self._update_validation_state(param, getattr(self, f'_{param}'))

    def _update_validation_state(self, param_name, value):
        """Update validation state for a specific parameter"""
        result = ValidationResponse(InputStatus.GOOD, "")
        if self.is_param_visible(param_name):
            result = self.validate_subparam_incoming_value(param_name, value)

        # Validate and store result
        self._validation_states[param_name] = result

        # Emit signal with updated validation state
        self._emit_validation_state(param_name, result)

    def _emit_validation_state(self, param_name:str, response:ValidationResponse):
        """Emit validation state signal for UI display"""
        status = response.status
        message = response.message
        
        # Emit signal with the consistent parameter name string
        self.subparam_validation_changed.emit(self, param_name, status, message)

    def get_validation_state(self, param_name: str = None) -> ValidationResponse:
        """Get validation state for a parameter or overall state
        
        Parameters
        ----------
        param_name : str, optional
            Distribution parameter to get validation for. If None, returns worst validation state.
            
        Returns
        -------
        ValidationResponse
            Validation response for the parameter or worst response
        """
        if param_name is not None:
            self.update_all_validation_states()
            return self._validation_states.get(param_name, ValidationResponse(InputStatus.GOOD, ""))
                   
        # Return worst validation state if no specific parameter requested
        for param in [DP.NOMINAL, DP.MEAN, DP.STD, DP.MU, DP.SIGMA, DP.LOWER, DP.UPPER, DP.ALPHA, DP.BETA]:
            state = self._validation_states.get(param)
            if state and state.status == InputStatus.ERROR:
                return state
                
        # All valid
        return ValidationResponse(InputStatus.GOOD, "")

    # Override the NumField value property to add validation
    @property
    def value(self):
        return super().value

    @value.setter
    def value(self, val):
        # Call original implementation to set the value, and validate
        super(UncertainField, self.__class__).value.fset(self, val)
        self.update_all_validation_states()

    def is_param_visible(self, param_name: str) -> bool:
        """Whether a sub-parameter is shown. NOMINAL is gated by
        ``use_nominal`` (uniform across distributions); the rest is up
        to the active ``DistributionBehavior``.

        A deterministic field is the exception: it has no distribution
        parameters, so its nominal is the only value it holds. Gating that on
        ``use_nominal`` too left a field with nothing to edit at all.
        """
        if param_name == DP.NOMINAL:
            return self.use_nominal or not self.is_probabilistic
        return param_name in self._distribution.params


    def get_sub_tooltip(self, param_name: str, include_validation=True):
        """Tooltip for a sub-parameter, optionally with validation
        context. Base tooltip + unit suffix is built here; the
        ``\\nMust be ≥ …`` lines come from the active behavior.
        """
        base_tooltip = self._sub_tooltips.get(param_name, "")

        # Add unit information where appropriate
        if hasattr(self, 'unit') and self.unit:
            unit_disp = self.unit_choices_display[self.get_unit_index()]
            if unit_disp != 'fraction':
                unit_str = f" ({unit_disp})"
                if base_tooltip and not base_tooltip.endswith(unit_str):
                    base_tooltip += unit_str

        if not include_validation:
            return base_tooltip

        return base_tooltip + self._distribution.get_tooltip(param_name, self)

    def _format_val_str(self, val) -> str:
        """Format ``val`` (standard units) for a validation message in
        the field's active display unit. ``None`` becomes ``"infinity"``
        — the convention for an unset upper bound."""
        if val is None:
            return "infinity"
        return get_num_str(self.unit_type.convert(val, new=self.unit))

    def validate_subparam_incoming_value(self, param_name: str, value) -> ValidationResponse:
        """Validate a raw incoming sub-parameter value. Numeric coercion
        and None/empty handling are done here; the rule application is
        delegated to the active ``DistributionBehavior``."""
        try:
            if value in [None, ""]:
                val = None
            else:
                val = float(value)
        except (ValueError, TypeError):
            return ValidationResponse(InputStatus.ERROR, "Sub-parameter value must be a valid number or None")

        return self._distribution.validate_param(param_name, val, self)

    def check_valid(self) -> ValidationResponse:
        resp = super().check_valid()
        if resp.status != InputStatus.GOOD:
            return resp

        responses = []
        if self.is_param_visible(DP.NOMINAL):
            responses.append(self.validate_subparam_incoming_value(DP.NOMINAL, self._value))

        if self.distr == Distributions.nor:
            responses.append(self.validate_subparam_incoming_value(DP.MEAN, self._mean))
            responses.append(self.validate_subparam_incoming_value(DP.STD, self._std))

        elif self.distr == Distributions.log:
            responses.append(self.validate_subparam_incoming_value(DP.MU, self._mu))
            responses.append(self.validate_subparam_incoming_value(DP.SIGMA, self._sigma))

        elif self.distr == Distributions.tnor:
            responses.append(self.validate_subparam_incoming_value(DP.MEAN, self._mean))
            responses.append(self.validate_subparam_incoming_value(DP.STD, self._std))
            responses.append(self.validate_subparam_incoming_value(DP.LOWER, self._lower))
            responses.append(self.validate_subparam_incoming_value(DP.UPPER, self._upper))

        elif self.distr == Distributions.tlog:
            responses.append(self.validate_subparam_incoming_value(DP.MU, self._mu))
            responses.append(self.validate_subparam_incoming_value(DP.SIGMA, self._sigma))
            responses.append(self.validate_subparam_incoming_value(DP.LOWER, self._lower))
            responses.append(self.validate_subparam_incoming_value(DP.UPPER, self._upper))

        elif self.distr == Distributions.uni:
            responses.append(self.validate_subparam_incoming_value(DP.LOWER, self._lower))
            responses.append(self.validate_subparam_incoming_value(DP.UPPER, self._upper))

        elif self.distr == Distributions.beta:
            responses.append(self.validate_subparam_incoming_value(DP.ALPHA, self._alpha))
            responses.append(self.validate_subparam_incoming_value(DP.BETA, self._beta))

        else:
            pass

        for resp in responses:
            if resp.status != InputStatus.GOOD:
                return resp
        else:
            return ValidationResponse(InputStatus.GOOD, "")

    def require_positive_spread(self, value, spread_name, distr_name):
        """Guard a distribution spread parameter (standard deviation / sigma)
        against a non-positive value before it reaches a backend distribution,
        where it would cause a division-by-zero. Returns ``value`` when valid;
        raises ``ValueError`` otherwise.

        The per-sub-parameter validation already flags a non-positive spread in
        the UI (see the distribution behaviors + ``check_valid``); this is the
        last-line guard apps call from ``get_prepped_value`` for values that
        reach preparation without passing validation (e.g. set programmatically).

        Parameters
        ----------
        value : float
            The spread value in the form the backend will consume (i.e. after any
            unit adjustment the app applies).
        spread_name : str
            Human-readable parameter name for the error message (e.g. "std deviation").
        distr_name : str
            Name of the distribution being built, for the error message.
        """
        if value <= 0:
            raise ValueError(
                f"Cannot create {distr_name} for '{self.label}': "
                f"{spread_name} must be positive (> 0), got {value}"
            )
        return value

    def to_dict(self) -> dict:
        """Returns data representation with values in standard (raw) format.

        Returns
        -------
        dict
            Parsed parameter data with values in standard units.
        """
        result = super().to_dict()
        result |= {
            'uncertainty': self._uncertainty,
            'distr': self._distr,
        }
        result |= self._distribution.to_dict_extra(self)
        return result

    def from_dict(self, data: dict, notify_from_model=True, silent=False):
        """Overwrite all parameter data from ``data``.

        Sub-parameters not owned by the loaded distribution are reset to
        defaults first, so a Normal→Lognormal load doesn't leak old
        values into the new distribution's slots. Required top-level
        properties are assumed present.
        """
        super().from_dict(data=data, notify_from_model=notify_from_model, silent=True)

        self.uncertainty = data['uncertainty']
        self.distr = data['distr']

        # Reset every distribution-specific slot to its default; the
        # active behavior then overlays its own keys onto whichever
        # subset it owns.
        defaults = self._defaults
        for param in (DP.MEAN, DP.STD, DP.MU, DP.SIGMA,
                      DP.LOWER, DP.UPPER, DP.ALPHA, DP.BETA):
            setattr(self, f'_{param}', defaults[param])

        self._distribution.from_dict_extra(data, self)

        if not silent:
            self.changed.emit(self)
            if notify_from_model:
                self.changed_by_model.emit(self)
