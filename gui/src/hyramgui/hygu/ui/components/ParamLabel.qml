/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import "../"


// A text label that shows `tipText` in a tooltip while the pointer hovers over it.
// Extends Text, so all label styling (text, font, width, textFormat, wrapMode,
// Layout.*) is set directly on the instance.
Text {
    id: root
    color: Globals.color_primary
    property string tipText: ""
    // Tooltip auto-hide, in ms. -1 means never: help stays as long as the pointer rests on
    // the label, since a timeout can pull long help out from under a reader.
    property int tipTimeout: -1

    horizontalAlignment: Text.AlignLeft
    // Parameter labels get a fixed column width; wrap so a long one doesn't run off the end
    // and lose its last words. Rows that hold these labels grow for the extra line.
    wrapMode: Text.WordWrap

    // for tooltip hover
    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
    }

    Tip {
        delay: Globals.tooltipDelay
        timeout: root.tipTimeout
        visible: root.tipText ? ma.containsMouse : false
        text: root.tipText
    }
}
