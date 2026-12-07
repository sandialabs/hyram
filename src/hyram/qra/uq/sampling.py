#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from abc import abstractmethod
from collections import defaultdict
import math
from typing import Union, Optional, Sequence

import numpy as np
from scipy.stats import qmc

from hyram.qra.uq.distributions import (UncertainInput,
                                        ConstantInput,
                                        UQMultiInput,
                                        UQInput)

""" module for sampling uncertainty definitions """


class UncertaintyStudy:
    """
    Generic Uncertainty Study Class

    Parameters
    ------------
    sample_size
    random_seed
    variables
    num_uncertain_variables
    """
    def __init__(self,
                 sample_size:Union[int, tuple[int]],
                 variables:Sequence[Union[
                     ConstantInput, UncertainInput, UQMultiInput]],
                 random_seed:Optional[Union[int, np.random.Generator]]=None):
        self.sample_size = sample_size
        self.random_seed = random_seed
        self.check_variable_types(variables)
        self.variables = variables
        self.num_uncertain_variables = self.count_uncertain_variables()
        self.uncertain_var_idx = 0
        self.samples = self.generate_samples()
        
    def check_variable_types(self, variables):
        """Verifies that all study variables are a valid type"""
        for variable in variables:
            if not isinstance(
                variable, (ConstantInput, UncertainInput, UQMultiInput)):
                raise TypeError(
                    "All study variables must be a ConstantInput, " +
                    "UncertainInput, or UQMultiInput object")
    
    def count_uncertain_variables(self):
        """Calculates the total number of uncertain variables and the number
        of uncertain variables at each index in the uncertainty study,
        including the individual inputs within each UQMultiInput object.
        """
        total_count = 0
        for variable in self.variables:
            if isinstance(variable, UncertainInput):
                total_count += 1
            elif isinstance(variable, UQMultiInput):
                for input in variable.inputs:
                    if isinstance(input, UncertainInput):
                        total_count += 1
            
        return total_count
    
    @staticmethod
    def repeat_constant_value(value:float, size:Union[int, tuple[int]]):
        """Repeat a constant value to match a given study size"""
        return np.ones(size) * value
    
    @abstractmethod
    def sample_variable(
        self, variable:UncertainInput, size:Union[int, tuple[int]]):
        """Probabilistically sample an uncertain variable"""
        raise NotImplementedError()
    
    def generate_samples_for_variable(
        self,
        variable:Union[ConstantInput, UncertainInput],
        size:Union[int, tuple[int]]):
        """Generate samples for a given variable in the uncertainty study"""
        if isinstance(variable, ConstantInput):
            return self.repeat_constant_value(value=variable.value,
                                              size=size).tolist()
        elif isinstance(variable, UncertainInput):
            return self.sample_variable(variable=variable,
                                        size=size).tolist()
    
    def generate_samples(self):
        """Generates all samples for all variables in the uncertainty study"""
        self.uncertain_var_idx = 0 # reset if run after initialization
        samples = []
        for variable in self.variables:
            if isinstance(variable, UQMultiInput):
                for input in variable.inputs:
                    samples.append(self.generate_samples_for_variable(
                        variable=input,
                        size=(self.sample_size, variable.quantity)))
            else:
                samples.append(self.generate_samples_for_variable(
                    variable=variable,
                    size=self.sample_size))
        return samples
            

class RandomStudy(UncertaintyStudy):
    """
    Random Sampling Uncertainty Study Class

    Parameters
    ------------
    num_aleatory_samples:int
    num_epistemic_samples:int
    random_seed
    """
    def sample_variable(self,
                        variable:UncertainInput,
                        size:Union[int, tuple[int]]):
        samples = variable.distribution.rvs(
            size=size, random_state=self.random_seed)
        if variable.distribution_type == 'trunc_lognormal':
            samples = np.exp(samples)
        return samples
            
                
