.. _sec-physics:

Physics Models
===================

HyRAM+ includes physical models relevant to the behavior, hazards, and
consequences of releases of different
fuels :cite:`HyRAMTRMv1p0`. Some of these models are used in
QRA analyses to determine the consequences of a release, as described in
:ref:`subsection-consequence`, but can also be
run as independent analyses. Jet flames, concentration profiles
for unignited jets/plumes, overpressure from the delayed ignition of a
plume, and indoor accumulation with delayed ignition causing
overpressure can all be analyzed. 

.. _subsection-prop:

Properties of the Fluids
-------------------------------

Several basic property thermochemical relationships are necessary to numerically
simulate the release scenarios. The formulations in this section describe the thermodynamic properties
of unignited and ignited hydrogen, methane, propane, and blends, which
are needed to calculate different aspects of dispersion and
combustion :cite:`HyRAMTRMv4p0`. They are described here in
detail, and then referred to in subsequent
sections :cite:`HyRAMTRMv1p0`.

.. _subsection-EOS:

Equation of State
~~~~~~~~~~~~~~~~~~~~~~~~~~

HyRAM+ utilizes the CoolProp library :cite:`coolprop`,
called through its Python interface to perform several thermodynamic
calculations (the ideal gas equation of state is used in some calculations, as noted elsewhere) :cite:`HyRAMTRMv3p0`. 
The property calculations are based on a Helmholtz energy function, and account for the real gas
behavior at high pressures and at liquid (which can be cryogenic)
temperatures, for liquids, gases, and two-phase mixtures.
CoolProp :cite:`coolprop` can be used to calculate the
properties of hydrogen, methane, propane, air, or other fluids,
including blends. For hydrogen, the relationships and energy functions
are detailed in Leachman et al. :cite:`refprop-H2`, for
methane, in Setzmann and Wagner :cite:`Setzmann1991`, and
for propane, in Lemmon et al. :cite:`Lemmon2009propaneEOS`.
CoolProp handles blends following the work of Kunz et
al. :cite:`Kunz2007, Kunz2012` and Lemmon et
al. :cite:`Lemmon1999mixtures, lemmon2000mixtures, Lemmon2004mixtures`.
The mixing parameters for the fluids available in the front-end of
HyRAM+ are from Kunz et al. :cite:`Kunz2007, Kunz2012`.
These thermodynamic calculations 
are used in mass, momentum, and energy balances in regions close to the
leak point. As an example, the relationships between
pressure, temperature, density, enthalpy, and entropy for hydrogen are plotted
in :numref:`H2EOS_zoomed`, :numref:`H2EOS`, and :numref:`H2EOS_entropy`.  In these figures,
the thick black line shows the liquid/two-phase/vapor boundary, and the black dots mark the triple point and critical points.

.. figure:: ../_static/trm/phys/P-T-phase-H2-unzoomed.png
   :name: H2EOS
   :width: 400px
   
   Hydrogen density as a function of temperature and pressure.

.. figure:: ../_static/trm/phys/P-T-phase-H2-zoomed.png
   :name: H2EOS_zoomed
   :width: 400px
   
   Zoomed view of hydrogen density as a function of temperature and pressure.

.. figure:: ../_static/trm/phys/T-S-phase-H2.png
   :name: H2EOS_entropy
   :width: 400px

   Shading of hydrogen density as a function of entropy and temperature, with iso-contours of pressure and enthalpy.

.. rubric:: Applicability:



The EOS validity ranges are shown in the table below.

.. list-table:: 
   :header-rows: 1

   * - Substance
     - Temperature range
     - Pressure range
     - Reference
   * - Hydrogen
     - 14 K – 1000 K
     - up to 2000 MPa
     - Leachman et al. :cite:`refprop-H2`
   * - Methane
     - 90 K – 620 K
     - up to 1000 MPa
     - Setzmann & Wagner :cite:`Setzmann1991`
   * - Propane
     - 85.5 K – 650 K
     - up to 1000 MPa
     - Lemmon et al. :cite:`Lemmon2009propaneEOS`
   * - | Mixtures 
       | (Blends)
     - | 90 K – 450 K (most accurate)  
       | 60 K – 700 K (extended)
     - | up to 35 MPa (most accurate)  
       | up to 70 MPa (extended)
     - (combined EOS) :cite:`Kunz2012`

.. warning::
   There is no check that the equation of state is being used within
   the stated validation limits. Users should note that HyRAM+ can calculate outputs for
   temperatures and pressures outside the range of validity.

.. _subsection-Combustion:

Combustion
~~~~~~~~~~~~~~~~~~~

HyRAM+ flame calculations are based on the work of Ekoto et
al. :cite:`Ekoto2014` and rely on several underlying
properties of burned fuel, namely the stoichiometric mixture fraction,
:math:`f_s`, the heat of combustion, :math:`\Delta H_c`, along with the
temperature, molecular weight, and density of combustion products for a
given mixture fraction :cite:`HyRAMTRMv3p0`.

.. rubric:: Assumptions:

Combustion is only assumed to occur in expanded fuel at atmospheric
pressure :cite:`HyRAMTRMv3p0`. Because combustion occurs at
ambient pressure, the ideal gas equation is used to calculate the
density of the product mixture (:math:`\rho`) based on the molecular
weight of the mixture (:math:`{\rm MW_{mixture}}`), the temperature
(:math:`T`), and the ideal gas constant (:math:`R`):

.. math::  
   \rho = \frac{P({\rm MW_{mixture}})}{R T}.
   :label: idealgas

These combustion calculations assume that there are no losses, that the
mixture is thermally perfect with the local enthalpy, and the pressure
of the products is the same as the pressure of the
reactants :cite:`HyRAMTRMv3p0`.

.. rubric:: Relationships:

It is assumed that there are fuels and inerts reacting with pure air,
and complete combustion drives the products to water and carbon
dioxide :cite:`HyRAMTRMv5p0`. For each mole of carbon as a
reactant, 1 mole O\ :math:`_2` is needed as a reactant and 1 mole of
CO\ :math:`_2` will be produced. For each mole of hydrogen as a
reactant, 1/4 mole of O\ :math:`_2` is needed as a reactant to produce
1/2 mole of H\ :math:`_2`\ O. For each mole of oxygen in the reactants
(for example, in CO), 1/2 mole less of O\ :math:`_2` is
needed as a reactant. Therefore, the moles of oxygen needed as a
reactant is

.. math:: \nu_{\rm O_2} = n_{\rm C} + \frac{n_{\rm H}}{4} - \frac{n_{\rm O}}{2}
   :label: nO_2
   
\ where :math:`n` is the moles of each species (subscripts C - carbon, H
- hydrogen, O - oxygen) in the fuel. For example, hydrogen
(H\ :math:`_2`) has 2 moles of hydrogen and requires :math:`2/4 = 1/2`
mole of O\ :math:`_2`, methane (CH\ :math:`_4`) has 4 moles of hydrogen
and 1 mole of carbon and requires :math:`1 + 4/4 = 2` moles of
O\ :math:`_2`, and propane (C\ :math:`_3`\ H\ :math:`_8`) has 3 moles of
carbon and 8 moles of hydrogen and therefore requires
:math:`3 + 8/4 = 5` moles of O\ :math:`_2` for complete combustion. For
blends, the moles of carbon, hydrogen, and oxygen are often
non-integers.

During combustion, 242 kJ is released for every mole of gaseous water
produced, and 394 kJ is released for every mole of carbon dioxide
produced :cite:`NISTwebbook`. Therefore, when hydrogen is
the fuel (with an enthalpy of formation of 0 kJ/mol), the heat of combustion is 242 kJ/mol\ :math:`_{\rm H_2}` or
120 MJ/kg\ :math:`_{\rm H_2}` (using the lower heating
value) :cite:`LeesLossPrevention, SFPEHandbook`. For methane
and propane, the enthalpies of formation are 74.8 kJ/mol and 104 kJ/mol, resulting in heats of combustion of 50 MJ/kg and 46.4 MJ/kg,
respectively :cite:`NISTwebbook`. The values can be calculated for other fuels in a similar
manner (and the enthalpy of formation is included as a property for a variety of fuels in the source code). The heat of combustion from a blend is weighted based on the
mass fraction of each reactant in the fuel.

From the moles of oxygen required for complete combustion
(Equation :eq:`nO_2`), the stoichiometric mixture fraction
(:math:`f_s`), which is the same as the mass fraction of fuel, can be
calculated as:

.. math:: f_s = {\rm \frac{MW_{fuel}}{MW_{fuel} + \nu_{O2}(MW_{O_2} + 3.76 MW_{N_2})}}.
   :label: fs

The stoichiometric mixture fractions for hydrogen, methane, and propane
are 0.02852, 0.05519, and 0.06034
respectively :cite:`HyRAMTRMv4p0`. If incomplete combustion
occurs (a mixture fraction other than stoichiometric), there will be
excess air or fuel as a reactant, with the stoichiometry given by

.. math:: \begin{aligned}
       {\rm (fuel)} + \eta \nu_{\rm O_2} \left({\rm O_2 + 3.76N_2}\right) \rightarrow &\max(0, 1-\eta) {\rm (fuel)} \nonumber \\
       & + \frac{n_{\rm H}}{2}\cdot\min(1, \eta) {\rm H_2O} + n_{\rm C}\cdot\min(1, \eta) {\rm CO_2}\nonumber \\ 
       & + \max\left(0, (\eta-1)\nu_{\rm O_2}\right) {\rm O_2} + 3.76 \eta\nu_{\rm O_2}{\rm N_2},
   \end{aligned}
   :label: combustion

where :math:`\eta`, which specifies the moles of air, can vary from 0 to
:math:`\infty` :cite:`HyRAMTRMv4p0`. In this case, the
mixture fraction is equal to

.. math:: f = Y_{\rm fuel} + Y_{\rm H_2O}\frac{{\rm MW}_{\rm fuel}}{{\rm MW}_{\rm H_2O}} + Y_{\rm CO_2}\frac{{\rm MW}_{\rm fuel}}{{\rm MW}_{\rm CO2}},
   :label: mixfrac

