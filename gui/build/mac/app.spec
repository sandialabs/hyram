# -*- mode: python ; coding: utf-8 -*-

#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os
import re
import sys
import shutil
import subprocess
from pathlib import Path
from PyInstaller.utils.hooks import copy_metadata

# Ensure dev environment is not active, as it contains many modules that must not be included in build.
try:
    import jupyter
    print("ERROR - successful Jupyter import indicates development environment is active. Halting build.")
    sys.exit(1)
except Exception as err:
    print("jupyter package not found - proceeding with build.")
    pass

try:
    import pytest
    print("ERROR - successful pytest import indicates development environment is active. Halting build.")
    sys.exit(1)
except Exception as err:
    print("pytest package not found - proceeding with build.")
    pass

"""
Creates code bundle for macOS distribution.

This script also excludes license-incompatible modules according to:
https://doc.qt.io/qt-6/qtmodules.html#gpl-licensed-addons

NOTES
-----
PyInstaller version may have issues with most-recent setuptools/pip; this will throw an error for jaraco package.

"""

# Activates filtering to exclude incompatible Qt directories and files.
do_filtering = True

version_str = "7.0.0"
appname = "HyRAM"

build_dir = Path(os.getcwd())
repo_dir = build_dir.parent.parent.parent
app_dir = repo_dir.joinpath('gui/src/hyramgui')
lib_dir = repo_dir.joinpath('hyram')
dist_dir = build_dir.joinpath(f'dist/{appname}')
pyside_dir = build_dir.joinpath(f'dist/{appname}/PySide6')

print(f"Repo dir exists {repo_dir.exists()}: {repo_dir}")
print(f"App dir exists {app_dir.exists()}: {app_dir}")
print(f"Lib dir exists {lib_dir.exists()}: {lib_dir}")
print(f"Build dir exists {build_dir.exists()}: {build_dir}")


# Final step verifies that these dirs don't exist in output
pyside_dir_blacklist = [
    'QtCharts',
    'QtCoAP',
    'DataVisualization',
    'Lottie',
    'MQTT',
    'NetworkAuthorization',
    'QtQuick3D',
    'Timeline',
    'VirtualKeyboard',
    'Wayland',
    'Scene3D',

    'QtDataVisualization',
    'QtRemoteObjects',
    'QtSensors',
    'QtWebChannel',
    'QtWebSockets',

    # GPL-only Qt modules added since 6.6 (ported from helpr's GPL list). Not used by
    # HyRAM+ and excluded by the whitelist above; listed here so the build verifies absence.
    'QtGraphs',
    'QtGraphsWidgets',
    'QtGrpc',
    'QtProtobuf',
    'QtHttpServer',
    'QtQuick3DPhysics',
    'Qt5Compat',
]

# main.py selects Material, whose fallback is Basic.
unused_controls_styles = [
    'Fusion',
    'Imagine',
    'Universal',
    'FluentWinUI3',
    'Windows',
    'macOS',
    'iOS',
    'NativeStyle',
]

# items within PySide6 directory that must be included
pyside_whitelist = [
    'PySide6/libpyside6.abi3',
    'PySide6/libpyside6qml.abi3',
    'PySide6/QtCore.abi3.so',
    'PySide6/QtGui.abi3.so',
    'PySide6/QtNetwork.abi3.so',
    'PySide6/QtOpenGL.abi3.so',
    'PySide6/QtPrintSupport.abi3.so',
    'PySide6/QtQml.abi3.so',
    'PySide6/QtQuick.abi3.so',
    'PySide6/QtQuickControls2.abi3.so',  # main.py imports QQuickStyle from it
    'PySide6/QtSvg.abi3.so',
    'PySide6/QtWidgets.abi3.so',

    'PySide6/Qt/qml/Qt/labs/folderlistmodel/',
    'PySide6/Qt/qml/Qt/labs/qmlmodels/',
    'PySide6/Qt/qml/Qt/labs/platform/',

    'PySide6/Qt/qml/QtCore/',
    'PySide6/Qt/qml/QtQml/',
    'PySide6/Qt/qml/QtQuick/Controls/',
    'PySide6/Qt/qml/QtQuick/Dialogs/',
    'PySide6/Qt/qml/QtQuick/Layouts/',
    # Controls/Basic/SelectionRectangle.qml imports QtQuick.Shapes.
    'PySide6/Qt/qml/QtQuick/Shapes/',
    'PySide6/Qt/qml/QtQuick/Templates/',
    'PySide6/Qt/qml/QtQuick/Window/',
    'PySide6/Qt/qml/QtQuick/libqtquick2plugin.dylib',
    'PySide6/Qt/qml/QtQuick/plugins.qmltypes',
    'PySide6/Qt/qml/QtQuick/qmldir',
]


