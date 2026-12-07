#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from typing import Union, Sequence

import matplotlib.pyplot as plt
import numpy as np
import scipy.stats as sps



""" Module for defining uncertainty distributions and capabilities """


class ConstantInput:
    """
    An input parameter with a constant value.

    Parameters
    -----------
    name : str
        Name of the input.
    value : float
        Set value of the input.
    """
    def __init__(self, name:str, value:float):
        self.name = name
        self.value = value
        
    def __repr__(self):
        return f'{self.name} = {self.value}'


class UncertainInput:
    """
    An input parameter with an uncertain value, to be sampled by a
    probability distribution.

    Parameters
    ------------
    name : str
        Name of the input.
    distribution_type : str
        The type of probability distribution defining the possible
        parameter values.
        Valid distributions are:

        - `beta`
        - `normal`
        - `lognormal`
        - `uniform`
        - `trunc_normal`
        - `trunc_lognormal`

    parameters : dict
        Key/value pairs specifying distribution parameters.
        Different distributions require different keys as follows:

        - `'beta'`: 'a', 'b'
        - `'normal'`: 'mean', 'std_deviation'
        - `'lognormal'`: 'mu', 'sigma'
        - `'uniform'`: 'lower_bound', 'upper_bound'
        - `'trunc_normal'`: 'mean', 'std_deviation',
          'lower_bound', 'upper_bound'
        - `'trunc_lognormal'`: 'mu', 'sigma',
          'lower_bound', 'upper_bound'
    """
    def __init__(self,
                 name:str,
                 distribution_type:str,
                 parameters:dict):
        self.name = name
        self.distribution = self.define_distribution(
            distribution_type, parameters)
        self.distribution_type = distribution_type
        self.parameters = parameters

    def __str__(self):
        return (f'{self.name} is a probabilistic variable ' +
                f'represented with a {self.distribution.dist.name} ' +
                f'distribution and parameters {str(self.parameters)}')

    def __repr__(self):
        repr_part1 = (f'{self.name}, {self.distribution.dist.name}, ' +
                      f'mean = {self.distribution.mean()}, ' +
                      f'parameters: ')
        repr_part2 = ', '.join(
            "{}={}".format(*i) for i in self.parameters.items())
        return repr_part1 + repr_part2

    def define_distribution(self, distribution_type, parameters):
        """Generates the distribution object from `scipy.stats` based
        on `distribution_type` and `parameters` inputs.
        """
        if distribution_type == 'beta':
            if 'loc' not in parameters:
                parameters['loc'] = 0
            if 'scale' not in parameters:
                parameters['scale'] = 1
            return sps.beta(a=parameters['a'],
                            b=parameters['b'],
                            loc=parameters['loc'],
                            scale=parameters['scale'])
        elif distribution_type == 'normal':
            return sps.norm(loc=parameters['mean'],
                            scale=parameters['std_deviation'])
        elif distribution_type == 'lognormal':
            return sps.lognorm(scale=np.exp(parameters['mu']),
                               s=parameters['sigma'])
        elif distribution_type == 'uniform':
            lb = parameters['lower_bound']
            ub = parameters['upper_bound']
            self._check_bounds(lb, ub)
            return sps.uniform(loc=lb,
                               scale=ub-lb)
        elif distribution_type == 'trunc_normal':
            mean = parameters['mean']
            std = parameters['std_deviation']
            lb = parameters['lower_bound']
            ub = parameters['upper_bound']
            self._check_bounds(lb, ub)
            return sps.truncnorm(loc=mean,
                                 scale=std,
                                 a=(lb - mean)/std,
                                 b=(ub - mean)/std)
        elif distribution_type == 'trunc_lognormal':
            mu = parameters['mu']
            sigma = parameters['sigma']
            lb = parameters['lower_bound']
            ub = parameters['upper_bound']
            self._check_bounds(lb, ub, require_positive=True)
            return sps.truncnorm(loc=mu,
                                 scale=sigma,
                                 a=(np.log(lb) - mu)/sigma,
                                 b=(np.log(ub) - mu)/sigma)
        else:
            raise ValueError(
                f"Input '{self.name}': Distribution type " +
                f"'{distribution_type}' not supported. " +
                 "Supported distributions are: 'beta', 'normal', " +
                 "'lognormal', 'uniform', 'trunc_normal', " +
                 "'trunc_lognormal'.")

    def _check_bounds(self, lower_bound, upper_bound, require_positive=False):
        """Validates the bounds of a bounded distribution.

        Parameters
        ----------
        require_positive : bool, optional
            True for distributions whose bounds are logged, so a non-positive bound
            is a domain error. Without this the log yields a NaN shape parameter and
            the distribution only fails later, when it is sampled.
        """
        if lower_bound > upper_bound:
            raise ValueError(
                f"Input '{self.name}': lower bound ({lower_bound})"
                f' is greater than the upper bound ({upper_bound}).')

        if require_positive and lower_bound <= 0:
            raise ValueError(
                f"Input '{self.name}': lower bound ({lower_bound}) must be"
                ' positive (> 0) for a truncated lognormal distribution.')

    def plot_distribution(self,
                          alternative_name=False,
                          plot_limits=False):
        """Function to create plot of uncertainty distribution"""
        name = alternative_name if alternative_name else self.name
        _, ax = plt.subplots(figsize=(4, 4))
        if not plot_limits:
            if self.distribution_type == 'trunc_lognormal':
                plot_limits = (self.parameters['lower_bound']*0.9,
                               self.parameters['upper_bound']*1.1)
            plot_spread = self.distribution.std()*3
            plot_limits = (self.distribution.mean() - plot_spread,
                           self.distribution.mean() + plot_spread)
        x_points = np.linspace(plot_limits[0], plot_limits[1], 100)
        if self.distribution_type == 'trunc_lognormal':
            y_points = self.distribution.pdf(
                np.log(x_points))/(x_points)
        else:
            y_points = self.distribution.pdf(x_points)

        ax.plot(x_points, y_points)
        ax.grid()
        ax.set_xlabel(name)
        ax.set_ylabel('PDF')


