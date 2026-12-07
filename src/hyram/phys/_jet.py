#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import matplotlib.pyplot as plt
from contourpy import contour_generator
import numpy as np
from scipy import integrate, optimize
import scipy.constants as const

from ._therm import FuelProperties
from ._plots import plot_contour
from ._jet_base import GaussianNode, DevelopingFlow, Entrainment

class Jet:
    def __init__(self, fluid, orifice, ambient, wind=None, mdot=None,
                 theta0=0, x0=0, y0=0,
                 lam=1.16, betaA=0.28,
                 nn_specification={'conserve_momentum': True, 'T': 'solve_energy'},
                 T_establish_min=-1,
                 c_entrain_parallel = 0.9, c_entrain_perpendicular = 1.8,
                 Ymin=7e-4, Smax=np.inf,
                 max_steps=1e5,
                 alpha=0.082, Yamb=0, numB=5, numpts=500,
                 developing_flow = None,
                 suppressWarnings=False, verbose=False):
        '''
        Class for solving for a 2D jet.
        If fluid pressure is <= 2 x ambient pressure, use subsonic initialization (specify mdot).

        Parameters
        ----------
        fluid: Fluid
            the fluid (fluid) that is being released
        orifice: Orifice
            the orifice through which the fluid flows
        ambient: Fluid
            the fluid into which the release occurs
        wind: Wind
            a wind object with information about wind velocity and direction, if None - there is no wind
        mdot: float, optional defaults to None
            mass flow rate (kg/s). Only used if flow is not choked.
        theta0 : float, optional defaults to horizontal
            angle of release, radians (0 is horizontal, pi/2 is vertical)
        x0: float, optional
            horizontal starting location (m)
        y0: float, optional
            vertical starting location (m)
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
            minimum temperature (K) at the zone of flow establishment, if specified, will implement the
            zone of initial entrainment and heating if temperature after notional nozzle model is lower
        c_entrain_parallel: float, optional
            constant for amount of entrainment due to the parallel component of the wind to the streamline
        c_entrain_perpendicular: float, optional
            constant for amount of entrainment due to the perpendicular component of the wind to the streamline
        Ymin: float, optional
            minimum mass fraction to integrate to (default is about 1 mol%)
        Smax: float, optional
            maximum limit of integration, integrator will stop when it reaches Ymin or Smax
        max_steps: float, optional
            maximum steps for integrator, defaults to 1e5
        alpha: float, optional
            empirical buoyancy induced entrainment constant
        Yamb: float, optional
            mass fraction of fluid in the ambient air
        numB: float, optional
            maximum number of halfwidths (B) considered to be infinity - for integration in energy equations
        numpts: int, optional
            maximum number of points in energy integration (from 0 to numB)
        developing_flow: DevelopingFlow, optional
            specified DevelopingFlow object
        suppressWarnings: boolean, optional
            whether to display warnings about fluid being under-/over-specified in DevelopingFlow object
        verbose: boolean, optional
            whether to include print statements about the model actions
        There are up to 4 engineering models that give initial conditions to an
        integral model:
        1) flow through the orifice - choked if pressure above critical pressure, assumed
           to be plug flow at volumetric flow rate if not
        2) if choked, underexpanded (notional nozzle)
        3) if choked and < 60K, initial entrainment and heating
        4) flow establishment

        Properties
        ----------
        S : ndarray of floats
            distance (m) along jet?
        '''
        self.verbose = verbose

        if developing_flow is None:
            self.developing_flow = DevelopingFlow(fluid, orifice, ambient, mdot,
                                                  theta0=theta0, x0=x0, y0=y0,
                                                  lam=lam, betaA=betaA,
                                                  nn_specification=nn_specification,
                                                  T_establish_min=T_establish_min,
                                                  suppressWarnings=suppressWarnings,
                                                  verbose=verbose)
        else:
            self.developing_flow = developing_flow
        self.wind = wind
        self.initial_node = self.developing_flow.initial_node
        self.mass_flow_rate = self.developing_flow.mass_flow_rate

        # Set up some entrainment parameters:
        Fr_den = self.developing_flow.expanded_plug_node.Froude(ambient.rho)
        self.Fr_den = Fr_den
        if Fr_den < 268:
            alpha_buoy = 17.313-0.11665*Fr_den+(2.0771e-4)*Fr_den**2
        else:
            alpha_buoy = 0.97
        expanded_plug_node = self.developing_flow.expanded_plug_node
        Emom = betaA*np.sqrt(const.pi/4*expanded_plug_node.d**2*
                             expanded_plug_node.rho*expanded_plug_node.v**2/ambient.rho)
        self.entrainment = Entrainment(True, Emom, alpha_buoy, alpha = alpha, rho_amb = ambient.rho,
                                       c_entrain_parallel = c_entrain_parallel, 
                                       c_entrain_perpendicular = c_entrain_perpendicular)
        self.lam, self.fluid, self.ambient = lam, fluid, ambient
        # some other objects and parameters that I don't want to keep recalculating
        # note: method of calculating heat capacity and enthalpy makes a significant difference in terms
        # of trajectory and density in the calculations...
        #####################################################################################################
        # TODO: account for variations in heat capacity as a function of temperature - used when getting rid of
        #       heat capacity in _gov_eqns
        MW_air, MW_fluid = ambient.therm.MW, fluid.therm.MW
        MW_cl0 = MW_air*MW_fluid/(self.initial_node.Y_cl*(MW_air - MW_fluid) + MW_fluid)
        T_cl0 = ambient.P*MW_cl0/(const.R*self.initial_node.rho_cl)
        # TODO: determine if _Cp_fluid should be at ambient T, or T_cl0
        self._Cp_fluid = self.fluid.therm.get_property('C', T = ambient.T, P = ambient.P)
        self._Cp_air, self._h_amb0 = ambient.therm.get_property(['C', 'H'], T = ambient.T, P = ambient.P)

        # Integrate in the zone of established flow
        self.solve(Ymin, Smax, max_steps, alpha, Yamb, numB, numpts)

    @classmethod
    def from_developed_flow(cls, developing_flow,
                            wind = None,
                            c_entrain_parallel = 0.9, c_entrain_perpendicular = 1.8,
                            lam=1.16, betaA=0.28,
                            Ymin=7e-4, Smax=np.inf,
                            max_steps=5000,
                            alpha=0.082, Yamb=0, numB=5, numpts=500,
                            suppressWarnings=False, verbose=False):
        '''
        Initialization of a Jet when the DevelopingFlow calculations have already been made.
        These calculations can be slow for a blend, so if both a Jet and Flame are to be created for the same
        release (e.g. during a QRA), doing the calculations a single time can significantly improve overall
        computation time.'''
        if developing_flow.lam != lam:
            developing_flow.lam = lam
        if developing_flow.betaA != betaA:
            developing_flow.betaA = betaA
        return cls(developing_flow.fluid, developing_flow.orifice, developing_flow.ambient,
                   wind=wind, mdot=None,
                   theta0=0, x0=0, y0=0,
                   lam=developing_flow.lam, betaA=developing_flow.betaA,
                   nn_specification={'conserve_momentum': True, 'T': 'solve_energy'},
                   T_establish_min=-1,
                   c_entrain_parallel = c_entrain_parallel, c_entrain_perpendicular = c_entrain_perpendicular,
                   Ymin=Ymin, Smax=Smax,
                   max_steps=max_steps,
                   alpha=alpha, Yamb=Yamb, numB=numB, numpts=numpts,
                   developing_flow = developing_flow,
                   suppressWarnings=suppressWarnings, verbose=verbose)

    def solve(self, Ymin, Smax, max_steps, 
              alpha, Yamb, numB, numpts):
        '''
        solves (integrates) the model equations from the initial node out to limit
        '''
        if self.verbose:
            print('integrating... ', end='')

        n_steps = 0

        # Set function attribute 'terminal' to end integration when one of these events is met
        def eventAttr():
            def decorator(f):
                f.terminal = True
                return f
            return decorator

        @eventAttr()
        def over_max_steps(*args):
            nonlocal n_steps
            n_steps += 1
            return max_steps - n_steps

        @eventAttr()
        def y_min(*args):
            return Ymin - args[1][3]

        sol = integrate.solve_ivp(self._govEqns, (self.initial_node.S, Smax), self.initial_node.conditions,
                                  method='BDF',
                                  events=(over_max_steps, y_min),
                                  args=(alpha, Yamb, numB, numpts))
        
        T = sol['t']
        Y = np.array(sol['y'])

        for key, val in zip(['V_cl', 'B', 'rho_cl', 'Y_cl', 'theta', 'x', 'y'], Y):
            self.__dict__[key] = val
        self.__dict__['S'] = np.array(T)

        MW_fluid, MW_air = self.fluid.therm.MW, self.ambient.therm.MW
        MW_cl  = MW_air*MW_fluid/(self.Y_cl*(MW_air-MW_fluid) + MW_fluid)
        self.X_cl = self.Y_cl*MW_cl/MW_fluid
        self.T_cl = self.ambient.P*MW_cl/(const.R*self.rho_cl)

        if self.verbose:
            print('done.')

        return self

    def _govEqns(self, S, ind_vars, alpha = 0.082, Yamb = 0, numB = 5, numpts = 500):
        '''
        Governing equations for a plume, written in terms of d/dS of (V_cl, B, rho_cl, Y_cl,
        theta, x, and y).

        A matrix solution to the continuity, x-momentum, y-momentum, species, and energy
        equations solves for d/dS of the dependent variables V_cl, B, rho_cl, Y_cl,  and Theta.
        Numerically integrated to infinity = numB * B(S) using numpts discrete points.
        '''
        # break independent variables out of ind_vars, then put them into node_in
        [V_cl, B, rho_cl, Y_cl, theta, x, y] = ind_vars
        node_in = GaussianNode(B, V_cl, rho_cl, Y_cl, theta, S = S)

        # pull some parameters out of objects so their definition isn't so long
        rho_amb, MW_air, MW_fluid = self.ambient.rho, self.ambient.therm.MW, self.fluid.therm.MW
        lam = self.lam
        Pamb = self.ambient.P
        h_amb0, Cp_fluid, Cp_air = self._h_amb0, self._Cp_fluid, self._Cp_air
        h_amb0 = Cp_air * self.ambient.T
        E = self.entrainment.entrainment(node_in, self.wind)
        if self.wind is not None:
            x_mom_wind = self.wind.v*np.cos(self.wind.theta)*self.ambient.rho*E
            y_mom_wind = self.wind.v*np.sin(self.wind.theta)*self.ambient.rho*E
        else:
            x_mom_wind, y_mom_wind = 0, 0

        # some stuff needed to integrate to infinity (numB*B):
        r = np.append(np.array([0]), np.logspace(-5, np.log10(numB*max(B, 1e-99)), numpts))
        zero = np.zeros_like(r)
        V       = V_cl*np.exp(-(r**2)/(B**2))
        dVdS = np.array([V/V_cl,                                                 #d/dS(V_cl)
                         2*V*r**2/B**3,                                          #d/dS(B)
                         zero,                                                   #d/dS(rho_cl)
                         zero,                                                   #d/dS(Y_cl)
                         zero])                                                  #d/dS(theta)
        rho     = (rho_cl - rho_amb)*np.exp(-(r**2)/((lam*B)**2))+rho_amb
        Y       = Y_cl*rho_cl/rho*np.exp(-r**2/(lam*B)**2)
        dYdS = np.array([zero,                                                      #d/dS(V_cl)
                         (2*Y**2*rho_amb*r**2*np.exp(r**2/(lam*B)**2)/
                         (lam**2*B**3*Y_cl*rho_cl)),                                #d/dS(B)
                         Y**2*rho_amb*(np.exp(r**2/(lam*B)**2)-1)/(Y_cl*rho_cl**2), #d/dS(rho_cl)
                         Y/Y_cl,                                                    #d/dS(Y_cl)
                         zero])                                                     #d/dS(theta)
        MW      = MW_air*MW_fluid/(Y*(MW_air - MW_fluid) + MW_fluid)
        dMWdS   = (MW*(MW_air - MW_fluid)/(MW_fluid*(Y-1) - MW_air*Y))*dYdS
        Cp      = Y*(Cp_fluid - Cp_air) + Cp_air
        dCpdS   = (Cp_fluid - Cp_air)*dYdS
        rhoh    = Pamb/const.R*MW*Cp
        drhohdS = Pamb/const.R*(MW*dCpdS + Cp*dMWdS)

        # governing equations:
        LHScont = np.array([(lam**2*rho_cl + rho_amb)*B**2,                        #d/dS(V_cl)
                            2*(lam**2*rho_cl + rho_amb)*B*V_cl,                    #d/dS(B)
                            lam**2*B**2*V_cl,                                      #d/dS(rho_cl)
                            0,                                                    #d/dS(Y_cl)
                            0])*const.pi/(lam**2 + 1)                             #d/dS(theta)
        RHScont = rho_amb*E

        LHSxmom = np.array([(2*lam**2*rho_cl+rho_amb)*B**2*V_cl*np.cos(theta),     #d/dS(V_cl)
                            (2*lam**2*rho_cl+rho_amb)*B*V_cl**2*np.cos(theta),     #d/dS(B)
                            lam**2*B**2*V_cl**2*np.cos(theta),                     #d/dS(rho_cl)
                            0,                                                    #d/dS(Y_cl)
                            -(2*lam**2*rho_cl+rho_amb)*(B*V_cl)**2*np.sin(theta)/2 #d/dS(theta)
                            ])*const.pi/(2*lam**2+1)
        RHSxmom = x_mom_wind

        LHSymom = np.array([(2*lam**2*rho_cl+rho_amb)*B**2*V_cl*np.sin(theta),     #d/dS(V_cl)
                            (2*lam**2*rho_cl+rho_amb)*B*V_cl**2*np.sin(theta),     #d/dS(B)
                            lam**2*B**2*V_cl**2*np.sin(theta),                     #d/dS(rho_cl)
                            0,                                                    #d/dS(Y_cl)
                            (2*lam**2*rho_cl+rho_amb)*(B*V_cl)**2*np.cos(theta)/2  #d/dS(theta)
                            ])*const.pi/(2*lam**2+1)
        RHSymom = -const.pi*lam**2*const.g*(rho_cl - rho_amb)*B**2 + y_mom_wind

        LHSspec = np.array([B*Y_cl*rho_cl,                                         #d/dS(V_cl)
                            2*V_cl*Y_cl*rho_cl,                                    #d/dS(B)
                            B*V_cl*Y_cl,                                           #d/dS(rho_cl)
                            B*V_cl*rho_cl,                                         #d/dS(Y_cl)
                            0,                                                    #d/dS(theta)
                            ])*const.pi*lam**2*B/(lam**2 + 1)
        RHSspec = Yamb*RHScont

        LHSener = 2*const.pi*integrate.trapezoid(V*drhohdS*r + rhoh*dVdS*r, r)
        LHSener += [const.pi/(6*lam**2 + 2)*(3*lam**2*rho_cl+rho_amb)*B**2*V_cl**2, #d/dS(V_cl)
                    const.pi/(9*lam**2 + 3)*(3*lam**2*rho_cl+rho_amb)*V_cl**3*B,    #d/dS(B)
                    const.pi/(6*lam**2 + 2)*lam**2*B**2*V_cl**3,                    #d/dS(rho_cl)
                    0,                                                             #d/dS(Y_cl)
                    0]                                                             #d/dS(theta)

        RHSener = h_amb0*RHScont

        LHS = np.array([LHScont,
                        LHSxmom,
                        LHSymom,
                        LHSspec,
                        LHSener
                        ])
        RHS = np.array([RHScont,
                        RHSxmom,
                        RHSymom,
                        RHSspec,
                        RHSener])

        dz = np.append(np.linalg.solve(LHS,RHS), np.array([np.cos(theta), np.sin(theta)]), axis = 0)

        return dz

    def reshape(self, enclosure, showPlot = False):
        '''
        reshapes the plume to turn upwards, should it hit the enclosure wall,
        and crops it so it stops at the ceiling
        '''
        if np.any(self.x > enclosure.Xwall):
            iwall = np.argmax(self.x > enclosure.Xwall)
            for k in ['S', 'rho_cl', 'V_cl', 'Y_cl', 'B', 'theta', 'y', 'x']:
                self.__dict__[k] = np.append(np.append(self.__dict__[k][:iwall],
                                                       np.interp(enclosure.Xwall, self.x, self.__dict__[k])),
                                             self.__dict__[k][iwall:])
            self.y[iwall+1:] = self.y[iwall] + self.S[iwall+1:] - self.S[iwall]
            self.x[iwall:] = enclosure.Xwall
            self.theta[iwall:] = np.pi/2
        if np.any(self.y > enclosure.H):
            iceil = np.argmax(self.y > enclosure.H)
            for k in ['S', 'rho_cl', 'V_cl', 'Y_cl', 'B', 'theta', 'x', 'y']:
                np.append(self.__dict__[k][:iceil],
                          np.interp(enclosure.H, self.y, self.__dict__[k]))
        if showPlot == True:
            plt.plot(self.x,self.y)
        return self

    def m_flammable(self, X_lean=None, X_rich=None, Hmax=np.inf):
        '''
        Calculates the amount of mass in the Jet
        that is within the flammability limits

        Parameters
        ----------
        X_lean : float, optional
            Mole fraction lower flammability limit
            Default is None: will use default LFL for fuel
        X_rich : float, optional
            Mole fraction upper flammability limit
            Default is None: will use default UFL for fuel
        Hmax : float, optional
            Maximum height for integration
            Default is infinity (np.inf)

        Outputs
        -------
        mass : float
            Flammable mass in Jet, up to height H (kg)
        '''
        MW_fluid = self.fluid.therm.MW
        MW_air = self.ambient.therm.MW
        if X_lean is None:
            fuel_props = FuelProperties(self.fluid.species)
            X_lean = fuel_props.LFL
        if X_rich is None:
            fuel_props = FuelProperties(self.fluid.species)
            X_rich = fuel_props.UFL
        Ylean = X_lean * MW_fluid / (X_lean * MW_fluid + (1 - X_lean) * MW_air)
        Yrich = X_rich * MW_fluid / (X_rich * MW_fluid + (1 - X_rich) * MW_air)

        S = np.copy(self.S)
        Y_cl = np.copy(self.Y_cl)
        B = np.copy(self.B)
        rho_cl = np.copy(self.rho_cl)

        if np.all(self.y > Hmax) or np.all(self.Y_cl < Ylean): # no flammable mass
            return 0

        # Trim the plume down to below Hmax:
        def trim_below(Hmax, y_vals, cl_vals):
            return np.append(cl_vals[np.argwhere(y_vals < Hmax)].T[0], np.interp(Hmax, y_vals, cl_vals))
        if np.any(self.y > Hmax):
            S = trim_below(Hmax, self.y, S)
            Y_cl = trim_below(Hmax, self.y, Y_cl)
            B = trim_below(Hmax, self.y, B)
            rho_cl = trim_below(Hmax, self.y, rho_cl)

        def rho(r, i):
            '''density at radius: r, for plume at node: i'''
            return (rho_cl[i] - self.ambient.rho) * np.exp(-r**2 / (self.lam * B[i]**2)) + self.ambient.rho
        def Y(r, i):
            '''mass fraction at radius: r, for plume at node: i'''
            return rho_cl[i] * Y_cl[i] * np.exp(-r**2 / (self.lam * B[i])**2) / rho(r, i)

        Slean = np.interp(Ylean, Y_cl[::-1], S[::-1])
        ivals = slice(0, np.argmax(Y_cl <= Ylean))
        def trim_cl_lean(var):
            return np.append(var[ivals], np.interp(Slean, S, var))
        Y_cl = trim_cl_lean(Y_cl)
        B = trim_cl_lean(B)
        rho_cl = trim_cl_lean(rho_cl)
        S = trim_cl_lean(S)

        def rval_at_Yval(Yval):
            if Y(0, i) <= Yval:
                rval = 0
            else:
                rval = optimize.brentq(lambda r: Y(r, i) - Yval, 0, 100*B[i])
            return rval
        def mass_per_cylindrical_shell(r):
            return Y(r, i) * rho(r, i) * 2 * const.pi * r
        mass_per_len = []
        # integrate to find the mass/length at each node
        for i in range(len(S)):
            r_lean_i = rval_at_Yval(Ylean)
            r_rich_i = rval_at_Yval(Yrich)
            mass_per_len_i = integrate.quad(mass_per_cylindrical_shell, r_rich_i, r_lean_i)[0]
            mass_per_len.append(mass_per_len_i)

        # integrate to find the total mass
        return integrate.trapezoid(mass_per_len, S)

    @property
    def _contourdata(self):
        """

        Returns
        -------
        x : ndarray
            horizontal positions along jet (m)
        y : ndarray
            vertical positions along jet (m)
        X : ndarray
            mole fractions
        Y : ndarray
            mass fractions
        v : ndarray
            velocities
        T : ndarray
            temperatures
        """
        iS = np.arange(len(self.S))

        poshalf = np.logspace(-5, np.log10(3*np.max(self.B)))
        r = np.concatenate((-1 * poshalf[::-1], [0], poshalf))
        
        rho_amb, Tamb, Pamb = self.ambient.rho, self.ambient.T, self.ambient.P
        MW_fluid, MW_air = self.fluid.therm.MW, self.ambient.therm.MW
        
        x0 = self.developing_flow.expanded_plug_node.x + r*np.sin(self.developing_flow.expanded_plug_node.theta)
        y0 = self.developing_flow.expanded_plug_node.y - r*np.cos(self.developing_flow.expanded_plug_node.theta)
        in_plug = abs(2*r) <= self.developing_flow.expanded_plug_node.d
        Y0 = np.zeros_like(r)
        Y0[in_plug] = self.developing_flow.expanded_plug_node.Y
        X0 = MW_air*Y0/(Y0*(MW_air-MW_fluid) + MW_fluid)
        v0 = np.zeros_like(r)
        v0[in_plug] = self.developing_flow.expanded_plug_node.v
        T0 = np.ones_like(r)*Tamb
        T0[in_plug] = self.developing_flow.expanded_plug_node.T

        r, iS = np.meshgrid(r, iS)
        B = self.B[iS]
        rho_cl = self.rho_cl[iS]
        Y_cl = self.Y_cl[iS]
        V_cl = self.V_cl[iS]

        rho = rho_amb + (rho_cl - rho_amb)*np.exp(-r**2/self.lam**2/B**2)
        Y   = Y_cl*rho_cl*np.exp(-(r**2)/((self.lam*B)**2))/rho
        MW  = MW_air*MW_fluid/(Y*(MW_air-MW_fluid) + MW_fluid)

        X = Y*MW/MW_fluid
        v = V_cl*np.exp(-(r**2)/(B**2))
        T = Pamb*MW/(const.R*rho)

        x = self.x[iS] + r*np.sin(self.theta[iS])
        y = self.y[iS] - r*np.cos(self.theta[iS])
        
        x = np.insert(x, 0, x0, axis = 0)
        y = np.insert(y, 0, y0, axis = 0)
        X = np.insert(X, 0, X0, axis = 0)
        Y = np.insert(Y, 0, Y0, axis = 0)
        v = np.insert(v, 0, v0, axis = 0)
        T = np.insert(T, 0, T0, axis = 0)
               
        return x, y, X, Y, v, T

    def _radial_profile(self, distance, ind_var = 'Y', nB = 3):
        '''
        Returns radial profile at a certain distance along the jet

        Parameters
        ----------
        distance: float
            distance along jet to plot profile
        ind_var: string
            independent variable to plot, either mass fraction ('Y'), mole fraction ('X') or velocity ('v')
        nB: int
            number of halfwidths to plot

        Returns
        -------
        [r, ind_var]: radial profile of independent variable from -nB*B to nB*B
        '''
        B = np.interp(distance, self.S, self.B)
        rho_cl = np.interp(distance, self.S, self.rho_cl)
        Y_cl = np.interp(distance, self.S, self.Y_cl)
        V_cl = np.interp(distance, self.S, self.V_cl)

        r = np.logspace(-5, np.log10(nB*B))
        r = np.concatenate((-1*r[::-1], [0], r))

        rho_amb, Tamb, Pamb = self.ambient.rho, self.ambient.T, self.ambient.P
        MW_fluid, MW_air = self.fluid.therm.MW, self.ambient.therm.MW

        rho = rho_amb + (rho_cl - rho_amb)*np.exp(-r**2/self.lam**2/B**2)
        Y   = Y_cl*rho_cl*np.exp(-(r**2)/((self.lam*B)**2))/rho
        MW  = MW_air*MW_fluid/(Y*(MW_air-MW_fluid) + MW_fluid)

        X = Y*MW/MW_fluid
        v = V_cl*np.exp(-(r**2)/(B**2))
        T = Pamb*MW/(const.R*rho)
        if ind_var == 'Y':
            return [r, Y]
        if ind_var == 'X':
            return [r, X]
        if ind_var == 'v':
            return [r, v]
        if ind_var == 'T':
            return [r, T]

    def get_contour_data(self):
        return self._contourdata

    def plot_moleFrac_contour(self, mcolors='w', xlims=None, ylims=None, vlims=(0,0.1),
                              contour_levels=['LFL'], add_colorbar=True, plot_color=None,
                              plot_title=None, x_label=None, y_label=None,
                              fig_params={}, plot_params={}, subplot_params={}, fig=None, ax=None):
        '''
        Creates mole fraction contour plot

        Sends parameters to phys._plots plot_contour function and runs it.
        '''
        if contour_levels is not None:
            contour_levels = [contour_levels] if type(contour_levels) in [int, float] else contour_levels

            contour_levels = [FuelProperties(self.fluid.species).LFL if value == 'LFL' else value for value in contour_levels]
            contour_levels = [FuelProperties(self.fluid.species).UFL if value == 'UFL' else value for value in contour_levels]

            for contour in contour_levels:
                if contour <= 0 or contour >= 1:
                    error_msg = (f'Mole fraction contour values must be >0 and <1 (current value: {contour})')
                    raise ValueError(error_msg)
        return plot_contour(data_type='mole', jet_or_flame=self,
                            mcolors=mcolors, xlims=xlims, ylims=ylims, vlims=vlims,
                            contour_levels=contour_levels, add_colorbar=add_colorbar, plot_color=plot_color,
                            plot_title=plot_title, x_label=x_label, y_label=y_label,
                            fig_params=fig_params, plot_params=plot_params,
                            subplot_params=subplot_params, ax=ax, fig=fig)

    def plot_massFrac_contour(self, mcolors='w', xlims=None, ylims=None, vlims=(0,1),
                              contour_levels=None, add_colorbar=True, plot_color=None,
                              plot_title=None, x_label=None, y_label=None,
                              fig_params={}, plot_params={}, subplot_params={}, fig=None, ax=None):
        '''
        Creates mass fraction contour plot

        Sends parameters to phys._plots plot_contour function and runs it.
        '''
        return plot_contour(data_type='mass', jet_or_flame=self,
                            mcolors=mcolors, xlims=xlims, ylims=ylims, vlims=vlims,
                            contour_levels=contour_levels, add_colorbar=add_colorbar, plot_color=plot_color,
                            plot_title=plot_title, x_label=x_label, y_label=y_label,
                            fig_params=fig_params, plot_params=plot_params,
                            subplot_params=subplot_params, ax=ax, fig=fig)

    def plot_velocity_contour(self, mcolors='w', xlims=None, ylims=None, vlims=(0,0.1),
                              contour_levels=None, add_colorbar=True, plot_color=None,
                              plot_title=None, x_label=None, y_label=None,
                              fig_params={}, plot_params={}, subplot_params={}, fig=None, ax=None):
        '''
        Creates velocity contour plot

        Sends parameters to phys._plots plot_contour function and runs it.
        '''
        return plot_contour(data_type='velocity', jet_or_flame=self,
                            mcolors=mcolors, xlims=xlims, ylims=ylims, vlims=vlims,
                            contour_levels=contour_levels, add_colorbar=add_colorbar, plot_color=plot_color,
                            plot_title=plot_title, x_label=x_label, y_label=y_label,
                            fig_params=fig_params, plot_params=plot_params,
                            subplot_params=subplot_params, ax=ax, fig=fig)

    def get_streamline_distances_to_mole_fractions(self, fracs):
        """
        Returns the streamline distance to a given mole fraction

        Parameters
        ----------
        fracs: int, float, list-like
            Mole fraction(s) of interest

        Returns
        -------
        streamline distances to centerline mole fraction of interest
        """
        return np.interp(fracs, self.X_cl[::-1], self.S[::-1])

    def get_xy_distances_to_mole_fractions(self, fracs):
        """
        Calculates the minimum and maximum distances
        along the x- and y-axes to mole fraction value(s) of interest

        Parameters
        ----------
        fracs: int, float, list-like
            Mole fraction(s) of interest

        Returns
        -------
        distances: dictionary
            Minimum and maximum distances of the form:
            {contour1: {[(min_x, max_x), (min_y, max_y)]},
            contour2: {...}}
        """
        contours = [fracs] if type(fracs) in [int, float] else fracs
        x_values, y_values, molefrac_values, __, __, __ = self._contourdata
        cg = contour_generator(x_values, y_values, molefrac_values)
        distances = {}

        for contour in contours:
            try:
                xs, ys = cg.lines(contour)[0].T
            except:
                raise ValueError(f"There doesn't seem to be a contour at {contour}, try a value between {molefrac_values.min()} and {molefrac_values.max()}.")

            xmin, xmax = min(xs), max(xs)
            xmin = 0 if xmin > 0 and xmax > 0 else xmin
            xmax = 0 if xmin < 0 and xmax < 0 else xmax

            ymin, ymax = min(ys), max(ys)
            ymin = 0 if ymin > 0 and ymax > 0 else ymin
            ymax = 0 if ymin < 0 and ymax < 0 else ymax

            distances[contour] = [(xmin, xmax), (ymin, ymax)]
        return distances
