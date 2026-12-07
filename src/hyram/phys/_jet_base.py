#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import warnings
import copy

import numpy as np
from scipy import optimize
import scipy.constants as const

from ._notional_nozzle import NotionalNozzle
from ._comps import NozzleFlow
from ._utils import PhysicsWarning

class DevelopingFlow:
    '''
    Engineering correlations to calculate the Gaussian profile boundary conditions for
    the Jet and Flame models
    '''
    def __init__(self, fluid, orifice, ambient, mdot=None,
                 theta0=0, x0=0, y0=0,
                 lam=1.16, betaA=0.28,
                 nn_specification={'conserve_momentum': True, 'T': 'solve_energy'},
                 T_establish_min=-1,
                 suppressWarnings=False, verbose=False):
        '''
        Parameters
        ----------
        fluid: Fluid
            fluid that is being released
        orifice: Orifice
            orifice through which fluid is being released
        ambient: Fluid
            fluid into which release is occurring
        mdot: float, optional
            should only be specified for subsonic release, mass flow rate (kg/s)
        theta0 : float, optional
            angle of release (rad) default value of 0 is horizontal
        x0 : float, optional
            horizontal starting point (m)
        y0 : float, optional
            vertical starting point (m)
        lam : float, optional
            Relative spreading ratio of concentration to velocity
        betaA : float, optional
            proportionality constant for air entrainment (see Li et al IJHE 2015)
        nn_specification: dict or string, optional
            - if dictionary, requires two keywords, 'conserve_momentum' and 'T': 
                - 'conserve_momentum': boolean
                    whether notional nozzle model should conserve mass and momentum, or mass only,
                - 'T': float or string
                    either 'solve_energy', 'Tthroat' or specified temperature (stagnation temperature)
            - if string, name based on authors, corresponding balances/specifications as below
                - 'yuce' - YuceilOtugen - conserve_momentum = True, T = 'solve_energy'
                - 'ewan' - EwanMoodie - conserve_momentum = False, T = 'Tthroat'
                - 'birc' - Birch - conserve_momentum = False, T = T0
                - 'bir2' - Birch2 - conserve_momentum = True, T = T0
                - 'molk' - Molkov - conserve_momentum = False, T = 'solve_energy'
        T_establish_min: float, optional
            minimum temperature for start of integral model
        suppressWarnings: boolean, optional
            whether to display warnings about fluid being under-/over-specified
        verbose : bool, optional
            If True, extra output will be printed (default True)
        '''
        self.fluid = fluid
        self.ambient = ambient
        self._lam = lam
        self._betaA = betaA
        self.verbose = verbose
        self._theta0, self.x0, self.y0 = theta0, x0, y0
        self.T_establish_min = T_establish_min
        self._nn_specification = nn_specification
        S0 = 0 # S always starts at 0. x and y may start somewhere else.
        Y0 = 1 # pure fluid
        
        # Orifice flow
        self._orifice = orifice
        if self.verbose:
            print('solving for orifice flow... ', end='')
        
        self.orifice_flow = NozzleFlow(fluid, self.orifice, ambient.P, mdot, suppressWarnings) # plug node at orifice exit
        self.fluid_orifice = self.orifice_flow.fluid
        
        self.mass_flow_rate = self.orifice_flow.mdot
        if self.verbose:
            print('done')
        self.d0 = orifice.d
        self.orifice_node = PlugNode(orifice.d*np.sqrt(orifice.Cd), self.fluid_orifice.v, self.fluid_orifice.rho,# diameter scaled to account for Cd
                                     1, self.fluid_orifice.T, theta0, x0, y0, S0)

        # Underexpanded jet (gets fluid to atmospheric pressure (if needed, otherwise retains same properties))
        self.fluid_exp, self.orifice_exp = self._expand(ambient, nn_specification)
 
        # Initial entrainment and heating (if needed: warms fluid to good T for thermodynamics)
        self.expanded_plug_node = self._dev_plug(self.fluid_exp, self.orifice_exp, ambient, Y0, theta0, x0, y0, S0,
                                                 T_establish_min, betaA)

        # Develop into established Gaussian profile from plug flow
        self.initial_node = self.expanded_plug_node.establish(ambient, self.fluid_exp, lam)

    @property
    def lam(self):
        return self._lam

    @lam.setter
    def lam(self, val):
        self._lam = val
        self.initial_node = self.expanded_plug_node.establish(self.ambient, self.fluid_exp, val)

    @property
    def betaA(self):
        return self._betaA

    @betaA.setter
    def betaA(self, val):
        self.expanded_plug_node = self._dev_plug(self.fluid_exp, self.orifice_exp, self.ambient,
                                                 1, self.theta0, self.x0, self.y0, 0,
                                                 self.T_establish_min, val)
        self.initial_node = self.expanded_plug_node.establish(self.ambient, self.fluid_exp, self.lam)
        self._betaA = val

    @property
    def theta0(self):
        return self._theta0

    @theta0.setter
    def theta0(self, val):
        self.orifice_node.theta = val
        S_out = self.expanded_plug_node.S
        x0, y0 = self.orifice_node.x, self.orifice_node.y
        self.expanded_plug_node.x = x0 + S_out*np.cos(val)
        self.expanded_plug_node.y = y0 + S_out*np.sin(val)
        self.expanded_plug_node.theta = val
        SE = self.initial_node.S - self.expanded_plug_node.S
        self.initial_node.x = self.expanded_plug_node.x + SE*np.cos(val)
        self.initial_node.y = self.expanded_plug_node.y + SE*np.sin(val)
        self.initial_node.theta = val
        self._theta0 = val

    @property
    def orifice(self):
        return self._orifice

    #todo: could probably improve orifice.setter - can likely redo _expand with less overhead - if notional nozzle models were modified
    @orifice.setter
    def orifice(self, new_orifice):
        self.orifice_flow.orifice = new_orifice
        self.mass_flow_rate = self.orifice_flow.mdot
        self.fluid_orifice = self.orifice_flow.fluid
        self._orifice = new_orifice
        self.d0 = new_orifice.d
        self.orifice_node = PlugNode(self.d0*np.sqrt(new_orifice.Cd), self.fluid_orifice.v, self.fluid_orifice.rho,# diameter scaled to account for Cd
                                     1, self.fluid_orifice.T, self.theta0, self.x0, self.y0, 0)
        # Underexpanded jet (if needed: gets fluid to atmospheric pressure)
        self.fluid_exp, self.orifice_exp = self._expand(self.ambient, self._nn_specification)

        # Initial entrainment and heating (if needed: warms fluid to good T for thermodynamics)
        self.expanded_plug_node = self._dev_plug(self.fluid_exp, self.orifice_exp, self.ambient,
                                                 1, self.theta0, self.x0, self.y0, 0,
                                                 self.T_establish_min, self.betaA)

        # Develop into established Gaussian profile from plug flow
        self.initial_node = self.expanded_plug_node.establish(self.ambient, self.fluid_exp, self.lam)

    def _expand(self, ambient, nn_specification):
        '''
        expands an underexpanded jet, if needed
        '''
        if self.fluid_orifice.P > ambient.P: # use notional nozzle model
            if self.verbose:
                print('solving for notional nozzle... ', end='')
            nn = NotionalNozzle(self.orifice_flow, ambient)
            g, o = nn.calculate(nn_specification)
            if self.verbose:
                print('done.')
        else:
            g, o = self.fluid_orifice, self.orifice
        return g, o

    def _dev_plug(self, fluid, orifice, ambient, Y0, theta0, x0, y0, S0,
                  T_establish_min, betaA):
        '''
        zone of initial entrainment and heating (if needed)
        conservation of energy and mass while air being entrained
        '''
        if fluid.T > T_establish_min:
            plug_node = PlugNode(orifice.d, fluid.v, fluid.rho, Y0, fluid.T, theta0, x0, y0, S0)
        else:
            if self.verbose:
                print('solving for zone of initial entrainment and heating... ', end='')
            air_out = copy.copy(ambient)
            air_out.update(T = T_establish_min, P = air_out.P)
            fluid_out = copy.copy(fluid)
            fluid_out.update(T = T_establish_min, P = fluid_out.P)
            mdot_in = orifice.mdot(fluid)
            h_in = fluid.therm.h(T = fluid.T, D = fluid.rho) + fluid.v**2/2 # assumes mdot_in is pure
            h_air_in = ambient.therm.h(T = ambient.T, P = ambient.P)
            h_air_out = air_out.therm.h(T = air_out.T, D = air_out.rho)
            h_fluid_out = fluid_out.therm.h(T = fluid_out.T, D = fluid_out.rho)
            def errH(Y):
                h_out = (1-Y)*h_air_out + Y*h_fluid_out
                rho_out = 1/((1-Y)/air_out.rho + Y/fluid_out.rho)
                mdot_out = mdot_in + (1-Y)/Y*mdot_in # assumes mdot_in is pure
                v_out = fluid.v*mdot_in/mdot_out # need to think about whether this is right
                h_out = h_out + v_out**2/2
                return mdot_in*h_in + (mdot_out - mdot_in)*h_air_in - mdot_out*h_out
            Y = optimize.brentq(errH, 1.e-6, 1)
            rho_out = 1/((1-Y)/air_out.rho + Y/fluid_out.rho)
            mdot_out = mdot_in + (1-Y)/Y*mdot_in
            v_out = fluid.v*mdot_in/mdot_out
            E = betaA*np.sqrt(orifice.mdot(fluid)*fluid.v/ambient.rho)
            S_out = (1-Y)*(mdot_out - mdot_in)/E/ambient.rho
            d_out = np.sqrt(mdot_out/(rho_out*v_out)*4/np.pi)
            plug_node = PlugNode(d_out, v_out, rho_out, Y, fluid_out.T, theta0,
                                 x0 + S_out*np.cos(theta0), y0 + S_out*np.sin(theta0), S0 + S_out)
            if self.verbose:
                print('done.')
        return plug_node
        
