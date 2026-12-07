# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Guard: there is one font scale, it is in pixels, and nothing may leave it.

Qt multiplies `font.pointSize` by the platform's *logical* DPI over 72, and it reports 72
on macOS against 96 on Windows and Linux -- by convention, not by measuring the glass. The
same point value therefore rendered a third larger off macOS. `font.pixelSize` is stated in
logical pixels, which Qt already scales by devicePixelRatio for high-DPI screens, so it
lands at the same visual size on every platform.

Two bugs came out of having both scales at once, and neither was visible on a Mac:

1. Section headings quoted the pixel scale on `font.pointSize` and rendered at 21px on
   Linux against 16px on a Mac.
2. `SectionTitle` was switched from points to pixels while keeping a property called
   `fontSize`, so twelve call sites went on passing point-scale numbers into it and every
   one of their titles quietly lost a third of its size off macOS.

So: `font.pointSize` is banned outright, a component's own size property must name its
unit (`fontSizePx`), and the point tokens are gone from Globals.
"""
import re
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[1] / 'ui'

_POINT_SIZE = re.compile(r'\bfont\.pointSize\s*:')
# A size property must carry its unit; `fontSizePt` no longer exists, there being no points.
_UNITLESS_PROP = re.compile(r'property\s+int\s+\w*[fF]ontSize\s*:')
_POINT_PROP = re.compile(r'\w*[fF]ontSizePt\b')
_COMMENT = re.compile(r'^\s*(//|\*|/\*)')


def _qml_files():
    return sorted(UI_DIR.rglob('*.qml'))


def _offences(path):
    bad = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        if _COMMENT.match(line):
            continue
        if _POINT_SIZE.search(line):
            bad.append(f'{lineno}: font.pointSize -- the scale is pixels: {line.strip()}')
        if _POINT_PROP.search(line):
            bad.append(f'{lineno}: a *FontSizePt property -- points are gone: {line.strip()}')
    return bad


@pytest.mark.parametrize('path', _qml_files(), ids=lambda p: p.name)
def test_nothing_uses_point_sizes(path):
    bad = _offences(path)
    assert not bad, (
        f'{path.name} uses the point scale (see the Font Sizes section of ui/Globals.qml):'
        f'\n  ' + '\n  '.join(bad))


# Globals.qml IS the token file -- `labelFontSize` and friends are declared there by
# definition, so the unit-less-property check would flag every one of them.
@pytest.mark.parametrize('path', [p for p in _qml_files() if p.name != 'Globals.qml'],
                         ids=lambda p: p.name)
def test_size_properties_name_their_unit(path):
    bad = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        if _COMMENT.match(line):
            continue
        if _UNITLESS_PROP.search(line):
            bad.append(f'{lineno}: size property without a Px suffix -> {line.strip()}')
    assert not bad, (
        f'{path.name} has a font-size property whose name does not state its unit.\n'
        f'A caller cannot see which scale it is feeding, so name it fontSizePx:\n  '
        + '\n  '.join(bad))


def test_globals_has_no_platform_branched_font_tokens():
    """The isMac branches existed only to undo pointSize's DPI multiplication."""
    text = (UI_DIR / 'Globals.qml').read_text()
    bad = [line.strip() for line in text.splitlines()
           if 'isMac' in line and 'FontSize' in line and not _COMMENT.match(line)]
    assert not bad, (
        'Globals still branches a font token on the platform. On one pixel scale that is '
        'never needed:\n  ' + '\n  '.join(bad))


def test_app_font_matches_the_qml_token():
    """The Python-side application font and Globals.fontSizeSm are one number.

    They cannot reference each other, so nothing but this test stops them drifting -- and a
    font scale with two sources of truth is exactly how the point/pixel split arose. Read
    from the source rather than importing, because under one app's `pytest gui/` this file
    is collected from the submodule copy where the package is `<app>gui.hygu`, not `hygu`.
    """
    fonts_py = (UI_DIR.parent / 'utils' / 'fonts.py').read_text()
    fm = re.search(r'CONTROL_FONT_PX\s*=\s*(\d+)', fonts_py)
    assert fm, 'utils/fonts.py no longer declares CONTROL_FONT_PX'
    control = int(fm.group(1))

    gm = re.search(r'property\s+int\s+fontSizeSm\s*:\s*(\d+)', (UI_DIR / 'Globals.qml').read_text())
    assert gm, 'Globals.qml no longer declares fontSizeSm'
    token = int(gm.group(1))

    assert control == token, (
        f'CONTROL_FONT_PX is {control} but Globals.fontSizeSm is {token}; '
        f'the application font and the type scale must agree.')
