.. _sec-qra:

Quantitative Risk Assessment Models
===================================

Risk can be described by a set of hazard exposure scenarios, the
likelihood of occurrence of these scenarios, and the consequences
associated with each scenario :cite:`KaplanGarrick1981`. In
HyRAM+, the number of fatalities is the life safety metric of interest
in the QRA. The consequences and fatality risk of jet flames and
overpressures are estimated for different release sizes, each of which
can be predicted to occur with different
frequencies :cite:`GrothTchouvelevPSAM2014, GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017, SAND2012-10150`.
These risk calculations utilize some of the physics models in HyRAM+ to
estimate the physical release behavior (see
:ref:`sec-physics`).

HyRAM+ calculates the risk for release (leak) sizes of 0.01%, 0.1%, 1%,
10%, or 100% of pipe flow
area :cite:`GrothTchouvelevPSAM2014, GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017`.
These release sizes are relative to the pipe flow area (:math:`A`) as
shown in Equation :eq:`flowarea`, where :math:`C_d`
is the discharge coefficient, and :math:`d` is the inner diameter of the
pipe. The leak sizes are all relative to the size of the interconnecting
piping, so leaks from all components are assumed to be the same size.

.. math:: A = \frac{\pi}{4} C_d d^2
   :label: flowarea

.. _subsection-releasefreq:

Frequency of a Release
----------------------

HyRAM+ estimates the annual frequency of a release for release sizes of
0.01%, 0.1%, 1%, 10%, or 100% of pipe flow
area :cite:`GrothTchouvelevPSAM2014, GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017`.
The annual frequency of a release :math:`(f_{{\rm Release}, s})` for
each of the four smallest release sizes (:math:`s=` 0.01%, 0.1%, 1%, and
10%) is based on the annual frequency of random leaks
(:math:`f_{{\rm Random\ Releases}, s}`, see :ref:`subsection-RandomLeakFreq`), as shown in
Equation :eq:`randomreleasefreq` :cite:`HyRAMTRMv1p0, SAND2012-10150`.

.. math:: f_{{\rm Release}, s} = f_{{\rm Random\ Releases}, s}
   :label: randomreleasefreq

The annual release frequency of the largest release size (100%) is due
to both random leaks (see :ref:`subsection-RandomLeakFreq`) and
other releases (dispenser failures, see :ref:`subsection-DispenserReleaseFreq`), as shown in
Equation :eq:`100pctReleaseFreq` :cite:`HyRAMTRMv1p0`.

.. math:: f_{{\rm Release},100\%} = f_{{\rm Random\ Releases},100\%} + f_{\rm Other\ Releases}
   :label: 100pctReleaseFreq

.. _subsection-RandomLeakFreq:

Frequency of Random Leaks
~~~~~~~~~~~~~~~~~~~~~~~~~

The annual frequency of random leaks is obtained for each release size
using a fault tree :cite:`HyRAMTRMv3p0`. These fault trees
are implemented in HyRAM+ to combine individual component leak
frequencies into an overall system leak frequency for each leak size. As
an example, the fault tree for random leaks for leak size 0.01% is shown
in :numref:`0p01pctfaulttree`. The fault trees for random
leaks for all other leak sizes are analogous.

.. figure:: ../_static/trm/qra/0p01pctFaultTree.png
   :name: 0p01pctfaulttree

   Fault tree for random leaks of size 0.01% from components.

The annual frequency of random leaks
:math:`(f_{{\rm Random\ Releases}, s})` for a leak size :math:`s` is
calculated using
Equation :eq:`ComponentLeakFreqs` by
combining the individual component leak frequencies for all the
components in the system of interest, where :math:`N_c` is the number of
components of a given type and :math:`f_{{\rm Leak}_{c,s}}` is the
annual leak frequency of leak size :math:`s` for component
:math:`c` :cite:`HyRAMTRMv1p0`. The component counts
:math:`(N_c)` and component leak frequencies
:math:`(f_{{\rm Leak}, c, s})` are all user inputs, and the default
values are given in :ref:`subsection-ComponentCountDefaults` and :ref:`subsection-ComponentLeakDefaults`, respectively.

.. math:: f_{{\rm Random\ Releases}, s} = \sum_c{N_c f_{{\rm Leak}, c, s}}
   :label: ComponentLeakFreqs
       
This implementation assumes that the causes in the fault tree (leaks)
are mutually exclusive; this is because a hydrogen leak in a system can
result in a shutdown of the system itself, thereby precluding other
releases.

.. note::
   While simultaneous releases are still possible, depending on how
   quickly a system shutdown can occur, treating the events as mutually
   exclusive will lead to a higher (and therefore more conservative)
   leak frequency compared to treating leak events as independent.

The available component types are Vessels (Cylinders/Tanks),
Compressors, Flanges, Hoses, Joints, Pipes (see :ref:`note <pipes_note>`), Valves, Filters,
Instruments, Heat Exchangers, Loading Arms, Vaporizers, Extra Component
#1, and Extra Component #2 :cite:`HyRAMTRMv3p0`.

.. _pipes_note:

.. note::
   The "Pipes" component type is per-meter of pipe; so if a system has
   15 m of piping, then the "number" of components for that type
   is 15. By contrast, the "Hoses" component type is specified as
   per-hose, not per-length. 

.. _subsection-ComponentCountDefaults:

Default Component Counts
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Default component count values are provided as a way to enable
exploration of the software and should be modified by users to represent
their system of interest. Default component counts are informed by
systems found in the literature, and are shown in
:numref:`tab-ComponentCounts` :cite:`HyRAMTRMv5p1`.

.. table:: Default component counts for different fuel types
   :name: tab-ComponentCounts

   +---------------+----------+----------+---------+---------+---------+
   | Component     | Gaseous  | Liquid   | Gaseous | Liquid  | Propane |
   |               |          |          |         |         |         |
   |               | Hydrogen | Hydrogen | Methane | Methane |         |
   +===============+==========+==========+=========+=========+=========+
   | Compressors   | 1        | --       | 1       | --      | 1       |
   +---------------+----------+----------+---------+---------+---------+
   | Vessels       | 2        | 1        | 2       | 1       | 1       |
   +---------------+----------+----------+---------+---------+---------+
   | Filters       | 3        | --       | 3       | --      | 2       |
   +---------------+----------+----------+---------+---------+---------+
   | Flanges       | --       | 8        | --      | 8       | 8       |
   +---------------+----------+----------+---------+---------+---------+
   | Hoses         | 1        | 1        | 1       | 1       | 1       |
   +---------------+----------+----------+---------+---------+---------+
   | Joints        | 43       | --       | 43      | --      | --      |
   +---------------+----------+----------+---------+---------+---------+
   | Pipes         | 30       | 30       | 30      | 30      | 30      |
   +---------------+----------+----------+---------+---------+---------+
   | Valves        | 7        | 44       | 7       | 44      | 44      |
   +---------------+----------+----------+---------+---------+---------+
   | Instruments   | 5        | --       | 5       | --      | --      |
   +---------------+----------+----------+---------+---------+---------+
   | Heat          | --       | --       | 1       | 1       | --      |
   | Exchangers    |          |          |         |         |         |
   +---------------+----------+----------+---------+---------+---------+

Default component counts for gaseous hydrogen are based upon the forklift
fueling system specified in Groth et al. :cite:`SAND2012-10150` with
a compressor added based on the judgment that this would be necessary for the
system :cite:`HyRAMTRMv5p1`. Default component counts for
liquid hydrogen systems come from a liquid hydrogen bulk supply system
specified within CGA P-28 2014 :cite:`CGAP28`, but a hose
and increased length of pipe were also included based on engineering
judgment :cite:`HyRAMTRMv5p1`. Gaseous methane and blends
utilize the default component counts for gaseous hydrogen, while liquid
methane and propane use the default component counts for liquid
hydrogen :cite:`HyRAMTRMv5p1`. Whenever a default component
leak frequency is not specified for a fuel type, due to lack of data,
then the default component count for that component is zero. A heat
exchanger was added to the gaseous and liquid methane default component
counts due to available default leak frequencies for that component 
for those fuels; a compressor was similarly added for
propane :cite:`HyRAMTRMv5p1`.

.. _subsection-ComponentLeakDefaults:

Default Component Leak Frequencies
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

In HyRAM+, the annual frequency of a random leak
:math:`(f_{{\rm Leak}, c, s})` for component :math:`c` and leak size
:math:`s` has default values for various fuel types,
component types, and leak sizes.

The default values for compressed hydrogen are based on generic system
leak frequencies and data from compressed hydrogen systems developed by
LaChance et al. :cite:`SAND2009-0874` and updated by both
Groth et al. :cite:`SAND2012-10150` and Glover et
al. :cite:`Glover2020`. For liquid hydrogen, leak
frequencies are determined using gaseous hydrogen and liquefied natural
gas data as described by Brooks et al. :cite:`Brooks2021`.
For compressed methane, values from the analysis by Brooks et al. are
used :cite:`Brooks2022`. For liquid methane, the analysis
described by Mulcahy et al. :cite:`Mulcahy2021` is used. For
propane, values are estimated by Brooks and
Ehrhart :cite:`Brooks2023` based on generic and liquid
propane gas data. The leak frequency parameters for the "filter"
component are updated for gaseous hydrogen, gaseous methane, and propane
from the values in Brooks et al. :cite:`Brooks2024`.

