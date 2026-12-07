#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import numpy as np

from hyram.qra.uq.distributions import ConstantInput, UncertainInput
from ..hygu.utils.helpers import InputStatus, ValidationResponse, get_num_str
from ..hygu.models.fields import NumField
from .enums import FailureDistribution
from ..hygu.models.fields_probabilistic import UncertainField
from ..hygu.utils.distributions import Distributions


# Maps the HyRAM backend's UncertainInput.distribution_type (long keys) to hygu's
# generic short distribution keys. hygu stays app-agnostic, so this mapping lives here.
_BACKEND_DISTR_TO_HYGU = {
    'normal': Distributions.nor,
    'trunc_normal': Distributions.tnor,
    'lognormal': Distributions.log,
    'trunc_lognormal': Distributions.tlog,
    'uniform': Distributions.uni,
    'beta': Distributions.beta,
}


class HyUncertainField(UncertainField):
    # Keep hygu's generic short distribution keys internally; get_prepped_value() and
    # set_values_from_uncertain_input() map these to/from the HyRAM backend's long keys
    # (e.g. 'nor' <-> 'normal'). hygu must stay app-agnostic, so the mapping lives here.
    _valid_distributions = ['det', 'nor', 'tnor', 'log', 'tlog', 'uni', 'beta']
    _distr_choices_display = ['Deterministic', 'Normal', 'Normal (Trunc)', 'Lognormal', 'Lognormal (Trunc)', 'Uniform', 'Beta']

    def __init__(self,
                 *args,
                 std=0.1, sigma=0.1,
                 # No blanket minimum. An uncertain field used to declare -inf regardless of
                 # what it holds, so nothing stopped a leak diameter of -5 mm, and the range
                 # half of every tooltip was empty. A field's limits are the field's to state,
                 # as they already are for its deterministic twin; the default matches
                 # NumField's. Only the sub-parameters that carry the field's own units are
                 # gated by them (nominal, mean, bounds) -- mu is log-space and std/sigma are
                 # spreads, so neither is range-checked.
                 min_value=0,
                 # A bounded distribution has to be told its bounds; there is no safe stand-in.
                 # A wide placeholder is not neutral: a uniform samples across the whole of it,
                 # a truncated normal's truncation becomes a no-op, and a truncated lognormal
                 # logs its lower bound, so anything non-positive yields a NaN shape parameter.
                 lower=None, upper=None,
                 **kwargs):
        if 'value' not in kwargs:
            kwargs['value'] = 0.0
        super().__init__(use_nominal=False, use_uncertainty_type=False,
                         min_value=min_value,
                         std=std, sigma=sigma,
                         lower=lower, upper=upper,
                         *args, **kwargs)

    @property
    def distr_choices_display(self):
        return self._distr_choices_display

    @property
    def optional_params(self):
        """Every parameter of a distribution must be provided.

        hygu lets a truncated distribution's upper bound be left empty, meaning infinity,
        as HELPR does. HyRAM+ cannot express that: it builds a truncated distribution's
        shape parameters from both bounds, so an open side has no representation and an
        empty one reaches scipy as None.
        """
        return []


    def set_values_from_uncertain_input(self, unc_input: UncertainInput) -> None:
        # Map the backend's long distribution key back to hygu's short key.
        self._distr = _BACKEND_DISTR_TO_HYGU.get(unc_input.distribution_type, unc_input.distribution_type)
        params = unc_input.parameters
        self._value = params.get('value', 0.0)
        self._mean = params.get('mean', 0.0)
        self._std = params.get('std_deviation', 0.0)
        self._sigma = params.get('sigma', 0.0)
        self._alpha = params.get('a', 0.0)
        self._beta = params.get('b', 0.0)
        self._lower = params.get('lower_bound')
        self._upper = params.get('upper_bound')
        self._mu = params.get('mu', 0.0)


    def get_prepped_value(self):
        """Returns input object suitable for backend consumption.

        Returns
        -------
        UQMultiInput or UncertainInput or ConstantInput
            Parameter parsed as input object ready for UQ analysis.

        Notes
        -----
        Must adjust std deviation (i.e. relative value) if using an absolutely-based unit like temperature.

        """
        if self._distr not in self._valid_distributions:
            raise ValueError(f"distribution key {self._distr} not recognized")

        # A parameter the app has no data for is left empty, and every field is prepped
        # regardless of whether the analysis will use it. There is no input object to
        # build from an empty distribution; callers that do need one must check first.
        if self.is_incomplete:
            return None

        result = None
        if self._distr == Distributions.det:
            result = ConstantInput(name=self.slug, value=self._value)

        if self._distr == Distributions.beta:
            result = UncertainInput(distribution_type='beta', name=self.slug, parameters={'a': self._alpha, 'b': self._beta})

        if self._distr == Distributions.nor:
            # convert std dev to difference if in scale unit (e.g. temperature) and not using std units
            std_dev = self._std
            if self.is_scale_unit and self.unit != self.unit_type.std_unit:
                std_dev -= self.unit_type.scale_base
            result = UncertainInput(distribution_type='normal', name=self.slug, parameters={'mean': self._mean, 'std_deviation': std_dev})

        if self._distr == Distributions.tnor:
            std_dev = self._std
            if self.is_scale_unit and self.unit != self.unit_type.std_unit:
                std_dev -= self.unit_type.scale_base
            result = UncertainInput(distribution_type='trunc_normal', name=self.slug,
                                    parameters={'mean': self._mean, 'std_deviation': std_dev, 'lower_bound': self._lower, 'upper_bound': self._upper})

        if self._distr == Distributions.log:
            result = UncertainInput(distribution_type='lognormal', name=self.slug, parameters={'mu': self._mu, 'sigma': self._sigma})

        if self._distr == Distributions.tlog:
            result = UncertainInput(distribution_type='trunc_lognormal', name=self.slug,
                                    parameters={'mu': self._mu, 'sigma': self._sigma, 'lower_bound': self._lower, 'upper_bound': self._upper})

        if self._distr == Distributions.uni:
            result = UncertainInput(distribution_type='uniform', name=self.slug, parameters={'lower_bound': self._lower, 'upper_bound': self._upper})

        return result


