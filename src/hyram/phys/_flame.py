#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import warnings

import numpy as np
from scipy import constants as const
from scipy import integrate, interpolate, optimize

from ._jet_base import DevelopingFlow, Entrainment
from ._therm import Combustion
from ._comps import Fluid
from ._plots import plot_sliced_contour, plot_contour, label_along_xy
from ._utils import get_distance_to_effect, PhysicsWarning

class Flame:
    def __init__(self, fluid, orifice, ambient, mdot=None,
                 theta0=0, x0=0, y0=0,
                 nn_specification={'conserve_momentum': True, 'T': 'solve_energy'},
                 chem=None,
                 lamf=1.24, lamv=1.24, betaA=3.42e-2, alpha_buoy=5.75e-4,
                 T_establish_min=-1, verbose=False,
                 Smax=np.inf, dS=None, tol=1e-6,
                 numB=5, n_pts_integral=100,
                 wind = None, c_entrain_parallel = 0, c_entrain_perpendicular = 0,
                 developing_flow=None):
        '''
        class for calculating the characteristics of a 2-D flame, without wind
        see Ekoto et al. International Journal of Hydrogen Energy, 39, 2014 (20570-20577)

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
        chem : chemistry class (see hc_therm for usage), optional
            if none given, will initialize new chemistry class
        lamf : float
            spreading ratio for mixture fraction Gaussian profile
        lamv : float
            spreading ratio for velocity Gaussian profile
        betaA : float
            momentum entrainment coefficient
        alpha_buoy : float
            buoyancy entrainment coefficient
        T_establish_min: float, optional
            minimum temperature for start of integral model
        verbose : bool, optional
            If True, extra output will be printed (default True)
        Smax: float, optional
            limit of integration, integrator will stop when it reaches minimum of Flame.length() or Smax
        dS: float, optional
            integrator step size, if None, defaults to Smax/Flame.length() solver adds steps in high gradient areas
        tol: float, optional
            relative and absolute tolerance for integrator
        max_steps: float, optional
            maximum steps for integrator
        numB: float, optional
            maximum number of halfwidths (B) considered to be infinity - for integration in equations
        n_pts_integral: int, optional
            maximum number of points in integration (from 0 to numB)
        wind: Wind, optional
            _comps.Wind object that contains a wind speed and direction - currently only uses speed and does not account for entrainment (m/s)
        c_entrain_parallel: float, optional
            constant for amount of entrainment due to the parallel component of the wind to the streamline, currently unused
        c_entrain_perpendicular: float, optional
            constant for amount of entrainment due to the perpendicular component of the wind to the streamline, currently unused
        developing_flow: DevelopingFlow, optional
            speeds up calculation by only initialzing the object once
        '''
        self.x, self.y, self.S = [], [], []
        if developing_flow is None:
            self.developing_flow = DevelopingFlow(fluid, orifice, ambient, mdot,
                                                  theta0=theta0, x0=x0, y0=y0,
                                                  lam=lamf, betaA=betaA,
                                                  nn_specification=nn_specification,
                                                  T_establish_min=T_establish_min,
                                                  verbose=verbose)
        else:
            self.developing_flow = developing_flow

        self.initial_node = self.developing_flow.initial_node
        self.mass_flow_rate = self.developing_flow.mass_flow_rate
        expanded_plug_node = self.developing_flow.expanded_plug_node

        self.fluid, self.ambient = fluid, ambient
        Emom = betaA * np.sqrt(const.pi / 4 * expanded_plug_node.d ** 2 * 
                               expanded_plug_node.rho * expanded_plug_node.v ** 2 / ambient.rho)
        self.lamf, self.lamv, self.alpha_buoy = lamf, lamv, alpha_buoy
        self.chem = chem
        self.verbose = verbose
        self.wind = wind
        self.x0 = x0
        self.y0 = y0
        self.theta0 = theta0
        self.entrainment = Entrainment(False, Emom, self.alpha_buoy, 
                                       rho_exp=self.developing_flow.fluid_exp.rho,
                                       c_entrain_parallel=c_entrain_parallel, 
                                       c_entrain_perpendicular=c_entrain_perpendicular)
        self.solve(Smax, dS, tol, numB, n_pts_integral)

    @classmethod
    def from_developed_flow(cls, developing_flow,
                            chem=None,
                            lamf=1.24, lamv=1.24, betaA=3.42e-2, alpha_buoy=5.75e-4,
                            verbose=False,
                            Smax=np.inf, dS=None, tol=1e-6,
                            numB=5, n_pts_integral=100,
                            wind = None, c_entrain_parallel = 0, c_entrain_perpendicular = 0):
        '''
        Initialization of a Flame when the DevelopingFlow calculations have already been made.
        These calculations can be slow for a blend, so if both a Jet and Flame are to be created for the same
        release (e.g. during a QRA), doing the calculations a single time can significantly improve overall
        computation time.
        '''
        if developing_flow.lam != lamf:
            developing_flow.lam = lamf
        if developing_flow.betaA != betaA:
            developing_flow.betaA = betaA
        return cls(developing_flow.fluid, developing_flow.orifice, developing_flow.ambient,
                   mdot=None,
                   theta0=0, x0=0, y0=0,
                   nn_specification={'conserve_momentum': True, 'T': 'solve_energy'},
                   chem=chem,
                   lamf=lamf, lamv=lamv, betaA=betaA, alpha_buoy=alpha_buoy,
                   T_establish_min=-1,
                   verbose=verbose,
                   Smax=Smax, dS=dS, tol=tol,
                   numB=numB, n_pts_integral=n_pts_integral,
                   wind = wind, c_entrain_parallel = c_entrain_parallel, c_entrain_perpendicular = c_entrain_perpendicular,
                   developing_flow = developing_flow)

    def _govEqns(self, S, ind_vars, numB=5, n_pts_integral=100):
        '''
        Governing equations for a flame, written in terms of d/dS of (v_cl, B, theta, f_cl, x, and y).

        A matrix soluition to the continuity, x-momentum, y-mometum and mixture fraction equations
        solves for d/dS of the dependent variables v_cl, B, theta, and f_cl.  Numerically integrated
        to infinity = numB * B(S) using numpts discrete points.
        '''
        # break independent variables out of ind_vars
        node = FlameNode(*ind_vars, S = S, 
                         numB = numB, n_pts_integral = n_pts_integral, lamf = self.lamf, lamv = self.lamv,
                         chem = self.chem, rho_amb = self.ambient.rho)
        E = self.entrainment.entrainment(node, self.wind)
        if self.wind is not None:
            x_mom_wind = self.wind.v*np.cos(self.wind.theta)*self.ambient.rho*E/(2*const.pi)
            y_mom_wind = self.wind.v*np.sin(self.wind.theta)*self.ambient.rho*E/(2*const.pi)
        else:
            x_mom_wind, y_mom_wind = 0, 0
        
        # right-hand side of governing equations:
        RHS = np.array([self.ambient.rho*E/(2*const.pi),  # continuity
                        x_mom_wind,  # x-momentum
                        integrate.trapezoid((self.ambient.rho - node.rho)*const.g*node.r, node.r) + y_mom_wind,  # y-momentum
                        0])  # mixture fraction

        zero = np.zeros_like(node.r)
        # partial derivatives - multiplied by [dv_cl/dS, dB/dS, dtheta/dS, df_cldS]
        dfdS = np.array([zero, 2*node.r**2/self.lamf**2/node.B**3*node.f, zero, node.f/node.f_cl]) 
        dvdS = np.array([node.v/node.v_cl, 2*node.r**2/self.lamv**2/node.B**3*node.v, zero, zero])
        drhodS = node.drhodf*dfdS
        dthetadS = np.array([zero, zero, np.ones_like(node.r), zero])

        # left-hand side of governing equations:
        LHS = node.r*np.array([drhodS*node.v + node.rho*dvdS,  # continuity
                               drhodS*node.v**2*np.cos(node.theta) + 2*node.rho*node.v*dvdS*np.cos(node.theta) + node.rho*node.v**2*-np.sin(node.theta)*dthetadS,  # x-momentum
                               drhodS*node.v**2*np.sin(node.theta) + 2*node.rho*node.v*dvdS*np.sin(node.theta) + node.rho*node.v**2*np.cos(node.theta)*dthetadS,  # y-momentum
                               drhodS*node.v*node.f + node.rho*dvdS*node.f + node.rho*node.v*dfdS])  # mixture fraction
        LHS = integrate.trapezoid(LHS, node.r)

        dz = np.append(np.linalg.solve(LHS, RHS), np.array([np.cos(node.theta), np.sin(node.theta)]), axis=0)
        return dz

    def create_or_update_chem(self):
        ''' Creates or updates self.chem if it doesn't exist or initialized temperature and pressure are different from atmospheric'''
        #ESH note: self.developing_flow.fluid_exp is at a much lower temperature than ambient but gives funky heat flux numbers if used in the Combustion object, hence initilization at ambient T and P - could be improved.
        if self.chem == None:
            self.chem = Combustion(Fluid(species = self.fluid.species, T = self.ambient.T, P = self.ambient.P))
        elif self.chem.Treac != self.ambient.T or abs(self.chem.Preac / self.ambient.P - 1) > 1e-10:
            self.chem.reinitilize(Fluid(species = self.fluid.species, T = self.ambient.T, P = self.ambient.P))
    
    def solve(self, Smax=np.inf, dS=None, tol=1e-6,
              numB=5, n_pts_integral=100):
        '''
        Solves for a flame. Returns a dictionary of flame results.  Also updates the Flame class with those results.

        Parameters
        ----------
        Smax : float, optional
            endopoint along curved flame for integration (m) default will calculate visible length of flame

        Returns
        -------
        res : dict
            dictionary of flame results
        '''
        self.create_or_update_chem()

        if self.verbose:
            print('solving for the flame...', end='')
        Smax = min(Smax, 2*self.length())

        initial_flame_node = FlameNode.from_gaussian(self.initial_node, chem = self.chem, rho_amb = self.ambient.rho,
                                                     numB = numB, n_pts_integral = n_pts_integral, lamf = self.lamf, lamv = self.lamv, 
                                                     )

        if dS == None:
            max_step = np.inf
            first_step = None
        else:
            max_step = dS
            first_step = dS
        sol = integrate.solve_ivp(self._govEqns, [self.initial_node.S, Smax],
                                  np.array(initial_flame_node.conditions),
                                  max_step = max_step, first_step = first_step,
                                  args = (numB, n_pts_integral),
                                  atol=tol, rtol=tol,
                                  method = 'LSODA')

        result = dict(zip(['v_cl', 'B', 'theta', 'f_cl', 'x', 'y'], sol.y))
        result['S'] = sol.t
        for k, v in result.items():
            self.__dict__[k] = v
        if self.verbose:
            print('done.')
        return result

    def length(self):
        '''
        These correlations come from Schefer et al. IJHE 31 (2006): 1332-1340
        and Molina et al PCI 31 (2007): 2565-2572

        returns the visible flame length
        also updates the Flame class with
        
        Attributes
        ----------
        Lvis: float
            flame length [m]
        Wf : float
            flame width [m]
        tauf : float
            flame residence time [s]
        Xrad : float
            radiant fraction
        '''
        self.create_or_update_chem()
        fs, Tad = self.chem.fstoich, self.chem.T_prod(self.chem.fstoich)
        Tamb = self.ambient.T
        rhoair, rhof = self.ambient.rho, self.chem.rho_prod(self.chem.fstoich)
        mdot = self.developing_flow.orifice_flow.mdot
        Deff = self.developing_flow.orifice_exp.d 
        rhoeff = self.developing_flow.fluid_exp.__dict__['rho']
        veff = self.developing_flow.fluid_exp.__dict__['v']

        # Compute the flame Froude number
        Fr_f = (veff * fs ** 1.5) / (((rhoeff / rhoair) ** 0.25) * np.sqrt(((Tad - Tamb) / Tamb) * const.g * Deff))
        self.Fr_f = Fr_f

        # Compute visible flame length
        Lstar = ((13.5 * Fr_f ** 0.4) / (1 + 0.07 * Fr_f ** 2) ** 0.2) * (Fr_f < 5) + 23 * (Fr_f >= 5)

        dstar = Deff * (rhoeff / rhoair) ** 0.5
        self.dstar = dstar

        self.Lvis = Lstar * dstar / fs  # visible flame length [m]
        self.Wf = 0.17 * self.Lvis  # flame residence time [ms]

        self.tauf = (const.pi / 12) * (rhof * (self.Wf ** 2) * self.Lvis * fs) / mdot * 1000
        self.Xrad = 9.45e-9 * (self.tauf * self.chem.absorption_coeff * Tad ** 4) ** 0.47  # see Panda, Hecht, IJHE 2016
        self.Srad = self.Xrad * mdot * self.chem.DHc

        return self.Lvis

    def Qrad_multi(self, x, y, z, RH, WaistLoc=0.75, N=50):
        '''
        MultiSource radiation model
        follows Hankinson & Lowesmith, CNF 159, 2012: 1165-1177
        '''
        obsOrg = np.array([x, y, z]).T

        try:
            Lvis = self.Lvis  # length of visible flame [m]
        except:
            Lvis = self.length()
        T = self.ambient.T

        n = int(WaistLoc * N)
        w = np.arange(1, N + 1, dtype=float)
        w[n:] = (n - ((n - 1) / (N - (n + 1))) * (w[n:] - (n + 1)))
        w /= np.sum(w)

        try:
            S = np.linspace(self.S[0], min([self.S[-1], self.Lvis]), N)
            X = interpolate.interp1d(self.S, self.x)(S)
            Y = interpolate.interp1d(self.S, self.y)(S)
        except:
            warnings.warn('Running flame model with default parameters.', category=PhysicsWarning)
            self.solve()
            S = np.linspace(self.S[0], min([self.S[-1], self.Lvis]), N)
            X = interpolate.interp1d(self.S, self.x)(S)
            Y = interpolate.interp1d(self.S, self.y)(S)

        sourceOrg = np.array([X, Y, np.zeros_like(X)]).T

        Qrad = np.zeros(obsOrg.shape[:-1])

        for j in range(len(w)):
            v = sourceOrg[j] - obsOrg
            if obsOrg.ndim > 1:
                obsNorm = v / (np.linalg.norm(v, axis=1) + 1e-99)[:, np.newaxis]
            else:
                obsNorm = v / (np.linalg.norm(v) + 1e-99)

            if obsOrg.ndim == 4:
                len_v = np.linalg.norm(v, axis=3)
                phi = np.arcsin(np.linalg.norm(np.cross(obsNorm, v), axis=3) / len_v)
            elif obsOrg.ndim == 3:
                len_v = np.linalg.norm(v, axis=2)
                phi = np.arcsin(np.linalg.norm(np.cross(obsNorm, v), axis=2) / len_v)
            elif obsOrg.ndim == 2:
                len_v = np.linalg.norm(v, axis=1)
                phi = np.arcsin(np.linalg.norm(np.cross(obsNorm, v), axis=1) / len_v)
            elif obsOrg.ndim == 1:
                len_v = np.linalg.norm(v)
                phi = np.arcsin(np.linalg.norm(np.cross(obsNorm, v)) / len_v)
            Qrad += w[j] / (4 * const.pi * len_v ** 2) * np.cos(phi) * self.Srad * calc_transmissivity(len_v, T, RH)

        return Qrad.T

    @property
    def _lengthdata(self):
        '''x and y coordinates of flame center from starting point to flame length'''
        return [np.append(self.__dict__[f'{k}0'], np.append(self.__dict__[k][self.S<self.Lvis], 
                                                            np.interp(self.Lvis, self.S, self.__dict__[k]))) 
                for k in ['x', 'y']]

    @property
    def _contourdata(self):
        iS = np.arange(len(self.S))
        r = np.append(
            np.append(-np.logspace(np.log10(10 * max(self.B)), -2), np.linspace(-10 ** -2.1, 10 ** -2.1, num=10)),
            np.logspace(-2, np.log10(10 * max(self.B))))
        r, iS = np.meshgrid(r, iS)
        B = self.B[iS]
        f_cl = self.f_cl[iS]
        v_cl = self.v_cl[iS]

        fvals = f_cl * np.exp(-(r / (self.lamf * B)) ** 2)
        Tvals = self.chem.T_prod(fvals)

        x = self.x[iS] + r * np.sin(self.theta[iS])
        y = self.y[iS] - r * np.cos(self.theta[iS])
        return x, y, Tvals

    def plot_temps(self, mcolors='w', xlims=None, ylims=None, vlims=None,
                   contour_levels=None, add_colorbar=True, plot_color=None,
                   plot_title=None, x_label=None, y_label=None,
                   fig_params={}, plot_params={}, subplot_params={}, fig=None, ax=None):
        '''
        Creates temperature contour plots.
        Sends parameters to phys._plots plot_contour function and runs it.
        Plots the visible flame length as a black line and labels it as such.

        If xlims and ylims are not given, smart zooms to fit out to 1.5*visible flame length with +/- 3B width
        '''
        if xlims==None or ylims==None:
            trim = self.S <= 1.5*self.Lvis
            B = np.append(0, self.B[trim])
            r = np.array([-3*B, 3*B])
        if xlims==None:
            x = np.append(self.x0, self.x[trim]) + r*np.sin(np.append(self.theta0, self.theta[trim]))
            xlims=[x.min(), x.max()]
        if ylims==None:
            y = np.append(self.y0, self.y[trim]) + r*np.cos(np.append(self.theta0, self.theta[trim]))
            ylims=[y.min(), y.max()]
        fig = plot_contour(data_type='temperature', jet_or_flame=self,
                            mcolors=mcolors, xlims=xlims, ylims=ylims, vlims=vlims,
                            contour_levels=contour_levels, add_colorbar=add_colorbar, plot_color=plot_color,
                            plot_title=plot_title, x_label=x_label, y_label=y_label,
                            fig_params=fig_params, plot_params=plot_params, subplot_params=subplot_params, fig=fig, ax=ax)

        fig.gca().plot(*self._lengthdata, color = 'k',  marker='o', markevery=[0, -1], ms = 3)
        label_along_xy(fig.gca(), *self._lengthdata, 'visible flame length')
        return fig
    
    def plot_heat_flux_sliced(self, title=None,
                              filename='HeatFluxSliced.png',
                              directory=None,
                              RH=0.89,
                              contours=None,
                              nx=50, ny=50, nz=50,
                              xlims=None, ylims=None, zlims=None,
                              WaistLoc=0.75,
                              savefig=True):
        '''
        plots slices of heat flux levels

        Parameters
        ----------
        title : string (optional)
            title shown on plot
        filename : string, optional
            file name to write
        directory : string, optional
            directory in which to save file, defaults to cwd
        RH : float
            relative humidity
        contours : ndarray or list (optional)
            contour levels shown on plot in kW/m^2
            (default values are 2012 International Fire Code (IFC) exposure limits
            for property lines (1.577 kW/m2),
            employees (4.732 kW/m2),
            and non-combustible equipment (25.237 kW/m2))
        nx, ny, nz: float (optional)
            number of points to solve for the heat flux in the x, y, and z directions
        xlims, ylims, zlims : tuple (optional)
            plot limits of (min, max) in each dimension
        WaistLoc : float (optoinal)
            value between 0 and 1 along flame length at which to make xz slice
        savefig : boolean (optional)
            whether to save the figure as filename

        Returns
        -------
        If savefig is True, returns full filepath of saved figure;
        if savefig is False, returns figure object.
        '''
        if contours is None:
            contours = [1.577, 4.732, 25.237]  # kW/m2

        Lvis = self.length()
        flameCen = [np.interp(Lvis * WaistLoc, self.S, self.x),
                    np.interp(Lvis * WaistLoc, self.S, self.y),
                    0]

        flame_centerlines = [self.x[self.S <= self.Lvis],
                             self.y[self.S <= self.Lvis],
                             np.ones_like(self.y[self.S <= self.Lvis]) * flameCen[2]]

        colorbar_label = 'Heat Flux [kW/m$^2$]'

        fig_or_filepath = plot_sliced_contour(contours, xlims, ylims, zlims, nx, ny, nz,
                                              self.calc_distance_to_heatflux, self.Qrad_multi,
                                              flameCen, colorbar_label,
                                              origin_lines=flame_centerlines,
                                              title=title, savefig=savefig,
                                              directory=directory, filename=filename,
                                              RH=RH, WaistLoc=WaistLoc)
        return fig_or_filepath

    def generate_positional_flux(self, flux_coordinates, rel_humid):
        """ Calculate flux at positions according to radiative source model

        Parameters
        ----------
        flux_coordinates : list of locations
            List of locations at which to determine flux,
            each location is a tuple of 3 coordinates (m):
            [(x1, y1, z1), (x2, y2, z2), ...]

        rel_humid : flat
            relative humitidy

        Returns
        -------
        flux : ndarray
            flux values at specified positions (W/m^2)
        """

        x_values = [flux_coordinate[0] for flux_coordinate in flux_coordinates]
        y_values = [flux_coordinate[1] for flux_coordinate in flux_coordinates]
        z_values = [flux_coordinate[2] for flux_coordinate in flux_coordinates]
        flux = self.Qrad_multi(x_values, y_values, z_values, rel_humid)
        return flux

    def get_srad(self):
        """
        Returns : float
            Total emitted radiative power for flame (W)
        """
        return self.Srad

    def get_visible_length(self):
        """
        Returns : float
            Visible flame length (m)
        """
        return self.Lvis

    @property
    def birds_eye_flame_length(self):
        '''
        returns : float
            flame length from above
        '''
        return np.interp(self.Lvis, self.S, self.x)

    def calc_distance_to_heatflux(self, heat_flux_level, direction='x',
                                  RH=0.89, WaistLoc=0.75,
                                  max_distance=500, negative_direction=False):
        '''
        Calculate distance from leak point to a given heatflux
        in the direction specified

        Parameters
        ----------
        heat_flux_level : float
            heat flux level for which to get the distance to (W/m^2)
        direction : 'x', 'y', or 'z', optional
            direction for which to calculate the distance
            (default is 'x')
        RH : float
            relative humidity
        WaistLoc : float
            fractional distance along flame at which to look for the distance
        max_distance : float (optional)
            maximum distance to look for heat flux level
        negative_direction : Boolean (optional)
            whether or not to look in the negative direction instead of positive
            (default is False)

        Returns
        -------
        distance : float
            distance to heat_flux_level (m)
        '''
        flame_center_streamline = self.Lvis * WaistLoc
        flame_center = [
            np.interp(flame_center_streamline, self.S, self.x),  # x
            np.interp(flame_center_streamline, self.S, self.y),  # y
            0  # z
        ]
        from_point = flame_center
        if direction == 'x':
            from_point[0] = 0
        elif direction == 'y':
            from_point[1] = 0
        elif direction == 'z':
            from_point[2] = 0
        else:
            raise ValueError(f"Direction ('{direction}') must be 'x', 'y', or 'z'")
        distance = get_distance_to_effect(value=heat_flux_level,
                                          from_point=from_point,
                                          direction=direction,
                                          effect_func=self.Qrad_multi,
                                          max_distance=max_distance,
                                          negative_direction=negative_direction,
                                          RH=RH)
        return distance

