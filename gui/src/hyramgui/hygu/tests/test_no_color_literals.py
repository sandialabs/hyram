# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Guard: no colour literal may live outside ui/Globals.qml.

Dark theme is a matter of giving the tokens in Globals a second set of values. That only
works if nothing else names a colour, so this test fails on any hex literal or bare colour
keyword that creeps back into a component. See the Theme section of ui/Globals.qml.
"""
import re
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[1] / 'ui'

# Globals.qml IS the palette. DevBorder is a debug-only overlay that must stay lurid.
EXEMPT = {'Globals.qml', 'DevBorder.qml'}

# "transparent" is an absence of colour, not a palette choice, so it is always allowed.
ALLOWED_KEYWORDS = {'transparent'}

_HEX = re.compile(r'"#[0-9a-fA-F]{3,8}"')
_KEYWORD = re.compile(r'\bcolor:\s*"([a-zA-Z]+)"')
_COMMENT = re.compile(r'^\s*(//|\*|/\*)')


def _qml_files():
    return sorted(p for p in UI_DIR.rglob('*.qml') if p.name not in EXEMPT)


@pytest.mark.parametrize('path', _qml_files(), ids=lambda p: p.name)
def test_no_color_literals(path):
    offenders = []
    for lineno, line in enumerate(path.read_text().splitlines(), 1):
        if _COMMENT.match(line):
            continue
        if _HEX.search(line):
            offenders.append(f'{lineno}: {line.strip()}')
        for kw in _KEYWORD.findall(line):
            if kw not in ALLOWED_KEYWORDS:
                offenders.append(f'{lineno}: {line.strip()}')
    assert not offenders, (
        f'{path.name} names colours directly; add a token to ui/Globals.qml instead:\n  '
        + '\n  '.join(offenders))
