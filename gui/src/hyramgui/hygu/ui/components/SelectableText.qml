/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import "../"


// Read-only, selectable text styled as a label. Use for values or body text users may copy.
TextEdit {
    id: root

    // Width to wrap inside. 0 leaves the text its natural width, so a short caption
    // never wraps; a paragraph passes its container's width.
    property int w: 0;

    color: Globals.color_primary
    font.pixelSize: Globals.labelFontSize
    wrapMode: TextEdit.WordWrap

    // Bind width only when supplied; feeding TextEdit.implicitWidth back causes a loop.
    Binding {
        target: root
        property: "width"
        value: root.w
        when: root.w > 0
    }

    readOnly: true
    selectByMouse: true
    // A label with a blinking caret in it reads as an input someone forgot to disable.
    // Selection still highlights without one.
    cursorVisible: false
}
