.. _sec-introduction:

Introduction
============

The Hydrogen Plus Other Alternative Fuels Risk Assessment Models (HyRAM+) software is a toolkit that provides publicly available models and default input values to enable straightforward and consistent safety assessments for hydrogen and other alternative fuel (i.e., natural gas and propane) systems.
The HyRAM+ quantitative risk assessment (QRA) calculation incorporates annual frequencies and probabilities of leaks or failures for both compressed gaseous and liquefied fuels, as well as probabilistic models for the effects of heat flux and overpressure.
HyRAM+ also contains experimentally validated models of various aspects of release behavior, including orifice flow, unignited dispersion, and flame behavior.
Installation files, links to the source code, and documentation are available at the `HyRAM+ website <https://hyram.sandia.gov>`_.

.. _subsection-design_goals:

Design Goals and Limitations
----------------------------

HyRAM+ was originally designed for the hydrogen safety, codes, and standards community to provide risk-informed insights for stakeholders by enabling risk and harm metric calculations for user-defined systems :cite:`GrothTchouvelevPSAM2014,GrothHechtICHS2015,HyRAMTRMv1p0,GrothHecht2017`.
HyRAM+ contains default inputs and reduced-order models, which users may use as a basis for comparing different system designs.
Default input values can be replaced by users with more specific information as needed.
Reduced-order models use simplifying assumptions to approximate behavior much more quickly than more complex high-fidelity models.
The physics models contained in HyRAM+ have been validated against available experimental data :cite:`HyRAM_5p1_Validation, LNG_validation, CNG_validation, propane_validation`.
There are some phenomena for which experimental validation is not available.
In these cases, HyRAM+ provides multiple model options that can be used to compare the effects of alternative models.

HyRAM+ is free and open source software: you can redistribute it and/or modify it under the terms of the GNU General Public License version 3, as published by the Free Software Foundation.
This program is distributed in the hope that it will be useful, but WITHOUT ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.
See the GNU General Public License for more details: `GNU General Public License <https://www.gnu.org/licenses/gpl-3.0.html>`_.

.. _subsection-summary_of_changes:

Summary of Changes Made
-----------------------

HyRAM+ is an open source software, meaning that changes to the code can be observed directly: https://github.com/sandialabs/hyram.
A summary of major changes to the software is included here for ease of reference.
More detailed changes are given in the source code changelog: https://github.com/sandialabs/hyram/blob/master/CHANGELOG.md.

The most significant changes for HyRAM+ version 7.0 from HyRAM+ version 6.1 are expanded and improved documentation with this web-based Technical Reference Manual 
and Sphinx-based package documentation, inclusion of an expanded and GUI accessible QRA :ref:`subsection-uq` 
(UQ) framework, and a new :ref:`subsection-pooling` physics model, which is also included in the QRA.

Other significant changes for this version of HyRAM+ include:

- Updated Jet and Flame physics to include wind-driven effects in the Python backend (not yet available in the GUI).
- Expanded the GUI to support probabilistic QRA studies with selectable sampling methods, reproducible seeds, run-cost estimates, dedicated UQ reports, and CSV export of all samples.
- Added interactive GUI visualizations for QRA results, including scenario risk ranking, annual leak frequency, outcome probabilities, and enhanced other analysis displays.
- Reorganized and simplified major portions of the QRA and physics codebase, including clearer module structure, renamed classes and modules, and more consistent APIs and outputs.