There are two extra components (Extra Component #1 and Extra Component
#2) which might not fall into the other component type
categories :cite:`HyRAMTRMv3p0`. The intention is that users
can specify a custom leak frequency distribution for these components
while still keeping the leak frequency distributions for the other
components. These extra component leak frequencies are meant to be set
by the user.

Not all components have default leak frequency values for all fuel types.
Therefore, if a user specifies a non-zero number of a component, and that component does not have a default for the fuel type in question,
the user will need to input leak frequency values for that component.
If a user has data for these components for a specific fuel, they can be updated.
If a user does not have specific information for these components for the specific fuel of
interest, leak frequency values for another fuel or another component could be used as a proxy.

Many of the leak frequency values were developed as probabilistic distributions,
typically using a lognormal distribution.
Probabilistic sampling of leak frequency distributions can be done in the HyRAM+
uncertainty propagation model, see :ref:`subsection-uq`.
For deterministic QRA calculations, the default leak frequency values are the median
from those default distributions.
The default leak frequency values for different fuels, component types, and leak sizes
are shown in :numref:`tab-LeakFreqDefaults-GH2` for gaseous hydrogen,
in :numref:`tab-LeakFreqDefaults-LH2` for liquid hydrogen,
:numref:`tab-LeakFreqDefaults-GCH4` for gaseous methane,
:numref:`tab-LeakFreqDefaults-LCH4` for liquid methane, and
:numref:`tab-LeakFreqDefaults-C3H8` for propane.

.. table:: Default annual frequency of random leaks for individual components for gaseous hydrogen
   :name: tab-LeakFreqDefaults-GH2

   +-----------------+--------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                            |
   +                 +--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   |                 | 0.01%                    | 0.1%                     | 1%                       | 10%                      | 100%                     |
   +=================+==========================+==========================+==========================+==========================+==========================+
   | Compressor      | :math:`1.0\times10^{-1}` | :math:`1.7\times10^{-2}` | :math:`4.6\times10^{-3}` | :math:`1.5\times10^{-4}` | :math:`1.5\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Vessel          | :math:`1.4\times10^{-6}` | :math:`1.2\times10^{-6}` | :math:`7.9\times10^{-7}` | :math:`4.5\times10^{-7}` | :math:`2.3\times10^{-7}` |
   |                 |                          |                          |                          |                          |                          |
   | (Tank/Cylinder) |                          |                          |                          |                          |                          |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Filter          | :math:`2.5\times10^{-3}` | :math:`9.3\times10^{-4}` | :math:`3.5\times10^{-4}` | :math:`1.3\times10^{-4}` | :math:`4.8\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Flange          | :math:`2.0\times10^{-2}` | :math:`2.2\times10^{-3}` | :math:`2.4\times10^{-4}` | :math:`2.7\times10^{-5}` | :math:`2.9\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Hose            | :math:`5.8\times10^{-4}` | :math:`2.0\times10^{-4}` | :math:`1.6\times10^{-4}` | :math:`1.5\times10^{-4}` | :math:`6.2\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Joint           | :math:`3.5\times10^{-5}` | :math:`4.7\times10^{-6}` | :math:`7.9\times10^{-6}` | :math:`7.5\times10^{-6}` | :math:`6.4\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Pipe            | :math:`8.0\times10^{-6}` | :math:`3.7\times10^{-6}` | :math:`9.6\times10^{-7}` | :math:`4.6\times10^{-7}` | :math:`1.5\times10^{-7}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Valve           | :math:`2.9\times10^{-3}` | :math:`5.9\times10^{-4}` | :math:`5.4\times10^{-5}` | :math:`2.5\times10^{-5}` | :math:`4.8\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Instrument      | :math:`6.2\times10^{-4}` | :math:`2.0\times10^{-4}` | :math:`1.1\times10^{-4}` | :math:`1.0\times10^{-4}` | :math:`3.7\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+

.. table:: Default annual frequency of random leaks for individual components for liquid hydrogen
   :name: tab-LeakFreqDefaults-LH2

   +-----------------+--------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                            |
   +                 +--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   |                 | 0.01%                    | 0.1%                     | 1%                       | 10%                      | 100%                     |
   +=================+==========================+==========================+==========================+==========================+==========================+
   | Vessel          | :math:`6.5\times10^{-4}` | :math:`1.4\times10^{-4}` | :math:`2.8\times10^{-5}` | :math:`5.7\times10^{-6}` | :math:`1.2\times10^{-6}` |
   |                 |                          |                          |                          |                          |                          |
   | (Tank/Cylinder) |                          |                          |                          |                          |                          |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Flange          | :math:`2.0\times10^{-2}` | :math:`2.2\times10^{-3}` | :math:`2.4\times10^{-4}` | :math:`2.7\times10^{-5}` | :math:`2.9\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Hose            | :math:`5.8\times10^{-4}` | :math:`2.0\times10^{-4}` | :math:`1.6\times10^{-4}` | :math:`1.5\times10^{-4}` | :math:`6.2\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Joint           | :math:`3.5\times10^{-5}` | :math:`4.7\times10^{-6}` | :math:`7.9\times10^{-6}` | :math:`7.5\times10^{-6}` | :math:`6.4\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Pipe            | :math:`8.0\times10^{-6}` | :math:`3.7\times10^{-6}` | :math:`9.6\times10^{-7}` | :math:`4.6\times10^{-7}` | :math:`1.5\times10^{-7}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Valve           | :math:`2.9\times10^{-3}` | :math:`5.9\times10^{-4}` | :math:`5.4\times10^{-5}` | :math:`2.5\times10^{-5}` | :math:`4.8\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+

.. table:: Default annual frequency of random leaks for individual components for gaseous methane
   :name: tab-LeakFreqDefaults-GCH4

   +-----------------+--------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                            |
   +                 +--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   |                 | 0.01%                    | 0.1%                     | 1%                       | 10%                      | 100%                     |
   +=================+==========================+==========================+==========================+==========================+==========================+
   | Compressor      | :math:`1.9\times10^{-1}` | :math:`2.8\times10^{-2}` | :math:`4.1\times10^{-3}` | :math:`6.0\times10^{-4}` | :math:`8.8\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Vessel          | :math:`2.6\times10^{-2}` | :math:`7.8\times10^{-3}` | :math:`2.3\times10^{-3}` | :math:`6.8\times10^{-4}` | :math:`2.0\times10^{-4}` |
   |                 |                          |                          |                          |                          |                          |
   | (Tank/Cylinder) |                          |                          |                          |                          |                          |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Filter          | :math:`2.5\times10^{-3}` | :math:`9.3\times10^{-4}` | :math:`3.5\times10^{-4}` | :math:`1.3\times10^{-4}` | :math:`4.8\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Flange          | :math:`8.7\times10^{-2}` | :math:`8.7\times10^{-3}` | :math:`8.8\times10^{-4}` | :math:`8.8\times10^{-5}` | :math:`9.2\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Hose            | :math:`2.8\times10^{-5}` | :math:`9.1\times10^{-5}` | :math:`2.9\times10^{-4}` | :math:`9.1\times10^{-4}` | :math:`2.9\times10^{-3}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Joint           | :math:`1.6\times10^{0}`  | :math:`2.3\times10^{-1}` | :math:`3.2\times10^{-2}` | :math:`4.6\times10^{-3}` | :math:`6.6\times10^{-4}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Pipe            | :math:`8.1\times10^{-2}` | :math:`1.5\times10^{-2}` | :math:`2.7\times10^{-3}` | :math:`5.0\times10^{-4}` | :math:`9.1\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Valve           | :math:`5.1\times10^{-2}` | :math:`2.0\times10^{-2}` | :math:`7.8\times10^{-3}` | :math:`3.0\times10^{-3}` | :math:`1.2\times10^{-3}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Instrument      | :math:`6.9\times10^{-4}` | :math:`3.0\times10^{-4}` | :math:`1.3\times10^{-4}` | :math:`5.7\times10^{-5}` | :math:`2.5\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Heat Exchanger  | :math:`1.8\times10^{0}`  | :math:`3.5\times10^{-1}` | :math:`6.7\times10^{-2}` | :math:`1.3\times10^{-2}` | :math:`2.4\times10^{-3}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+

.. table:: Default annual frequency of random leaks for individual components for liquid methane
   :name: tab-LeakFreqDefaults-LCH4

   +-----------------+--------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                            |
   +                 +--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   |                 | 0.01%                    | 0.1%                     | 1%                       | 10%                      | 100%                     |
   +=================+==========================+==========================+==========================+==========================+==========================+
   | Vessel          | :math:`4.8\times10^{-4}` | :math:`1.4\times10^{-4}` | :math:`3.9\times10^{-5}` | :math:`1.1\times10^{-5}` | :math:`3.1\times10^{-6}` |
   |                 |                          |                          |                          |                          |                          |
   | (Tank/Cylinder) |                          |                          |                          |                          |                          |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Flange          | :math:`4.2\times10^{-5}` | :math:`2.3\times10^{-5}` | :math:`1.4\times10^{-5}` | :math:`8.6\times10^{-6}` | :math:`5.2\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Hose            | :math:`1.5\times10^{-6}` | :math:`7.9\times10^{-6}` | :math:`4.1\times10^{-5}` | :math:`2.1\times10^{-4}` | :math:`1.1\times10^{-3}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Joint           | :math:`3.5\times10^{4}`  | :math:`4.8\times10^{2}`  | :math:`6.5\times10^{0}`  | :math:`8.8\times10^{-2}` | :math:`1.2\times10^{-3}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Pipe            | :math:`2.7\times10^{-6}` | :math:`1.4\times10^{-6}` | :math:`7.9\times10^{-7}` | :math:`4.2\times10^{-7}` | :math:`2.3\times10^{-7}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Valve           | :math:`8.4\times10^{-5}` | :math:`4.2\times10^{-5}` | :math:`2.2\times10^{-5}` | :math:`1.2\times10^{-5}` | :math:`6.5\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Heat Exchanger  | :math:`2.3\times10^{-3}` | :math:`8.9\times10^{-4}` | :math:`3.2\times10^{-4}` | :math:`1.2\times10^{-4}` | :math:`4.2\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Vaporizer       | :math:`8.1\times10^{-3}` | :math:`2.6\times10^{-2}` | :math:`8.4\times10^{-2}` | :math:`2.7\times10^{-1}` | :math:`8.8\times10^{-1}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Transfer Arm    | :math:`2.0\times10^{-1}` | :math:`1.2\times10^{-2}` | :math:`7.5\times10^{-4}` | :math:`3.3\times10^{-5}` | :math:`3.0\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+

.. table:: Default annual frequency of random leaks for individual components for propane
   :name: tab-LeakFreqDefaults-C3H8

   +-----------------+--------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                            |
   +                 +--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   |                 | 0.01%                    | 0.1%                     | 1%                       | 10%                      | 100%                     |
   +=================+==========================+==========================+==========================+==========================+==========================+
   | Compressor      | :math:`3.3\times10^{-3}` | :math:`1.2\times10^{-3}` | :math:`4.3\times10^{-4}` | :math:`1.6\times10^{-4}` | :math:`5.7\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Vessel          | :math:`1.6\times10^{-4}` | :math:`8.4\times10^{-5}` | :math:`4.5\times10^{-5}` | :math:`2.3\times10^{-5}` | :math:`1.2\times10^{-5}` |
   |                 |                          |                          |                          |                          |                          |
   | (Tank/Cylinder) |                          |                          |                          |                          |                          |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Filter          | :math:`2.5\times10^{-3}` | :math:`9.3\times10^{-4}` | :math:`3.5\times10^{-4}` | :math:`1.3\times10^{-4}` | :math:`4.8\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Flange          | :math:`4.1\times10^{-5}` | :math:`2.0\times10^{-5}` | :math:`9.2\times10^{-6}` | :math:`4.1\times10^{-6}` | :math:`1.9\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Hose            | :math:`2.8\times10^{-5}` | :math:`3.7\times10^{-5}` | :math:`5.7\times10^{-5}` | :math:`8.4\times10^{-5}` | :math:`1.2\times10^{-4}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Joint           | :math:`9.2\times10^{-1}` | :math:`1.6\times10^{-1}` | :math:`2.8\times10^{-2}` | :math:`5.0\times10^{-3}` | :math:`8.8\times10^{-4}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Pipe            | :math:`6.1\times10^{-6}` | :math:`3.7\times10^{-6}` | :math:`2.0\times10^{-6}` | :math:`1.2\times10^{-6}` | :math:`7.5\times10^{-7}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Valve           | :math:`9.5\times10^{-5}` | :math:`5.2\times10^{-5}` | :math:`2.8\times10^{-5}` | :math:`1.5\times10^{-5}` | :math:`8.3\times10^{-6}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Instrument      | :math:`6.9\times10^{-4}` | :math:`3.0\times10^{-4}` | :math:`1.3\times10^{-4}` | :math:`5.7\times10^{-5}` | :math:`2.5\times10^{-5}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+
   | Transfer Arm    | :math:`8.3\times10^{-3}` | :math:`4.7\times10^{-3}` | :math:`2.6\times10^{-3}` | :math:`1.5\times10^{-3}` | :math:`8.3\times10^{-4}` |
   +-----------------+--------------------------+--------------------------+--------------------------+--------------------------+--------------------------+


.. _subsection-DispenserReleaseFreq:

Frequency of Dispenser Releases
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The annual frequency of other releases :math:`(f_{\rm Other\ Releases})`
includes failures that can happen at a dispenser, rather than random
leaks from individual
components :cite:`HyRAMTRMv3p0, SAND2012-10150`. The
probability of an accident can be high for several reasons: fueling
typically involves direct human interaction to operate the fueling
dispenser, connections are temporary rather than hard-plumbed lines, and
connections can be inadvertently broken because the vehicle is not a
permanent part of the system. On the other hand, releases from fueling
can only occur when fueling occurs, and so different systems that
involve different numbers of fueling events can be impacted by these
releases to varying degrees. It is assumed that a dispenser failure
would result in a large release of fuel, and so this frequency is only
used in the largest (100%) leak size.

The annual frequency of other releases :math:`(f_{\rm Other\ Releases})`
is calculated using
Equation :eq:`DispenserFailureFreq`, in
which :math:`f_{\rm Fueling\ Demands}` is the annual frequency of
fueling demands (i.e., the number of times a dispenser is used to refuel
a vehicle in a year) and :math:`p_{\rm Dispenser\ Releases}` is the
probability of a release from a dispenser during
fueling :cite:`HyRAMTRMv3p0`. This implementation assumes
that the causes in the fault tree are mutually exclusive; this is
because a hydrogen leak in a system can result in a shutdown of the
system itself, thereby precluding other releases [*]_.

.. math:: f_{\rm Other\ Releases} = f_{\rm Fueling\ Demands} \times p_{\rm Dispenser\ Releases}
   :label: DispenserFailureFreq

The annual frequency of fueling demands
:math:`(f_{\rm Fueling\ Demands})` is given by
Equation :eq:`FuelingDemands` where
:math:`N_{\rm Vehicles}` is the number of vehicles at the facility,
:math:`N_{\rm Fuelings\ per\ Day}` is the average number of times each
vehicle is fueled per day, and
:math:`N_{\rm Operating\ Days\ per\ Year}` is the number of operating
days in a year :cite:`HyRAMTRMv3p0`.

.. math:: f_{\rm Fueling\ Demands} = N_{\rm Vehicles} \times N_{\rm Fuelings\ per\ Day} \times N_{\rm Operating\ Days\ per\ Year}
   :label: FuelingDemands

Dispenser failures are categorized in HyRAM+ as Accidents (in which the
vehicle tank overpressurizes or a drive-off occurs) or Shutdown Failures
(in which the system fails to shut down after a release from the
nozzle) :cite:`HyRAMTRMv3p0`. The probability for these
types of releases is estimated using a fault tree as shown in
:numref:`FailureFaultTree`.

.. figure:: ../_static/trm/qra/FailureFaultTree.png
   :name: FailureFaultTree
   :width: 6.41in
   :height: 5.7in

   Fault tree for Other Releases from a dispenser :cite:`HyRAMTRMv3p0`.

The probability of a release from a dispenser during fueling
:math:`(p_{\rm Dispenser\ Releases})` is given by
Equation :eq:`DispenserFailureProp`, where
:math:`p_{\rm Accidents}` is the probability of an accident during
fueling and :math:`p_{\rm Shutdown\ Failure}` is the probability of a
shutdown failure during fueling :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Dispenser\ Releases} = p_{\rm Accidents} + p_{\rm Shutdown\ Failure}
   :label: DispenserFailureProp