# top-level items that must be included. Other top-level exe's beginning with 'Qt' are excluded.
toplevel_exe_whitelist = [
    'QtQuick',
    'QtGui',
    'QtCore',
    'QtConcurrent',
    'QtQml',
    'QtQmlModels',
    'QtWidgets',
    'QtSvg',
    'QtQuickControls2Impl',
    'QtQuickTemplates2',
    'QtQuickControls2',
    'QtQuickDialogs2QuickImpl',
    'QtQuickDialogs2',
    'QtQuickLayouts',
    'QtQmlWorkerScript',
    'QtQmlCore',
    # Controls/Basic/SelectionRectangle.qml imports QtQuick.Shapes.
    'QtQuickShapes',
    'QtPrintSupport',
    'QtQuickDialogs2Utils',

    'QtLabsFolderListModel',
    'QtLabsQmlModels',

    'QtDBus',
    'QtNetwork',
    'QtOpenGL',

    # Transitive @rpath dependencies of the QtQuick / Effects / Pdf qml plugins that
    # actually load. These MUST be present or the QML engine fails to load its plugins
    # and the app hangs on a blank window. The list is the dynamic-link closure of the
    # bundled, non-excluded qml plugins (verified by the assertion at the end of this
    # spec). QtQuick.Controls dlopens the active style's *StyleImpl at runtime, so every
    # bundled Controls style needs its impl.
    'QtQmlMeta',
    'QtQuickControls2Basic',
    'QtQuickControls2BasicStyleImpl',
    'QtQuickControls2Material',
    'QtQuickControls2MaterialStyleImpl',
    'QtLabsPlatform',
]


# top-level items that must be excluded
toplevel_qt_blacklist = [
    'QtMultimedia',
    'QtMultimediaQuick',
    'QtQuick3DRuntimeRender',
    'QtQuick3D',
    'QtQuick3DUtils',
    'QtQuick3DEffects',
    'Qt3DCore',
    'Qt3DLogic',
    'Qt3DRender',
    'Qt3DInput',
    'Qt3DAnimation',
    'QtRemoteObjectsQml',
    'QtRemoteObjects',
    'QtVirtualKeyboard',
    'QtLabsAnimation',
    'QtLabsSharedImage',
    'QtCharts',
    'QtOpenGLWidgets',
    'QtChartsQml',
    'QtWebEngineCore',
    'QtWebEngineQuick',
    'QtWebChannel',
    'QtDataVisualizationQml',
    'QtQuickTimeline',
    'Qt3DQuick',
    'Qt3DQuickRender',
    'QtSpatialAudio',
    'QtQuick3DHelpers',
    'Qt3DExtras',
    'Qt3DQuickExtras',
    'QtScxmlQml',
    'QtScxml',
    'QtQuick3DAssetImport',
    'QtQuick3DParticles',
    'QtWebEngineQuickDelegatesQml',
    'QtQuick3DAssetUtils',
    'QtLabsWavefrontMesh',
    'Qt3DQuickAnimation',
    'Qt3DQuickInput',
    'Qt3DQuickScene2D',
    'QtStateMachineQml',
    'QtStateMachine',
    'QtQmlXmlListModel',
    'QtQuickParticles',
    'QtQuick3DParticleEffects',
    'QtWebSockets',
    'QtSensors',
    'QtSensorsQuick',
    'QtDataVisualization',

    # GPL-only Qt modules added since 6.6 (ported from helpr's GPL list).
    'QtGraphs',
    'QtGraphsWidgets',
    'QtGrpc',
    'QtProtobuf',
    'QtHttpServer',
    'QtQuick3DPhysics',
    'QtCore5Compat',
]

