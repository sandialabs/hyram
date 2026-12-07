# -*- mode: python ; coding: utf-8 -*-

#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os
import re
import shutil
import struct
import sys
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
Creates code bundle for Windows distribution.

This script also excludes license-incompatible modules according to:
https://doc.qt.io/qt-6/qtmodules.html#gpl-licensed-addons

cd gui/build/windows
pyinstaller .\app.spec --noconfirm

"""

# Specify included Qt directories and files to ensure incompatible (GPL) modules are excluded.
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
    # HyRAM+ and excluded by the whitelist below; listed here so the build verifies absence.
    'QtGraphs',
    'QtGraphsWidgets',
    'QtGrpc',
    'QtProtobuf',
    'QtHttpServer',
    'QtQuick3DPhysics',
    'QtQuickTimeline',
    'Qt5Compat',
]

pyside_qml_subdir_whitelist = [
    'QtCore',
    'QtQml',
    'QtQuick',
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

# Qt adds modules to this tree independently of the application's requirements.
pyside_qml_labs_whitelist = [
    'qmlmodels',        # DataTable imports Qt.labs.qmlmodels
    'folderlistmodel',  # the non-native file dialogs list directories through it
]

# Dependency closure is required only for imported modules and their implementations.
# Exact matches keep unrelated descendants such as QtQuick/Particles optional.
required_qml_dirs = [
    'qml/QtCore',
    'qml/QtQml',
    'qml/QtQml/Models',
    'qml/QtQml/WorkerScript',
    'qml/QtQuick',
    'qml/QtQuick/Controls',
    'qml/QtQuick/Controls/impl',
    'qml/QtQuick/Controls/Basic',
    'qml/QtQuick/Controls/Basic/impl',
    'qml/QtQuick/Controls/Material',
    'qml/QtQuick/Controls/Material/impl',
    'qml/QtQuick/Dialogs',
    'qml/QtQuick/Dialogs/quickimpl',
    'qml/QtQuick/Layouts',
    'qml/QtQuick/Shapes',
    'qml/QtQuick/Templates',
    'qml/QtQuick/Window',
    'qml/Qt/labs/qmlmodels',
    'qml/Qt/labs/folderlistmodel',
]

qt_file_whitelist = [
    # Microsoft's redistributable runtime is not a Qt module; retain it under the GPL filter.
    'msvcp140.dll',
    'msvcp140_1.dll',
    'msvcp140_2.dll',
    'msvcp140_codecvt_ids.dll',
    'vcruntime140.dll',
    'vcruntime140_1.dll',
    'concrt140.dll',

    'opengl32sw.dll',
    'pyside6.abi3.dll',
    'pyside6qml.abi3.dll',

    'Qt6Concurrent.dll',
    'Qt6Core.dll',
    'Qt6Gui.dll',
    'Qt6Network.dll',
    'Qt6OpenGL.dll',

    # Required by DataTable and the non-native file dialogs.
    'Qt6LabsQmlModels.dll',
    'Qt6LabsFolderListModel.dll',

    'Qt6Qml.dll',
    'Qt6QmlCore.dll',
    'Qt6QmlMeta.dll',
    'Qt6QmlModels.dll',
    'Qt6QmlWorkerScript.dll',
    # LocalStorage and XmlListModel are not imported; LocalStorage also requires Qt6Sql.

    'Qt6Quick.dll',
    'Qt6QuickControls2.dll',
    'Qt6QuickControls2Impl.dll',

    # The Material style plugin links against Basic too.
    'Qt6QuickControls2Basic.dll',
    'Qt6QuickControls2BasicStyleImpl.dll',
    'Qt6QuickControls2Material.dll',
    'Qt6QuickControls2MaterialStyleImpl.dll',

    'Qt6QuickDialogs2.dll',
    'Qt6QuickDialogs2QuickImpl.dll',
    'Qt6QuickDialogs2Utils.dll',

    'Qt6QuickLayouts.dll',
    # Controls/Basic/SelectionRectangle.qml imports QtQuick.Shapes.
    'Qt6QuickShapes.dll',
    'Qt6QuickTemplates2.dll',

    'Qt6Svg.dll',
    'Qt6Widgets.dll',

    'QtCore.pyd',
    'QtGui.pyd',
    'QtNetwork.pyd',
    'QtOpenGL.pyd',
    'QtQml.pyd',
    'QtQuick.pyd',
    'QtQuickControls2.pyd',  # main.py imports QQuickStyle from it
    'QtSvg.pyd',
    'QtWidgets.pyd',
]
qt_file_whitelist = {name.lower() for name in qt_file_whitelist}

# Misc. dirs not caught by above, that should be removed
dirs_to_delete = [
    pyside_dir.joinpath('qml/Qt/labs/animation'),
    pyside_dir.joinpath('qml/Qt/labs/platform'),
    pyside_dir.joinpath('qml/Qt/labs/sharedimage'),
    pyside_dir.joinpath('qml/Qt/labs/wavefrontmesh'),
]


def filter_output_files(lst):
    """
    Rebuilds file lists based on whitelists.
    DO NOT DISABLE THIS - it ensures only license-compatible modules are included.

    """
    to_keep = []
    for (dest, source, kind) in lst:
        if 'PySide6' in dest:
            fpath = Path(dest)
            parts = fpath.parts

            # For simplicity, check for main GPL modules first
            skip = False
            for entry in pyside_dir_blacklist:
                if entry in parts:
                    skip = True
                    break
            if skip:
                print(f"Excluding {fpath}")
                continue

            if 'translations' in parts:
                print(f"Excluding {fpath}")
                continue

            elif 'plugins' in parts:
                # The PDF image format links a Qt6Pdf library nothing else needs.
                if fpath.stem.lower() in ('qpdf', 'qlottievectorimage'):
                    print(f"Excluding (pdf imageformat): {fpath}")
                elif 'platforminputcontexts' not in parts and 'qmltooling' not in parts:
                    to_keep.append((dest, source, kind))

            elif 'qml' in parts:
                # qml/ sub-directories. The labs tree is whitelisted by module name; the
                # rest by top-level import name.
                if 'labs' in parts:
                    allowed = any(name in parts for name in pyside_qml_labs_whitelist)
                elif ('designer' in parts or 'DesignHelpers' in parts
                      or any(style in parts for style in unused_controls_styles)):
                    allowed = False
                else:
                    allowed = any(name in parts for name in pyside_qml_subdir_whitelist)
                if allowed:
                    to_keep.append((dest, source, kind))
                else:
                    print(f"Excluding {fpath}")

            else:
                # top-level DLLs and .pyd files
                if fpath.name.lower() in qt_file_whitelist:
                    to_keep.append((dest, source, kind))
                else:
                    print(f"Excluding {fpath}")

        else:
            to_keep.append((dest, source, kind))

    return to_keep


def post_build_cleanup():
    """
    Defense-in-depth: actively remove GPL-licensed Qt modules that PyInstaller's
    binary-dependency analysis can re-pull into the output AFTER whitelist filtering.
    The whitelist in filter_output_files is the primary exclusion; this guarantees no
    GPL module ships even if one slips past it. DO NOT DISABLE.
    """
    print('== POST-BUILD CLEANUP ==')
    for dirpath in dirs_to_delete:
        print(dirpath.as_posix())
        if dirpath.exists():
            try:
                shutil.rmtree(dirpath)
                print(f"Deleted {dirpath.as_posix()}")
            except OSError as e:
                print(f"Could not remove dir: {dirpath} - {e.strerror}")

    def matches_blacklist(fpath):
        stem = fpath.stem
        normalized = stem.replace('Qt6', 'Qt', 1)  # Qt6Charts.dll -> QtCharts
        for entry in pyside_dir_blacklist:
            if entry in fpath.parts or entry in stem or entry in normalized:
                return True
        return False

    for fpath in sorted(dist_dir.rglob('*'), reverse=True):
        if fpath.exists() and matches_blacklist(fpath):
            if fpath.is_dir():
                shutil.rmtree(fpath)
                print(f"Deleted dir: {fpath}")
            else:
                fpath.unlink()
                print(f"Deleted file: {fpath}")


def pe_imports(path):
    """Return a PE binary's imported DLLs without requiring dumpbin.

    Unparseable files are reported and skipped because this parser is a build check, not
    part of the bundle transformation.
    """
    try:
        data = path.read_bytes()
        if data[:2] != b'MZ':
            return None
        pe_off = struct.unpack_from('<I', data, 0x3c)[0]
        if data[pe_off:pe_off + 4] != b'PE\0\0':
            return None
        n_sections, = struct.unpack_from('<H', data, pe_off + 6)
        opt_size, = struct.unpack_from('<H', data, pe_off + 20)
        opt_off = pe_off + 24
        magic, = struct.unpack_from('<H', data, opt_off)
        # The data directory follows the optional header, whose size differs between
        # PE32 (0x10b) and PE32+ (0x20b); entry 1 is the import table.
        dir_off = opt_off + (96 if magic == 0x10b else 112)
        import_rva = struct.unpack_from('<I', data, dir_off + 8)[0]
        if not import_rva:
            return set()

        sections = []
        sec_off = opt_off + opt_size
        for i in range(n_sections):
            base = sec_off + i * 40
            v_size, v_addr, r_size, r_off = struct.unpack_from('<IIII', data, base + 8)
            sections.append((v_addr, max(v_size, r_size), r_off))

        def to_offset(rva):
            for v_addr, size, r_off in sections:
                if v_addr <= rva < v_addr + size:
                    return r_off + (rva - v_addr)
            return None

        names = set()
        table = to_offset(import_rva)
        if table is None:
            return None
        while True:
            entry = data[table:table + 20]
            if len(entry) < 20 or entry == b'\0' * 20:
                break
            name_rva = struct.unpack_from('<I', entry, 12)[0]
            if name_rva:
                off = to_offset(name_rva)
                if off is not None:
                    names.add(data[off:data.index(b'\0', off)].decode('ascii', 'replace'))
            table += 20
        return names
    except Exception as err:  # noqa: BLE001 - never fail the build on a parse problem
        print(f"Could not read imports from {path}: {err}")
        return None


def check_vc_runtime() -> None:
    """Require Qt's MSVCP imports beside the PySide6 DLLs on clean Windows PCs."""
    print('== VC++ RUNTIME ==')
    # A runtime under shiboken6 is not on PySide6's DLL search path.
    present = {path.name.lower() for path in pyside_dir.iterdir() if path.is_file()}
    missing = {}
    for library in ('Qt6Core.dll', 'Qt6Gui.dll'):
        imports = pe_imports(pyside_dir / library)
        if imports is None:
            raise RuntimeError(f"Cannot verify VC++ runtime imports for {library}")
        for dependency in sorted(imports):
            name = dependency.lower()
            if name.startswith('msvcp140') and name.endswith('.dll') and name not in present:
                missing.setdefault(name, []).append(library)
    if missing:
        raise RuntimeError(
            "VC++ runtime DLLs are missing from PySide6; the app will fail on clean Windows PCs:\n"
            + "\n".join(f"  {name} (needed by {', '.join(users)})"
                        for name, users in sorted(missing.items()))
            + "\nRetain these DLLs in PySide6 through qt_file_whitelist."
        )
    print('VC++ runtime OK')