class FlameNode:
    '''
    conditions at a node within the flame
    '''
    def __init__(self, v_cl, B, theta, f_cl, x=0, y=0, S=0, 
                 numB=5, n_pts_integral=100, lamf=1.24, lamv=1.24, 
                 chem=None, rho_amb=None):
        '''
        Parameters
        ----------
        v_cl : float
            velocity at centerline (m/s)
        B: float
            Gaussian halfwidth (m)
        theta: float
            angle of jet (rad, 0 is horizontal)
        f_cl : float
            mixture fraction at centerline (kg/kg)
        x: float (optional)
            horizontal position of node (m)
        y: float (optional)
            vertical position of node (m)
        S : float (optional)
            length along jet(m)
        '''
        self.B, self.v_cl, self.f_cl, self.theta = B, v_cl, f_cl, theta
        self.x, self.y, self.S = x, y, S
        self.numB, self.n_pts_integral, self.lamf, self.lamv = numB, n_pts_integral, lamf, lamv
        self.chem, self.rho_amb = chem, rho_amb
    
    @classmethod
    def from_gaussian(cls, gaussian_node, chem, rho_amb, 
                      numB = 5, n_pts_integral=100, lamf=1.24, lamv=1.24):
        '''
        Initializes a FlameNode object from an (unignited) GaussianNode
        
        Parameters
        ----------
        gaussian_node: object
            GaussianNode object that contains unignited properties
        chem: object
            Chemistry object that contains conversion from mixture fraction to mass fraction of reactants
        rho_amb: float
            ambient density (kg/m^3)
        '''
        f_cl = optimize.newton(lambda f: gaussian_node.Y_cl - chem._Yreac(f)[chem.reac],
                               gaussian_node.Y_cl)
        return cls(gaussian_node.v_cl, gaussian_node.B, gaussian_node.theta, f_cl, 
                   gaussian_node.x, gaussian_node.y, gaussian_node.S, 
                   numB = numB, n_pts_integral = n_pts_integral, lamf = lamf, lamv = lamv, 
                   chem = chem, rho_amb = rho_amb)
    
    @property
    def r(self):
        '''array of radial points out to "infinity"'''
        if '_r' not in self.__dict__:
            self._r = np.zeros(self.n_pts_integral)
            self._r[1:] = np.logspace(-7, np.log10(self.numB * self.B), self.n_pts_integral - 1)
        return self._r

    @property
    def f(self):
        '''radial mixture fraction profile at the node'''
        if '_f' not in self.__dict__:
            self._f = self.f_cl * np.exp(-(self.r / (self.lamf * self.B)) ** 2)
        return self._f

    @property
    def v(self):
        '''radial velocity profile at the node'''
        if '_v' not in self.__dict__:
            self._v = self.v_cl * np.exp(-(self.r / (self.lamv * self.B)) ** 2)
        return self._v

    @property
    def rho(self):
        '''density out to "infinity" at the node'''
        if '_rho' not in self.__dict__:
            try:
                self._rho = self.chem.rho_prod(self.f)
            except:
                warnings.warn('Clipping mixture fraction - something has gone wrong and mixture fraction has exceeded 1 or fell below 0.', category=PhysicsWarning)
                self._rho = self.chem.rho_prod(np.clip(self.f, 0, 1))
        return self._rho

    @property
    def drhodf(self):
        '''derative of density with respect to mixture fraction out to "infinity"'''
        if '_drhodf' not in self.__dict__:
            try:
                self._drhodf = self.chem.drhodf(self.f)
            except:
                warnings.warn('Clipping mixture fraction - something has gone wrong and mixture fraction has exceeded 1 or fell below 0.', category=PhysicsWarning)
                self._drhodf = self.chem.drhodf(np.clip(self.f, 0, 1))
        return self._drhodf

    @property
    def rho_int(self):
        '''numerical integral of (rho_ambient - rho)*dr from 0 to infinity'''
        if '_rho_int' not in self.__dict__:
            self._rho_int = integrate.trapezoid(self.rho_amb - self.rho, self.r)
        return self._rho_int

    @property
    def conditions(self):
        return np.array([self.v_cl, self.B, self.theta, self.f_cl, self.x, self.y])