where :math:`Y` is the mass fraction of
products :cite:`HyRAMTRMv4p0`. HyRAM+ uses
CoolProp :cite:`coolprop` to calculate the mass fraction
weighted enthalpy (:math:`h`) of the fuel along with the enthalpy of
H\ :math:`_2`\ O, CO\ :math:`_2`, O\ :math:`_2`, and N\ :math:`_2` as a
function of temperature and then solves for the temperature of products
assuming an isenthalpic reaction :cite:`HyRAMTRMv3p0`, i.e.,

.. math::
   \begin{aligned}
       \sum_{i = {\rm fuel, O_2, N_2}}Y_{i, {\rm reac}}h_{i, {\rm reac}}(T_{\rm reac}, P_{\rm reac}) = & 
       \sum_{i = {\rm fuel, O_2, N_2, CO_2, H_2O}}Y_{i, {\rm prod}}h_{i, {\rm prod}}(T_{\rm prod}, P_{\rm prod}) \nonumber \\ & 
       + Y_{\rm H_2O, prod}\frac{\rm MW_{fuel}}{\rm (n_{\rm C}+1)MW_{H_2O}}\Delta H_c.
   \end{aligned} 
   :label:

The calculation of the adiabatic flame temperature (:math:`T_{ad}`) and
density of the products of 298 K, 101,325 Pa pure fuels are shown in
:numref:`combustion_T_rho` :cite:`HyRAMTRMv4p0`.

.. figure:: ../_static/trm/phys/combustion-T-rho.png
   :name: combustion_T_rho

   Temperature and density of products for the combustion of 298 K,
   101,325 Pa fuels as a function of mixture
   fraction :cite:`HyRAMTRMv4p0`.

.. _applicability-1:

.. rubric:: Applicability:

These combustion calculations are applicable in atmospheric pressure
regions where heat losses are
negligible :cite:`HyRAMTRMv3p0`.

.. _subsection-pooling:

Pool Formation
----------------------

There are some common simplified models for pool formation and
vaporization, three of which are included in HyRAM+. 

Engineering
~~~~~~~~~~~~~~~~~~

An engineering model was developed by
Cirrone et al. :cite:`Cirrone2021` for liquid hydrogen where a semi-infinite surface conducts
heat into the liquid, driving vaporization at the same rate to which
the liquid is flowing into the pool. The latent heat of
vaporization, :math:`\Delta H_{vap}`, relates the mass flow rate
:math:`\dot{m}_{\rm H_2}` and the heat transfer, which is limited only
to 1-D conduction from the surface (:math:`q_{cond}`) through the
relationship

.. math:: \dot{m}_{\rm H_2} = \frac{q_{cond}}{\Delta H_{vap}}.
   :label: cont

The 1-dimensional conduction to a semi-infinite surface can be
analytically evaluated to

.. math:: q_{cond} = \pi r_{pool}^2\frac{k\left(T_{surface, \infty} - T_{boil}\right)}{\sqrt{\pi\alpha t}},
   :label: oneDcond

where :math:`r_{pool}` is the radius of the pool, :math:`k` and
:math:`\alpha` are the thermal conductivity and thermal diffusivity,
respectively of the surface, :math:`T_{surface, \infty}` is the
far-field (usually also the initial) temperature of the surface, and
:math:`T_{boil}` is the boiling point of the hydrogen at atmospheric
pressure. Algebraic manipulation results in the pool radius as a
function of time

.. math:: r_{pool} = \sqrt{\frac{\dot{m}_{\rm H_2}\Delta H_{vap}}{k\left(T_{surface, \infty} - T_{boil}\right)}\sqrt{\frac{\alpha t}{\pi}}}.
   :label: engineering_rad

Inspection of this equation shows that the pool will continually grow at
a rate proportional to :math:`t^{1/4}`. This is due to the assumption of
a semi-infinite solid with a constant temperature gradient at the
surface (i.e., the use of Equation :eq:`oneDcond`) and the
lack of other heat loss terms from the liquid fuel.

Gas Accumulation over Spreading Pools (GASP)
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The second means of modeling the pool, colloquially called the Gas Accumulation over Spreading Pools (GASP)
model, is a first-order system of differential equations described by
:cite:`Webber2012`:

.. math:: \frac{dr}{dt} = u 
   :label: gasp1

.. math:: \frac{du}{dt} = \frac{4 g h(1-s)}{r} - F, 
   :label: gasp2

where :math:`r` is the pool radius at time :math:`t`, :math:`u` is the
velocity of the pool front, :math:`g` is acceleration due to gravity,
:math:`h` is the height of the pool (assumed to be uniform), :math:`s`
is a shape factor that can be used to modify for non-solid surfaces (but
is 0 for solid ground), and :math:`F` is the frictional force of
resistance to spreading. The height is related to the pool volume
(assumed to be cylindrical) through the liquid hydrogen density and pool
radius, while enforcing conservation of mass, which is given in
Equation :eq:`cont` to close the system of equations.
Conduction to the surface is calculated via
Equation :eq:`oneDcond`, but the radius of the pool over
time is tracked, with conduction integrated over the differential
conduction annuli as the pool expands. Friction is calculated using the
correlation from :cite:`webber1991source`: the maximum of
laminar (:math:`F_{laminar}`) or turbulent (:math:`F_{turbulent}`)
frictional resistance is assumed where

.. math:: F_{laminar} = 7.59\frac{\nu u}{h^2} 
   :label: laminarfriction

.. math::  F_{turbulent} = 4.49 C_f\frac{u^2}{h}
   :label: turbulentfriction

where :math:`\nu` is the dynamic viscosity of the liquid hydrogen, and
:math:`C_f` is a constant (assumed to be 1.69\ :math:`\times10^{-3}`).
This system of equations is solved using an explicit Runge-Kutta method
of order 8 implemented by SciPy :cite:`2020SciPy-NMeth`.

Shallow water equations
~~~~~~~~~~~~~~~~~~~~~~~~

Finally, the third available means of modeling pool formation uses the
shallow water equations as described by several
authors :cite:`brandeis1983,brandeis1983numerical,verfondern2007`.
The shallow water equations are a coupled set of first order partial
differential equations with both time and radius as independent
variables, where conservation of mass and momentum are written as

.. math:: \frac{\partial (u h)}{\partial t} + \frac{\partial (u r h)}{\partial r} + r(u - w) =0
   :label: shallow1
   
.. math:: \frac{\partial u}{\partial t} + \frac{\partial}{\partial r}\left(\frac{u^2}{2} + g h\right) + \frac{F}{h} = 0,
   :label: shallow2

where :math:`w` is the vaporization velocity of the pool. Similar to the
other models, the vaporization velocity is found by algebraically
solving Eqs. :eq:`cont` and
:eq:`oneDcond`, tracking the annular conduction over
time. To use the ODE solver of SciPy :cite:`2020SciPy-NMeth`, the
domain is discretized in the radial dimension to 5000 points using
upwinding and downwinding schemes suggested by
Brandeis and Kansa :cite:`brandeis1983` before integrating the resulting system
of ordinary differential equations over time using an explicit
Runge-Kutta method of order 8 implemented by
SciPy :cite:`2020SciPy-NMeth`.

Any of these models will output the pool dimensions as a function of time.  It is possible
to select a characteristic time and use the pool dimensions as an oversized, unchoked orifice (:ref:`subsection-orificeflow`), which can be a
source of flow (see :ref:`subsection-developingflow`) into the :ref:`subsection-jet_plume` and :ref:`subsection-Ekotojetflame` models. 

.. _subsection-developingflow:

Developing Flow
----------------------

Several engineering models are used in HyRAM+ to develop boundary
conditions for the integral models of jets/plumes and diffusion
flames :cite:`HyRAMTRMv4p1`. These engineering models
describe the flow through an orifice, how the fluid expands to
atmospheric pressure (if necessary), how the fluid warms to a level that
the equation of state is valid (if necessary), and finally how the flow
develops into the Gaussian profiles that serve as the boundary
conditions to the models described in
:ref:`subsection-jet_plume` and :ref:`subsection-Ekotojetflame`.

.. _subsection-orificeflow:

Orifice Flow
~~~~~~~~~~~~~~~~~~~~~

HyRAM+ assumes that fluid flow is isentropic through an
orifice :cite:`HyRAMTRMv3p0`.
CoolProp :cite:`coolprop` is used to calculate the entropy
(:math:`s_0`) and enthalpy (:math:`h_0`) of the fluid upstream of an
orifice, using the specified pressure and temperature (or phase if a
saturated vapor or saturated liquid is specified).
CoolProp :cite:`coolprop` is then used to calculate the
enthalpy (:math:`h`) and density (:math:`\rho`) of a fluid at a given
pressure with the same entropy as the upstream fluid (:math:`s_0`). For 
isentropic expansion, the stagnation enthalpy is conserved, where

.. math:: \frac{v^2}{2} + h = h_0 
   :label: isenthalpicexpansion

which can be solved for the velocity, :math:`v`, and the mass flux can
be calculated as

.. math:: \dot{m''} = \rho v. 
   :label: massflux

A maximum mass flux is sought between the ambient and upstream
pressures :cite:`TRAVIS201217373, SpicerMiller2018, VENETSANOS201822715`
using a bounded solver :cite:`HyRAMTRMv4p1`. If the maximum
mass flux occurs at atmospheric pressure, the flow is unchoked, while if
the maximum mass flux is at a pressure above atmospheric, the flow is
choked. In the case of choked flow, the velocity through the orifice
will be the speed of sound for the given throat conditions. The choked
flow speed of sound for gases is the same as that calculated by
CoolProp :cite:`coolprop`, but this algorithm also works for
two-phase and liquid flows through the throat, for which the speed of
sound is ill-defined.

.. _unchoked_note:

