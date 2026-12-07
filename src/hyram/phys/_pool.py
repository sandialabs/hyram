#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os

import numpy as np
import matplotlib.pyplot as plt
from scipy.integrate import trapezoid    
from scipy.integrate import solve_ivp 
from scipy import interpolate, constants

from ._therm import CoolPropWrapper
from ..utilities import misc_utils

def terminal():
    def term(f):
        f.terminal = True
        return f
    return term
    
class Cryogen:
    '''
    contains (saturated) properties of cryogen calculated using CoolProp
    
    Attributes
    ----------
    rho_l: float
        saturated liquid density (kg/m^3)
    rho_g: float
        saturated vapor density (kg/m^3)
    dH_vap: float
        change in enthalpy upon conversion from liquid to gas (J/kg)
    mu_g: float
        vapor viscosity (Pa-s)
    sigma: float
        surface tension (N/m)
    cp_l: float
        heat capacity of saturated liquid (J/kg-K)
    cp_g: float
        heat capacity of saturated vapor (J/kg-K)
    nu_l: float
        kinematic viscosity of saturated liquid (m^2/s)
    k_l: float
        thermal conductivity of liquid (W/m-K)
    k_g: float
        thermal conductivity of saturated vapor (W/m-K)
    P: float
        pressure (Pa)
    substance: string
        cryogenic fluid name (must be in CoolProp database)
    '''
    def __init__(self, substance, P=101325.):
        '''
        Parameters
        ----------
        substance: string 
            Cryogenic fluid (must be in CoolProp database)
        P: float 
            Pressure at which Cryogen is used (properties are looked up at this pressure) [Pa]
        '''
        therm = CoolPropWrapper(substance)
        [[self.rho_l, H_l, mu_l, self.Tboil, self.cp_l, self.sigma, self.k_l], 
         [self.rho_g, H_g, self.mu_g, _, self.cp_g, _, self.k_g]
         ] = therm.get_property(['D', 'H', 'V', 'T', 'C', 'I', 'L'], P = P, Q = [0, 1])
        self.dH_vap = H_g - H_l
        self.nu_l = mu_l/self.rho_l
        self.P = P
        self.substance = substance
    
    def heat_flux_boil(self, dT):
        '''
        heat flux (W/m^2) for a given temperature difference from boiling - transitions from nucleate to film boiling depending on temperatrue difference
        correlations from: https://doi.org/10.1016/j.ijheatmasstransfer.2019.118848 and https://doi.org/10.1016/j.ijheatmasstransfer.2020.120464
        see also https://doi.org/10.1016/j.ijheatmasstransfer.2021.121450
         
        Parameters
        ----------
        dT: float
            temperature difference between ground and fluid
        
        Returns
        -------
        heat flux: float
             (W/m^2)
        '''
        # nucleate_boiling
        K1 = self.sigma/(self.rho_l*constants.g)
        nucleate_term = (3.25e-4*self.k_l*K1**-0.5 *
                         (self.cp_l*self.rho_l/(self.dH_vap*self.rho_g*self.k_l)*K1**0.5)**0.6 *
                         (constants.g*(1/self.nu_l)**2*K1**1.5)**0.125 * 
                         (self.P/(self.sigma*constants.g*self.rho_l)**.5)**.7
                        )**2.5
        heat_flux_nucleate = nucleate_term*dT**2.5
        heat_flux_nucleate_max = 0.16*self.dH_vap*self.rho_g**.5*(self.sigma*constants.g*(self.rho_l-self.rho_g))**0.25
        dT1 = (heat_flux_nucleate_max/nucleate_term)**(1/2.5)
        # film boiling
        film_term = 0.18*self.k_g*(constants.g*self.cp_g*self.rho_g**2/(self.mu_g*self.k_g)*(self.rho_l/self.rho_g-1))**(1/3)
        heat_flux_film = film_term*dT
        heat_flux_film_min = 0.16*self.dH_vap*self.rho_g*(self.sigma*constants.g/(self.rho_l-self.rho_g))**0.25
        dT2 = heat_flux_film_min/film_term
        # transition_boiling
        heat_flux_transition = (heat_flux_nucleate_max*(1-(dT-dT1)/(dT2-dT1))**7 +
                                heat_flux_film_min*(1-(1-(dT-dT1)/(dT2-dT1))**7))
        return heat_flux_nucleate*(dT < dT1) + heat_flux_transition*(dT>=dT1)*(dT<=dT2) + heat_flux_film*(dT>dT2)
    def __str__(self):
        out = self.substance + f'\n{30*"-"}\nheat of vaporization: {self.dH_vap:.3g} J/kg\n'
        out += f'liquid density: {self.rho_l:.3g} kg/m^3, vapor density: {self.rho_g:.3g} kg/m^3\nboiling temperature = {self.Tboil:.1g} K'
        return out
    def __repr__(self):
        return self.__str__()
        