def check_dependency_closure():
    """Require every Qt library imported by a bundled, loadable binary."""
    print('== DEPENDENCY CLOSURE ==')
    present = {p.name.lower() for p in dist_dir.rglob('*.dll')}
    unresolved = {}
    unused = {}

    for binary in sorted(dist_dir.rglob('*')):
        if not binary.is_file() or binary.suffix.lower() not in ('.dll', '.pyd', '.exe'):
            continue
        imports = pe_imports(binary)
        if imports is None:
            continue
        rel = binary.relative_to(dist_dir)
        # A qml plugin only matters if the app imports the module it backs; Qt ships
        # styles and modules HyRAM+ never touches, and their plugins are never dlopened.
        in_qml = 'qml' in rel.parts
        parent = rel.parent.as_posix()
        required = (not in_qml) or any(parent == d or parent.endswith('/' + d)
                                       for d in required_qml_dirs)
        for dep in imports:
            if dep.lower().startswith('qt6') and dep.lower() not in present:
                bucket = unresolved if required else unused
                bucket.setdefault(dep, []).append(rel.as_posix())

    if unused:
        print("Plugins for modules HyRAM+ does not import, whose libraries were filtered "
              "out (harmless, but they are dead weight in the installer):")
        for dep, users in sorted(unused.items()):
            print(f"  {dep} <- {', '.join(users[:3])}")

    assert not unresolved, (
        "Qt libraries are missing from the bundle - the app will fail to load these "
        "plugins and open a blank window:\n"
        + "\n".join(f"  {dep}  (needed by {', '.join(users[:3])})"
                    for dep, users in sorted(unresolved.items()))
        + "\nAdd each missing library to qt_file_whitelist."
    )
    print('Dependency closure OK')