The probability of an accident during fueling
:math:`(p_{\rm Accidents})` is given by
Equation :eq:`AccidentProb`, where
:math:`p_{\rm Rupture\ During\ Fueling}` is the probability of a rupture
that occurs during fueling and
:math:`p_{\rm Release\ Due\ to\ Drive-Off}` is the probability of a
release occurring due to a vehicle
drive-off :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Accidents} = p_{\rm Rupture\ During\ Fueling} + p_{\rm Release\ Due\ to\ Drive-Off}
   :label: AccidentProb

The probability of a rupture during fueling is given by
Equation :eq:`FuelingRuptureProp`, in which
:math:`p_{\rm Overpressure\ During\ Fueling}` is the probability of an
overpressure occurring during fueling (e.g., the dispenser over-fills
the vehicle tank) and :math:`p_{\rm PRD\ FTO}` is the probability of the
dispenser pressure relief device failing to open on
demand :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Rupture\ During\ Fueling} = p_{\rm Overpressure\ During\ Fueling} \times p_{\rm PRD\ FTO}
   :label: FuelingRuptureProp

The probability of a release occurring due to a vehicle drive-off
:math:`(p_{\rm Release\ Due\ to\ DriveOff})` is given by
Equation :eq:`DriveOffReleaseProb`, where
:math:`p_{\rm DriveOff}` is the probability of a vehicle driving off
while still attached to the dispenser during fueling and
:math:`p_{\rm Breakaway\ FTC}` is the probability of the breakaway
coupling failing to close on demand :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Release\ Due\ to\ DriveOff} = p_{\rm DriveOff} \times p_{\rm Breakaway\ FTC}
   :label: DriveOffReleaseProb

The probability of a shutdown failure during fueling
:math:`(p_{\rm Shutdown\ Failure})` is given by
Equation :eq:`ShutdownFailureProb`, where
:math:`p_{\rm Nozzle\ Release}` is the probability of the dispensing
nozzle releasing fuel, :math:`p_{\rm Manual\ Valve\ FTC}` is the
probability of the manual shutoff valve failing to close on demand, and
:math:`p_{\rm Solenoid\ Valves\ FTC}` is the probability of the
automated solenoid valves on the dispenser failing to close on
demand :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Shutdown\ Failure} = p_{\rm Nozzle\ Release} \times p_{\rm Manual\ Valve\ FTC} \times p_{\rm Solenoid\ Valves\ FTC}
   :label: ShutdownFailureProb

The probability of the dispensing nozzle releasing fuel
:math:`(p_{\rm Nozzle\ Release})` is given by
Equation :eq:`NozzleReleaseProb`, in which
:math:`p_{\rm Nozzle\ Ejection}` is the probability of the dispenser
nozzle being ejected during fueling, and :math:`p_{\rm Nozzle\ FTC}` is
the probability of the dispenser nozzle failing to close on
demand :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Nozzle\ Release} = p_{\rm Nozzle\ Ejection} + p_{\rm Nozzle\ FTC}
   :label: NozzleReleaseProb

The probability of the automated solenoid valves (see :ref:`note below <fault_tree_note>`) on the dispenser
failing to close on demand :math:`(p_{\rm Solenoid\ Valves\ FTC})` is
given by
Equation :eq:`SolenoidValvesFTCProb`,
where :math:`p_{\rm Solenoid\ Valve\ FTC}` is the probability of any one
automated solenoid valve failing to close on demand and
:math:`p_{\rm Common\ Cause\ FTC}` is the probability of a single common cause failure
causing all of the solenoid valves to fail to close on demand (e.g.,
loss of connection to sensors) :cite:`HyRAMTRMv3p0`.

.. math:: p_{\rm Solenoid\ Valves\ FTC} = [p_{\rm Solenoid\ Valve\ FTC}]^3 + p_{\rm Common\ Cause\ FTC}
   :label: SolenoidValvesFTCProb

.. _fault_tree_note:

.. note::
   This fault tree implementation assumes that there are 3 solenoid valves and
   that all of them need to fail in order for fuel to be released; thus, the
   probability for any single valve failing is cubed.

The probabilities :math:`p_{\rm Overpressure\ During\ Fueling}`,
:math:`p_{\rm PRD\ FTO}`, :math:`p_{\rm DriveOff}`,
:math:`p_{\rm Breakaway\ FTC}`, :math:`p_{\rm Manual\ Valve\ FTC}`,
:math:`p_{\rm Nozzle\ Ejection}`, :math:`p_{\rm Nozzle\ FTC}`,
:math:`p_{\rm Solenoid\ Valve\ FTC}`, and
:math:`p_{\rm Common\ Cause\ FTC}` can each be specified as a specific
expected value from 0.0 to 1.0, or can be specified as a probability
distribution such as beta or lognormal
distributions :cite:`HyRAMTRMv3p0`. If a probability
distribution is specified, the mean (or median for a lognormal
distribution) value will be calculated and used in the above
calculations. Default values for these probabilities are given in
:ref:`subsection-DispenserFailureDefaults`.

Any of the probabilities in this section can be used to estimate an
annual frequency of any of the events in question. This can be done by
multiplying the probability for event of interest :math:`A`
:math:`(p_A)` by the annual number of fueling demands
:math:`(f_{\rm Fueling\ Demands})`, as shown in
Equation :eq:`GenericFailureFreq` :cite:`HyRAMTRMv3p0`.

.. math:: f_A = p_A \times f_{\rm Fueling\ Demands}
   :label: GenericFailureFreq

.. [*]
   While simultaneous releases are still possible, depending on how
   quickly a system shutdown can occur, treating the events as mutually
   exclusive will lead to a higher (and therefore more conservative)
   release probability compared to treating leak events as independent.

.. _subsection-DispenserFailureDefaults:

Default Dispenser Failure Probabilities
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The default dispenser failure probabilities in HyRAM+ were estimated
from generic data from the offshore oil, process chemical, and nuclear
power industries as part of a risk assessment for indoor refueling of
hydrogen-powered forklifts :cite:`SAND2012-10150`.
Many of the failure probability values were developed as probabilistic distributions.
Probabilistic sampling of failure probability distributions can be done in the HyRAM+
uncertainty propagation model, see :ref:`subsection-uq`.
For deterministic QRA calculations, the default failure probability values are taken
from the median (for lognormal distributions) or mean (for beta distributions) from the default distributions.
The default dispenser failure probability values are shown in :numref:`tab-DispenserFailureProbs`.