class Surface:
    '''
    The surface a cryogen is spilling onto, creating a pool
    '''
    def __init__(self, thermal_conductivity, thermal_diffusivity, temperature=295., 
                 const_friction=1.69e-3, reduction_factor=1, name=''):
        '''
        Parameters
        -------
        thermal_conductivity: float
            thermal conductivity of the surface (W/m-K)
        thermal_diffusivity: float
            thermal diffusivity of the surface (k/(rho-cp), m^2/s)
        temperature: float
            temperature of the surface (K)
        const_friction: float
            turbulent friction constant
        reduction_factor: float
            reduction in depth for non solid surface (1 for solid surface, 
            Webber suggests capillary depth (I think) = sqrt(surface_tension/g*rho)
            Verfondern and Dienhart note LN2 on water = 0.2 and LH2 on water = 0.93)
        '''
        self.thermal_conductivity, self.thermal_diffusivity = thermal_conductivity, thermal_diffusivity
        self.const_friction, self.reduction_factor = const_friction, reduction_factor
        self.temperature = temperature
        if name == '': self.name = 'surface' 
        else: self.name = name + ' surface'
    @classmethod
    def from_k_rho_cp(cls, thermal_conductivity, rho, cp, temperature=295., 
                      const_friction=1.69e-3, reduction_factor=1, name=''):
        '''
        Parameters
        -------
        thermal_conductivity: float
            thermal conductivity of the surface (W/m-K)
        rho: float
            density of the surface material (kg/m^3)
        cp: float
            heat capacity of the surface material (J/kg)
        temperature: float
            temperature of the surface (K)
        const_friction: float
            turbulent friction constant
        reduction_factor: float
            reduction in depth for non solid surface (1 for solid surface, webber suggests capillary depth (I think) = sqrt(surface_tension/g*rho))
        '''
        thermal_diffusivity = thermal_conductivity/(rho*cp)
        return cls(thermal_conductivity, thermal_diffusivity, temperature, const_friction, reduction_factor, name)        
    def friction(self, velocity, height, cryogen, hmin=1e-8):
        '''friction acceleration (m/s^2) on a surface, given a velocity profile, height profile, and cryogenic fluid'''
        F_lam = np.zeros_like(height)
        F_lam[height > hmin] = 7.59*cryogen.nu_l*velocity[height > hmin]/height[height > hmin]**2
        F_turb = np.zeros_like(height)
        F_turb[height > hmin] = 4.49*self.const_friction*velocity[height > hmin]**2/height[height > hmin]
        return np.array([F_lam, F_turb]).max(axis = 0)
    def initialize_pool(self, r_contact = np.array([0])):
        '''
        initializes a pool on the surface with r as either the initial pool radius or an array of 
        points at t = 0
        '''
        self.r_contact = r_contact if type(r_contact) == np.ndarray else np.array([r_contact])
        self.t_contact = np.zeros_like(self.r_contact)
    def update_pool(self, t, r, h, hmin, dt_contact=0.):
        '''
        updates t_contact and r_contact, based on the current pool parameters - used with shallow water equations

        Parameters
        ----------
        t: float
            current time - when pool is at radius r [s]
        r: float
            array of radii into which domain is discretized [m]
        h: float
            current array of pool height at radius r [m]
        hmin: float
            height of cyrogen for which to consider it to be a pool [m]
        dt_contact: float
            time offset required before update to contact array is made [s]

        Returns
        -------
        None 
            updates self.t_contact and self.r_contact to track when pool first makes contact surface
        '''
        if t > max(self.t_contact) + dt_contact and np.any(h>hmin):
            t_contact = t*np.ones_like(r[h>hmin])
            t_contact[np.isin(r[h>hmin], self.r_contact)] = self.t_contact[np.isin(self.r_contact, r[h>hmin])]
            self.t_contact = t_contact
            self.r_contact = r[h>hmin]
    def update_pool_contact(self, t, r, dt_contact=0.01):
        '''
        updates t_contact and r_contact, based on the current pool parameters - used with GASP equations

        Parameters
        ----------
        t: float
            current time - when pool is at radius r [s]
        r: float
            current radius of edge of pool [m]
        dt_contact: float
            time offset required before update to contact array is made [s]

        Returns
        -------
        None 
            updates self.t_contact and self.r_contact to track when pool first makes contact surface
        '''
        if (t > (max(self.t_contact) + dt_contact)) and (len(self.t_contact) > 0):
            if r > max(self.r_contact): #growing - append
                self.t_contact = np.append(self.t_contact, t)
                self.r_contact = np.append(self.r_contact, r)
            else: #shrinking
                if r in self.r_contact:
                    self.t_contact = self.t_contact[self.r_contact <= r]
                    self.r_contact = self.r_contact[self.r_contact <= r]
                else:
                    self.t_contact = np.append(self.t_contact[self.r_contact < r], self.t_contact[self.r_contact > r][0])
                    self.r_contact = np.append(self.r_contact[self.r_contact < r], r)
    def __str__(self):
        out = self.name + f'\n{30*"-"}\nthermal conductivity: {self.thermal_conductivity:.3g} W/m-K\n'
        out += f'thermal diffusivity: {self.thermal_diffusivity:.3g} m^2/s\ntemperature = {self.temperature} K'
        return out
    def __repr__(self):
        return self.__str__()
        