class DistributionField(NumField):
    """Unitless parameter described by distribution type and up to two parameters.

    Attributes
    ----------
    distr : {'beta', 'ln', 'ev'}
    pa : float
        Parameter of distribution function.
    pb : float
        Parameter of distribution function.
    str_display : str
        String representation of field, for display.

    Notes
    -----

    """
    _dtype = float
    descrip: str
    _distr: str
    _pa: float
    _pb: float

    def __init__(self, label, descrip, slug='', distr=FailureDistribution.ev, pa=0, pb=1, tooltip=None, label_rtf=None):
        super().__init__(label=label, slug=slug, value=1, label_rtf=label_rtf, tooltip=tooltip)
        self.descrip = descrip
        self._distr = distr
        self._pa = pa
        self._pb = pb

    @property
    def distr(self):
        return self._distr

    @distr.setter
    def distr(self, val: str):
        if val in FailureDistribution.keys:
            self._distr = val
            self.notify_changed()

    @property
    def pa(self):
        return self._pa

    @pa.setter
    def pa(self, val):
        self._pa = float(val)
        self.notify_changed()

    @property
    def pa_str(self):
        return get_num_str(self.pa)

    @property
    def pb(self):
        return self._pb

    @pb.setter
    def pb(self, val):
        self._pb = float(val)
        self.notify_changed()

    @property
    def pb_str(self):
        return get_num_str(self.pb)

    @property
    def str_display(self):
        """ Returns string-representation of parameter, including label."""
        result = f"{self.label}: pa {self.pa} pb {self.pb}"
        return result

    def check_valid(self) -> ValidationResponse:
        resp = super().check_valid()
        if resp.status != InputStatus.GOOD:
            return resp

        msg = ""
        status = InputStatus.ERROR if msg else InputStatus.GOOD
        return ValidationResponse(status, msg)

    def get_prepped_value(self):
        return {'pa': self.pa, 'pb': self.pb, 'distr': self.distr, 'label': self.label}

    def to_dict(self) -> dict:
        """Returns data representation with values in standard (raw) format.

        Returns
        -------
        dict
            Parsed parameter data with values in standard units.

        """
        result = super().to_dict()
        extra = {
            'descrip': self.descrip,
            'distr': self._distr,
            'pa': self._pa,
            'pb': self._pb,
        }
        result |= extra
        return result

    def from_dict(self, data: dict, notify_from_model=True, silent=False):
        """
        Overwrites all parameter data from contents of incoming dict.

        Parameters
        ----------
        data : dict
            parameter data in standard units with keys matching field names.

        notify_from_model : bool, default=True
            flag indicating the call originated from backend model. Triggers corresponding event.

        Notes
        -----
        Assumes all required properties are present.
        Min and max values stored as strings to accommodate infinity.

        """
        super().from_dict(data=data, notify_from_model=notify_from_model, silent=True)
        # Verify all extra data present
        # expected_keys = self.to_dict().keys()
        # for key in expected_keys:
        #     if key not in data:
        #         raise ValueError(f'Required key {key} not found in data {data}')

        self.descrip = data['descrip']
        self._distr = data['distr']
        self._pa = data['pa']
        self._pb = data['pb']

        if not silent:
            self.changed.emit(self)

            if notify_from_model:
                self.changed_by_model.emit(self)