.. table:: Default dispenser failure probability values
   :name: tab-DispenserFailureProbs

   +--------------------+-----------------------------------------------+----------------------------+
   | Failure/Accident   | Variable                                      |  Value                     |
   +====================+===============================================+============================+
   | Nozzle pop-off     | :math:`p_{\rm Nozzle\ Ejection}`              | :math:`8.2 \times 10^{-7}` |
   +--------------------+-----------------------------------------------+----------------------------+
   | Nozzle failure     | :math:`p_{\rm Nozzle\ FTC}`                   | :math:`0.002`              |
   | to close           |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Breakaway coupling | :math:`p_{\rm Breakaway\ FTC}`                | :math:`9.9 \times 10^{-5}` |
   | failure to close   |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Pressure relief    | :math:`p_{\rm PRD\ FTO}`                      | :math:`8.0 \times 10^{-6}` |
   | valve failure to   |                                               |                            |
   | open               |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Manual valve       | :math:`p_{\rm Manual\ Valve\ FTC}`            | :math:`0.001`              |
   | failure to close   |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Solenoid valve     | :math:`p_{\rm Solenoid\ Valve\ FTC}`          | :math:`0.002`              |
   | failure to close   |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Solenoid valves    | :math:`p_{\rm Common\ Cause\ FTC}`            | :math:`1.3 \times 10^{-4}` |
   | common cause       |                                               |                            |
   | failure            |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+
   | Drive-off          | :math:`p_{\rm DriveOff}`                      | :math:`5.2 \times 10^{-5}` |
   +--------------------+-----------------------------------------------+----------------------------+
   | Overpressure       | :math:`p_{\rm Overpressure\ During\ Fueling}` | :math:`1.1 \times 10^{-5}` |
   | during fueling     |                                               |                            |
   +--------------------+-----------------------------------------------+----------------------------+


The default number of vehicles that use the dispenser
:math:`(N_{\rm Vehicles})` is 20, each with 2 fuelings per day
:math:`(N_{\rm Fuelings\ per\ Day})`, and the default number of vehicle
operating days per year :math:`(N_{\rm Operating\ Days\ per\ Year})` is
250. This results in 10,000 annual fueling demands by default
(:math:`f_{\rm Fueling\ Demands}`, see
Equation :eq:`FuelingDemands`).

.. _subsection-scenarios:

Outcome Likelihood of a Release
--------------------------------------

A release of a flammable fuel could lead to several possible
hazards :cite:`GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017`.
Currently, HyRAM+ calculates harm from thermal effects of jet fires (for
immediate ignition) and overpressure (for delayed ignition). A release
of a liquid fuel (e.g., liquid hydrogen or liquid natural gas) may also
form a pool on the ground, which could also lead to an overpressure event.
However, the thermal effects from the cold temperatures of these
cryogenic liquid fuels are not considered. The likelihood of potentially harmful scenarios
is estimated using an event sequence diagram (also called an event tree)
for release of a flammable fuel, shown in :numref:`EventSequenceDiagram`. 

.. figure:: ../_static/trm/qra/EventSequenceDiagram.png
   :name: EventSequenceDiagram

   Event sequence diagram used by HyRAM+ for flammable gas releases.

The probability of the first outcome, Shutdown, is given by
Equation :eq:`ESD_shutdown_prob`, in which
:math:`p_{\rm Shutdown}` is the probability of the Shutdown outcome
given a leak and :math:`p_{\rm Isolate}` is the probability of detecting
and isolating a release (leak) before ignition. The probability of
detecting and isolating a release (leak) before ignition
:math:`(p_{\rm Isolate})` is a user input, and the default value is
given in :ref:`subsection-isolateprob`.

.. math:: p_{\rm Shutdown} = p_{\rm Isolate}
   :label: ESD_shutdown_prob

The probability of the second outcome, Dissipation, is given by
Equation :eq:`ESD_dissipation_prob`, in
which :math:`p_{\rm Dissipation}` is the probability of the Dissipation
outcome given a leak and :math:`p_{\rm No Ignition}` is the probability
of ignition not occurring for a given release (leak). This includes the
probability of failing to detect and isolate a release (leak) without
ignition, as shown in the event tree (:numref:`EventSequenceDiagram`), which is
the :math:`\left( 1 - p_{\rm Isolate} \right)` term in
Equation :eq:`ESD_dissipation_prob`.

.. math:: p_{\rm Dissipation} = \left( 1 - p_{\rm Isolate} \right) p_{\rm No Ignition}
   :label: ESD_dissipation_prob

The probability of ignition not occurring for a given release
:math:`(p_{\rm No Ignition})` is the complementary probability of the
total probability of ignition given a release
:math:`(p_{\rm Ignition})`, as shown in
Equation :eq:`no_ign_prob`.

.. math:: p_{\rm No Ignition} = 1 - p_{\rm Ignition}
   :label: no_ign_prob

The total probability of ignition given a release
:math:`(p_{\rm Ignition})` is a combination of the probability of
immediate ignition given a release :math:`(p_{\rm Immediate Ignition})`
and the probability of delayed ignition given a release
:math:`(p_{\rm Delayed Ignition})`, as shown in
Equation :eq:`total_ign_prob`. These equations
are written in this way to utilize immediate and delayed ignition
probabilities that are each conditional to a leak occurring
(such as those given by Tchouvelev :cite:`H2CANIgnition`) as user
inputs. The default values for these ignition probability inputs
(:math:`p_{\rm Immediate Ignition}` and
:math:`p_{\rm Delayed Ignition}`) are given in
:ref:`subsection-ignitionprobs`.

.. math:: p_{\rm Ignition} = p_{\rm Immediate Ignition} + p_{\rm Delayed Ignition}
   :label: total_ign_prob

The probability of the third outcome, Jet Fire, is given by
Equation :eq:`ESD_jetfire_prob`, in which
:math:`p_{\rm Jet Fire}` is the probability of the Jet Fire outcome
given a leak and :math:`p_{\rm Immediate}` is the probability of
immediate ignition given that ignition has occurred. This includes the
probability of failing to detect and isolate a release (leak) without
ignition, as well as the probability of ignition occurring.

.. math:: p_{\rm Jet Fire} = \left( 1 - p_{\rm Isolate} \right) \left( 1 - p_{\rm No Ignition} \right) p_{\rm Immediate}
   :label: ESD_jetfire_prob

The probability of immediate ignition given that ignition has occurred
:math:`(p_{\rm Immediate})` can be calculated from the probability of
immediate ignition given a release :math:`(p_{\rm Immediate Ignition})`
and the total probability of ignition given a release
:math:`(p_{\rm Ignition})`, as shown in
Equation :eq:`cond_immediate_ign_prob`.

.. math:: p_{\rm Immediate} = \frac{p_{\rm Immediate Ignition}}{p_{\rm Ignition}}
   :label: cond_immediate_ign_prob

The probability of the fourth outcome, Jet Explosion, is given by
Equation :eq:`ESD_jet_explosion_prob`, in which
:math:`p_{\rm Jet Explosion}` is the probability of the Jet Explosion outcome
given a leak and :math:`p_{\rm No Pool}` is the probability of a jet explosion
occurring before (or instead of) a liquid pool explosion.
This includes the probability that the release is not detected ad isolated, ignition occurs,
immediate ignition does not occur, and a jet explosion occurs before or instead of a 
pool explosion.

.. math:: p_{\rm Jet Explosion} = \left( 1 - p_{\rm Isolate} \right)
                           \left( 1 - p_{\rm No Ignition} \right)
                           \left( 1 - p_{\rm Immediate} \right)
                           p_{\rm No Pool}
   :label: ESD_jet_explosion_prob

The probability of a jet explosion occurring before (or instead of) a liquid pool explosion
:math:`(p_{\rm No Pool})` is the complementary probability of a cryogenic
liquid pool forming and igniting given a release :math:`(p_{\rm Pool})`,
as shown in Equation :eq:`no_pool_prob`.

.. math:: p_{\rm No Pool} = 1 - p_{\rm Pool}
   :label: no_pool_prob

The probability of a cryogenic liquid pool forming and igniting
given a release :math:`(p_{\rm Pool})` considers a specific scenario of a cryogenic pool
forming and leading to a delayed ignition overpressure hazard.
The likelihood of a cryogenic pool forming and not igniting is not currently considered separately in HyRAM+;
in the current implementation, this would fall under the No Ignition outcome as described above.
This implies that the delayed ignition probability is the same for a jet release as for a pool formation.
More complex ignition probabilities and additional outcome scenarios may be considered by a more complex
event tree.
The probability of a cryogenic liquid pool forming and igniting
given a release :math:`(p_{\rm Pool})` is a user input, and the default value is given in
:ref:`subsection-poolprob`.

The probability of the fifth and final outcome, Pool Explosion, is given by
Equation :eq:`ESD_pool_explosion_prob`, in which
:math:`p_{\rm Pool Explosion}` is the probability of the Pool Explosion outcome
given a leak.
This pool explosion outcome is the product of specific events: the probability of the failure to detect
and isolate the leak before ignition, the probability of a delayed ignition (instead of immediate ignition), 
and the probability of liquid pool formation.

.. math:: p_{\rm Pool Explosion} = \left( 1 - p_{\rm Isolate} \right)
                           \left( 1 - p_{\rm No Ignition} \right)
                           \left( 1 - p_{\rm Immediate} \right)
                           \left( 1 - p_{\rm No Pool} \right)
   :label: ESD_pool_explosion_prob

As with any such event sequence diagram, the probabilities of all
outcomes :math:`(o)` given that a release has occurred
(Equations :eq:`ESD_shutdown_prob`-:eq:`ESD_pool_explosion_prob`)
sum to 1, as shown in
Equation :eq:`total_outcome_probs`.

.. math:: \sum_{o} p_{o} = 1 = p_{\rm Shutdown} + p_{\rm Dissipation} + p_{\rm Jet Fire}
                              + p_{\rm Jet Explosion} + p_{\rm Pool Explosion}
   :label: total_outcome_probs

The annual frequency of any of these outcomes (:math:`f_{s,o}` for leak
size :math:`s` and outcome :math:`o`)
can be obtained by multiplying the annual frequency of a leak of a given
size (:math:`f_{{\rm Release}, s}` for leak size :math:`s`, see
:ref:`subsection-releasefreq`) by the probability for each outcome
(:math:`p_{s,o}`, see
Equations :eq:`ESD_shutdown_prob`-:eq:`ESD_pool_explosion_prob`),
as shown in Equation :eq:`outcome_freqs`.

.. math:: f_{s,o} = f_{{\rm Release}, s} p_{s,o}
   :label: outcome_freqs

.. _subsection-isolateprob:

Default Detection and Isolation Probability
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

Successful release detection and isolation :math:`(p_{\rm Isolate})` is
assigned a default value of
:math:`0.9` :cite:`HyRAMTRMv1p0`. This value incorporates
many considerations on detection and isolation including ventilation,
sensor placement, leak location, and the ability of the sensor and
isolation valve to operate successfully on demand.