class Pool:
    '''
    Pool of a cryogen.  Initialized with a Cryogen object and a Surface object.  Pool development can be
    calculated using an engineering model, the shallow water equations, the GASP model, or a force balance.
    '''
    _g = constants.g
    def __init__(self, cryogen, surface):
        self.cryogen, self.surface = cryogen, surface
        
    def radius_engineering(self, t, mass_flow):
        '''
        Determine pool radius at time using an engineering model correlatoin from PreSLHy
        (https://hysafe.info/wp-content/uploads/sites/3/2021/04/210429_PRESLHY_D6.5_Version2.1_Final.pdf)
        which is a balance of conduction from the ground with the latent heat of vaporization
        
        Parameters
        ----------
        t: float
            time (s)
        mass_flow: function
            mass flow as a function of time.  If steady mass flow, lambda function can be used: e.g., lambda t: mass_flow_steady
            
        Returns
        -------
        radius: float
            radius of pool (m)
        '''
        return np.sqrt(mass_flow(t)*self.cryogen.dH_vap*np.sqrt(np.pi*self.surface.thermal_diffusivity)/
                       (self.surface.thermal_conductivity*np.pi*(self.surface.temperature - self.cryogen.Tboil)))*t**.25
    
    def solve_engineering(self, mass_flow, sim_time, num_points = 50):
        '''
        sets time and radius attributes of instance using the engineering model
        
        Parameters
        ----------
        mass_flow: function
            mass flow as a function of time.  If steady mass flow, lambda function can be used: e.g., lambda t: mass_flow_steady
        sim_time: float
            time (s)
        num_points: int, optional
            number of points between 0 and sim_time at which to find the radus
        '''
        self.time = np.linspace(0, sim_time, num_points)
        self.radius = self.radius_engineering(self.time, mass_flow)
    
    def mass_flux(self, t, dt_contact_min=0):
        '''
        1D analytical solution of the Fourier equation to give the mass flux due to vaporization
        requires surface object that is tracking when (t_contact) and where (r_contact) the cryogen first
        makes contact with the surface
        
        Parameters
        ----------
        t: float 
          time (s)

        Returns
        -------
        mass flux:
          interpolating function of mass_flux at radius r at the current time [kg/m^2-s]
        '''
        surface, cryogen = self.surface, self.cryogen
        if 'r_contact' not in surface.__dict__.keys():
            raise ValueError('initialize Surface object by running Surface.initialize_pool method')
        i = (t >= surface.t_contact + dt_contact_min)
        if np.all(t <= surface.t_contact) or np.all(surface.r_contact == 0) or np.count_nonzero(i) < 2:
            return lambda r: np.zeros_like(r)
        mass_flux = interpolate.interp1d(surface.r_contact[i], 
                                         surface.thermal_conductivity*(surface.temperature - cryogen.Tboil)/
                                         (cryogen.dH_vap*np.sqrt(np.pi*surface.thermal_diffusivity*(t-surface.t_contact[i]))),
                                         fill_value = 0, bounds_error = False)
        return mass_flux

    def mass_flow_vaporization(self, t, dt_contact_min=0):
        '''
        Total mass flow rate due to vaporization (kg/s), calculated assuming 1d semi-infinite heat transfer 
        from a surface is causing vaporization.
        
        Parameters
        ----------
        t - time [s]
        
        Returns
        -------.
        mass_flow - total mass flow due to vaporization [kg/s]
        '''
        surface, cryogen = self.surface, self.cryogen
        if 'r_contact' not in surface.__dict__.keys():
            raise ValueError('initialize Surface object by running Surface.initialize_pool method')
        i = (t >= surface.t_contact + dt_contact_min)
        if np.all(t <= surface.t_contact) or np.all(surface.r_contact == 0) or np.count_nonzero(i) < 2:
            return 0
        r = surface.r_contact[i]; t = t - surface.t_contact[i]
        mass_flow = trapezoid(2*np.pi*r*surface.thermal_conductivity*(surface.temperature - cryogen.Tboil)/
                              (cryogen.dH_vap*np.sqrt(np.pi*surface.thermal_diffusivity*t)),
                              r)
        return mass_flow 
        
    def _gov_eqns_GASP(self, t, radius_mass_velocity, mass_flow):
        '''
        See sources below - model originally proposed by Weber.
        
        GASP governning equations: 
        drdt = u
        dmdt = mass_flow_in - density*vap_velocity*pi*radius**2
        dudt = 4*g*height*reduction_factor/radius - friction_force # reduction_factor is same as 1-shape_factor
        
        source for equations:
        http://dx.doi.org/10.1016/j.jlp.2012.05.003
        https://doi.org/10.1016/j.ijheatmasstransfer.2019.118848
        ''' 
        r, m, u = radius_mass_velocity
        h = m/(self.cryogen.rho_l*np.pi*r**2)
        mdot_vap = self.mass_flow_vaporization(t)
        friction_force = self.surface.friction(u, h, self.cryogen)
        drdt = u
        dmdt = mass_flow(t) - mdot_vap
        dudt = (4*self._g*h*self.surface.reduction_factor/r) - np.sign(u)*friction_force
        return([drdt, dmdt, dudt])

    def _mass_force_balance(self, t, radius_height_velocity, mass_flow):
        '''
        Balance of gravitational and frictional forces.
        
        Equations derived internally, but similar system described here:
        https://doi.org/10.1016/j.jlp.2014.04.012
        
        Similar to GASP governning equations: 
        drdt = u
        dmdt = mass_flow_in - density*vap_velocity*pi*radius**2
        dudt = g*height/radius - friction_force # for some reason GASP has factor of 4, but I don't get this if I look at the force balance - if you multiply first dudt term * 4, ends up exactly like GASP
        ''' 
        r, h, u = radius_height_velocity
        mdot_vap = self.mass_flow_vaporization(t)
        friction_force = self.surface.friction(u, h, self.cryogen)
        drdt = u
        dudt = self._g*h/r  - np.sign(u)*friction_force 
        dhdt = -2*h/r*drdt + (mass_flow(t) - mdot_vap)/(np.pi*r**2*self.cryogen.rho_l) 
        
        return [drdt, dhdt, dudt]

    def solve_mass_force_balance(self, mass_flow, inflow_radius, sim_time, 
                                 initial_mass= 0, atol=1e-5, rtol=1e-4, 
                                 first_step=None, max_step=np.inf, t_eval=None, method='DOP853'):
        '''
        solves a mass and force balance on a cylindrical mass of cryogen
        
        Equations derived internally, but similar system described here:
        https://doi.org/10.1016/j.jlp.2014.04.012
        
        Parameters
        ----------
        mass_flow: function
            function of time describing mass flow, function should return flow rate in [kg/s]
        inflow_radius: float
            radius of inflow_pipe [m]
        sim_time: float
            time to end simulation [s]
        initial_mass: float, optional
            initial mass of cryogen in the pool [kg]
        atol: float, optional
            absolute tolerace used in scipy.integrate.solve_ivp
        rtol: float, optional
            relative tolerace used in scipy.integrate.solve_ivp
        first_step: float, optional
            first timestep used in scipy.integrate.solve_ivp [s]
        max_step: float, optional
            maximum timestep used in scipy.integrate.solve_ivp [s]   
        t_eval: array of floats, optional
            array of times at which to return the solution [s]
        method: string, optional
            method of integration to use in scipy.integrate.solve_ivp
        '''
        if initial_mass > 0 and inflow_radius > 0:
            h0 = initial_mass/(self.cryogen.rho_l*np.pi*inflow_radius**2)
            self.surface.initialize_pool(np.array([0, inflow_radius]))
        else:
            h0 = 0
            self.surface.initialize_pool()
        
        @terminal()
        def update(t, rhu, mass_flow):
            r, h, u = rhu
            self.surface.update_pool_contact(t, r)
            return h + (t==0)
        
        result = solve_ivp(self._mass_force_balance, (0, sim_time), [inflow_radius, h0, 0], 
                           events = (update),
                           args = (mass_flow,),
                           method = method,
                           t_eval = t_eval,
                           first_step = first_step, max_step = max_step,
                           dense_output = False,
                           atol = atol, rtol = rtol)
        
        self.time = result.t
        self.radius, self.height, self.velocity = result.y
        #Go back through the results and calculate some other aspects of the pool:
        if initial_mass > 0 and inflow_radius > 0:
            self.surface.initialize_pool(np.array([0, inflow_radius]))
        else:
            self.surface.initialize_pool()
        self.mdot_vap = self.mass_flow_vaporization(0)
        for t, (r, h, u) in zip(result.t[1:], result.y[:, 1:].T):
            self.mdot_vap = np.append(self.mdot_vap, self.mass_flow_vaporization(t))
            self.surface.update_pool_contact(t, r)
        
    def solve_GASP(self, mass_flow, inflow_radius, sim_time, 
                   initial_mass=0, atol=1e-5, rtol=1e-4, 
                   first_step=None, max_step=np.inf, t_eval=None, method='DOP853'):
        '''
        solves the gas accumulation over spreading pools (GASP) equations described in 
        http://dx.doi.org/10.1016/j.jlp.2012.05.003
        https://doi.org/10.1016/j.ijheatmasstransfer.2019.118848
        
        Parameters
        ----------
        mass_flow: function
            function of time describing mass flow, function should return flow rate in [kg/s]
        inflow_radius: float
            radius of inflow_pipe [m]
        sim_time: float
            time to end simulation [s]
        initial_mass: float, optional
            initial mass of cryogen in the pool [kg]
        atol: float, optional
            absolute tolerace used in scipy.integrate.solve_ivp
        rtol: float, optional
            relative tolerace used in scipy.integrate.solve_ivp
        first_step: float, optional
            first timestep used in scipy.integrate.solve_ivp [s]
        max_step: float, optional
            maximum timestep used in scipy.integrate.solve_ivp [s]   
        t_eval: array of floats, optional
            array of times at which to return the solution [s]
        method: string, optional
            method of integration to use in scipy.integrate.solve_ivp
        '''
        m0, u0 = initial_mass, 0
        if m0 > 0 and inflow_radius > 0:
            h0 = np.array([m0/(self.cryogen.rho_l*np.pi*inflow_radius**2)])
            self.surface.initialize_pool(np.array([0, inflow_radius]))
        else:
            h0 = np.array([0])
            self.surface.initialize_pool()
        
        @terminal()
        def update(t, rmu, mass_flow):
            r, m, u = rmu
            self.surface.update_pool_contact(t, r)
            return m + (t==0)

        result = solve_ivp(self._gov_eqns_GASP, (0, sim_time), [inflow_radius, m0, u0], 
                           events = (update),
                           args = (mass_flow,),
                           method = method,
                           t_eval = t_eval,
                           first_step = first_step, max_step = max_step,
                           dense_output = False,
                           atol = atol, rtol = rtol)
        
        if not result.success: print('integration error:', result.message)
        self.time = np.array(result.t)
        self.radius, self.mass, self.velocity = result.y
        # Go back through the results and calculate some other aspects of the pool:
        if m0 > 0 and inflow_radius > 0:
            self.height = np.array([m0/(self.cryogen.rho_l*np.pi*inflow_radius**2)])
            self.surface.initialize_pool(np.array([0, inflow_radius]))
        else:
            self.height = np.array([0])
            self.surface.initialize_pool()
        self.mdot_vap = self.mass_flow_vaporization(0)
        self.friction_force = self.surface.friction(np.array([u0]), np.array([self.height[0]]), self.cryogen)
        for t, (r, m, u) in zip(result.t[1:], result.y[:, 1:].T):
            self.height = np.append(self.height, m/(self.cryogen.rho_l*np.pi*r**2))
            self.mdot_vap = np.append(self.mdot_vap, self.mass_flow_vaporization(t))
            self.friction_force = np.append(self.friction_force, self.surface.friction(np.array([u]), np.array([self.height[-1]]), self.cryogen))
            self.surface.update_pool_contact(t, r)
        
    def _dhu_dt(self, t, hu, source_rate, hmin=1e-4):
        '''
        governing equations from Brandeis & Kansa/Verfondern
        
        equation sources:
        https://doi.org/10.1002/fld.1650030404
        https://doi.org/10.1002/fld.1650030405
        https://doi.org/10.1016/j.ijhydene.2007.04.015
        '''
        h, u = np.reshape(hu, (2, -1))
        r = self.pool_radius
        # Approach in Dienhart/Brandeis and Kansa 
        uhalf = (u[:-1] + u[1:])/2
        rhalf = (r[:-1] + r[1:])/2
        u_wind = u[:-1]*(uhalf > 0) + u[1:]*(uhalf < 0) + (u[:-1] + u[1:])/2*(uhalf == 0) # use downwind value depending on sign of u 
        h_wind = h[:-1]*(uhalf > 0) + h[1:]*(uhalf < 0) + (h[:-1] + h[1:])/2*(uhalf == 0) # use downwind value depending on sign of u 
        r_wind = r[:-1]*(uhalf > 0) + r[1:]*(uhalf < 0) + (r[:-1] + r[1:])/2*(uhalf == 0) # use downwind value depending on sign of u 
        
        vaporization_rate = self.mass_flux(t)(r)/(self.cryogen.rho_l) #m/s
        friction_force = self.surface.friction(u, h, self.cryogen, hmin = hmin)
        
        dhdt0 =    source_rate(t)[0] -  vaporization_rate[0] - (u[1]* h[1]*r[1] - u[0]* h[0]*r[0])/(rhalf[0]*(r[1] -  r[0]))
        dhdtlast = source_rate(t)[-1] - vaporization_rate[-1] - (u[-1]*h[-1]*r[-1] - u[-2]*h[-2]*r[-2])/(rhalf[-1]*(r[-1] - r[-2]))
        dhdt = source_rate(t)[1:-1] - vaporization_rate[1:-1] - (uhalf[1:]*h_wind[1:]*r_wind[1:] - uhalf[:-1]*h_wind[:-1]*r_wind[:-1])/(rhalf[1:]-rhalf[:-1])/r[1:-1]
        dhdt = np.append(np.append(dhdt0, dhdt), dhdtlast)

        dudt0 = 0# u[0] is always zero
        dudtlast = 0# solid edge - if open domain is too small, must be expanded    
        dudt = -(uhalf[1:]*u_wind[1:] - uhalf[:-1]*u_wind[:-1])/(2*(rhalf[1:]-rhalf[:-1])) - self.surface.reduction_factor*self._g*(h[2:] - h[:-2])/(r[2:]-r[:-2]) - friction_force[1:-1]
        dudt = np.append(np.append(dudt0, dudt), dudtlast)
        return np.reshape(np.array([dhdt, dudt]), -1)
    
    def solve_shallow(self, mass_flow, inflow_radius, sim_time, 
                      max_radius=20, nr=5000, hmin=1e-4, save_interval=None,
                      atol=1e-5, rtol=1e-4):  
        '''
        solves shallow water equations, as described by Brandeis & Kansa and Verfondern & Dienhart
        see:
        https://doi.org/10.1002/fld.1650030404
        https://doi.org/10.1002/fld.1650030405
        https://doi.org/10.1016/j.ijhydene.2007.04.015
        
        Parameters
        ----------
        mass_flow: function
            function of time describing mass flow, function should return flow rate in [kg/s]
        inflow_radius: float
            radius of inflow_pipe [m]
        sim_time: float
            time to end simulation [s]
        max_radius: float, optional
            radius of total domain [m]
            should be extended if pool reaches this
        nr: int
            number of points to discritize out to max_radius
        hmin: float, optional
            minimum height that is considered to be a pool [m]
        '''
        self.pool_radius = np.linspace(0, max_radius, nr)
        t_eval = None if save_interval == None else np.append(np.arange(0, sim_time, save_interval), sim_time)
        
        if inflow_radius not in self.pool_radius:
            self.pool_radius = np.insert(self.pool_radius, len(self.pool_radius[self.pool_radius < inflow_radius]), inflow_radius)
        inflow = lambda t: np.ones_like(self.pool_radius)*(self.pool_radius<=inflow_radius)*mass_flow(t)/(self.cryogen.rho_l*np.pi*inflow_radius**2) # m/s
        self.surface.initialize_pool(np.array([0, inflow_radius]))
        
        h0, u0 = [np.zeros_like(self.pool_radius) for i in range(2)]
        
        def terminal():
            def term(f):
                f.terminal = True
                return f
            return term
        
        @terminal()
        def update(t, hu, inflow, hmin):
            h, u = np.reshape(hu, (2, -1))
            self.surface.update_pool(t, self.pool_radius, h, hmin)
            terminate = np.all(inflow(t) == 0) and (np.all(h <= hmin) or np.all(self.surface.r_contact == np.array([0])))
            return int(~terminate)
        
        result = solve_ivp(self._dhu_dt, (0, sim_time), 
                           np.reshape(np.array([h0, u0]), -1), 
                           events = (update),
                           args = (inflow, hmin),
                           t_eval = t_eval,
                           atol = atol, rtol = rtol)
        
        self.time = result.t
        self.height, self.velocity = result.y.reshape((2, -1, len(result.t)))
        self.height, self.velocity = self.height.T, self.velocity.T
        self.vaporization_rate, self.friction = [np.zeros_like(self.height) for i in range(2)]
        self.surface.initialize_pool(np.array([0, inflow_radius]))
        for j, (t, h, u) in enumerate(zip(result.t, self.height, self.velocity)):
            self.surface.update_pool(t, self.pool_radius, h, hmin)
            self.vaporization_rate[j] = self.mass_flux(t)(self.pool_radius)/(self.cryogen.rho_l)
            self.friction[j] = self.surface.friction(u, h, self.cryogen, hmin = hmin)
        self.radius = self.pool_radius[np.argmax(self.height <= hmin, axis = 1)]

        self.v_fun = lambda r, t: interpolate.RectBivariateSpline(self.pool_radius, self.time, self.velocity.T)(r, t).T
        self.h_fun = lambda r, t: interpolate.RectBivariateSpline(self.pool_radius, self.time, self.height)(r, t).T
        self.vap_fun = lambda r, t: interpolate.RectBivariateSpline(self.pool_radius, self.time, self.vaporization_rate)(r, t).T
        self.fric_fun = lambda r, t: interpolate.RectBivariateSpline(self.pool_radius, self.time, self.friction)(r, t).T
    
    def generate_animation(self, dt=0.1, rmax=2):
        '''
        Generates an animation of the solution to the shallow water equations.  Requires running .solve_shallow method before execution.
        
        Parameters
        ----------
        dt: float, optional 
            timestep [s]
        rmax: float, optional    
            max radius of animation [m]
            
        Attribute
        -------------------
        animation: HTML object
            can be displayed in interactive python session
        '''
        if 'velocity' not in self.__dict__.keys():
            raise RuntimeError('annimation cannot be generated until solve_shallow method has been executed')
        if len(np.shape(self.velocity)) != 2:
            raise RuntimeError('annimation cannot be generated until solve_shallow method has been executed')
        from matplotlib.pyplot import rc
        rc('animation', html='jshtml')
        from matplotlib.animation import FuncAnimation
        fig, axs = plt.subplots(3,1, sharex = True, figsize = (6, 8))
        uax, hax, vax = axs
        uax.set_ylabel('velocity (m/s)')
        hax.set_ylabel('height (m)')
        vax.set_xlabel('radius (m)')
        vax.set_ylabel('vaporization rate (m/s)')

        uline, = uax.plot(self.pool_radius, self.velocity[0])
        hline, = hax.plot(self.pool_radius, self.height[0])
        vline, = vax.plot(self.pool_radius, self.vaporization_rate[0])
        plt.xlim(0, rmax);
        tvals = np.arange(0, max(self.time)+1e-5, dt)
        velocities, heights, vaporization_rates = [interpolate.interp1d(self.time, qty.T)(tvals).T for qty in          
                                                   [self.velocity, self.height, self.vaporization_rate]]
        hax.set_ylim(-.01*np.amax(heights), 1.01*np.amax(heights))
        uax.set_ylim(-.01*np.amax(velocities), 1.01*np.amax(velocities))
        vax.set_ylim(-.01*np.amax(vaporization_rates[np.isfinite(vaporization_rates)]), 
                     1.01*np.amax(vaporization_rates[np.isfinite(vaporization_rates)]))
        tit = uax.set_title('t=%.2f sec'%0)

        def update(i):
            uline.set_data(self.pool_radius, velocities[i])
            hline.set_data(self.pool_radius, heights[i])
            vline.set_data(self.pool_radius, vaporization_rates[i])
            tit.set_text('t=%.2f sec'%tvals[i])
            return uline, hline, vline, tit

        anim = FuncAnimation(fig, update, frames = range(len(tvals)), interval = dt*1000, 
                             blit = True, cache_frame_data = False)
        self.animation = anim
        plt.close(fig)

    def plot_radius(self,
                    ax=None,
                    title=None,
                    savefig=False,
                    directory=None,
                    filename='cryogen_radius.png'
                    ):
        '''
        Plots the radius as a function of time.  Required to have run one of the .solve methods to generate time and radius arrays.
        '''
        if 'time' not in self.__dict__.keys():
            raise RuntimeError('Plot cannot be generated until solve_engineering, solve_GASP, or solve_shallow method has been executed.')
        if ax is None:
            fig, ax = plt.subplots(1,1)
            ax.set_xlabel('time [s]')
            ax.set_ylabel('radius [m]')
        ax.plot(self.time, self.radius)
        if title is not None:
            ax.set_title(title)
        if savefig:
            output_folder = misc_utils.get_output_folder(directory)
            filepath = os.path.join(output_folder, filename)
            fig.savefig(filepath, bbox_inches='tight')
            plt.close(fig)
            return filepath
        else:
            return fig