.. note::
   If the flow is unchoked, HyRAM+ warns the user and suggests specifying 
   the mass flow rate explicitly. If the user provides this mass flow rate, 
   the calculations described above are ignored and the density of the fuel is calculated at ambient pressure and the upstream entropy.
   However, if the flow is choked and the mass flow rate is specified, the calculations described above 
   are used and the user specified mass flow rate is ignored.

Orifices in HyRAM+ are assumed to be circular, characterized by their
diameter, :math:`d`, and a coefficient of discharge,
:math:`C_d` :cite:`HyRAMTRMv1p0`. When the velocity and
density of the fluid at the orifice is known, the mass flow rate is
calculated as:

.. math:: \dot{m} = \frac{\pi}{4} d^2 \dot{m''} C_d = \frac{\pi}{4} d^2 \rho v C_d. 
   :label: massflowrate

.. _subsection-notionalnoz:

Notional Nozzles
~~~~~~~~~~~~~~~~~~~~~~~~~

Notional nozzles are used to calculate the effective diameter, velocity,
and thermodynamic state after the complex shock structure of an
under-expanded jet :cite:`HyRAMTRMv1p0`. In HyRAM+, a
notional nozzle model is used if the pressure at the orifice is above
atmospheric pressure :cite:`HyRAMTRMv3p0`. They are not
necessarily a physical description of the phenomena, but a jet with the
diameter, velocity and state (temperature and atmospheric pressure) of
the notional nozzle would lead to the same dispersion characteristics as
the underexpanded jet. There are five different notional nozzle models
in HyRAM+, with each model conserving mass between flow through the real
orifice and flow through the notional nozzle. This means that

.. math:: \rho_{\rm eff} v_{\rm eff} A_{\rm eff} = \rho_{\rm throat} v_{\rm throat} A_{\rm throat} C_D
   :label: NNmass

where :math:`\rho` is the density, :math:`v` is the velocity, :math:`A`
is the cross-sectional area, :math:`C_D` is the discharge coefficient,
the subscript "throat" denotes the choke point (at the orifice, see
:ref:`subsection-orificeflow`), and the subscript "eff" denotes
effective (after the shock structure and the pressure has returned to
atmospheric).

The default notional nozzle model in HyRAM+ is based on the work of
Yüceil and Ötügen :cite:`Yuceil2002`. In this case, mass
(Equation :eq:`NNmass`), momentum, and energy are
conserved :cite:`HyRAMTRMv3p0`. Conservation of momentum is
written as

.. math::
   :label: NNmomentum

   \rho_{\rm eff} v_{\rm eff}^2 A_{\rm eff} = \rho_{\rm throat} v_{\rm throat}^2 A_{\rm throat} C_D + A_{\rm throat}(P_{\rm throat} - P_{\rm ambient})

where :math:`P` is the pressure. Simultaneous solution of
Equations :eq:`NNmass` and
:eq:`NNmomentum` yields a solution for the velocity
at the notional nozzle

.. math:: v_{\rm eff} = v_{\rm throat} C_D + \frac{P_{\rm throat} - P_{\rm ambient}}{\rho_{\rm throat} v_{\rm throat} C_D}
   :label: veff

and the effective area of the notional nozzle

.. math:: A_{\rm eff} = \frac{\rho_{\rm throat} v_{\rm throat}^2 A_{\rm throat} C_D^2}{\rho_{\rm eff}\left(P_{\rm throat} - P_{\rm ambient} + \rho_{\rm throat} V_{\rm throat}^2 C_D^2\right)}
   :label: NNAeff

The effective area calculation in Equation :eq:`NNAeff`
requires the effective density, which can be calculated using the
conservation of energy (assuming isentropic expansion), where

.. math:: \frac{v_{\rm eff}^2}{2} + h(\rho_{\rm eff}, P_{\rm ambient}) = \frac{v_{\rm throat}^2}{2} + h_{\rm throat}.
   :label: NNenergy

CoolProp :cite:`coolprop` is used to calculate the enthalpy
and Equation :eq:`NNenergy` is iteratively solved to
determine the effective density.

Alternative to using Equation :eq:`NNenergy`, the
second notional nozzle model follows the work of Birch et
al. (1987) :cite:`Birch1987`. In this work, the effective
density is calculated by assuming that the temperature of the notional
nozzle is the same as the temperature of the stagnant gas, or

.. math:: \rho_{\rm eff} = \rho(T_0, P_{\rm ambient})
   :label: Birch2rho

where :math:`T_0` is the temperature of the stagnant gas (storage
temperature) and CoolProp :cite:`coolprop` is used to
calculate the density.

Three other notional nozzle models do not conserve momentum
(Equation :eq:`NNmomentum`), but rather assume that
the notional nozzle velocity is at the speed of sound, as follows. The
third notional nozzle model follows the work of Birch et
al. (1984) :cite:`Birch1984`. For this model, it is assumed
that the temperature at the notional nozzle is the same as temperature
of the stagnant gas, the density (see
Equation :eq:`Birch2rho`) and velocity at the
notional nozzle can be calculated

.. math:: v_{\rm eff} = a(T_0, P_{\rm ambient})
   :label: Birch-v

where :math:`a` is the speed of sound, calculated using
CoolProp :cite:`coolprop`. The conservation of mass,
Equation :eq:`NNmass` along with
Equations :eq:`Birch2rho` and
:eq:`Birch-v`, can be used to specify the notional
nozzle conditions.

Alternatively, Ewan and Moodie :cite:`Ewan1986` use the
assumption that the temperature at the notional nozzle is the same as
the temperature at the throat, or

.. math:: \rho_{\rm eff} = \rho(T_{\rm throat}, P_{\rm ambient})
   :label: EwanMoodierhoeff

.. math:: v_{\rm eff} = a(T_{\rm throat}, P_{\rm ambient}). 
   :label: EwanMoodieVeff
       
Finally, Molkov et al. :cite:`Molkov2009` specify that
mass and energy are conserved between the orifice and the notional
nozzle and that the notional nozzle is at the speed of sound, i.e.,
Equation :eq:`NNmass` along with the simultaneous
solution of the equations,

.. math:: \frac{v_{\rm eff}^2}{2} + h(\rho_{\rm eff}, P_{\rm ambient}) = \frac{v_{\rm throat}^2}{2} + h_{\rm throat}
   :label: MolkovEnergy

.. math:: v_{\rm eff} = a(\rho_{\rm eff}, P_{\rm ambient})
   :label: MolkovVeff

where :math:`h` and :math:`a` are calculated using
CoolProp :cite:`coolprop`.

To summarize, the 5 different notional nozzles available in HyRAM+ solve
the equations :cite:`HyRAMTRMv3p0`:

- (default) Yüceil and Ötügen :cite:`Yuceil2002`:
  Equations :eq:`veff`, :eq:`NNAeff`, and
  :eq:`NNenergy`

- Birch et al. (1987) :cite:`Birch1987`:
  Equations :eq:`veff`, :eq:`NNAeff`, and
  :eq:`Birch2rho`

- Birch et al. (1984) :cite:`Birch1984`:
  Equations :eq:`NNmass`,
  :eq:`Birch2rho`, and :eq:`Birch-v`

- Ewan and Moodie :cite:`Ewan1986`:
  Equations :eq:`NNmass`,
  :eq:`EwanMoodierhoeff`, and
  :eq:`EwanMoodieVeff`

- Molkov et al. :cite:`Molkov2009`:
  Equations :eq:`NNmass`,
  :eq:`MolkovEnergy`, and
  :eq:`MolkovVeff`

.. _subsection-initEntrainHeat:

Initial Entrainment and Heating
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The models in HyRAM+ are valid for hydrogen, methane, propane, and
blends, including saturated vapor and saturated liquid
releases :cite:`HyRAMTRMv4p0`. Specifically for cryogenic
hydrogen, there are challenges calculating properties in regions of the
flow where oxygen and nitrogen from the entrained air would condense due
to the extremely low temperatures, as noted by Houf and
Winters :cite:`Houf2013`. To account for this, conservation
of mass, energy and momentum can be applied until the temperature of the
mixture (still assumed to be a plug-flow) is above a specified
temperature (:math:`T_{min}`). 

.. note:: 
   The default minimum temperature is 0 K, so initial entrainment and heating
   are currently neglected in the GUI implementation and can only be used in
   the Python implementation. 

If the temperature of the notional nozzle (or
at the orifice, if the flow is unchoked) is below :math:`T_{min}`, the
state after initial entrainment and heating is specified as the fuel at
:math:`T_{min}`, and simultaneous solution to the momentum and energy
balances yields the mass fraction of fuel (:math:`Y`) when the mixture
has warmed to :math:`T_{min}`, i.e.,

.. math:: \dot{m}_{\rm out} = \dot{m}_{\rm in} + \frac{1-Y}{Y}\dot{m}_{\rm in}
   :label: massflow_out

.. math:: v_{\rm out} = v_{\rm in}\frac{\dot{m}_{\rm in}}{\dot{m}_{\rm out}}
   :label: velocity_out

.. math:: h_{\rm out} = (1 - Y)h_{\rm air}(T_{min}, P_{\rm ambient}) + Y h_{\rm H_2}(T_{min}, P_{\rm ambient}) +\frac{v_{\rm out}^2}{2} 
   :label: enthalpy_out

.. math:: \dot{m}_{\rm out}h_{\rm out} = \dot{m}_{in}h_{\rm in} + (\dot{m}_{\rm out} - \dot{m}_{\rm in})h_{\rm air}(T_{\rm ambient}, P_{\rm ambient}).
   :label: massdot_h_out
   

Once the mass fraction (:math:`Y`) is known, conservation of mass is
used to yield the diameter of the plug flow at the end of the zone of
initial entrainment and heating,

.. math:: \rho_{\rm out} = \frac{1}{\frac{1-Y}{\rho_{\rm air}(T_{min}, P_{\rm ambient})} + \frac{Y}{\rho_{\rm H_2}(T_{min}, P_{\rm ambient})}}    
   :label: rho_out