.. warning::
   This value can vary significantly based on a particular system setup,
   so the user/analyst needs to carefully consider
   the system being assessed and decide if this default value is
   appropriate.

.. _subsection-ignitionprobs:

Default Ignition Probabilities
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The default values for the probability of immediate ignition given a
release :math:`(p_{\rm Immediate Ignition})` and the probability of
delayed ignition given a release :math:`(p_{\rm Delayed Ignition})` are
a function of release rate and are given in
:numref:`tab-default_ign_probs_h2` and :numref:`tab-default_ign_probs_ch4` :cite:`H2CANIgnition`.

.. table:: Default ignition probabilities for hydrogen
   :name: tab-default_ign_probs_h2

   +-------------+----------------------+
   | Release     | Ignition Probability |
   | Rate (kg/s) +-----------+----------+
   |             | Immediate | Delayed  |
   +=============+===========+==========+
   |   <0.125    | 0.008     | 0.004    |
   +-------------+-----------+----------+
   |  0.125-6.25 | 0.053     | 0.027    |
   +-------------+-----------+----------+
   |   >6.25     | 0.230     | 0.120    |
   +-------------+-----------+----------+

.. table:: Default ignition probabilities for methane and propane
   :name: tab-default_ign_probs_ch4

   +-------------+----------------------+
   | Release     | Ignition Probability |
   | Rate (kg/s) +-----------+----------+
   |             | Immediate | Delayed  |
   +=============+===========+==========+
   |    <1       |  0.007    | 0.003    |
   +-------------+-----------+----------+
   |    1-50     |  0.047    | 0.023    |
   +-------------+-----------+----------+
   |    >50      |  0.200    | 0.100    |
   +-------------+-----------+----------+

.. _subsection-poolprob:

Default Pool Explosion Probability
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

This cryogenic pooling scenario is not always possible, such as for high-pressure gaseous fuels.
Thus, the default value for the probability of a cryogenic
liquid pool forming and igniting given a release is zero :math:`(p_{\rm Pool} = 0)`.

.. warning::
   This default value of zero means that the pool explosion scenario will not be considered possible
   unless a user assigns a non-zero probability to that input.

.. _subsection-consequence:

Consequence Models
-------------------------

The consequences of a leak scenario outcome :math:`(c_{s, o})` can vary
by both the leak size :math:`s` (0.01%, 0.1%, 1%, 10%, and 100% leak
sizes) and by outcome :math:`o` (see :ref:`subsection-scenarios`).
Fatality risk is calculated by HyRAM+ using the estimated likelihood of
a fatality from each of the :math:`l` occupants of the facility (see
:ref:`subsection-occupant-locations`). Thus, the consequences for
each leak size, outcome, and occupant :math:`(c_{s, o, l})` combine to
calculate the consequence for that leak size and outcome
:math:`(c_{s, o})` as shown in
Equation :eq:`ScenarioConseq`.

.. math:: c_{s, o} = \sum_l c_{s, o, l}
   :label: ScenarioConseq

The consequences for each of the leak scenarios are estimated by the
probability of a fatality for each of the occupants in the facility, as
described in the following sub-sections.

.. _subsection-occupant-locations:

Occupant Locations
~~~~~~~~~~~~~~~~~~

The harm and fatality likelihood of interest in HyRAM+ are calculated for
individual occupant locations :cite:`HyRAMTRMv3p0, SAND2012-10150`.
The occupant positions and number of occupants are defined by user input.
Each dimension of the occupant position in space
(:math:`x`, :math:`y`, :math:`z`) is defined as relative to the leak point;
i.e., the leak occurs at the origin (0, 0, 0) and extends in the
:math:`xy`-plane depending on the angle of the leak.
The :math:`x` and :math:`z` coordinates are parallel to the ground,
while the :math:`y` coordinate is vertical height.

A selection of 9 arbitrarily chosen occupant locations are used as default values
for the graphical user interface QRA calculation.
These default occupants are assumed to have 2,000
exposed hours per occupant per year. The number, location
specifications, and exposed hours for these default occupants can be
edited by the user, and additional groups with occupants with separate
numbers, locations, and exposed hours can be specified by the user as
well.

Shutdown Scenario Consequences
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The scenario in which a leak is safely detected and isolated is assumed
to result in no fatalities for all occupant
positions :cite:`SAND2012-10150`, as shown in
Equation :eq:`ShutdownConseq`.

.. math:: c_{s, {\rm Shutdown}, l} = 0
   :label: ShutdownConseq

Dissipation Scenario Consequences
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The scenario in which a leak dissipates and does not ignite is assumed
to result in no fatalities for all of the occupant
positions :cite:`SAND2012-10150`, as shown in
Equation :eq:`DissipationConseq`.

.. math:: c_{s, {\rm Dissipation}, l} = 0
   :label: DissipationConseq

Jet Fire Scenario Consequences
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The consequences of a jet fire on facility occupants are calculated
using Equation :eq:`JetFireConseq`, in which
:math:`p_{{\rm fatal}, s, {\rm jetfire}, l}` is the probability of a
fatality from a jet fire for the leak size :math:`s` and occupant
location :math:`l`.

.. math:: c_{s, {\rm Jetfire}, l} = p_{{\rm fatal}, s, {\rm jetfire}, l}
   :label: JetFireConseq

The probability of a fatality from a jet fire is described in
:ref:`subsection-harmmodels`, which uses physical effect modeling
as described in :ref:`sec-physics`. Specifically,
the flame model described in
:ref:`subsection-Ekotojetflame` and multi-point
radiative heat flux model described in
:ref:`subsection-flame_rad` are used for this scenario.
These models are coupled to the developing flow models described in
:ref:`subsection-developingflow`. The heat flux
calculation is performed at each of the occupant locations, and the
resulting values are then used to estimate the probability of a fatality
at each of the occupant locations using the fatality probits in
:ref:`subsection-thermalharm`.

Jet Explosion Scenario Consequences
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The consequences of a jet explosion on facility occupants are calculated
using Equation :eq:`JetExplosionConseq`, in which
:math:`p_{{\rm fatal}, s, {\rm Jet Explosion}, l}` is the probability of a
fatality from a jet explosion for the leak size :math:`s` and occupant
position :math:`l`.

.. math:: c_{s, {\rm Jet Explosion}, l} = p_{{\rm fatal}, s, {\rm Jet Explosion}, l}
   :label: JetExplosionConseq

The probability of a fatality from a jet explosion is described in
:ref:`subsection-harmmodels`, which uses physical effect modeling
as described in :ref:`sec-physics`. The unconfined
overpressure model described in
:ref:`subsection-unconfinedOPmodel` is used for
this scenario; this assumes that the overpressure occurs outdoors or in
a large enough indoor space such that the overpressure is unconfined.
The overpressure calculation is performed at each of the occupant
locations, and the resulting values are then used to estimate the
probability of a fatality at each of the occupant locations using the
fatality probits in :ref:`subsection-overpharm`.

Pool Explosion Scenario Consequences
~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~~

The consequences of a pool explosion on facility occupants are calculated
using Equation :eq:`PoolExplosionConseq`, in which
:math:`p_{{\rm fatal}, s, {\rm Pool Explosion}, l}` is the probability of a
fatality from an explosion for the leak size :math:`s` and occupant
position :math:`l`.

.. math:: c_{s, {\rm Pool Explosion}, l} = p_{{\rm fatal}, s, {\rm Pool Explosion}, l}
   :label: PoolExplosionConseq

The probability of a fatality from a pool explosion is described in
:ref:`subsection-harmmodels`, which uses physical effect modeling
as described in :ref:`sec-physics`. The unconfined
overpressure model described in
:ref:`subsection-unconfinedOPmodel` is used for
this scenario, based on the unignited concentration from a cryogenic pool
as described in :ref:`subsection-pooling`.
As with the jet explosion, this assumes that the overpressure occurs outdoors or in
a large enough indoor space such that the overpressure is unconfined.
The overpressure calculation is performed at each of the occupant
locations, and the resulting values are then used to estimate the
probability of a fatality at each of the occupant locations using the
fatality probits in :ref:`subsection-overpharm`.

.. _subsection-harmmodels:

Harm and Loss Models
---------------------------

Probit models are used in HyRAM+ to estimate the probability of a
fatality for a given harmful
effect :cite:`GrothTchouvelevPSAM2014, GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017, SAND2012-10150`.
The probability of a fatality for the probit models in HyRAM+ is given
by Equation :eq:`probit`, which is the standard normal
cumulative distribution function evaluated at :math:`Y`; :math:`Y` is
obtained by the corresponding probit model (see
:ref:`subsection-thermalharm` and :ref:`subsection-overpharm`) :cite:`HyRAMTRMv1p0, SAND2012-10150`.
The standard normal cumulative distribution function :math:`\left(\Phi(x)\right)`
is the case in which the normal cumulative distribution function
:math:`\left(F(x | \mu, \sigma)\right)` has parameters of :math:`\mu = 0` and
:math:`\sigma = 1`.

.. math:: p_{\rm fatal} = F(Y | \mu = 5, \sigma = 1) = \Phi (Y - 5)
   :label: probit

.. _subsection-thermalharm:

Thermal Harm
~~~~~~~~~~~~~~~~~~~~~

Equation :eq:`TDU` calculates the harm, as a thermal dose
unit :math:`(V)`, from a radiant heat
flux :cite:`HyRAMTRMv1p0, SAND2012-10150`. This calculation
uses the heat flux intensity (:math:`I`, in W/m\ :math:`^2`) and
exposure time (:math:`t`, in seconds). The default thermal exposure time
used in the current version of HyRAM+ is 30 s (see :ref:`note below <thermal_exposure_time_note>`), 
but users may modify this value. This default value was selected based on multiple literature
sources that include the ability of a person to move away from a heat
source such that they are not exposed for longer than 30 seconds :cite:`GreenBook, Raj2008`.

.. math:: V = I^{(4/3)} t
   :label: TDU

.. _thermal_exposure_time_note:

.. note::
   The default thermal exposure time in HyRAM+ version 4.1 and earlier was
   60 s :cite:`HyRAMTRMv1p0, SAND2012-10150`.

The thermal probit models implemented in HyRAM+ are shown in
:numref:`tab-thermalprobits` :cite:`HyRAMTRMv1p0, SAND2012-10150`.
The probability of a fatality due to thermal harm is evaluated using the
probit value resulting from the equations in
:numref:`tab-thermalprobits` with
Equation :eq:`probit`.