class PlugNode:
    '''
    Plug flow node, uniform velocity, mole/mass fraction, temperature
    '''
    def __init__(self, d, v, rho, Y, T, theta, x=0, y=0, S=0):
        '''
        Parameters
        ----------
        d: float
            diameter (m)
        v: float
            velocity (m/s)
        rho: float
            density (kg/m^3)
        Y: float
            mass fraction fuel
        theta: float
            release angle from horizontal (rad)
        x: float
            x position (m),
        y: float
            y position (m),
        S: float
            distance along streamline (m)
        '''
        self.d, self.v, self.rho, self.Y = d, v, rho, Y
        self.theta, self.x, self.y, self.S = theta, x, y, S
        self.T = T

    def Froude(self, rho_amb):
        '''Densimetric Froude number'''
        return self.v/np.sqrt(const.g*self.d*abs(rho_amb - self.rho)/self.rho) #ESH - 7/23/20 - added abs to work with negatively buoyant jets

    def establish(self, ambient, fluid, lam):
        '''
        returns the gaussian node after flow establishment
        '''
        V_clE = self.v
        BE = self.d/np.sqrt(2*(2*lam**2+1)/(lam**2*self.rho/ambient.rho + lam**2 + 1))
        Y_clE = self.Y*(lam**2+1.)/(2.*lam**2)
        h_amb, cp_ambient = ambient.therm.get_property(['H', 'C'], T = ambient.T, P = ambient.P)

        cp_gas = fluid.therm.get_property('C', T = (self.T + ambient.T)/2., P = ambient.P)
        MW_clE = 1 / (Y_clE / fluid.therm.MW + (1 - Y_clE) / ambient.therm.MW)
        h_amb = ambient.T*cp_ambient
        cp_s3 = self.Y * cp_gas + (1 - self.Y) * cp_ambient # this is just cp_gas - using self.Y screws it up

        T_s3 = self.T
        # TODO: Use ThermoProps to calculate enthalpy
        h_s3 = cp_s3 * T_s3
        h_clE = h_amb + (lam**2+1)/(2*lam**2)*(h_s3 - h_amb)
        cp_clE = Y_clE * cp_gas + (1 - Y_clE) * cp_ambient
        T_clE = h_clE / cp_clE

        rho_clE = ambient.P*MW_clE/(const.R*T_clE)
        Fr_den = self.Froude(ambient.rho)
        SE = self.d*((6.2                  ) if (Fr_den**2 >= 40) else
                     (3.9 + 0.057*Fr_den**2) if (5<=Fr_den**2<40) else
                     (2.075+0.425*Fr_den**2) if (1<=Fr_den**2<5 ) else
                     (0                    ))
        xE = self.x + SE*np.cos(self.theta)
        yE = self.y + SE*np.sin(self.theta)
        SE = self.S + SE
        thetaE = self.theta
        return GaussianNode(BE, V_clE, rho_clE, Y_clE, thetaE, xE, yE, SE)