def check_qml_imports(scan_root, qml_root):
    """Require QML modules, whose imports are invisible to the dynamic linker."""
    print(f'== QML IMPORTS: {scan_root} ==')
    pattern = re.compile(r'^\s*import\s+((?:QtQuick|QtQml|QtCore|Qt\.labs)[A-Za-z0-9_.]*)',
                         re.MULTILINE)
    missing = {}
    for qml in scan_root.rglob('*.qml'):
        # Loaded only by the macOS branch of main.qml; Windows does not ship its
        # native-menu plugin or the QtLabsPlatform runtime library.
        if qml.name == 'MacMenuBar.qml':
            continue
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


def prune_dead_plugins():
    """Delete QML plugin directories whose backing Qt library is absent."""
    print('== PRUNING DEAD PLUGINS ==')
    present = {p.name.lower() for p in dist_dir.rglob('*.dll')}
    removed = []
    for plugin in sorted(dist_dir.rglob('*.dll')):
        if 'qml' not in plugin.relative_to(dist_dir).parts:
            continue
        imports = pe_imports(plugin)
        if imports is None:
            continue
        missing = sorted(d for d in imports
                         if d.lower().startswith('qt6') and d.lower() not in present)
        if missing and plugin.parent.exists():
            removed.append((plugin.parent.relative_to(dist_dir).as_posix(), missing))
            shutil.rmtree(plugin.parent)

    for path, missing in removed:
        print(f"Deleted dead plugin dir: {path} (needs {', '.join(missing)})")
    print(f"{len(removed)} dead plugin directories removed")