.. table:: Thermal harm probit models where :math:`V` is the thermal dose (in units of :math:`(W/m^2)^{(4/3)} s`) :cite:`HyRAMTRMv1p0, SAND2012-10150`.
   :name: tab-thermalprobits

   +---------------------------------------------+--------------------------------------------+
   | Model                                       | Equation                                   |
   +=============================================+============================================+
   | Eisenberg :cite:`Tsao1979`                  | :math:`Y = -38.48 + 2.56 \times \ln(V)`    |
   +---------------------------------------------+--------------------------------------------+
   | Tsao & Perry :cite:`Tsao1979`               | :math:`Y = -36.38 + 2.56 \times \ln(V)`    |
   +---------------------------------------------+--------------------------------------------+
   | TNO :cite:`GreenBook`                       | :math:`Y = -37.23 + 2.56 \times \ln(V)`    |
   +---------------------------------------------+--------------------------------------------+
   | Lees :cite:`Lees1994`                       | :math:`Y = -29.02 + 1.99 \times \ln(0.5V)` |
   +---------------------------------------------+--------------------------------------------+

LaChance et al. :cite:`LaChance2011` recommended using
either the Eisenberg or the Tsao & Perry probit models for
hydrogen-related assessments. The HyRAM+ default for hydrogen is the
Eisenberg probit model for heat flux. This recommendation is based on
the fact that hydrogen flames are less radiative than hydrocarbon
flames, so the Tsao & Perry probit model may overpredict due to the
inclusion of infrared radiation. By contrast, the Tsao & Perry probit
may be more relevant for hydrocarbon fuels like methane and propane;
therefore, the Tsao & Perry probit is the default when methane or
propane is selected as the fuel. The TNO and Lees probit models account for
clothing, which may be appropriate for some situations, though may be
less conservative than the probits that do not account for clothing.

Structures can also be damaged by radiant heat flux, and it is possible
that structural damage can cause physical harm (fatalities) to humans,
which is the risk metric of interest within HyRAM+. However, significant
structural damage would require a long radiant heat flux exposure in
excess of 30 minutes :cite:`LaChance2011`; the fatality risk
due to thermal radiation from fires on structures and equipment is
assumed to be less significant than direct thermal exposure, since it is assumed that
people would be able to evacuate a building before thermal exposure
reaches a threshold for significant structural
damage :cite:`HyRAMTRMv1p0, SAND2012-10150`.


.. _subsection-overpharm:

Overpressure Harm
~~~~~~~~~~~~~~~~~~~~~~~~~~

The probit models to predict the harm from the effects of overpressures
that are implemented in HyRAM+ are shown in
:numref:`tab-OPprobits` :cite:`HyRAMTRMv1p0`. The
probability of a fatality due to overpressure is evaluated using the
probit value resulting from the equations in :numref:`tab-OPprobits` with Equation :eq:`probit`.
In this context, the overpressure is defined as the maximum pressure
above ambient.

.. table:: Overpressure probit models where :math:`P_s` is peak overpressure (Pa) and :math:`i` is the impulse of the shock wave (Pa\ :math:`\cdot`\ s) :cite:`HyRAMTRMv1p0`.
   :name: tab-OPprobits

   +------------------------------------------------------+---------------------------------------------------------------------------------------------------------------+
   | Model                                                | Equation                                                                                                      |
   +======================================================+===============================================================================================================+
   | Eisenberg - Lung                                     | :math:`Y = -77.1 + 6.91 \ln(P_s)`                                                                             |
   | hemorrhage :cite:`CCPS1999`                          |                                                                                                               |
   +------------------------------------------------------+---------------------------------------------------------------------------------------------------------------+
   | HSE - Lung                                           | :math:`Y = 5.13 + 1.37 \ln\left(\frac{P_s}{10^{5}}\right)`                                                    |
   | hemorrhage :cite:`HSE1991, HSEsupplement`            |                                                                                                               |
   +------------------------------------------------------+---------------------------------------------------------------------------------------------------------------+
   | TNO - Head impact :cite:`GreenBook`                  | :math:`Y = 5 - 8.49 \ln\left[\frac{2430}{P_s} + \frac{4.0 \times 10^{8}}{P_s i}\right]`                       |
   +------------------------------------------------------+---------------------------------------------------------------------------------------------------------------+
   | TNO - Structure                                      | :math:`Y = 5 - 0.22 \ln\left[\left(\frac{40000}{P_s}\right)^{7.4} + \left(\frac{460}{i}\right)^{11.3}\right]` |
   | collapse :cite:`GreenBook`                           |                                                                                                               |
   +------------------------------------------------------+---------------------------------------------------------------------------------------------------------------+

LaChance et al. :cite:`LaChance2011` recommended the use of
the TNO probit models in hydrogen risk assessments. A person inside a
structure would be more likely to be killed by the facility collapsing
than from lung damage :cite:`HyRAMTRMv1p0, SAND2012-10150`.
However, a person located outdoors would not be at risk of a structure
collapse; therefore, the HyRAM+ default is the TNO - Head Impact probit
model for explosion/overpressure effects.

.. note::
   Some of the unconfined overpressure models in :ref:`subsection-unconfinedOPmodel` only
   estimate peak overpressure, not impulse values, so they cannot be used
   with probit models that include an impulse term (the TNO probit models).

.. _subsection-risk_metrics:

Risk Metrics
-------------------

HyRAM+ risk calculations are done using the Potential Loss of Life (PLL)
metric, which expresses the expected number of fatalities for a group of
people per system-year. The PLL calculation is shown in
Equation :eq:`PLL`, where :math:`f_{s,o}` is the annual
frequency (see :ref:`subsection-scenarios`) and :math:`c_{s,o}` is
the consequence (see :ref:`subsection-consequence`) of leak size
:math:`s` with outcome
:math:`o` :cite:`HyRAMTRMv1p0, GrothHecht2017`.

.. math:: {\rm PLL} = \sum_{s,o} f_{s,o} c_{s,o}
   :label: PLL

In order to determine the relative contribution of individual scenarios
(leak size and outcome) to the total risk, the contribution to the PLL
can be calculated as in Equation :eq:`PLL_contrib`
based on the fraction of the total PLL that each individual scenario
contributes.

.. math:: {\rm PLL\ Contribution}_{s,o} = \frac{f_{s,o} c_{s,o}}{\rm PLL}
   :label: PLL_contrib

Another risk metric calculated by HyRAM+ is the Fatal Accident Rate
(FAR), which is the expected number of fatalities for a group of people
per 100 million exposed hours. The FAR is calculated using
Equation :eq:`FAR`, where :math:`N_{\rm Pop}` is the number
of exposed people, :math:`h_{\rm Year}` is the number of exposed hours
for the year, and dividing by 8760 converts from years to hours
(exposure of 24 hours per day and 365 days per
year) :cite:`HyRAMTRMv1p0, GrothHecht2017, SAND2012-10150`.

.. math:: {\rm FAR} = {\rm PLL} \frac{10^{8}}{h_{\rm Year}} = {\rm PLL} \frac{10^{8}}{N_{\rm Pop} \times 8760}
   :label: FAR

The third metric calculated in HyRAM+ is the Average Individual Risk
(AIR), which is the average number of fatalities per year per exposed
individual and is based on the number of hours the occupant is exposed
to the hazard :cite:`GrothHecht2017`. The AIR is calculated
using Equation :eq:`AIR`, where :math:`h_{\rm Exposed}` is
the number of hours that a person spends at the facility annually (e.g.,
2000 hours for a full-time
worker) :cite:`HyRAMTRMv1p0, SAND2012-10150`.

.. math:: {\rm AIR} = {\rm PLL} \frac{h_{\rm Exposed}}{h_{\rm Year}} = h_{\rm Exposed} \times {\rm FAR} \times 10^{-8}
   :label: AIR

.. _subsection-uq:

Uncertainty Quantification
--------------------------

HyRAM+ calculates risk deterministically, where
each input is explicitly defined and set to a single value. However,
the complexity of flammable fuel systems can make having high confidence in
exact values for all of the needed inputs challenging and this can make the 
resulting risk calculations potentially misleading. To address this, uncertainty
quantification (UQ) methods are provided in HyRAM+ to incorporate this
uncertainty/variability into risk predictions.

The HyRAM+ QRA UQ model is predicated on Monte Carlo sampling, which uses
many independent pseudo-random iterations of the risk calculation to
quantify how uncertain inputs affect risk outcomes. HyRAM+
assumes all uncertain inputs are random variables that are
probabilistically sampled from the given distribution functions. 
HyRAM+ will use these parametric distributions to generate and apply the
input values for the QRA for each sample. In other words, the UQ model will
run many QRA simulations, with different sampled values for the uncertain parameters
applied in each QRA. The combined outputs of all the QRA simulations
provide a distribution of the risk metrics of interest, which shows a
more holistic picture of the risk uncertainty for a system to better
inform decision making.

.. seealso::

   An example of a preliminary version of the HyRAM+ QRA UQ model can be found in Schroeder and Brooks :cite:`Schroeder2024`.

.. _subsection-UQinputs:

Inputs
~~~~~~

HyRAM+ version 7.0 allows for nearly all QRA inputs to be uncertain.
The only exceptions to this (i.e., inputs that are not able to be specified
as uncertain) are shown in :numref:`tab-UnsamplableQRAInputs`. All other QRA inputs are able to
be specified as either uncertain (in which a distribution will be specified)
or as a constant value. This allows users to hold some input variables constant
while studying uncertainty in other parameters.

.. table:: HyRAM+ QRA inputs that are not able to be specified as uncertain
   :name: tab-UnsamplableQRAInputs

   =================== =================================================
   Input               Description
   =================== =================================================
   `rel_species`       Flammable gas species
   `rel_phase`         Phase of flammable gas species
   `component_set`     Components to include in calculation
   `overp_method`      Method of calculating unconfined overpressure
   `thermal_probit_id` Probit model used to calculate thermal harm
   `overp_probit_id`   Probit model used to calculate overpressure harm
   `nozzle_model`      Notional nozzle model
   `verbose`           Level of detail to output to command line
                       (not available in GUI)
   =================== =================================================

The HyRAM+ QRA UQ model supports several types of probability distributions,
which are outlined in :numref:`tab-IncludedProbDistributions`.
These distributions use the SciPy statistics Python package
(``scipy.stats``) :cite:`2020SciPy-NMeth`; more specifics on
the listed probability distributions can be found in the `SciPy user
documentation <https://docs.scipy.org/doc/scipy/reference/stats.html>`__.

.. table:: Probability distributions available in the HyRAM+ QRA UQ model
   :name: tab-IncludedProbDistributions

   =================== =================================================
   Distribution        Parameters
   =================== =================================================
   Deterministic       Value
   Normal              :math:`\mu`, :math:`\sigma`
   Lognormal           :math:`\mu`, :math:`\sigma`
   Beta                :math:`\alpha`, :math:`\beta`
   Truncated Normal    :math:`\mu`, :math:`\sigma`, Lower & Upper Bounds
   Truncated Lognormal :math:`\mu`, :math:`\sigma`, Lower & Upper Bounds
   Uniform             Lower & Upper Bounds
   =================== =================================================

