# Copyright 2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
# Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
# You should have received a copy of the BSD License along with Hygu.

"""Guard: no `Text {}` may rely on QML's default colour.

A Text with no `color` renders #000000, and QML gives no way to retarget that default the
way Material.foreground retargets a Control's. Today the difference is invisible -- near
black on a near-white page -- so it went unnoticed in 147 places. Under a dark theme every
one of them is black text on a dark ground.

Components whose colour is genuinely the caller's to choose expose it as a property and
still bind `color` to their own default, so they are covered too.
"""
import re
from pathlib import Path

import pytest

UI_DIR = Path(__file__).resolve().parents[1] / 'ui'

# Matches both `Text {` and a delegate assignment such as `contentItem: Text {`.
_TEXT_OPEN = re.compile(r'^(\s*)(?:\w+:\s*)?Text\s*\{\s*$')
_COLOR = re.compile(r'^\s*color:')


def _bare_text_blocks(path):
    lines = path.read_text().splitlines()
    offenders, i = [], 0
    while i < len(lines):
        m = _TEXT_OPEN.match(lines[i])
        if not m:
            i += 1
            continue
        depth, j, has_color = 1, i + 1, False
        while j < len(lines) and depth > 0:
            depth += lines[j].count('{') - lines[j].count('}')
            if depth == 1 and _COLOR.match(lines[j]):
                has_color = True
            j += 1
        if not has_color:
            offenders.append(i + 1)
        i = j
    return offenders


@pytest.mark.parametrize('path', sorted(UI_DIR.rglob('*.qml')), ids=lambda p: p.name)
def test_every_text_sets_a_colour(path):
    offenders = _bare_text_blocks(path)
    assert not offenders, (
        f'{path.name} has Text blocks with no `color`, which renders #000000 and will be '
        f'invisible under a dark theme. Give them Globals.color_primary (or a role token). '
        f'Lines: {offenders}')