class GaussianNode:
    def __init__(self, B, v_cl, rho_cl, Y_cl, theta, x=0, y=0, S=0):
        '''
        Describes the properties of a node

        Parameters
        ----------
        B: float
            Gaussian halfwidth (m)
        v_cl : float
            velocity at centerline (m/s)
        rho_cl : float
            density at centerline (kg/m^3)
        Y_cl : float
            mass fraction at centerline (kg/kg)
        theta: float
            angle of jet (rad, 0 is horizontal)
        x: float
            horizontal position of node (m)
        y: float
            vertical position of node (m)
        S : float (optional)
            length along jet(m)
        '''
        self.B, self.v_cl, self.rho_cl, self.Y_cl = B, v_cl, rho_cl, Y_cl
        self.S, self.theta, self.x, self.y = S, theta, x, y

    @property
    def conditions(self):
        return np.array([self.v_cl, self.B, self.rho_cl, self.Y_cl, self.theta, self.x, self.y])
     
class Entrainment:
    '''
    Used to calculate entrainment
    '''
    def __init__(self, unignited, Emom, alpha_buoy, alpha=0.082, rho_exp=0, rho_amb=1.2, 
                 c_entrain_parallel=0.9, c_entrain_perpendicular=1.8):
        '''
        Initializes the entrainment class
        Parameters
        ----------
        unignited: boolean 
            whether this is for a Jet (True) or Flame (False)
        Emom: float
            momentum driven entrainment - steady throughout the length of the Jet or Flame
        alpha_buoyancy: float
            constant for momentum driven entrainment (m^2/s)
        alpha: float
            constant used in the Jet entrainment model (unused for Flame)
        rho_exp: float
            density for the expanded node (used for Flame, but not for Jet)
        rho_amb: float
            ambient fluid density (used for Jet, but not Flame)
        c_entrain_parallel: float
            constant for wind driven entrainment in the parallel direction to the jet streamline (used ofr Jet, not Flame)
        c_entrain_perpendicular: float
            constant for wind driven entrainment in the perpendicular direction to the jet streamline (used ofr Jet, not Flame)
        '''
        self.unignited = unignited
        self.Emom = Emom
        self.alpha_buoy = alpha_buoy
        self.alpha = alpha
        self.rho_exp = rho_exp
        self.rho_amb = rho_amb
        self.c_entrain_parallel = c_entrain_parallel
        self.c_entrain_perpendicular = c_entrain_perpendicular

    def entrainment(self, node, wind):
        '''
        amount of entrainment at a specific node with a specific wind 
        
        Parameters
        ----------
        node: GaussianNode or FlameNode
            GaussianNode or FlameNode that describes the Jet or Flame parameters at that point along the streamline
        wind: Wind
            Wind object that contains the wind speed and direction
        
        Returns
        -------
        E: float
            entrainment (m^2/s)
        '''
        if self.unignited: # Jet
            E = self.Emom + self.E_buoy_unignited(node)
            alphatest = E/(2*const.pi*node.v_cl*node.B)
            if alphatest > self.alpha:
                E = self.alpha*2*const.pi*node.B*node.v_cl
            E += self.E_wind(node, wind)
        else: # Flame            
            if self.c_entrain_parallel != 0 or self.c_entrain_perpendicular != 0:
                warnings.warn('Wind entrainment not yet implemented for flame model')   
            E = self.Emom + self.E_buoy_ignited(node)
        return E

    def E_wind(self, node, wind):
        '''
        amount of entrainment due to wind (m^2/s)
        '''
        if wind is None:
            return 0
        rel_theta = node.theta - wind.theta # relative angle of jet with respect to ambient
        return node.B*(self.c_entrain_perpendicular*abs(wind.v*np.sin(rel_theta)) + 
                       self.c_entrain_parallel*abs(wind.v*np.cos(rel_theta) - node.v_cl))

    def E_buoy_unignited(self, node):
        '''
        amount of entrainment due to buoyancy for a Jet (m^2/s)
        '''
        Fr_L = node.v_cl**2*node.rho_cl/(const.g*node.B*abs(self.rho_amb-node.rho_cl)) # ESH: added absolute value 07/23/20 - for negatively buoyant jets, this was a negative number - might need justification 
        return self.alpha_buoy/Fr_L*(2*const.pi*node.v_cl*node.B)*np.sin(node.theta)  # m**2/s

    def E_buoy_ignited(self, node):
        '''
        amount of entrainment due to buoyancy for a Flame (m^2/s)
        '''
        return (2*np.pi*self.alpha_buoy*np.sin(node.theta)*const.g*node.rho_int/
               (node.B*node.v_cl*self.rho_exp))
    