Some of the QRA UQ inputs have default uncertainty distributions; these
are described in :ref:`subsection-UQinputs-defaultleakfreqs`,
:ref:`subsection-UQinputs-defaultdispenserfails`, and
:ref:`subsection-UQinputs-defaultlocs`.

.. note::
   Previous versions of HyRAM/HyRAM+ had a mixture of uncertain and
   deterministic inputs in the QRA calculation. This included the
   component leak frequencies and dispenser failure probabilities,
   that had specified input distributions; for those inputs, only the 
   mean or median values were used in the QRA calculations. Previously
   the occupant locations could be specified by input distributions,
   and those were sampled probabilistically. Now nearly any QRA input
   can be sampled, and mean/median values are not used.

.. _subsection-UQinputs-defaultleakfreqs:

Default Component Leak Frequency Distributions
""""""""""""""""""""""""""""""""""""""""""""""

In HyRAM+ QRA UQ, the annual frequency of a random leak
:math:`(f_{{\rm Leak}, c, s})` for component :math:`c` and leak size
:math:`s` has default uncertainty distributions that were developed as 
a lognormal distribution with
parameters :math:`\mu` and :math:`\sigma`, as noted in
Equation :eq:`LognormalDistribution`
:cite:`GrothTchouvelevPSAM2014, GrothHechtICHS2015, HyRAMTRMv1p0, GrothHecht2017, SAND2012-10150`.
The :math:`\mu` and :math:`\sigma` parameters are obtained from fitted
distributions based on the reported distribution results from each of
the original sources (see below) :cite:`HyRAMTRMv4p0`.

.. math:: f_{{\rm Leak}, c, s} \sim {\rm Lognormal}(\mu, \sigma^2)
   :label: LognormalDistribution

The default values for compressed hydrogen are based on generic system
leak frequencies and data from compressed hydrogen systems developed by
LaChance et al. :cite:`SAND2009-0874` and updated by both
Groth et al. :cite:`SAND2012-10150` and Glover et
al. :cite:`Glover2020`. For liquid hydrogen, leak
frequencies are determined using gaseous hydrogen and liquefied natural
gas data as described by Brooks et al. :cite:`Brooks2021`.
For compressed methane, values from the analysis by Brooks et al. are
used :cite:`Brooks2022`. For liquid methane, the analysis
described by Mulcahy et al. :cite:`Mulcahy2021` is used. For
propane, values are estimated by Brooks and
Ehrhart :cite:`Brooks2023` based on generic and liquid
propane gas data. The leak frequency parameters for the "filter"
component are updated for gaseous hydrogen, gaseous methane, and propane
from the values in Brooks et al. :cite:`Brooks2024`.

Not all components have default leak frequency distributions for all fuel types.
Therefore, if a user specifies a non-zero number of a component, and that component does not have a default for the fuel type in question,
the user will need to input leak frequency distribution parameters for that component.
If a user has data for these components for a specific fuel, they can be updated.
If a user does not have specific information for these components for the specific fuel of
interest, leak frequency distribution parameters for another fuel or
another component could be used as a proxy.

The default leak frequency distributions for each component are shown in
:numref:`fig-LeakFreqDistGH2`, :numref:`fig-LeakFreqDistLH2`, :numref:`fig-LeakFreqDistGCH4`,
:numref:`fig-LeakFreqDistLCH4`, and :numref:`fig-LeakFreqDistC3H8`.
For each of these box-and-whisker plots, the thick central line is the median leak 
frequency, the boxes show the 25th and 75th percentiles of the distribution and the whiskers
show the 5th and 95th percentiles.
The default parameters and median values for the distributions are
listed in :numref:`tab-LeakFreqDists-GH2` for gaseous hydrogen,
:numref:`tab-LeakFreqDists-LH2` for liquid hydrogen,
:numref:`tab-LeakFreqDists-GCH4` for gaseous methane,
:numref:`tab-LeakFreqDists-LCH4` for liquid methane, and
:numref:`tab-LeakFreqDists-C3H8` for propane.

.. figure:: ../_static/trm/qra/LeakFreqDist_GaseousHydrogen.png
   :name: fig-LeakFreqDistGH2
   :width: 700.0px

   Gaseous hydrogen leak frequencies for the different components and each leak size


.. table:: Default lognormal distribution parameters for frequency of random leaks for individual components for gaseous hydrogen
   :name: tab-LeakFreqDists-GH2

   +-----------------+----------------------------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                                                |
   |                 +------------------------------+------------------------------+------------------------------+------------------------------+------------------------------+
   |                 | 0.01%                        | 0.1%                         | 1%                           | 10%                          | 100%                         |
   |                 +-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   |                 | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` |
   +=================+=============+================+=============+================+=============+================+=============+================+=============+================+
   | Compressor      | -2.3        | 0.3            | -4.1        | 0.5            | -5.4        | 0.8            | -8.8        | 0.7            | -11.1       | 1.2            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Vessel          | -13.5       | 0.7            | -13.6       | 0.6            | -14.1       | 0.6            | -14.6       | 0.6            | -15.3       | 0.6            |
   |                 |             |                |             |                |             |                |             |                |             |                |
   | (Tank/Cylinder) |             |                |             |                |             |                |             |                |             |                |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Filter          | -6.0        | 0.6            | -7.0        | 0.6            | -8.0        | 0.6            | -9.0        | 0.7            | -9.9        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Flange          | -3.9        | 1.5            | -6.1        | 1.1            | -8.3        | 2.1            | -10.5       | 0.7            | -12.7       | 1.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Hose            | -7.5        | 0.4            | -8.5        | 0.6            | -8.7        | 0.6            | -8.8        | 0.6            | -9.7        | 1.0            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Joint           | -10.3       | 0.2            | -12.3       | 0.9            | -11.8       | 0.5            | -11.8       | 0.6            | -12.0       | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Pipe            | -11.7       | 0.7            | -12.5       | 0.7            | -13.9       | 1.3            | -14.6       | 1.2            | -15.7       | 1.8            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Valve           | -5.9        | 0.3            | -7.4        | 0.4            | -9.8        | 1.1            | -10.6       | 0.6            | -12.2       | 1.4            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Instrument      | -7.4        | 0.7            | -8.5        | 0.9            | -9.1        | 0.9            | -9.2        | 1.1            | -10.2       | 1.5            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+


.. figure:: ../_static/trm/qra/LeakFreqDist_LiquidHydrogen.png
   :name: fig-LeakFreqDistLH2
   :width: 700.0px

   Liquid hydrogen leak frequencies for the different components and each leak size


.. table:: Default lognormal distribution parameters for frequency of random leaks for individual components for liquid hydrogen
   :name: tab-LeakFreqDists-LH2

   +-----------------+----------------------------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                                                |
   |                 +------------------------------+------------------------------+------------------------------+------------------------------+------------------------------+
   |                 | 0.01%                        | 0.1%                         | 1%                           | 10%                          | 100%                         |
   |                 +-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   |                 | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` |
   +=================+=============+================+=============+================+=============+================+=============+================+=============+================+
   | Vessel          | -7.3        | 1.8            | -8.9        | 2.6            | -10.5       | 2.1            | -12.1       | 2.7            | -13.7       | 3.1            |
   |                 |             |                |             |                |             |                |             |                |             |                |
   | (Tank/Cylinder) |             |                |             |                |             |                |             |                |             |                |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Flange          | -3.9        | 1.5            | -6.1        | 1.1            | -8.3        | 2.1            | -10.5       | 0.7            | -12.7       | 1.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Hose            | -7.5        | 0.4            | -8.5        | 0.6            | -8.7        | 0.6            | -8.8        | 0.6            | -9.7        | 1.0            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Joint           | -10.3       | 0.2            | -12.3       | 0.9            | -11.8       | 0.5            | -11.8       | 0.6            | -12.0       | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Pipe            | -11.7       | 0.7            | -12.5       | 0.7            | -13.9       | 1.3            | -14.6       | 1.2            | -15.7       | 1.8            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Valve           | -5.9        | 0.3            | -7.4        | 0.4            | -9.8        | 1.1            | -10.6       | 0.6            | -12.2       | 1.4            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+


.. figure:: ../_static/trm/qra/LeakFreqDist_GaseousMethane.png
   :name: fig-LeakFreqDistGCH4
   :width: 700.0px

   Gaseous methane leak frequencies for the different components and each leak size


.. table:: Default lognormal distribution parameters for frequency of random leaks for individual components for gaseous methane
   :name: tab-LeakFreqDists-GCH4

   +-----------------+----------------------------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                                                |
   |                 +------------------------------+------------------------------+------------------------------+------------------------------+------------------------------+
   |                 | 0.01%                        | 0.1%                         | 1%                           | 10%                          | 100%                         |
   |                 +-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   |                 | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` |
   +=================+=============+================+=============+================+=============+================+=============+================+=============+================+
   | Compressor      | -1.7        | 1.0            | -3.6        | 0.8            | -5.5        | 0.6            | -7.4        | 0.6            | -9.3        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Vessel          | -3.6        | 1.2            | -4.8        | 0.9            | -6.1        | 0.7            | -7.3        | 0.6            | -8.5        | 0.9            |
   |                 |             |                |             |                |             |                |             |                |             |                |
   | (Tank/Cylinder) |             |                |             |                |             |                |             |                |             |                |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Filter          | -6.0        | 0.6            | -7.0        | 0.6            | -8.0        | 0.6            | -8.9        | 0.7            | -9.9        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Flange          | -2.4        | 1.2            | -4.7        | 0.9            | -7.0        | 0.7            | -9.3        | 0.6            | -11.6       | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Hose            | -10.5       | 1.2            | -9.3        | 0.9            | -8.2        | 0.7            | -7.0        | 0.6            | -5.9        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Joint           | 0.5         | 1.1            | -1.5        | 0.8            | -3.4        | 0.6            | -5.4        | 0.5            | -7.3        | 0.6            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Pipe            | -2.5        | 1.2            | -4.2        | 0.9            | -5.9        | 0.9            | -7.6        | 0.6            | -9.3        | 0.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Valve           | -3.0        | 1.1            | -3.9        | 0.8            | -4.9        | 1.4            | -5.8        | 0.6            | -6.8        | 1.2            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Instrument      | -7.3        | 0.7            | -8.1        | 0.6            | -8.9        | 0.6            | -9.8        | 0.5            | -10.6       | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Heat Exchanger  | 0.6         | 1.3            | -1.1        | 1.0            | -2.7        | 1.1            | -4.4        | 0.6            | -6.0        | 0.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+


.. figure:: ../_static/trm/qra/LeakFreqDist_LiquidMethane.png
   :name: fig-LeakFreqDistLCH4
   :width: 700.0px

   Liquid methane leak frequencies for the different components and each leak size


.. table:: Default lognormal distribution parameters for frequency of random leaks for individual components for liquid methane
   :name: tab-LeakFreqDists-LCH4

   +-----------------+----------------------------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                                                |
   |                 +------------------------------+------------------------------+------------------------------+------------------------------+------------------------------+
   |                 | 0.01%                        | 0.1%                         | 1%                           | 10%                          | 100%                         |
   |                 +-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   |                 | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` |
   +=================+=============+================+=============+================+=============+================+=============+================+=============+================+
   | Vessel          | -7.6        | 1.1            | -8.9        | 2.2            | -10.1       | 1.9            | -11.4       | 2.4            | -12.7       | 3.2            |
   |                 |             |                |             |                |             |                |             |                |             |                |
   | (Tank/Cylinder) |             |                |             |                |             |                |             |                |             |                |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Flange          | -10.1       | 0.7            | -10.7       | 1.2            | -11.2       | 2.4            | -11.7       | 2.8            | -12.2       | 2.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Hose            | -13.4       | 0.7            | -11.7       | 0.6            | -10.1       | 4.2            | -8.5        | 0.9            | -6.8        | 3.6            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Joint           | 10.5        | 2.2            | 6.2         | 1.7            | 1.9         | 1.1            | -2.4        | 0.7            | -6.7        | 0.6            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Pipe            | -12.8       | 1.3            | -13.4       | 1.4            | -14.1       | 1.2            | -14.7       | 1.4            | -15.3       | 1.8            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Valve           | -9.4        | 0.7            | -10.1       | 1.0            | -10.7       | 1.2            | -11.3       | 1.9            | -11.9       | 1.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Heat Exchanger  | -6.1        | 1.0            | -7.0        | 1.3            | -8.0        | 1.4            | -9.1        | 2.3            | -10.1       | 1.6            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Vaporizer       | -4.8        | 2.5            | -3.6        | 1.9            | -2.5        | 1.2            | -1.3        | 0.7            | -0.1        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Transfer Arm    | -1.6        | 3.0            | -4.4        | 2.1            | -7.2        | 1.9            | -10.3       | 1.0            | -12.7       | 3.4            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+


.. figure:: ../_static/trm/qra/LeakFreqDist_Propane.png
   :name: fig-LeakFreqDistC3H8
   :width: 700.0px

   Propane (same default values for both gaseous and liquid) leak frequencies
   for the different components and each leak size

.. table:: Default lognormal distribution parameters for frequency of random leaks for individual components for propane
   :name: tab-LeakFreqDists-C3H8

   +-----------------+----------------------------------------------------------------------------------------------------------------------------------------------------------+
   | Component       | Leak Size                                                                                                                                                |
   |                 +------------------------------+------------------------------+------------------------------+------------------------------+------------------------------+
   |                 | 0.01%                        | 0.1%                         | 1%                           | 10%                          | 100%                         |
   |                 +-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   |                 | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` | :math:`\mu` | :math:`\sigma` |
   +=================+=============+================+=============+================+=============+================+=============+================+=============+================+
   | Compressor      | -5.7        | 0.7            | -6.7        | 0.7            | -7.8        | 1.6            | -8.8        | 0.7            | -9.8        | 1.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Vessel          | -8.7        | 1.0            | -9.4        | 1.8            | -10.0       | 2.6            | -10.7       | 2.0            | -11.3       | 4.2            |
   |                 |             |                |             |                |             |                |             |                |             |                |
   | (Tank/Cylinder) |             |                |             |                |             |                |             |                |             |                |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Filter          | -6.0        | 0.6            | -7.0        | 0.6            | -8.0        | 0.6            | -8.9        | 0.7            | -9.9        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Flange          | -10.1       | 0.7            | -10.8       | 1.1            | -11.6       | 2.2            | -12.4       | 0.6            | -13.2       | 1.6            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Hose            | -10.5       | 0.8            | -10.2       | 1.4            | -9.8        | 2.9            | -9.4        | 1.1            | -9.0        | 2.2            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Joint           | -0.1        | 2.5            | -1.8        | 1.9            | -3.6        | 1.2            | -5.3        | 0.7            | -7.0        | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Pipe            | -12.0       | 1.1            | -12.5       | 1.0            | -13.1       | 1.8            | -13.6       | 1.3            | -14.1       | 1.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Valve           | -9.3        | 0.6            | -9.9        | 1.1            | -10.5       | 2.7            | -11.1       | 1.2            | -11.7       | 2.2            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Instrument      | -7.3        | 0.7            | -8.1        | 0.6            | -8.9        | 0.6            | -9.8        | 0.5            | -10.6       | 0.7            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+
   | Transfer Arm    | -4.8        | 1.2            | -5.4        | 0.9            | -5.9        | 0.7            | -6.5        | 0.6            | -7.1        | 0.9            |
   +-----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+-------------+----------------+

.. _subsection-UQinputs-defaultdispenserfails:

Default Dispenser Failure Probability Distributions
"""""""""""""""""""""""""""""""""""""""""""""""""""