def calc_transmissivity(path_length, ambient_temperature, relative_humidity, atmospheric_CO2_ppm=335):
    '''
    Calculates atmospheric transmissivity from:
    Wayne, J. Loss Prev. Proc. Ind. 1991

    Parameters
    ----------
    path_length : float
        Path length (m) through which radiative light must travel

    ambient_temperature : float
        Ambient temperature (K)

    relative_humidity : float
        Fractional relative humidity (0-1)

    atmospheric_CO2_ppm : float
        Atmospheric CO2 concentration (ppm),
        default is 335 ppm

    Returns
    -------
    transmissivity : float
        Atmospheric transmissivity
    '''
    sat_water_vap_pressure_mmHg = np.exp(20.386 - 5132 / ambient_temperature)  # mmHg, saturated vapor pressure from Wikipedia
    XH2O = relative_humidity * path_length * sat_water_vap_pressure_mmHg * 2.88651e2 / ambient_temperature
    XCO2 = path_length * 273. / ambient_temperature * atmospheric_CO2_ppm / 335.
    transmissivity = (1.006 - 0.01171 * np.log10(XH2O) - 0.02368 * np.log10(XH2O) ** 2
                       - 0.03188 * np.log10(XCO2) + 0.001164 * np.log10(XCO2) ** 2)
    return transmissivity
