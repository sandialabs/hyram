"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

Drift guard for the qmldir module type-lists.

hygu's ui directories are identified QML modules (each has a qmldir with a `module`
line + explicit `[singleton] <Type> <Version> <File>` declarations). Once a directory
has a qmldir, QML resolves that directory's types ONLY from the declarations - the
filename auto-discovery that applies to qmldir-less directories no longer happens
(see Qt "Module Definition qmldir Files"). So an out-of-sync qmldir silently breaks
BOTH the app-side module imports (import hygu.ui.components) AND hygu's own relative
directory imports (import "../components"). This test keeps every qmldir in exact
one-to-one correspondence with the .qml files beside it.
"""
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[1] / 'ui'

# Every ui directory that is a registered module, with its expected module URI.
QMLDIR_MODULES = {
    '.': 'hygu.ui',
    'components': 'hygu.ui.components',
    'components/buttons': 'hygu.ui.components.buttons',
    'parameters': 'hygu.ui.parameters',
    'pages': 'hygu.ui.pages',
}


def _parse_qmldir(path: Path):
    """Return (module_uri, {declared .qml filenames}) from a qmldir file."""
    module_uri = None
    declared = set()
    for raw in path.read_text().splitlines():
        line = raw.strip()
        if not line or line.startswith('#'):
            continue
        parts = line.split()
        if parts[0] == 'module':
            module_uri = parts[1]
        elif parts[0] == 'singleton':
            declared.add(parts[3])          # singleton <Type> <Version> <File>
        elif len(parts) == 3 and parts[2].endswith('.qml'):
            declared.add(parts[2])          # <Type> <Version> <File>
    return module_uri, declared


@pytest.mark.parametrize('subdir,module_uri', sorted(QMLDIR_MODULES.items()))
def test_qmldir_matches_directory(subdir, module_uri):
    d = UI_DIR if subdir == '.' else UI_DIR / subdir
    qmldir = d / 'qmldir'
    assert qmldir.is_file(), f'{module_uri}: missing qmldir at {qmldir}'

    declared_module, declared_files = _parse_qmldir(qmldir)
    assert declared_module == module_uri, (
        f'{qmldir}: module line is {declared_module!r}, expected {module_uri!r}')

    on_disk = {p.name for p in d.glob('*.qml')}

    missing = on_disk - declared_files          # a .qml exists but is not registered
    stale = declared_files - on_disk            # qmldir points at a non-existent file
    assert not missing, (
        f'{qmldir}: these .qml files are not declared (they would be invisible to '
        f'module AND relative imports): {sorted(missing)}')
    assert not stale, (
        f'{qmldir}: declares files that do not exist: {sorted(stale)}')
