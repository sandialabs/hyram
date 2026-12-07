# Contributing to HyRAM+
This document describes the Hydrogen Plus Other Alternative Fuesl Risk Assessment Models ("HyRAM+") application development.
The application comprises a Qt-based GUI and a backend module written in Python.
Step-by-step instructions are included for setting up a development environment for both the GUI and scientific library.

# Changelog
For any significant changes made to the source code, it is expected that the change will be summarized in the [CHANGELOG](./CHANGELOG.md) document. Guidance and suggestions for how to best enter these changes in the changelog are [here](https://keepachangelog.com/en/1.1.0/). New changes should be added to the `[Unreleased]` section at the top of the file; these will be removed to a release section during the next public release.


# Table of Contents
[A. Repository Layout](#repo-layout)<br>

[B. GUI Development](#gui)<br>

&nbsp;&nbsp; [B.1. Development Environment Setup](#gui-dev)

&nbsp;&nbsp; [B.2. Building the HyRAM+ Application for Distribution](#gui-distr)

[C. HyRAM+ Module Development](#py-dev)<br>

&nbsp;&nbsp;[C.1 Package Layout](#py-layout)<br>

&nbsp;&nbsp;[C.2 Installation](#py-install)<br>

[D. HyRAM+ Usage](#py-usage)<br>



<a name="repo-layout">&nbsp;</a>
# A. Repository Layout
Development of HyRAM+ includes both the Qt GUI and the backend scientific Python module.
Source code is organized as follows:

```
$
├─── gui
│   ├─── build
│   │   ├─── windows
│   │   └─── mac
│   ├─── src
|   │   ├─── hyramgui
|   │   │   ├─── assets
|   │   │   ├─── forms
|   │   │   ├─── models
|   │   │   ├─── ui
|   │   │   └─── hygu
├─── src
│   └─── hyram
│       ├─── phys
│       ├─── qra
│       └─── utilities
└───tests
    ├─── gui
    └─── hyram
        ├─── phys
        ├─── qra
        └─── validation
```

* `src` - HyRAM+ scientific library Python package.
* `src/hyram` - HyRAM+ scientific library source code, including physics and quantitative risk assessment tools.
* `gui` - Qt-based multi-platform GUI Python package.
* `gui/build` - Scripts for building GUI installers for Windows, intel-based macOS, and Apple Silicon macOS.
* `gui/src` - GUI source code.
* `tests` - automated tests for both the GUI and HyRAM+ (`hyram`) packages.


<a name="gui">&nbsp;</a>
# B. GUI Development

The GUI uses PySide6 and Qt Quick/QML. Python controllers connect it to the
`hyram` backend; `.qml` files live under `gui/src/hyramgui/ui`.
PySide6 wheels supply the Qt runtime and QML engine. Qt Creator is optional;
no separate Qt SDK installation or Qt account is required.

<a name="gui-dev"></a>
## B.1. Development Environment Setup

### Install the development environment

Activate a Python 3.13 virtual environment. From the repository root,
install the requirements and both local packages. With uv available:

```bash
uv pip install --exclude-newer "7 days" -r gui/requirements-dev.txt -e . -e ./gui
```

The GUI is a separate package from the backend, so installing only the
repository-root package does not install the GUI. Use the same interpreter for
installation, launching, and testing. The pinned GUI dependency set is in
`gui/requirements.txt`.

### Launch and edit the GUI

From the repository root, with the development environment active:

```bash
cd gui/src/hyramgui
python main.py
```

For an IDE, select that environment's interpreter and use
`gui/src/hyramgui/main.py` as the run target. Edit QML under
`gui/src/hyramgui/ui`. On macOS, select the virtual environment's Python
executable rather than its resolved system-Python target.

### Run tests

From the repository root, enter `gui` and use its pytest configuration:

```bash
cd gui
python -m pytest
```

This collects `tests/gui`, the backend tests under `tests/hyram`, and the shared
Hygu tests under `gui/src/hyramgui/hygu/tests`. For GUI-only tests, use
`python -m pytest ../tests/gui`. See the [tests README](tests/README.md) for
single-file examples and Windows offscreen-font setup.

Qt tests default to offscreen rendering. On Windows, make the system fonts
available before starting a direct pytest run in PowerShell:

```powershell
$env:QT_QPA_FONTDIR = Join-Path $env:WINDIR 'Fonts'
```

### Prepare a separate distribution environment

Activate a fresh virtual environment with the same Python version and target
architecture. From the repository root, install only the runtime/build requirements
and local packages:

```bash
uv pip install --exclude-newer "7 days" -r gui/requirements.txt -e . -e ./gui
```

Keep development-only packages, including pytest and Jupyter, out of this
environment. The PyInstaller specs reject those imports. Keep their Qt-module
filters and dependency checks enabled.

<a name="gui-distr"></a>
## B.2. Building the HyRAM+ Application for Distribution

Build on the target operating system using the clean distribution environment.
For macOS, the interpreter and installed wheels must match the target architecture.
An x86_64 build can use an Intel Mac or an x86_64 environment under Rosetta on
Apple Silicon; an arm64 build uses an arm64 environment.

For manual builds, keep the GUI version in `gui/pyproject.toml`,
`gui/src/hyramgui/app_settings.py`, both `app.spec` files, and the Windows
`installer.iss` consistent. Set `DEBUG = False` in `app_settings.py`.
The backend package has its own version metadata.

<a name="distr-win"></a>
### Windows

Install Inno Setup 6 and configure the signing tool named by `SignTool` in
`gui/build/windows/installer.iss`. Signed releases also need the Windows SDK
signing tools and a valid code-signing certificate.

From the repository root, with the distribution environment active:

```powershell
cd gui/build/windows
python -m PyInstaller app.spec --noconfirm
.\dist\HyRAM\HyRAM.exe
```

After checking the bundled application, compile `installer.iss` with Inno Setup.
Its `OutputDir` is `installer`, relative to `gui/build/windows`. The script
reads the shared application identity from the built payload and uses the
bundled ICO for both shortcuts. Keep the payload's `assets` directory intact.

Install the resulting executable on a clean Windows machine and verify launch,
shortcuts, taskbar icons, and analyses. Passing source tests alone does not
verify an installed application.

<a name="distr-mac"></a>
### macOS

Install Xcode command-line tools. Signed, notarized releases require an Apple
Developer account, a Developer ID Application certificate, and a stored
`notarytool` credential profile. Keep credentials outside source control.
Set the macOS spec's `codesign_identity` to the full signing identity for the
certificate you intend to use.

From the repository root, with the matching distribution environment active:

```bash
cd gui/build/mac
python -m PyInstaller app.spec --noconfirm
open dist/HyRAM.app
```

After checking the bundle, verify its signature and create a disk image:

```bash
codesign --verify --deep --strict --verbose=2 dist/HyRAM.app
hdiutil create -volname "HyRAM" -srcfolder dist/HyRAM.app \
    -ov -format UDZO "dist/HyRAM-<version>-macos.dmg"
xcrun notarytool submit "dist/HyRAM-<version>-macos.dmg" --wait \
    --keychain-profile "<Profile>"
xcrun stapler staple "dist/HyRAM-<version>-macos.dmg"
```

Verify the notarized image by downloading and installing it on the target
architecture. Keep signature, notarization, and installed-launch checks separate
from source test results.

### References

- [Qt Quick and QML](https://doc.qt.io/qt-6/qmlapplications.html)
- [PyInstaller usage](https://pyinstaller.org/en/stable/usage.html)
- [PyInstaller macOS signing](https://pyinstaller.org/en/stable/feature-notes.html#macos-binary-code-signing)
- [Apple notarization](https://developer.apple.com/documentation/security/notarizing-macos-software-before-distribution)

<a name="py-dev">&nbsp;</a>
# C. Python HyRAM+ Module Development

This section describes the layout, usage, and front-end integration of the Python HyRAM+ module. 
The complete package source code can be cloned from the [HyRAM+ Github page](https://github.com/sandialabs/hyram).

The standalone Python package source code can also be downloaded from [PyPI](https://pypi.org/project/hyram/#files) or from [Conda-Forge](https://anaconda.org/conda-forge/hyram/files).

For more information about the installation, use, and developement of the Python HyRAM+ module specifically, see the [README](./src/hyram/README.md) file in the `src/hyram` directory.

<a name="py-layout">&nbsp;</a>
## C.1 Module Layout
HyRAM+ primarily consists of two sub-modules: physics and qra.

    ├───hyram
        ├───phys
        ├───qra
        └───utilities

The physics sub-module includes a `api.py` file for interacting with the main function calls programmatically.
The quantitative risk analysis algorithm can be found in `qra/analysis.py`.

<a name="py-install">&nbsp;</a>
## C.2 Installation

Install the HyRAM+ module via the `editable` flag (symbolic link) to enable modifications without re-installation.
Navigate to the repository root directory containing the `pyproject.toml` file, and run:
~~~~ 
pip install -e .
~~~~

This is especially useful with the `%load_ext autoreload` and `%autorelaod 2` commands in iPython/Jupyter Notebooks.





<a name="py-usage">&nbsp;</a>
# D. Python HyRAM+ Usage
QRA analysis can be executed via command-line through the `qra/analysis.py` file.
Physics analyses can be conducted via the `phys/api.py` file.
Docstrings are provided for details and guidance.
For more information about Python usage, see the [README](./src/hyram/README.md) file in the `src/hyram` directory.