.. math:: d_{\rm out} = \sqrt{\frac{\pi \dot{m}_{\rm out}}{4 \rho_{\rm out} v_{\rm out}}} 
   :label: diam_out

and the momentum driven entrainment rate (see
Equation :eq:`entmom`) is used to calculate the length
of this zone,

.. math:: S_{\rm out} = \frac{(1-Y)(\dot{m}_{\rm out} - \dot{m}_{\rm in})}{\rho_{\rm ambient}(T_{\rm ambient}, P_{\rm ambient})E_{mom}}.
   :label: streamline_out

Establishment of a Gaussian Profile
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The flows described in :ref:`subsection-pooling`, :ref:`subsection-orificeflow`,
:ref:`subsection-notionalnoz`, and :ref:`subsection-initEntrainHeat` are
all assumed to be plug flows, where the properties (e.g., velocity,
density) are constant across the entire cross-section of the
flow :cite:`HyRAMTRMv3p0`. However, jets, plumes, or flames
from a pure source are well-known to have Gaussian profiles of their
properties (e.g., velocity, density, mixture fraction) in the downstream
regions :cite:`Ekoto2014, Houf2008`. The final model for
developing flow describes the transition from plug flow to the Gaussian
profile that is used as an input to a one-dimensional system of ordinary
differential equations that describes unignited dispersion or a
diffusion flame (see :ref:`subsection-jet_plume` and
:ref:`subsection-Ekotojetflame`). Following the work of
Winters :cite:`Winters2009`, the centerline velocity of the
Gaussian flow is assumed to be equivalent to the plug flow velocity, the
jet is characterized by a half-width, :math:`B`, where the velocity
drops to half of the center-line value, and a spreading ratio,
:math:`\lambda`, the ratio of density spreading relative to velocity.
The center-line (denoted with a :math:`cl` subscript) mass-fraction is
related to :math:`\lambda` via the relationship,

.. math:: \frac{\lambda^2 + 1}{2 \lambda^2} =  \frac{Y_{cl} - Y_{\rm ambient}}{Y_{\rm plug} - Y_{\rm ambient}}.
   :label: centerline

Then the center-line molecular weight can be calculated,

.. math:: {\rm MW}_{cl} = \frac{1}{Y_{cl}/ {\rm MW_{fuel}} + (1 - Y_{cl})/{\rm MW}_{\rm air}}.
   :label: centerline_MW

The heat capacity of the fluid and ambient air are determined from
CoolProp :cite:`coolprop` and used to calculate the
individual and mixture enthalpies as :math:`h = c_p\cdot T`, where

.. math:: c_{p, {\rm plug}} = c_{p, {\rm fuel}}Y_{\rm plug} + c_{p, {\rm air}}(1-Y_{\rm plug})
   :label: individual_heatcapacity

.. math:: c_{p, cl} = c_{p, {\rm plug}}Y_{cl} + c_{p, {\rm air}}(1-Y_{cl}),
   :label: mixture_heatcapacity

.. math:: \frac{\lambda^2+1}{2\lambda^2} = \frac{h_{cl} - h_{\rm ambient}}{h_{\rm plug} - h_{\rm ambient}}.
   :label: enthalpy

From these equations, the center-line temperature can be calculated, and
the center-line density is calculated using the ideal gas equation of
state, where

.. math:: \rho_{cl} = \frac{{\rm MW}_{cl}P}{RT_{cl}}.
   :label: centerline_density

The length of the developing flow region is a function of the
densimetric Froude number, as described by
Winters :cite:`Winters2009` (see :ref:`note below <developing_flow_length_note>`). 
The densimetric Froude number
and plug flow diameter are based either on the flow from the orifice (as
described in :ref:`subsection-orificeflow`), or on the expanded
orifice (described in :ref:`subsection-notionalnoz`) after
initial entrainment and heating (described in
:ref:`subsection-initEntrainHeat`), if either or both of
those engineering models are applied. The starting point of the
streamline coordinate, :math:`S_0` for the Gas Jet/Plume model
(:ref:`subsection-jet_plume`) or the Jet Flame model
(:ref:`subsection-Ekotojetflame`) is given by

.. math::    \frac{S_0 - S_{\rm out}}{d_{out}} =
        \begin{cases} 
         6.2 & {\rm Fr_{den}}^2\geq 40 \\
         3.9+0.057{\rm Fr_{den}}^2 & 5\leq {\rm Fr_{den}}^2 < 40  \\
         2.075 + 0.425{\rm Fr_{den}}^2 & 1 \leq {\rm Fr_{den}}^2 < 5\\
         0 & 0 \leq {\rm Fr_{den}}^2 < 1
        \end{cases},
   :label: streamline_coordinate

where

.. math:: {\rm Fr_{den}} = \frac{v_{\rm out}}{\sqrt{g d_{\rm out} |\rho_{\infty} - \rho_{\rm out}|/\rho_{\rm out}}}.
   :label: Froude

.. _developing_flow_length_note:

.. note::
   In HyRAM+ versions 5.1 and previous, the developing flow length was fixed at
   :math:`S/d = 6.2`, which was only valid for high densimetric Froude
   numbers

.. _subsection-unignitedreleases:

Unignited Releases
-------------------------

.. _subsection-jet_plume:

Gas Jet/Plume
~~~~~~~~~~~~~~~~~~~~~~

For a jet or plume, HyRAM+ follows the one-dimensional model described
by Houf and Winters :cite:`Houf2013`. While the model only
considers one dimension, this dimension is along the streamline, and the
jet/plume can curve due to buoyancy effects or wind (see :ref:`note below <wind_note>`) :cite:`HyRAMTRMv1p0`. The
reduction in dimension comes from the assumption that the mean profiles
of the velocity (:math:`v`), density (:math:`\rho`), and product of
density and mass fraction (:math:`Y`) of fuel are Gaussian, as

.. math:: v = v_{cl}\exp\left(-\frac{r^2}{B^2}\right)
   :label: gauss_velocity

.. math:: \rho = (\rho_{cl} - \rho_{amb})\exp\left(-\frac{r^2}{\lambda^2B^2}\right) + \rho_{amb}
   :label: gauss_density
   
.. math:: \rho Y = \rho_{cl} Y_{cl}\exp\left(-\frac{r^2}{\lambda^2B^2}\right)
   :label: gauss_density_massfrac_product

where :math:`B` is a characteristic half-width, :math:`\lambda` is the
ratio of density spreading relative to velocity, the subscript
:math:`cl` denotes the centerline, the subscript :math:`amb` denotes
ambient, and :math:`r` is perpendicular to the stream-wise direction.
Gravity acts in the negative :math:`y`-direction, and the plume angle,
:math:`\theta` is relative to the :math:`x`-axis (horizontal), as shown
in :numref:`coordinate_system_sketch`.

.. figure:: ../_static/trm/phys/coordinate_system_sketch.png
   :name: coordinate_system_sketch

   Sketch of plume model coordinates :cite:`HyRAMTRMv1p0`.
   Gravity acts in the negative :math:`y`-direction.

The derivatives of the spatial dimensions are therefore

.. math:: \frac{dx}{dS} = \cos\theta, 
   :label: dx_dS

.. math:: \frac{dy}{dS} = \sin\theta.
   :label: dy_dS

The conservation equations can be written as follows:

.. math:: \text{continuity:} \quad \frac{d}{dS}\int_0^{\infty}(\rho v) 2\pi rdr = \rho_{amb} E, 
   :label: continuity

.. math:: \text{$x$-momentum: } \quad \frac{d}{dS}\int_0^{\infty}\left(\rho v^2\cos\theta\right) 2\pi rdr = v_{wind}\cos(\theta_{wind})\rho_{amb}E, 
   :label: x_momentum

.. math:: \text{$y$-momentum:} \quad \frac{d}{dS}\int_0^{\infty}\left(\rho v^2\sin\theta\right) rdr = \int_0^{\infty}(\rho_{amb} - \rho) g rdr + v_{wind}\sin(\theta_{wind})\rho_{amb}E,
   :label: y_momentum

.. math:: \text{species continuity:} \quad  \frac{d}{dS}\int_0^{\infty}\left(\rho v Y \right)2\pi rdr = 0, 
   :label: species_continuity

.. math:: \text{energy:} \quad \frac{d}{dS}\int_0^{\infty}\rho v \left(h + \frac{v^2}{2} - h_{amb}\right) 2\pi r dr  = 0.
   :label: energy

In these equations, :math:`v_{wind}` is the wind velocity, and :math:`\theta_{wind}` is the angle of the wind relative to horizontal.

.. _wind_note:

.. note::
   In the current implementation, wind acts only in the :math:`x`-:math:`y` plane and the jet is 
   symmetric in the :math:`z`-dimension.

Similar to Houf and Winters :cite:`Houf2013`, HyRAM+ assumes
that :math:`h = c_p T` and the ideal gas equation of state is used for
these ambient pressure mixtures :cite:`HyRAMTRMv3p0`. The
mixture molecular weight, heat capacity, and product of density and
enthalpy all vary with respect to the radial coordinate (due to the fact
that :math:`Y` and :math:`\rho` vary radially, see
Equation :eq:`gauss_density_massfrac_product`) according to the following
expressions:

.. math:: {\rm MW} = \frac{{\rm MW}_{amb}{\rm MW}_{\rm fuel}}{Y({\rm MW}_{amb} - {\rm MW}_{\rm fuel}) + {\rm MW}_{\rm fuel}}, 
   :label: mixture_MW_radial

.. math:: c_p = Y(c_{p, {\rm fuel}} - c_{p, {amb}}) + c_{p, {amb}} , 
   :label: mixture_heatcapacity_radial

.. math:: \rho h = \frac{P}{R}c_p {\rm MW}.
   :label: mixture_density_radial