class UQMultiInput:
    """
    A container with multiple `ConstantInput` and/or `UncertainInput`
    objects. This is used to contain several related
    uncertainty quantification inputs that may use several
    probability distributions to sample from.
    If `quantity` is specified, these objects are sampled repeatedly.

    Parameters
    ----------
    name : str
        Name of the UQ input type

    inputs : list of ConstantInput and/or UncertainInput
        ConstantInput and UncertainInput definitions for each input
        within the container.

    quantity : int, optional
        Number of items of the specified inputs.
        Default is 1.
    """
    def __init__(self,
                 name:str,
                 inputs:Sequence[
                     Union[ConstantInput, UncertainInput]],
                 quantity:int=1):
        if any(not isinstance(input, (ConstantInput, UncertainInput))
               for input in inputs):
            raise TypeError(
                "All inputs must be either a ConstantInput or " +
                "UncertainInput object")
        self.name = name.lower()
        self.inputs = inputs
        self.constant_inputs = [input for input in self.inputs
                              if isinstance(input, ConstantInput)]
        self.uncertain_inputs = [input for input in self.inputs
                               if isinstance(input, UncertainInput)]
        if not isinstance(quantity, int) or quantity < 0:
            raise ValueError(f"Quantity ({quantity}) must be a " +
                                "non-negative integer")
        self.quantity = int(quantity)

    def __str__(self):
        str1 = f'{self.name} is a UQ variable '
        if self.quantity > 1:
            str2 = f'representing {self.quantity} objects '
        else:
            str2 = ''
        str3 = f'with {len(self.constant_inputs)} constant inputs and '
        str4 = f'{len(self.uncertain_inputs)} uncertain inputs'
        return str1 + str2 + str3 + str4

    def __repr__(self):
        if self.quantity > 1:
            str1 = f'UQMultiInput {self.name} ({self.quantity})'
        else:
            str1 = f'UQMultiInput {self.name}'
        str2 = f'Constant inputs: {repr(self.constant_inputs)}'
        str3 = f'Uncertain inputs: {repr(self.uncertain_inputs)}'
        return f'{str1} | {str2} | {str3}'


# Set up global to contain valid parameter names
UQInput = Union[ConstantInput, UncertainInput, UQMultiInput]
