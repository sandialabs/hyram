/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick

import "../"


// The surface a host app's menu bar wears, so the toolbar reads as a distinct region
// rather than blending into the form beneath it: a flat fill closed by a hairline rule
// along its bottom edge.
//
// Intended as the `background` delegate of a QtQuick.Controls MenuBar. Its implicitHeight
// is what actually sets the bar's height -- a Control takes the larger of its content and
// its background -- so Globals.headerBarHeight is the single knob for both apps.
Rectangle {
    implicitHeight: Globals.headerBarHeight
    color: Globals.color_header_bg

    Rectangle {
        anchors.left: parent.left
        anchors.right: parent.right
        anchors.bottom: parent.bottom
        height: 1
        color: Globals.color_border
    }
}