The Gaussian profiles in
Equations :eq:`gauss_velocity`-:eq:`gauss_density_massfrac_product`
are inputted into the governing equations, and with the exception of the
energy equation, can be integrated
analytically :cite:`HyRAMTRMv3p0`. For the energy equation,
Equation :eq:`energy`, the numeric integration to
infinity is estimated by evaluation to :math:`5B`. This results in a
system of 7 first order differential equations where the independent
variable is :math:`S` and the dependent variables are :math:`v_{cl}`,
:math:`B`, :math:`\rho_{cl}`, :math:`Y_{cl}`, :math:`\theta`, :math:`x`,
and :math:`y`. This system of equations is integrated from the starting
point to the distance desired using an explicit Runge-Kutta method of
order (4)5.

The static entrainment model follows Houf and
Schefer :cite:`Houf2008`, where there is a combination of
momentum and buoyancy driven
entrainment :cite:`HyRAMTRMv1p0`,

.. math:: E_{static} = E_{mom} + E_{buoy},
   :label: static_entrainment

where

.. math:: E_{mom} = 0.282\left(\frac{\pi d_{\rm exp}^2}{4}\frac{\rho_{\rm exp}v_{\rm exp}^2}{\rho_{\infty}}\right)^{1/2},
   :label: entmom

where the "exp" subscript denotes after the notional nozzle and zone of
initial entrainment and heating (if used; see
:ref:`subsection-notionalnoz` and
:ref:`subsection-initEntrainHeat`), and

.. math:: E_{buoy} = \frac{a}{{\rm Fr}_l}(2\pi v_{cl} B)\sin\theta,
   :label: entbuoy

where the local Froude number,

.. math:: {\rm Fr}_l = \frac{v_{cl}^2}{g D(\rho_\infty - \rho_{cl})/\rho_{\rm exit}}. 
   :label: localFroude

In these equations, :math:`a` is empirically determined:

.. math::
   \begin{cases}
           a = 17.313 - 0.116665{\rm Fr_{den}} + 2.0771 \times 10^{-4} {\rm Fr_{den}}^2, & {\rm Fr_{den}} < 268 \\
           a = 0.97, & {\rm Fr_{den}} \geq 268, 
   \end{cases}
   :label: a_constant

with the densimetric Froude number given in
Equation :eq:`Froude`.

As the jet/plume becomes buoyancy-dominated (as opposed to
momentum-dominated), the non-dimensional number

.. math:: \alpha = \frac{E_{static}}{2\pi B v_{cl}} 
   :label: alpha_variable

will increase. When :math:`\alpha` reaches the limiting value of
:math:`\alpha = 0.082`, :math:`\alpha` is held constant and the
static entrainment value becomes:

.. math:: E_{static} = 2\pi \alpha B v_{cl} = 0.164 \pi B v_{cl}. 
   :label: limiting_entrainment

Entrainment due to wind is calculated as

.. math:: E_{wind} = B\left(c_{\perp}\left|v_{wind}\sin(\theta_{plume} - \theta_{wind})\right| + c_{\parallel} \left|v_{wind}\cos(\theta_{plume} - \theta_{wind}) - v_{plume, CL}\right|\right),
   :label: wind_entrainment

which has two empirical coefficients, a proportionality to the component of wind that is parallel to the flow direction, :math:`c_{\parallel}`, and 
a proportionality to the component of the wind that is perpendicular, :math:`c_{\perp}`.

This wind driven entrainment is added to the static entrainment for a total entrainment as

.. math:: E = E_{static} + E_{wind}.
   :label: entrainment

Mole fractions are used in many analyses, which are calculated after
solving the system of equations using the mass fraction and molecular
weight as

.. math:: X = Y\frac{\rm MW}{\rm MW_{\rm fuel}} 
   :label: massfrac_solved

.. _subsection-tankmass:

Tank Mass
~~~~~~~~~~~~~~~~~~

The mass of fuel in a storage container (:math:`m`) is calculated using
the density of the fuel (:math:`\rho`) and fixed volume of the container
(:math:`V`) using
Equation :eq:`tankmass` :cite:`HyRAMTRMv1p1`.
The density of the fuel (:math:`\rho`) is calculated using the specified
temperature and pressure using the CoolProp
library :cite:`coolprop` as described in
:ref:`subsection-EOS`.

.. math:: m = \rho V
   :label: tankmass

.. _subsection-blowdown:

Tank Emptying
~~~~~~~~~~~~~~~~~~~~~~

In the case of a storage tank with a given volume, the transient process
of the tank emptying (blowdown) can also be calculated by
HyRAM+ :cite:`HyRAMTRMv1p1`. In this case, energy and mass
are conserved :cite:`HyRAMTRMv3p0`, following the work of
Hosseini et al. :cite:`Hosseini2012`. The mass flow rate
:math:`\dot{m}` is calculated as described in
:ref:`subsection-orificeflow`, whether the flow is choked or not.
Energy is conserved in the tank volume, where

.. math:: \frac{du}{dt} = \frac{\dot{m}(h - u)+q}{m}, 
   :label: tank_energy_conservation

