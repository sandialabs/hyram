Implementation Details
===========================

.. _subsection-dependencies:

Python Calculation Dependencies
-----------------------------------

The calculations in HyRAM+ utilize the NumPy and SciPy packages :cite:`oliphant2006guide,van2011numpy,2020SciPy-NMeth`. NumPy
provides support for multi-dimensional arrays, mathematical functions of arrays, and some
numerical linear algebra routines. SciPy provides a variety of numerical method routines
including support for statistical distributions, numerical linear algebra, integration, interpolation,
optimization, root-finding, ordinary differential equation solvers, and others. Plots in HyRAM+
are made using Matplotlib :cite:`Hunter2007`.

.. _subsection-unit-conversion:

Unit Conversions
----------------------

HyRAM+ modules perform calculations using values in the International System of Units
(SI) :cite:`HyRAMTRMv1p0`. Users can enter values in their preferred units since the graphical user interface automatically performs conversions.  
Internally, all data are converted to SI before being passed to the Python algorithms.
:numref:`tab-UnitsAvailable` contains the convertible units currently
available in HyRAM+, with the SI unit listed first. Note that all pressure units are assumed to be
absolute pressure, not gauge pressure.

 .. table:: HyRAM+ convertible units
    :name: tab-UnitsAvailable

    +----------------------+----------------------------------------------------------------------------------------+
    | Unit Type            | Units Available                                                                        |
    +======================+========================================================================================+
    | Area                 | m\ :sup:`2`, cm\ :sup:`2`, mm\ :sup:`2`, ft\ :sup:`2`, in\ :sup:`2`, yd :sup:`2`       |
    +----------------------+----------------------------------------------------------------------------------------+
    | Angle                | rad, deg                                                                               |
    +----------------------+----------------------------------------------------------------------------------------+
    | Distance             | m, mm, in, ft, yd                                                                      |
    +----------------------+----------------------------------------------------------------------------------------+
    | Mass                 | kg, mg, g, lb                                                                          |
    +----------------------+----------------------------------------------------------------------------------------+
    | Mass Flow Rate       | kg/s                                                                                   |
    +----------------------+----------------------------------------------------------------------------------------+
    | Pressure             | Pa, kPa, MPa, psi, atm, bar, J/m\ :sup:`3`                                             |
    +----------------------+----------------------------------------------------------------------------------------+
    | Speed                | m/s                                                                                    |
    +----------------------+----------------------------------------------------------------------------------------+
    | Temperature          | K, °C, °F                                                                              |
    +----------------------+----------------------------------------------------------------------------------------+
    | Time                 | s, ms, min, hr                                                                         |
    +----------------------+----------------------------------------------------------------------------------------+
    | Volumetric Flow Rate | m\ :sup:`3`/s                                                                          |
    +----------------------+----------------------------------------------------------------------------------------+
    | Volume               | m\ :sup:`3`, mm\ :sup:`3`, cm\ :sup:`3`, mL, L, in\ :sup:`3`, ft\ :sup:`3`             |
    +----------------------+----------------------------------------------------------------------------------------+