# QML dirs are named by import path, not by the library their plugin loads
# (qml/QtQuick/Scene2D needs Qt3DQuickScene2D), so the lists above miss them.
qml_dir_aliases = [
    'Scene2D',
    'XmlListModel',
    'Particles',
    'StateMachine',
]


def filepath_whitelisted(filepath: str, whitelist: list):
    """ Checks if filepath is included in an item on whitelist. """
    for allowable in whitelist:
        if allowable in filepath or allowable == filepath:
            return True
    return False


def file_whitelisted(filepath: str, whitelist: list):
    """ Checks if file is included in an item on whitelist. """
    fp = Path(filepath)
    return fp.parts[0] in whitelist


def filter_output_files(lst):
    """
    Rebuilds file lists based on whitelists.
    DO NOT DISABLE THIS - it ensures only license-compatible modules are included.

    """
    print("Filtering output files...")
    to_keep = []
    for (dest, source, kind) in lst:
        if 'DS_Store' in source:
            print("Skipping DS_Store file")
            continue

        elif (Path(dest).parts and ('designer' in Path(dest).parts or 'DesignHelpers' in Path(dest).parts)
              or any(style in Path(dest).parts for style in unused_controls_styles)):
            print(f"Excluding (unused style): {dest}")
            continue

        elif 'PySide6/Qt/plugins' in dest:
            allowables = ['generic', 'iconengines', 'imageformats', 'platforms', 'styles']
            # The PDF and Lottie image formats link Qt libraries nothing else needs.
            if Path(dest).stem in ('libqpdf', 'libqlottievectorimage'):
                print(f"Excluding (unused imageformat): {dest}")
                continue
            if filepath_whitelisted(dest, allowables):
                to_keep.append((dest, source, kind))
                continue

        elif 'PySide6/Qt/lib' in dest:
            # PySide6 6.x ships the Qt C++ libraries as .framework bundles under
            # Qt/lib, and PyInstaller creates top-level Qt* symlinks that point into
            # them (e.g. QtCore -> PySide6/Qt/lib/QtCore.framework/Versions/A/QtCore).
            # Keep a framework iff its module is in toplevel_exe_whitelist, i.e. iff we
            # keep its top-level symlink. Dropping the framework while keeping the
            # symlink leaves a dangling link, which Gatekeeper rejects at launch
            # ("invalid destination for symbolic link in bundle" -> app reported as
            # "damaged and should be moved to the Trash"). Deriving this from the same
            # list that governs the symlinks keeps the two in lock-step.
            framework = next(
                (p[:-len('.framework')] for p in Path(dest).parts if p.endswith('.framework')),
                None)
            if framework is not None and framework in toplevel_exe_whitelist:
                to_keep.append((dest, source, kind))
            continue

        elif 'PySide6/Qt' in dest:  # includes Qt* files like PySide6/QtCore.abi3.so
            if filepath_whitelisted(dest, pyside_whitelist):
                to_keep.append((dest, source, kind))
                continue

        # filter top-level linux exe's.
        elif 'PySide6' not in dest and 'Qt' in dest:
            if file_whitelisted(dest, toplevel_exe_whitelist):
                to_keep.append((dest, source, kind))
                continue

        else:
            to_keep.append((dest, source, kind))

    print("Filtering complete!")
    return to_keep