class LHSStudy(UncertaintyStudy):
    """
    LHS Uncertainty Study Class

    Parameters
    ------------
    num_aleatory_samples:int
    num_epistemic_samples:int
    random_seed
    """
    def __init__(self,
                 sample_size:Union[int, tuple[int]],
                 variables:Sequence[Union[
                     ConstantInput, UncertainInput, UQMultiInput]],
                 random_seed:Optional[Union[int, np.random.Generator]]=None,
                 optimization:Optional[str]=None):
        self.variables = variables
        self.num_uncertain_variables = self.count_uncertain_variables()
        if self.num_uncertain_variables == 1:
            self.optimization = None
        else:
            self.optimization = optimization
        self.lhs_sampler = self.create_lhs_sampler(random_seed)
        super().__init__(sample_size, variables, random_seed)
    
    def create_lhs_sampler(self, random_seed):
        """
        Generates the Latin hypercube sampler based on the total number of
        uncertain variables.
        """
        return qmc.LatinHypercube(d=self.num_uncertain_variables,
                                  seed=random_seed,
                                  optimization=self.optimization)

    def sample_variable(self,
                        variable:UncertainInput,
                        size:Union[int, tuple[int]]):
        if isinstance(size, int):
            num = size
        else:
            num = math.prod(size)
        lhs_pts = self.lhs_sampler.random(n=num)
        samples = variable.distribution.ppf(lhs_pts[:, self.uncertain_var_idx])
        if variable.distribution_type == 'trunc_lognormal':
            samples = np.exp(samples)
        self.uncertain_var_idx += 1
        return samples.reshape(size)


def get_inputs_per_sample(study:UncertaintyStudy):
    """Creates a list of dictionaries, where each dictionary has keys
    corresponding to the uncertain parameters, and each list element
    corresponding to a given sample that will be applied to the QRA.
    """
    all_sample_parameters = []
    for i in range(study.sample_size):
        sample_parameters = {}
        j = 0
        for variable in study.variables:
            if isinstance(variable, UQMultiInput):
                if variable.name in sample_parameters:
                    multiinput_parameters = sample_parameters[variable.name]
                else:
                    multiinput_parameters = defaultdict(list)
                for input in variable.inputs:
                    multiinput_parameters[input.name].extend(
                        study.samples[j][i])
                    j += 1
                sample_parameters[variable.name] = multiinput_parameters
            else:
                sample_parameters[variable.name] = study.samples[j][i]
                j += 1            
        all_sample_parameters.append(sample_parameters)
    return all_sample_parameters


def create_study(study_type:str,
                 num_samples:int,
                 variables:Sequence[UQInput],
                 random_seed:Optional[int]=None,
                 optimization_method:Optional[str]=None):
    """Generates a sampling study object specified in `qra.uq.sampling` module.

    Parameters
    ----------
    study_type : str
        Type of uncertainty study to be conducted. Valid inputs
        are `'random'` for a random sampling study, or
        `'lhs'` for a Latin hypercube sampling study.

    num_samples : int
        Number of samples per parameter

    variables : [UQInput]
        Variables to probabilistically sample in the uncertainty study
        
    random_seed : int or None
        A seed number used to create a random number generator state to
        allow for reproducible results. If `None`, the state itself will
        be random. Default is `None`.

    optimization_method : str or None
        The optimization scheme used to improve the quality after sampling.
        Valid strings are 'random-cd' or 'lloyd'.
        See documentation for `scipy.stats.qmc.LatinHypercube`
        for more details.
        
    Returns
    -------
    `RandomStudy` or `LHSStudy` object
    """
    if study_type.lower() == 'random':
        return RandomStudy(sample_size=num_samples,
                           variables=variables,
                           random_seed=random_seed)
    elif study_type.lower() == 'lhs':
        return LHSStudy(sample_size=num_samples,
                        variables=variables,
                        random_seed=random_seed,
                        optimization=optimization_method)
    else:
        raise ValueError('Uncertainty study type invalid.' +
                         "Valid types are 'random' and 'lhs'.")