res = Analysis(
        [app_dir.joinpath('main.py')],
        pathex=[
            app_dir,
            lib_dir,
        ],
        datas=[
            (app_dir.joinpath('ui'), 'ui/'),
            (app_dir.joinpath('hygu/ui'), 'hygu/ui/'),
            (app_dir.joinpath('hygu/resources'), 'hygu/resources/'),
            (app_dir.joinpath('assets'), 'assets/'),
            # Read at runtime by the About screen; single sources of truth at the repo root.
            (repo_dir.joinpath('COPYRIGHT.txt'), '.'),
            (repo_dir.joinpath('ACKNOWLEDGEMENTS.md'), '.'),
        # Bundle hyram's metadata so the About screen can read the author/maintainer lists.
        ] + copy_metadata('hyram'),
        binaries=[],
        hiddenimports=[],
        hookspath=[],
        hooksconfig={},
        runtime_hooks=[],
        excludes=[],
        noarchive=False,
)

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

exe = EXE(
        pyz,
        res.scripts,
        [],
        exclude_binaries=True,
        name=f'{appname}',
        debug=False,
        bootloader_ignore_signals=False,
        strip=False,
        upx=True,
        console=False,
        icon="icon.ico",
        disable_windowed_traceback=False,
        argv_emulation=False,
        target_arch=None,
        codesign_identity=None,
        entitlements_file=None,
        contents_directory='.',
)

coll = COLLECT(
        exe,
        res.binaries,
        res.zipfiles,
        res.datas,
        strip=False,
        upx=True,
        upx_exclude=[],
        name=f'{appname}',
)

if do_filtering:
    post_build_cleanup()
    prune_dead_plugins()
    check_dependency_closure()
    check_qml_imports(dist_dir, pyside_dir.joinpath('qml'))


# Spot-check that filtering was applied
assert pyside_dir.joinpath('Qt6Core.dll').exists()
check_vc_runtime()
assert pyside_dir.joinpath('qml/QtQuick/Layouts').exists()

# Pin the Material plugin's runtime-loaded dependencies.
for _required in ['Qt6QmlMeta.dll',
                  'Qt6QuickControls2Basic.dll', 'Qt6QuickControls2BasicStyleImpl.dll',
                  'Qt6QuickControls2Material.dll', 'Qt6QuickControls2MaterialStyleImpl.dll']:
    assert pyside_dir.joinpath(_required).exists(), (
        f"{_required} was filtered out of the bundle; the QtQuick/Material QML "
        f"plugins link against it and will fail to load. Add it to qt_file_whitelist."
    )

assert not pyside_dir.joinpath('Qt6Charts.dll').exists()
assert not pyside_dir.joinpath('Qt6QuickTimeline.dll').exists()

assert not pyside_dir.joinpath('qml/QtQuick/Timeline').exists()
assert not pyside_dir.joinpath('QtCharts').exists()

for item in pyside_dir_blacklist:
    fpath = pyside_dir.joinpath(item)
    assert not fpath.exists()

assert do_filtering