def post_build_cleanup(roots):
    """
    Defense-in-depth: actively remove GPL-licensed Qt modules that PyInstaller's
    binary-dependency analysis can re-pull into the output AFTER whitelist filtering.
    The whitelist in filter_output_files is the primary exclusion; this guarantees no
    GPL module ships even if one slips past it. DO NOT DISABLE.
    """
    print('== POST-BUILD CLEANUP ==')
    blacklist = pyside_dir_blacklist + toplevel_qt_blacklist + qml_dir_aliases

    def matches_blacklist(fpath):
        stem = fpath.stem
        normalized = stem.replace('Qt6', 'Qt', 1)  # libQt6Charts / Qt6Charts -> QtCharts
        for entry in blacklist:
            if entry in fpath.parts or entry in stem or entry in normalized:
                return True
        return False

    for root in roots:
        if not root.exists():
            continue
        for fpath in sorted(root.rglob('*'), reverse=True):
            if fpath.exists() and matches_blacklist(fpath):
                if fpath.is_dir():
                    shutil.rmtree(fpath)
                    print(f"Deleted dir: {fpath}")
                else:
                    fpath.unlink()
                    print(f"Deleted file: {fpath}")


def check_qml_imports(scan_root, qml_root):
    """Require QML modules, whose imports are invisible to the dynamic linker."""
    print(f'== QML IMPORTS: {scan_root} ==')
    pattern = re.compile(r'^\s*import\s+((?:QtQuick|QtQml|QtCore|Qt\.labs)[A-Za-z0-9_.]*)',
                         re.MULTILINE)
    missing = {}
    for qml in scan_root.rglob('*.qml'):
        parts = qml.relative_to(scan_root).parts
        # File-selector variants (+Fusion/FileDialog.qml) load only under that style, and
        # the styles the app never selects do not ship.
        if any(p.startswith('+') and p[1:] in unused_controls_styles for p in parts):
            continue
        text = qml.read_text(errors='replace')
        for match in pattern.finditer(text):
            module = match.group(1).rstrip('.')
            if not qml_root.joinpath(*module.split('.')).exists():
                missing.setdefault(module, set()).add(
                    qml.relative_to(scan_root).as_posix())

    assert not missing, (
        "Shipped QML imports modules that are not in the bundle - the QML engine will "
        "fail to resolve them at runtime:\n"
        + "\n".join(f"  {mod}  (imported by {', '.join(sorted(users)[:3])})"
                     for mod, users in sorted(missing.items()))
    )
    print('QML imports OK')


def prune_dead_plugins(pyside_roots):
    """Delete QML plugin directories whose backing Qt framework is absent."""
    print('== PRUNING DEAD PLUGINS ==')
    for root in pyside_roots:
        qml_root = root.joinpath('Qt/qml')
        if not qml_root.exists():
            continue
        present = {p.name[:-len('.framework')] for p in root.rglob('*.framework')}
        removed = []
        for plugin in sorted(qml_root.rglob('*.dylib')):
            if not plugin.is_file() or plugin.is_symlink() or not plugin.parent.exists():
                continue
            otool = subprocess.run(['otool', '-L', str(plugin)],
                                   capture_output=True, text=True).stdout
            needed = {m.group(1) for m in re.finditer(r'@rpath/(Qt[A-Za-z0-9_]+)', otool)}
            missing = sorted(needed - present)
            if missing:
                removed.append((plugin.parent.relative_to(root).as_posix(), missing))
                shutil.rmtree(plugin.parent)
        for path, missing in removed:
            print(f"Deleted dead plugin dir: {path} (needs {', '.join(missing)})")
        print(f"{len(removed)} dead plugin directories removed from {root}")