where :math:`u` and :math:`h` are the specific energy and specific
enthalpy (J/kg), respectively, of the fuel in the tank (calculated using
CoolProp :cite:`coolprop`), :math:`m` is the mass of fuel in
the tank (kg, see :ref:`subsection-tankmass`, and :math:`q` is
the heat flow into the tank (J/s, :math:`q = 0` if adiabatic). This
equation and the equations describing the mass flow rate (which are
functions of the pressure and temperature inside the tank) are
integrated until the mass or pressure in the tank reaches the desired
stopping point (e.g., the tank pressure reaches ambient).

.. _subsection-jet_confined_accumulation:

Accumulation in Confined Areas/Enclosures
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

When a release occurs in an enclosure, a stratified mixture of fuel and
air can accumulate :cite:`HyRAMTRMv1p0`. For hydrogen or
methane, the accumulated mixture will be near the ceiling due to
buoyancy :cite:`HyRAMTRMv4p0`.

The release inside an enclosure can be assumed to come from a tank
with a fixed volume :cite:`HyRAMTRMv3p0`. Therefore, the
flow from the tank follows :ref:`subsection-blowdown`. At each
point in time for the blowdown, the jet/plume is modeled as described in
:ref:`subsection-jet_plume`. The release can also be assumed to
come from a steady-state source.

When these releases occur indoors, the plumes could impinge on a
wall :cite:`HyRAMTRMv1p0`. Currently, should this
impingement happen, the trajectory of the jet/plume is modified such
that the fuel will travel vertically upwards along the wall 
(see :ref:`note below <trajectory_note>`, rather than
in the horizontal direction, with the same features (e.g., half-width,
centerline velocity). 

.. _trajectory_note:

.. note:: 
   Upward deflection when encountering a wall is assumed 
   regardless of the fuel and may be a poor assumption for heavier than air fuels such
   as propane.

Accumulation occurs following the model of Lowesmith et
al. :cite:`Lowesmith2009`, where a layer forms along the
ceiling :cite:`HyRAMTRMv1p0`. Conservation of mass requires
that

.. math:: \frac{dV_l}{dt} = Q_{\rm in} - Q_{\rm out},
   :label: layercont

where :math:`V_l` is the volume of gas in the layer, and :math:`Q` is
the volumetric flow rate, with subscript “in” referring to the flow rate
of fuel and air entrained into the jet at the height of the layer, and
“out” referring to flow out the ventilation. Species conservation
requires that

.. math:: \frac{d(\chi V_l)}{dt} = Q_{\rm leak} - \chi Q_{\rm out}, 
   :label: species_conservation

where :math:`\chi` is the mole or volume fraction of fuel in the layer
and :math:`Q_{\rm leak}` is the leak rate of the fuel. Expanding the
derivative and substituting Equation :eq:`layercont`
yields

.. math:: V_l\frac{d\chi}{dt} = Q_{\rm leak} - \chi Q_{\rm in}. 
   :label: expanded_derivative_Qleak

:math:`Q_{\rm in}` is solved for by modeling a jet/plume within the
enclosure to calculate the jet half-width (:math:`B`) and centerline
velocity (:math:`v_{cl}`), as described in
:ref:`subsection-jet_plume` at the height of the bottom of the
layer. The volumetric flow rate (:math:`Q_{\rm in}`) is calculated as:

.. math:: Q_{\rm in} = \pi B^2 v_{cl}. 
   :label: volumetricflowrate

Flows out of the enclosure are driven by buoyancy, and potentially wind
or a fan. Buoyancy driven flow is calculated as

.. math:: Q_b = C_d A_v\sqrt{g' H_l}, 
   :label: buoyancy_driven_flow

where :math:`C_d` is a coefficient of discharge, :math:`A_v` is the area
of the upper (outlet) vent, :math:`H_l` is the height of the layer
(between the bottom of the layer and the center-point of the outlet
vent), and :math:`g'` is reduced gravity:

.. math:: g' = g \frac{\rho_{\rm air} - \rho_l}{\rho_{\rm air}}, 
   :label:  reduced_gravity

where :math:`g` is the gravitational constant, :math:`\rho_l` is the
density of the layer, and :math:`\rho_{\rm air}` is the density of air
(at the temperature and pressure of the enclosure). The density in the
layer (:math:`\rho_l`) is calculated from the density of air
(:math:`\rho_{\rm air}`) and the density of the fuel
(:math:`\rho_{{\rm C}_{n}{\rm H}_{2n+2}}`), both at the temperature and
pressure of the enclosure, as:

.. math:: \rho_l = \chi \rho_{{\rm C}_{n}{\rm H}_{2n+2}} + (1 - \chi)\rho_{\rm air}. 
   :label: layerdensity

Wind (or mechanical ventilation) is assumed to drive the flow at a rate
of:

.. math:: Q_w = \frac{C_d A_v U_w}{\sqrt{2}} = \frac{C_d Q_{\rm vent}}{\sqrt{2}}, 
   :label: windrate

where :math:`C_d` is a coefficient of discharge, :math:`A_v` is the area
of the lower (inlet) vent, :math:`U_w` is the velocity of the wind (or
mechanical ventilation) through the lower (inlet) vent, and
:math:`Q_{\rm vent}` is the volumetric flow rate through the lower
(inlet) vent (:math:`Q_{\rm vent} = A_v U_w`). Note that
:math:`Q_{\rm vent}` is a user input.

The total flow out of the enclosure, accounting for buoyancy driven flow
and flow from the vent, is calculated as

.. math:: Q_{\rm out} = Q_{\rm leak} + \sqrt{Q_b^2 + Q_w^2}. 
   :label: totalflow

Ignited Releases
-----------------------

.. _subsection-flamecorrelations:

Flame Correlations
~~~~~~~~~~~~~~~~~~~~~~~~~~~

As noted by Houf and Schefer :cite:`Houf2007`, a
non-dimensional flame length, defined as

.. math:: L^* = \frac{L_{\rm vis} f_s}{d_j\sqrt{\rho_j/\rho_{amb}}}
   :label: Lstardef

collapses onto a single curve for a range of fuels (hydrogen, methane,
and propane), where :math:`L_{\rm vis}` is the visible flame length
(from the orifice, including any liftoff distance), :math:`f_s` is the
mass fraction of fuel in a stoichiometric mixture of fuel and air
(Equation :eq:`fs`), and :math:`d_j`, :math:`\rho_j`, and
:math:`\rho_{amb}` are the orifice diameter, density of fuel at the
orifice, and density of air,
respectively :cite:`HyRAMTRMv3p0`. It is assumed that this
curve will also be valid for blends :cite:`HyRAMTRMv5p0`.
The curve is given by

.. math:: L^* =
         \begin{cases}
         \frac{13.5 {\rm Fr}_f^{2/5}}{(1 + 0.07 {\rm Fr}_f^2)^{1/5}}, &{\rm Fr}_f < 5, \\
         23, &{\rm Fr}_f > 5,
         \end{cases}
   :label: Lstarcorrelation
   
which is a function of the flame Froude number (Fr\ :math:`_f`), which
is the ratio of inertial (momentum) to buoyancy forces :cite:`HyRAMTRMv3p0`. The flame Froude number is
defined as

.. math:: {\rm Fr}_f = \frac{u_j f_s^{3/2}}{\sqrt{g d_j (T_{\rm ad} - T_{amb}) / T_{amb} \sqrt{\rho_j/\rho_{amb}}}}, 
   :label: flameFroude

where :math:`g` is the gravitational constant, :math:`u_j` is the
velocity of the jet at the orifice, :math:`T_{\rm ad}` is the adiabatic
flame temperature (for a stoichiometric mixture, see
:ref:`subsection-Combustion`), and :math:`T_{amb}` is the
ambient temperature. The flame width is constant at
:math:`W_f = 0.17 L_{\rm vis}` :cite:`HyRAMTRMv1p0, TURNS1991319, schefer2006spatial`.

The total emitted radiative power from a flame, :math:`S_{\rm rad}`, is
related to the total energy in the flame by the radiant
fraction :cite:`HyRAMTRMv1p0`,

.. math:: S_{\rm rad} = X_{\rm rad} \dot m_{\rm fuel}\Delta H_c,
   :label: Srad

where :math:`X_{\rm rad}` is the radiant fraction,
:math:`\dot m_{\rm fuel}` is the mass flow rate of fuel, and
:math:`\Delta H_c` is the heat of combustion (120 MJ/kg for hydrogen, 50
MJ/kg for methane, and 46.4 MJ/kg for
propane :cite:`LeesLossPrevention, SFPEHandbook`). The
radiant fraction (:math:`X_{\rm rad}`) varies with the flame residence
time (:math:`\tau_f`); the relationship is :cite:`Panda2016`

.. math:: X_{\rm rad} = {9.45} \times 10^{-4} (\tau_f a_pT_{\rm ad}^4)^{0.47},
   :label: radiant_fraction

where :math:`a_p` is the Planck-mean absorption coefficient for an
optically thin flame. To calculate the absorption coefficient, the
absorption coefficients of H\ :math:`_2`\ O and CO\ :math:`_2` are
calculated at the adiabatic flame temperature from correlations given by
Chmielewski and Gieras :cite:`chmielewski2015`. The total
Planck-mean absorption coefficient is calculated by averaging the
absorption coefficient for all of the products of combustion (only
H\ :math:`_2`\ O and CO\ :math:`_2` are radiatively active), weighted by
the stoichiometric mole fractions of the products. This results in
absorption coefficients similar to those reported by Molina et
al. :cite:`Molina2007` (approximately 0.2 for a hydrogen
flame and 0.5 for a methane flame).

The flame residence time can be calculated as

.. math:: \tau_f = \frac{\pi \rho_f W_f^2 L_{\rm vis} f_s}{12\dot m_{\rm fuel}},
   :label: restime

where :math:`\rho_f` is the flame
density :cite:`HyRAMTRMv1p0`. The flame density is
calculated as the density at the adiabatic flame temperature:

.. math:: \rho_f = \frac{p_{amb} W_{\rm mix}}{R T_{\rm ad}},
   :label: flame_density

where :math:`p_{amb}` is the ambient pressure, :math:`W_{\rm mix}` is
the mean molecular weight of the stoichiometric products of combustion
in air, and :math:`R` is the universal gas constant.

The transmissivity, which can reduce the radiated heat flux, is
calculated to account for the absorption from water vapor and
CO\ :math:`_2` :cite:`HyRAMTRMv1p0`, using a correlation
from Wayne :cite:`Wayne1991`:

.. math:: \begin{aligned}
         \tau =1.006 & - 0.001171\left(\log_{10}X_{\rm H_2O}\right) - 0.02368 \left(\log_{10}X_{\rm H_2O}\right)^2 \\ 
         &- 0.03188 \left(\log_{10}X_{\rm CO_2}\right) + 0.001164 \left(\log_{10}X_{\rm CO_2}\right)^2,
         \end{aligned}
   :label: transmissivity

where :math:`X_{\rm H_2O}` and :math:`X_{\rm CO_2}` is proportional to
the amount of water vapor or CO\ :math:`_2` in the path (dimensionless).
These values are calculated by:

.. math:: X_{\rm CO_2} = L \cdot \frac{273}{T} \cdot \frac{c_{\rm CO_2}}{335}, 
   :label: X_CO2

.. math:: X_{\rm H_2O} = R_H \cdot L \cdot S_{\rm mm} \cdot \frac{2.88651 \times 10^{2}}{T}. 
   :label: X_H2O

In these relationships, :math:`L` is the path length (m) through which
the radiative light must travel, :math:`T` is the ambient temperature
(K), :math:`c_{\rm CO_2}` is the concentration of CO\ :math:`_2` in the
atmosphere (ppm, assumed to be 400 ppm), :math:`R_H` is the fractional
relative humidity (ranges from 0–1), and :math:`S_{\rm mm}` is the
saturated water vapor pressure (mm Hg), estimated by the relationship:

.. math:: S_{\rm mm} = \exp \left( 10.386 - \frac{5132}{T} \right). 
   :label: saturated_water_vapor_pressure

.. _subsection-Ekotojetflame:

Jet Flame with Buoyancy Correction
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

A similar model to the jet/plume model described in
:ref:`subsection-jet_plume` is also used to describe a
flame :cite:`HyRAMTRMv1p0`. The model is described by Ekoto
et al. :cite:`Ekoto2014`. The major difference between the
jet/plume model and the flame model is that rather than the mole
fraction, the mixture fraction, shown in
Equation :eq:`mixfrac`, is a conserved scalar. Similar
assumptions are made for Gaussian profiles of the velocity and mixture
fraction:

.. math:: v = v_{cl}\exp\left(-\frac{r^2}{B^2}\right), 
   :label: vComb

.. math:: f = f_{cl}\exp\left(-\frac{r^2}{\lambda^2B^2}\right), 
   :label: mixfracrad

with the conservation equations written as

.. math:: \text{$x$-centerline:} \quad \frac{dx}{dS} = \cos\theta, 
   :label: x_centerline_flame

.. math:: \text{$y$-centerline:} \quad \frac{dy}{dS} = \sin\theta, 
   :label: y_centerline_flame

.. math:: \text{continuity:} \quad \frac{d}{dS}2\pi\int_0^{\infty}\rho v r dr = \rho_{amb} E,
   :label: continuity_flame

.. math:: \text{$x$-momentum: } \quad \frac{d}{dS}{2\pi}\int_0^{\infty}\rho v^2\cos\theta r dr = \rho_{amb} E v_{\rm wind}\cos(\theta_{wind}), 
   :label: x_momentum_flame

.. math:: \text{$y$-momentum:} \quad \frac{d}{dS}{2\pi}\int_0^{\infty}\rho v^2\sin\theta r dr = {2\pi}\int_0^{\infty}(\rho_{amb} - \rho) g r dr + \rho_{amb} E v_{\rm wind}\sin(\theta_{wind}), 
   :label: y_momentum_flame

.. math:: \text{mixture fraction:} \quad \frac{d}{dS}{2\pi}\int_0^{\infty}\rho V f r dr = 0. 
   :label: mixture_fraction_flame


.. note::
   Energy conservation is not included in this formulation, but
   rather the mixture is assumed to be thermally
   perfect :cite:`HyRAMTRMv1p0`, with combustion calculations
   shown in :ref:`subsection-Combustion`. These calculations
   assume that the mixture is always in equilibrium (neglecting
   heat-losses), which results in a calculation of flame temperature and
   density as functions of mixture fraction similar to
   :numref:`combustion_T_rho` (with slight variations depending
   on the reactant temperature).

Equation :eq:`x_momentum_flame` does not explicitly set
the right-hand side of the :math:`x`-momentum equation to 0, as is done
in the unignited jet/plume model
(Equation :eq:`x_momentum`) :cite:`HyRAMTRMv4p1`.
While the GUI version of HyRAM+ sets :math:`v_{\rm wind}=0`, the Python
backend enables specification of a cross-wind velocity,
:math:`v_{\rm wind}`. The Gaussian profiles in
Equations :eq:`vComb` and
:eq:`mixfracrad` are numerically evaluated out to
:math:`5B` (an estimate of :math:`\infty`), along with the radial
profiles of the density (based on the mixture fraction), which can
be plugged into
Equations :eq:`x_centerline_flame`-:eq:`mixture_fraction_flame`
and numerically integrated. This results in a system of six first order
differential equations where the independent variable is :math:`S` and
the dependent variables are :math:`v_{cl}`, :math:`B`, :math:`\theta`,
:math:`f_{cl}`, :math:`x`, and :math:`y`. This system of equations is
integrated from the starting point to the distance desired using the
LSODA algorithm from the scipy.integrate
sub-package :cite:`2020SciPy-NMeth`. By default, the
integration distance is twice the visible flame length, calculated using the
correlations in Equations :eq:`Lstardef` and
:eq:`Lstarcorrelation`.

Similar to the nonreacting jet, entrainment in the jet flame is modeled
as the sum of momentum, buoyancy and wind contributions
(Equation :eq:`entrainment`) :cite:`HyRAMTRMv1p0`.
However, the contributions have modified empirical parameters and
calculation methods. The momentum driven entrainment is calculated as

.. math:: E_{mom} = 0.0342\left(\frac{\pi d_{\rm exp}^2}{4}\frac{\rho_{\rm exp}v_{\rm exp}^2}{\rho_{\infty}}\right)^{1/2}
   :label: entmom_flame

and buoyancy driven entrainment is calculated as

.. math:: E_{buoy} = 2\pi\alpha_{buoy}g\sin\theta\frac{\int_0^\infty(\rho_{amb} - \rho)dr}{B v_{cl}\rho_{exit}}
   :label: Ebuoy_flame

where
:math:`\alpha_{buoy} = 5.75 \times 10^{-4}` :cite:`Ekoto2014`.

Wind driven entrainment is given in Equation :eq:`wind_entrainment`, although :math:`c_{\parallel}` and :math:`c_{\perp}` 
can be assigned different values from the unignited model.

.. _subsection-flame_rad:

Radiation From a Curved Flame
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The radiative heat flux from the buoyancy corrected, curved flame is
calculated by a weighted multi-source
model :cite:`HyRAMTRMv1p0`, similar to that described by
Hankinson and Lowesmith :cite:`Hankinson2012`. The heat flux
at a point along the flame is calculated as

.. math:: q = \tau S_{\rm rad}\frac{V_F}{A_f},
   :label: heat_flux_flame

where :math:`S_{\rm rad}` is calculated according to
Equations :eq:`Srad`-:eq:`restime`,
:math:`V_F` is the view-factor, proportional to the heat flux
transmitted to the observer, :math:`\tau` is the transmissivity,
calculated by Equation :eq:`transmissivity`, and
:math:`A_f` is the surface area of the flame. Contributions to the total
heat flux are broken up into many (:math:`N`, generally 50) points along
the length of the curved flame, and the weighted average proceeds as

.. math:: \tau\frac{V_F}{A_f} = \sum_{i = 1}^N\frac{w_i\cos\beta_i}{4\pi D_i^2} \tau_i,
   :label: transmissivity_weighted_average

where the emitter strength weighting parameter is

.. math:: w_i = 
         \begin{cases}
         i w_1 & i \leq 0.75 N \\
         \left[ n - \frac{n-1}{N - n-1}(i - (n + 1))\right]w_1 & i > 0.75N,
         \end{cases}
   :label: emitter_strength

with the constraint that :math:`1 \leq n \leq N` and
:math:`\sum_{i = 1}^N w_i = 1`. In these equations, :math:`D` and
:math:`\beta` are the distance and angle, respectively between the
observer and unit normal to the point emitter.

.. _subsection-enclosureOPmodel:

Overpressure in Enclosures
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If a confined mixture ignites, significant overpressures can develop
within the enclosure or confinement
area :cite:`HyRAMTRMv1p0`. Overpressure is calculated
assuming that the cause of overpressure is the volume change on
combustion pressurizing the enclosure. Within HyRAM+, the models
described in :ref:`subsection-jet_confined_accumulation` are used
to calculate the volume of fuel within the layer and entire enclosure.
It is assumed that all of the fuel within the flammability limits (in
both the jet/plume and the accumulated layer) reacts, and the
overpressure is calculated, following Bauwens and
Dorofeev :cite:`Bauwens2014` as

.. math:: \Delta p = p_0 \left( \left[ \left( \frac{V_T + V_{\rm fuel}}{V_T} \right) \left( \frac{V_T + V_{\rm stoich} (\sigma - 1)}{V_T} \right) \right]^\gamma - 1 \right),
   :label: bauwens_dorofeev_overp

where :math:`p_0` is the initial pressure, :math:`V_T` is the total
volume of the enclosure, :math:`V_{\rm fuel}` is the expanded volume of
pure fuel following the release, :math:`V_{\rm stoich}` is the volume of
a stoichiometric mixture of the consumed fuel, :math:`\sigma` is the
expansion ratio of a stoichiometric fuel-air mixture, and :math:`\gamma`
is the specific heat ratio of air. The expanded volume is given by
:math:`V_{\rm fuel} = m_{\rm fuel}/\rho_{\rm fuel}` where
:math:`m_{\rm fuel}` is the mass of fuel consumed and
:math:`\rho_{\rm fuel}` is the density of the fuel at ambient
conditions. :math:`V_{\rm stoich}` is :math:`V_{\rm fuel}` divided by
the stoichiometric mole fraction of fuel.

.. _subsection-unconfinedOPmodel:

Unconfined Overpressure
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

If an unconfined mixture ignites after a release has been flowing for
some time, an overpressure can be observed as the initial mixture
burns :cite:`HyRAMTRMv4p0`. In this context, the
overpressure is defined as the pressure above ambient. HyRAM+ has
four different methods for calculating the overpressure, each of
which requires the calculations from an unconfined and unignited
jet/plume as described in :ref:`subsection-jet_plume`. Each
method calculates an overpressure and possibly impulse as a function of
distance, :math:`R`. The origin for the overpressure/impulse (distance
from which :math:`R` is measured) is the point at which the fuel
concentration is assumed to be halfway between the lower and upper
flammability limits along the jet streamline. This is assumed to be a
reasonable origin location, given the overpressure blast wave will
originate from the flammable mixture (and is roughly consistent with the suggested ignition
concentration by Jallais et al. :cite:`Jallais2018` for hydrogen).

.. note::
   Although four overpressure models are described below and available via the Python interface, 
   currently only the BST, TNT, and Bauwens models are
   accessible from the graphical user interface.

Baker-Strehlow-Tang (BST) Model
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

The Baker-Strehlow-Tang (BST) model is based on blast curves that relate
overpressure and impulse to the Mach flame
speed :cite:`TNTmodel2010`. The flammable mass of fuel
within the unignited jet/plume (:math:`m_{flam}`) is first found by
volumetrically integrating the product of the mass fraction (:math:`Y`)
and density (:math:`\rho`) of the jet/plume that is within the
flammability limits (:math:`Y_{\rm LFL}`, :math:`Y_{\rm UFL}`) along the
entire length of the jet/plume streamline coordinate
(:math:`S`) :cite:`HyRAMTRMv4p0`, or

.. math:: m_{\rm flam} = \int_{S = 0}^{S = \infty}\left(\int_{r_{Y = Y_{\rm UFL}}}^{r_{Y=Y_{\rm LFL}}}\rho Y 2\pi r dr\right)dS .
   :label: flame_mass

The energy within the unignited flammable mixture (:math:`E_{\rm flam}`)
is related to the flammable mass through the relationship

.. math:: E_{\rm flam} = k_{\rm reflection} m_{\rm flam} \Delta H_c 
   :label: flame_energy

where :math:`k_{\rm reflection}` is a ground reflection factor (assumed
to be 2) and :math:`\Delta H_c` is the heat of combustion of the
fuel :cite:`TNTmodel2010`. The scaled distance is related to
the energy through the relationship :cite:`TNTmodel2010`

.. math:: R^*_{\rm BST} = \frac{R}{(E_{\rm flam}/P_{\rm ambient})^{1/3}}.
   :label: flame_energy_distance

The scaled overpressure and impulse are related to the scaled distance,
based on the Mach flame speed, as shown in
:numref:`BST_P_I` :cite:`TNTmodel2010`. The
Mach flame speed selection is an important choice for BST model results,
and can depend on the fuel being combusted, confinement and congestion
of the flammable mixture, and other
factors :cite:`TNTmodel2010`. The default value in HyRAM+
for the Mach flame speed is 0.35 (see :ref:`note below <flame_speed_note>`), 
based on overpressure observations for
unconfined releases of hydrogen :cite:`Jallais2018`;
this value can be changed by the user.

.. _flame_speed_note:

.. note::
   The default Mach flame speed value was 5.2 for HyRAM+ versions 4.0
   and 4.1, which is used for detonations; however for later versions of HyRAM+, 
   the default Mach flame speed of 0.35, which agrees with  experimental observations of 
   unconfined deflagrations was deemed more appropriate 
   for greater accuracy and applicability.

.. figure:: ../_static/trm/phys/BST_P_I.png
   :name: BST_P_I

   Mapping of scaled distance to scaled overpressure (left) and scaled
   impulse (right) for the BST unconfined overpressure
   model :cite:`HyRAMTRMv4p1`.

The scaled overpressure (:math:`P^*`) is the peak overpressure
(:math:`P_s`) relative to ambient pressure (:math:`P_{\rm ambient}`),

.. math:: P^* = P_s / P_{\rm ambient},
   :label: scaled-overp

and the impulse (:math:`I`) is scaled by the flammable energy
(:math:`E_{\rm flam}`), ambient pressure (:math:`P_{\rm ambient}`), and
speed of sound for air (:math:`a_{\rm air} = 340` m/s) as

.. math:: I^*_{\rm BST} = \frac{I a_{\rm air}}{(E_{\rm flam} P_{\rm ambient}^2)^{1/3}}. 
   :label: impulse_BST

Jallais Model
^^^^^^^^^^^^^
.. note::
   Currently the Jallais model is not accessible from the graphical user
   interface, but can be used from the Python package.

The Jallais model is based on the work of Jallais et
al. :cite:`Jallais2018`. As implemented in HyRAM+, this
model is based on the BST model above but with a few modifications. For
calculating the flammable mass (see
Equation :eq:`flame_mass`), the Jallais model uses
flammability limits of 10–75 vol-% hydrogen in air rather than the full
flammability range for hydrogen of
4-75 vol-% :cite:`Jallais2018`. The Jallais model calculates the
flame speed (:math:`v_f`) for use in the BST model based on the mass
flow rate (:math:`\dot{m}`) of the leak, as per
Equation :eq:`JallaisMachFlameSpeeds`.

.. math:: 
       v_f =
       \begin{cases}
           100~{\rm m/s} & \dot{m} < 0.5~{\rm kg/s} \\
           140~{\rm m/s} & 0.5~{\rm kg/s} < \dot{m} < 1~{\rm kg/s} \\
           240~{\rm m/s} & 1~{\rm kg/s} < \dot{m} < 10~{\rm kg/s}
       \end{cases} 
   :label: JallaisMachFlameSpeeds

The flame speed (:math:`v_f`) is then used to calculate the Mach flame
speed (:math:`M_f`) for the BST method using the speed of sound in air
(:math:`a_{\rm air}`) in
Equation :eq:`MachFlameSpeed`.

.. math:: M_f = \frac{v_f}{a_{\rm air}}
   :label: MachFlameSpeed

The calculated Mach flame speed (:math:`M_f`) is then used to select the
closest (based on absolute value) Mach flame speed curve (see
:numref:`BST_P_I`) for use in the BST method.

As these modifications to the BST method were done specifically for
hydrogen, this model is only valid for hydrogen.


TNT Equivalence Model
^^^^^^^^^^^^^^^^^^^^^

The TNT equivalence method is based on calculating the mass of TNT that
is equivalent to the energy as the fuel being
combusted :cite:`TNTmodel2010`. The flammable mass of fuel
within the jet/plume (:math:`m_{flam}`) is found by volumetrically
integrating the product of the mass fraction and density of the
jet/plume that is within the flammability limits (see
Equation :eq:`flame_mass`) :cite:`HyRAMTRMv4p0`.
The flammable mass is scaled by an equivalence factor
(:math:`F_{equiv}`, 3% by default :cite:`TNTmodel2010`, and
the equivalent mass of TNT (:math:`m_{TNT_{equiv}}`) is calculated as

.. math:: m_{\rm TNT_{\rm equiv}} = F_{\rm equiv} \frac{m_{\rm flam} \Delta H_c}{\Delta H_{c, {\rm TNT}}},
   :label: TNTequivmass

where :math:`\Delta H_{c, {\rm TNT}} = 4.68` MJ/kg is the equivalent
specific blast energy of TNT [*]_. The scaled distance
(:math:`R^*_{\rm TNT}`) is related to the equivalent mass of TNT
(:math:`m_{\rm TNT_{\rm equiv}}`) through the relationship

.. math:: R^*_{\rm TNT} = \frac{R}{m_{\rm TNT_{\rm equiv}}^{1/3}}, 
   :label: scaled_distance_TNT

and the scaled overpressure (:math:`P^*`) and scaled impulse
(:math:`I^*_{\rm TNT}`) resulting from combustion are related to the
scaled distance as shown by :numref:`TNT_P_I`.

.. figure:: ../_static/trm/phys/TNT_P_I.png
   :name: TNT_P_I

   Mapping of scaled distance to scaled overpressure (left) and scaled
   impulse (right) for the TNT equivalence unconfined overpressure
   model :cite:`HyRAMTRMv4p1`.

The scaled overpressure (:math:`P^*`) is the overpressure (:math:`P_s`)
relative to ambient pressure (see
Equation :eq:`scaled-overp`), and the impulse
(:math:`I`) is scaled by the third root of the TNT mass
(:math:`m_{\rm TNT_{\rm equiv}}`), or

.. math:: I^*_{\rm TNT} = \frac{I}{m_{\rm TNT_{\rm equiv}}^{1/3}}. 
   :label: scaled_impulse_TNT

.. [*]
   Previous versions of HyRAM+ (e.g., :cite:`HyRAMTRMv4p1`)
   had a separate Engineering Toolkit calculation that used a slightly
   different value for the TNT blast energy.

Bauwens Method
^^^^^^^^^^^^^^

The Bauwens method for unconfined overpressure calculation is based on
the work of Bauwens and
Dorofeev :cite:`Bauwens2020, Bauwens2019`. In this method,
the detonable mass within the unconfined jet/plume is calculated and
the overpressure is based on detonation of that mass of
fuel :cite:`HyRAMTRMv4p0`. Due to the dependence of this
model on detonation cell size, it has not been updated to work with
mixtures/blends yet :cite:`HyRAMTRMv5p0`.

The detonation cell size (:math:`\lambda_{det}`) is calculated at each
point in the jet/plume, based on equivalence ratio (:math:`\phi`) and
fits to data from the detonation
database :cite:`DetonationDatabase`. The fits to the data
are based on a polynomial fit in log-log
space :cite:`HyRAMTRMv4p1`:

.. math:: \ln \lambda_{det} = a + b \ln \phi + c (\ln \phi)^2 + d (\ln \phi)^3 + e (\ln \phi)^4, 
   :label: polynomial_fit_Bauwens

where the parameters :math:`a`–:math:`e` are given in
:numref:`tab-DetonationCellSizeParameters`. The equivalence ratio
(:math:`\phi`) is calculated from the mole fraction field (:math:`X`,
see :ref:`subsection-jet_plume`) and the stoichiometric fuel to
air ratio (:math:`{\rm FAR}_s`) as

.. math:: \phi = \frac{X/(1-X)}{{\rm FAR}_s} 
   :label: equivalence_ratio_Bauwens

where

.. math:: {\rm FAR}_s = \frac{1}{4.76\frac{1+3n_C}{2}}, 
   :label: FAR_Bauwens

where :math:`n_C` is the number of carbon atoms in the fuel.

.. table:: Detonation cell size fitted parameters
   :name: tab-DetonationCellSizeParameters

   +------------------------------+---------------+---------------+---------------+---------------+---------------+
   | **Fuel**                     |    **a**      |     **b**     |    **c**      |    **d**      |    **e**      |
   +==============================+===============+===============+===============+===============+===============+
   | H\ :math:`_2`                | 2.94771698    | -0.16536739   | 2.2608031     | -1.18064551   | 0.45823461    |
   +------------------------------+---------------+---------------+---------------+---------------+---------------+
   | CH\ :math:`_4`               | 5.768321      | 1.13938677    | 113.36802963  | 0             | 0             |
   +------------------------------+---------------+---------------+---------------+---------------+---------------+
   | C\ :math:`_3`\ H\ :math:`_8` | 4.44856885    | -0.73108257   | 5.50526263    | 0             | 0             |
   +------------------------------+---------------+---------------+---------------+---------------+---------------+

The fits and data for different fuels are shown in
:numref:`detonation_cell_size`.

.. figure:: ../_static/trm/phys/detonation_cell_size.png
   :name: detonation_cell_size
   
   Detonation cell size data (points) from the detonation
   database :cite:`DetonationDatabase` and fits to the data
   (lines) on a linear (left) and logarithmic (right)
   scale :cite:`HyRAMTRMv4p1`.

Once the detonation cell size is calculated, the gradient in the radial
direction of the detonation cell size (:math:`d\lambda_{det}/dr`) is
found numerically :cite:`HyRAMTRMv4p0`. In addition, the
number of cells that fit within the layer (:math:`n_{\lambda_{det}}`) is
numerically calculated as

.. math:: n_{\lambda_{det}} = \int_0^r \frac{dr}{\lambda_{det}(r)}. 
   :label: num_cells_Bauwens

Detonations are presumed to propagate in areas that are within the
flammability limits, with a detonation cell size gradient less than 0.1
(:math:`d\lambda_{det}/dr` < 0.1), and where there are at least five
cells within the layer (:math:`n_{\lambda_{det}} \geq 5`). The mass of
fuel within the jet/plume that meets these constraints is calculated as
the detonable mass (:math:`m_{\rm det}`). In equation form,

.. math:: m_{\rm det} = \int_{S = 0}^{\infty}\left(\int_{r=0}^{\infty}\rho Y 2\pi r dr\right) dS,~~~~~{\rm where}~Y_{\rm lean}\leq Y\leq Y_{\rm rich},~d\lambda_{det}/dr < 0.1,~{\rm and~}n_{\lambda_{det}} \geq 5. 
   :label: fuel_mass_Bauwens

The dimensionless distance (:math:`R^*_{\rm Bauwens}`) from the center
of the detonable region is calculated as

.. math:: R^*_{\rm Bauwens} = R\left(\frac{P_{\rm ambient}}{E_{\rm det}}\right)^{1/3},  
   :label: distance_Bauwens

where the energy of detonable fuel (:math:`E_{\rm det}`) is calculated
as

.. math:: E_{\rm det} = m_{\rm det}\Delta H_c . 
   :label: energy_Bauwens

Finally, the scaled overpressure (:math:`P^*`) is calculated as

.. math:: P^* = \frac{0.34}{(R^*_{\rm Bauwens})^{4/3}} + \frac{0.062}{(R^*_{\rm Bauwens})^{2}}+ \frac{0.0033}{(R^*_{\rm Bauwens})^{3}}. 
   :label: overpressure_Bauwens

To prevent infinite overpressure calculation and division by zero
errors, the scaled distance, :math:`R^*`, is limited to a minimum value
of 0.01 and any scaled distances less than that will use 0.01 in
calculation of the scaled overpressure.

There is currently no calculation of impulse for this model. This means
that the overpressure probit models in
:ref:`subsection-overpharm` that use impulse cannot
be used with this model :cite:`HyRAMTRMv4p0`.