The default dispenser failure probabilities in HyRAM+ were estimated
from generic data from the offshore oil, process chemical, and nuclear
power industries as part of a risk assessment for indoor refueling of
hydrogen-powered forklifts :cite:`SAND2012-10150`.
:numref:`tab-DispenserFailureProbDists` shows the default
probability distributions and parameters for various types of
component-specific dispenser failures and
:numref:`tab-AccidentProbDists` shows the default accident
occurrence probability distributions and parameters for different types
of accidents for dispensers that are described in
:ref:`subsection-DispenserReleaseFreq`.

.. table:: Default probability distributions and parameters for dispenser failure
   :name: tab-DispenserFailureProbDists

   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Component     | Failure     | Variable                             | Distribution                                               | Parameters                  |
   |               | Mode        |                                      |                                                            |                             |
   +===============+=============+======================================+============================================================+=============================+
   | Nozzle        | Pop-off     | :math:`p_{\rm Nozzle\ Ejection}`     | :math:`\operatorname{Beta} \left(\alpha,\beta\right)`      | :math:`\alpha = 0.5`        |
   |               |             |                                      |                                                            +-----------------------------+
   |               |             |                                      |                                                            | :math:`\beta = 610415.5`    |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Nozzle        | Failure to  | :math:`p_{\rm Nozzle\ FTC}`          | Expected value                                             | :math:`0.002`               |
   |               | close       |                                      |                                                            |                             |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Breakaway     | Failure to  | :math:`p_{\rm Breakaway\ FTC}`       | :math:`\operatorname{Beta} \left(\alpha,\beta\right)`      | :math:`\alpha = 0.5`        |
   |               | close       |                                      |                                                            +-----------------------------+
   | coupling      |             |                                      |                                                            | :math:`\beta = 5031`        |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Pressure      | Failure to  | :math:`p_{\rm PRD\ FTO}`             | :math:`\operatorname{Lognormal} \left(\mu,\sigma^2\right)` | :math:`\mu = -11.74`        |
   | relief        | open        |                                      |                                                            +-----------------------------+
   | valve         |             |                                      |                                                            | :math:`\sigma = 0.67`       |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Manual valve  | Failure to  | :math:`p_{\rm Manual\ Valve\ FTC}`   | Expected value                                             | :math:`0.001`               |
   |               | close       |                                      |                                                            |                             |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Solenoid      | Failure to  | :math:`p_{\rm Solenoid\ Valve\ FTC}` | Expected value                                             | :math:`0.002`               |
   | valve         | close       |                                      |                                                            |                             |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+
   | Solenoid      | Common      | :math:`p_{\rm Common\ Cause\ FTC}`   | Expected value                                             | :math:`1.28 \times 10^{-4}` |
   | valves        | cause       |                                      |                                                            |                             |
   |               | failure     |                                      |                                                            |                             |
   +---------------+-------------+--------------------------------------+------------------------------------------------------------+-----------------------------+

.. table:: Default probability distributions for accident occurrence
   :name: tab-AccidentProbDists

   +----------------+-----------------------------------------------+-------------------------------------------------------+--------------------------+
   | Accident       | Variable                                      | Distribution                                          | Parameters               |
   +================+===============================================+=======================================================+==========================+
   | Drive-off      | :math:`p_{\rm DriveOff}`                      | :math:`\operatorname{Beta} \left(\alpha,\beta\right)` | :math:`\alpha = 31.5`    |
   |                |                                               |                                                       +--------------------------+
   |                |                                               |                                                       | :math:`\beta = 610384.5` |
   +----------------+-----------------------------------------------+-------------------------------------------------------+--------------------------+
   | Overpressure   | :math:`p_{\rm Overpressure\ During\ Fueling}` | :math:`\operatorname{Beta} \left(\alpha,\beta\right)` | :math:`\alpha = 3.5`     |
   | during fueling |                                               |                                                       +--------------------------+
   |                |                                               |                                                       | :math:`\beta = 310289.5` |
   +----------------+-----------------------------------------------+-------------------------------------------------------+--------------------------+

.. _subsection-UQinputs-defaultlocs:

Default Occupant Locations
""""""""""""""""""""""""""

By default, HyRAM+ includes a set of 9 occupants that are meant to
provide an example of workers within a station or facility. The
locations of these default occupants are assumed to be distributed with
a uniform distribution in the :math:`x`-direction between 1–20 m, a
constant height of 0 m (i.e., same height as the leak itself), and
distributed with a uniform distribution in the :math:`z`-direction
between 1–12 m.

The occupants are assumed not to occupy the
same physical space as the leak point, and so an exclusion radius is
used; if a generated occupant position is within the specified exclusion
radius, that position is rejected and another position generated. By
default, the exclusion radius is 0.01 m.

.. _subsection-UQworkflow:

Workflow
~~~~~~~~

The HyRAM+ QRA UQ model follows the following procedure:

#. **Input parsing:** HyRAM+ takes the distribution parameters and
   quantities for each uncertain input and arranges them into
   individual uncertain items to sample. The input parameters are then
   checked for validity (e.g., some input distributions have restrictions
   on zero or negative values for certain parameters).

#. **Sampling:** HyRAM+ samples each uncertain item from its defined
   probability distributions. The user sets the number of samples as an
   input to the QRA UQ model. The user also sets whether the sampling is
   performed using simple random sampling or Latin hypercube sampling,
   which is a sampling method designed to ensure more efficient coverage
   of the full input space than simple random sampling :cite:`McKay1992`.
   Deterministic inputs that are not uncertain are held constant for
   every sample.

#. **Calculating QRA for samples:** The UQ model sends sets of samples
   to the QRA model, and each set of samples functions as inputs to a
   standard QRA calculation. If the computer has multiple CPU cores
   available, the QRA simulations will run in parallel to reduce
   execution time.

#. **Compiling QRA results:** Once all QRA simulations are complete,
   HyRAM+ collects the QRA outputs (see
   :ref:`subsection-risk_metrics`) for all simulations and returns
   them to the user.