datas = [
    (app_dir.joinpath('ui'), 'ui/'),
    (app_dir.joinpath('ui/resources'), 'ui/resources/'),
    (app_dir.joinpath('hygu/ui'), 'hygu/ui/'),
    (app_dir.joinpath('hygu/resources'), 'hygu/resources/'),
    (app_dir.joinpath('assets'), 'assets/'),
    # Read at runtime by the About screen; single sources of truth at the repo root.
    (repo_dir.joinpath('COPYRIGHT.txt'), '.'),
    (repo_dir.joinpath('ACKNOWLEDGEMENTS.md'), '.'),
]
# Bundle hyram's package metadata so the About screen can read the author and
# maintainer lists from it (mirrors the project pyproject.toml).
datas += copy_metadata('hyram')
# must recurse these or xarray will throw error after build
# datas += copy_metadata('numpy', recursive=True)
# datas += copy_metadata('xarray', recursive=True)


res = Analysis(
    [app_dir.joinpath('main.py')],
    pathex=[
        app_dir,
        lib_dir,
    ],
    datas=datas,
    binaries=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)

# Remove DS_Store files

if do_filtering:
    # empty PySide6 dir
    if dist_dir.exists():
        shutil.rmtree(dist_dir.as_posix())

    if pyside_dir.exists():
        shutil.rmtree(pyside_dir.as_posix())

    # filter based on above whitelists
    res.binaries = filter_output_files(res.binaries)
    res.datas = filter_output_files(res.datas)

pyz = PYZ(res.pure)

exe = EXE(pyz,
          res.scripts,
          [],
          exclude_binaries=True,
          name=f'{appname}',
          debug=False,
          bootloader_ignore_signals=False,
          strip=False,
          upx=True,
          console=False,
          icon=f"icon.icns",
          disable_windowed_traceback=False,
          # argv_emulation=False,
          target_arch=None,
          codesign_identity="Developer ID Application",
          entitlements_file="entitlements.plist",
          contents_directory='.')

coll = COLLECT(exe,
               res.binaries,
               res.zipfiles,
               res.datas,
               strip=False,
               upx=True,
               upx_exclude=[],
               name=f'{appname}')

app = BUNDLE(coll,
             name=f'{appname}.app',
             icon="icon.icns",  # Mac requires icns file
             bundle_identifier=f"com.SandiaNationalLaboratories.{appname}",
             version=version_str,
             info_plist={
                 'NSPrincipalClass': 'NSApplication',
                 'NSAppleScriptEnabled': False,
                 'CFBundleName': 'HyRAM+',
                 'CFBundleDisplayName': 'HyRAM+',
                 'CFBundleDocumentTypes': [
                     {
                         'CFBundleTypeName': f'{appname}',
                         'CFBundleTypeRole': 'Editor',
                         'CFBundleTypeIconFile': 'Icon.icns',
                         # 'LSItemContentTypes': ['com.example.myformat'],
                         'LSItemContentTypes': ['public.hrm'],
                         'LSHandlerRank': 'Owner'
                     }
                 ]
             },
             )

if do_filtering:
    post_build_cleanup([dist_dir, build_dir.joinpath(f'dist/{appname}.app')])
    _app_pyside_dir = build_dir.joinpath(f'dist/{appname}.app/Contents/Frameworks/PySide6')
    prune_dead_plugins([pyside_dir, _app_pyside_dir])
    check_qml_imports(dist_dir, pyside_dir.joinpath('Qt/qml'))
    check_qml_imports(build_dir.joinpath(f'dist/{appname}.app'),
                      _app_pyside_dir.joinpath('Qt/qml'))

# Spot-check that filtering was applied
assert pyside_dir.joinpath('Qt/qml/Qt').exists()
assert pyside_dir.joinpath('Qt/qml/QtCore').exists()
assert pyside_dir.joinpath('Qt/qml/QtQuick').exists()
assert not pyside_dir.joinpath('Qt/qml/QtQuick3D').exists()

for item in toplevel_qt_blacklist:
    fpath = dist_dir.joinpath(item)
    assert not fpath.exists()

