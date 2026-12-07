# HyRAM+ Python Package

The Hydrogen Plus Other Alternative Fuels Risk Assessment Models (HyRAM+) Python package contains modules for the calculation of physical release and risk for alternative fuels.


## Installation

To install [HyRAM+ from the Python Package Index](https://pypi.org/project/hyram/), use the command:

```
pip install hyram
```

More instructions on installing Python packages with `pip` can be found [here](https://packaging.python.org/en/latest/tutorials/installing-packages/).

To install [HyRAM+ from Conda-Forge](https://anaconda.org/conda-forge/hyram), use the command:

```
conda install -c conda-forge hyram
```

More instructions on installing Python packages with `conda` can be found [here](https://docs.anaconda.com/anacondaorg/user-guide/howto/#use-packages).


## Usage

The HyRAM+ package can be utilized after installation using a standard Python import:
```python
import hyram
```

Specific models can be accessed within the HyRAM+ package.

The convenience wrappers that were previously exposed as `hyram.phys.api`
(`create_fluid`, `compute_mass_flow`, `analyze_jet_plume`, `jet_flame_analysis`,
`compute_overpressure`, and similar) are no longer part of this package; they now
live with the HyRAM+ GUI. The underlying model objects they wrapped remain here
and can be used directly.

The main risk calculation can be performed using `hyram.qra.analysis.conduct_analysis`.

The following are the main model objects that can be accessed using `hyram.phys`:
* `Fluid`
* `Orifice`
* `Jet`
* `Flame`
* `Wind`
* `Cryogen`
* `Surface`
* `Pool`
* `Source`
* `Enclosure`
* `Vent`
* `IndoorRelease`
* `BST_method`
* `TNT_method`
* `Bauwens_method`
* `DevelopingFlow`
* `Combustion`
* `FuelProperties`
* `NozzleFlow`

More information about the specific models and the inputs/outputs for each one can be found in the specific modules and in the [Python Package documentation](https://sandialabs.github.io/hyram/py/hyram.html).

## Documentation

The models and equations used in the HyRAM+ Python package are described in the Technical Reference Manual, located on the [HyRAM+ documentation](https://sandialabs.github.io/hyram/).


## Development/Modifications

To make changes to the source code, either for a specific need or to contribute to HyRAM+, please follow the instructions in the [CONTRIBUTING](https://github.com/sandialabs/hyram/blob/master/CONTRIBUTING.md) file for the HyRAM+ Python package.
