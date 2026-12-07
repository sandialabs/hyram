#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import copy

import numpy as np
from scipy import optimize

from ._comps import Orifice
from ..utilities import misc_utils

class NotionalNozzle:
    def __init__(self, nozzle, low_P_fluid):
        '''Notional nozzle class'''
        self.nozzle, self.low_P_fluid = nozzle, low_P_fluid

    def calculate(self, nn_specification):
        '''
        Calculates the properties after the notional nozzle using one of the following models:

        Parameters
        ----------
        nn_specification: string or dictionary 
            string can be ['yuce', 'ewan', 'birc', 'bir2', 'molk']
            dict needs to have 'T' and 'conserve_momentum' keywords
                T: string ('solve_energy', or 'Tthroat' - if conserve_momentum is false) or value
                   how to calculate or specify temperature at end of notional nozzle
                conserve_momentum: boolean
                   whether to use conservation of momentum equation
            Literature references for models of different combinations are:
                'yuce': YuceilOtugen - conserve_momentum = True, T = solve_energy
                'ewan': EwanMoodie - conserve_momentum = False, T = Tthroat
                'birc': Birch - conserve_momentum = False, T = T0
                'bir2': Birch2 - conserve_momentum = True, T = T0
                'molk': Molkov - conserve_momentum = False, T = solve_energy
 
        Returns
        -------
        tuple of (fluid object, orifice object), all at exit of notional nozzle
        '''
        if type(nn_specification) == str:
            nn_specification = self.convert_named_model_to_dict(nn_specification) 
        return self.calculate_from_keys(**nn_specification)
    
    def calculate_from_keys(self, T = 'solve_energy', conserve_momentum = True):
        '''
        Calculates the properties after the notional nozzle using one of the following models:

        Parameters
        ----------
        T: string ('solve_energy', or 'Tthroat' - if conserve_momentum is false) or value
            how to calculate or specify temperature at end of notional nozzle
        conserve_momentum: boolean
            whether to use conservation of momentum equation
        Literature references for models of different combinations are:
            YuceilOtugen - conserve_momentum = True, T = solve_energy
            EwanMoodie - conserve_momentum = False, T = Tthroat
            Birch - conserve_momentum = False, T = T0
            Birch2 - conserve_momentum = True, T = T0
            Molkov - conserve_momentum = False, T = solve_energy

        Returns
        -------
        tuple of (fluid object, orifice object), all at exit of notional nozzle
        '''
        throat = self.nozzle.fluid
        if conserve_momentum:
            #YuceilOtugen, Birch2
            v = throat.v*self.nozzle.orifice.Cd + (throat.P - self.low_P_fluid.P)/(throat.v*throat.rho*self.nozzle.orifice.Cd)
            if T == 'solve_energy':
                #YuceilOtugen
                throat_enthalpy = throat.therm.get_property('H0', P=throat.P, D=throat.rho, v=throat.v)
                rho = optimize.brentq(lambda rho: throat_enthalpy - throat.therm.get_property('H0', P=self.low_P_fluid.P, D=rho, v=v),
                                      throat.rho, throat.therm.get_property('D', T=self.low_P_fluid.T, P=self.low_P_fluid.P))
            elif np.isreal(T):
                #Birch2 - T specified as T0
                rho = throat.therm.get_property('D', T=T, P=self.low_P_fluid.P)
            else:
                raise NotImplementedError('Notional nozzle model not defined properly, ' +
                                          "nn_T must be specified temperature or 'solve_energy'.")
        else:
            #EwanMoodie, Birch, Molkov -- assume sonic at notional nozzle location
            if np.isreal(T):
                # Birch: T specified as T0
                v = throat.therm.get_property('A', T=T, P=self.low_P_fluid.P)
                rho = throat.therm.get_property('D', T=T, P=self.low_P_fluid.P)
            elif T == 'Tthroat':
                #EwanMoodie - T is Throat temperature
                v = throat.therm.get_property('A', T=throat.T, P=self.low_P_fluid.P)
                rho = throat.therm.get_property('D', T=throat.T, P=self.low_P_fluid.P)
            elif T == 'solve_energy':
                #Molkov
                def err(rho):
                    T = throat.therm.get_property('T', P=self.low_P_fluid.P, D=rho)
                    v = throat.therm.get_property('A', T=T, P=self.low_P_fluid.P)
                    return (throat.therm.get_property('H0', P=throat.P, D=throat.rho, v=throat.v) -
                            throat.therm.get_property('H0', P=self.low_P_fluid.P, D=rho, v=v))
                rho = optimize.newton(err, throat.therm.get_property('D', T=self.low_P_fluid.T, P=self.low_P_fluid.P))
                T = throat.therm.get_property('T', P=self.low_P_fluid.P, D=rho)
                v = throat.therm.get_property('A', T=T, P=self.low_P_fluid.P)
            else:
                raise NotImplementedError('Notional nozzle model not defined properly, ' +
                                          "nn_T must be specified temperature or 'solve_energy'")
        fluid = copy.copy(throat)
        fluid.update(rho=rho, P=self.low_P_fluid.P, v=v)
        # conserve mass to solve for effective diameter:
        orifice = Orifice(np.sqrt(self.nozzle.mdot/(fluid.rho*fluid.v)*4/np.pi))
        return fluid, orifice
        
    def convert_named_model_to_dict(self, nozzle_model):
        """ Convert named nozzle model to conservation and solve spec dictionary

        Parameters
        ----------
        nozzle_model : {'yuce', 'ewan', 'birc', 'bir2', 'molk'}
            Notional nozzle model ID

        Returns
        -------
        dictionary of 'T' and 'conserve_momentum' specifications of nozzle_model
        """
        cleanstr = misc_utils.clean_name(nozzle_model)
        if cleanstr in ['yuc', 'yuce', 'yuceil_otugen', 'yuceilotugen', 'yuceil-otugen']:
            con_mom = True
            t_param = 'solve_energy'
        elif cleanstr in ['ewan', 'ewan_moodie', 'ewanmoodie', 'ewan-moodie']:
            con_mom = False
            t_param = 'Tthroat'
        elif cleanstr in ['bir', 'birc', 'birch', 'birch1']:
            con_mom = False
            t_param = self.nozzle.fluid.T
        elif cleanstr in ['birch2' 'bir2', 'b2']:
            con_mom = True
            t_param = self.nozzle.fluid.T
        elif cleanstr in ['molkov', 'molk', 'mol']:
            con_mom = False
            t_param = 'solve_energy'
        else:  # includes hars
            raise ValueError("Named nozzle model unimplemented")
        return {'T': t_param, 'conserve_momentum': con_mom}