pyside_qml_dir = pyside_dir.joinpath('Qt', 'qml')
for item in pyside_dir_blacklist:
    fpath = pyside_qml_dir.joinpath(item)
    assert not fpath.exists()

# No qml plugin may ship without its library. Checked in the .app, which is what ships.
app_qml_dir = build_dir.joinpath(
    f'dist/{appname}.app/Contents/Frameworks/PySide6/Qt/qml')
for item in ('QtQuick/Scene2D', 'QtQuick/Particles',
             'QtQml/XmlListModel', 'QtQml/StateMachine'):
    assert not app_qml_dir.joinpath(item).exists(), f"orphaned qml plugin: {item}"

# The app imports Qt.labs.qmlmodels; the plugin is useless without its framework.
assert app_qml_dir.joinpath('Qt/labs/qmlmodels').exists()
assert build_dir.joinpath(
    f'dist/{appname}.app/Contents/Frameworks/PySide6/Qt/lib/'
    'QtLabsQmlModels.framework/Versions/A/QtLabsQmlModels').exists()
assert app_qml_dir.joinpath('Qt/labs/platform/liblabsplatformplugin.dylib').exists()
assert build_dir.joinpath(
    f'dist/{appname}.app/Contents/Frameworks/PySide6/Qt/lib/'
    'QtLabsPlatform.framework/Versions/A/QtLabsPlatform').exists()

assert do_filtering

# Gatekeeper requires every bundle symlink to resolve internally.
app_bundle = build_dir.joinpath(f'dist/{appname}.app')
assert app_bundle.joinpath('Contents/Frameworks/PySide6/QtOpenGL.abi3.so').exists(), \
    "QtQuick requires the PySide6.QtOpenGL binding at startup"
assert pyside_dir.joinpath('Qt/lib/QtCore.framework').exists(), \
    "QtCore.framework missing from bundle - Qt libraries were filtered out"
broken_symlinks = [p for p in app_bundle.rglob('*') if p.is_symlink() and not p.exists()]
assert not broken_symlinks, (
    "Broken symlinks in .app bundle - Gatekeeper will reject it as 'damaged':\n"
    + "\n".join(f"  {p} -> {os.readlink(p)}" for p in broken_symlinks[:25])
)

# Validate the dynamic-link closure: every @rpath/Qt* dependency of a bundled binary
# must resolve to a top-level Frameworks/<Module> entry, otherwise the QML engine fails
# to load its plugins and the app hangs on a blank window. This guard turns "app
# launches to a blank hang" into a build-time failure. allowed_absent covers only the
# blacklisted frameworks; qml plugins that would need them are deleted above rather
# than excused here, since a single import of one crashes the app at startup.
frameworks_dir = app_bundle.joinpath('Contents/Frameworks')
present_modules = {p.name for p in frameworks_dir.iterdir()}
allowed_absent = set(toplevel_qt_blacklist) | set(pyside_dir_blacklist)
unresolved = {}
for binary in frameworks_dir.rglob('*'):
    if not binary.is_file() or binary.is_symlink():
        continue
    if 'Mach-O' not in subprocess.run(['file', '-b', str(binary)],
                                      capture_output=True, text=True).stdout:
        continue
    otool = subprocess.run(['otool', '-L', str(binary)], capture_output=True, text=True).stdout
    for line in otool.splitlines()[1:]:
        m = re.match(r'@rpath/(Qt[A-Za-z0-9_]+)', line.strip())
        if m and m.group(1) not in present_modules and m.group(1) not in allowed_absent:
            unresolved.setdefault(m.group(1), binary.name)
assert not unresolved, (
    "Unresolved @rpath Qt dependencies - the app will hang/fail to load these plugins:\n"
    + "\n".join(f"  {mod}  (needed by {by})" for mod, by in sorted(unresolved.items()))
    + "\nAdd each missing module to toplevel_exe_whitelist (or blacklist its feature)."
)
