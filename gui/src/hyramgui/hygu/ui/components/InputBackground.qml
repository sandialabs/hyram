/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls.Material

import "../"


// The one background every text input in hygu wears, so error / focus / read-only read
// the same everywhere: an error tints the fill and thickens a red border, focus
// thickens the accent border, and a read-only field is a flat muted box with no border
// (it is not something you can type into).
// NOTE for callers: pass `focused: parent.activeFocus`, not a bare `activeFocus` --
// inside a Control's `background` delegate a bare `activeFocus` resolves to the
// background item's own (always false), so the focus border never appeared.
Rectangle {
    property bool error: false
    property bool focused: false
    property bool readOnly: false
    // Pass `hovered: parent.hovered` -- same reason as `focused` above.
    property bool hovered: false

    radius: 4
    color: error ? Globals.color_input_error_bg
                 : (readOnly ? Globals.color_input_readonly_bg : Globals.color_input_bg)
    border.width: readOnly && !error ? 0 : ((focused || error) ? 2 : 1)
    // A hovered input darkens its border, so it reads as something you can type into
    // before you click it. A read-only box has no border and stays inert.
    border.color: error ? Globals.color_danger
                        : ((focused || (hovered && !readOnly)) ? Globals.color_accent
                                                              : Globals.color_border)
}
