/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls.Material

import "../"


// The optional-icon + title row shared by SectionHeader and Section, so a
// collapsible section's title renders identically to a plain one.
Row {
    property string title
    property string iconSrc: ""
    // PIXELS, and named so no caller can forget: a point-scale number here would render a
    // third larger on Windows and Linux than on macOS (see the unit note in Globals).
    property int fontSizePx: Globals.fontH2
    property color textColor: Globals.headerColor
    property bool bold: true
    property bool italic: false
    property bool uppercase: false
    property int hAlign: Text.AlignLeft
    property real textOpacity: 1.0
    property alias titleRef: textId
    property alias iconRef: iconId

    spacing: Globals.spaceXs

    AppIcon {
        id: iconId
        enabled: iconSrc !== "";
        visible: iconSrc !== "";  // don't layout
        source: iconSrc
        iconColor: textColor
        anchors.verticalCenter: parent.verticalCenter
    }

    Text {
        id: textId
        text: title
        horizontalAlignment: hAlign
        anchors.verticalCenter: parent.verticalCenter
        font.pixelSize: fontSizePx
        font.bold: bold
        font.italic: italic
        font.capitalization: uppercase ? Font.AllUppercase : Font.MixedCase
        font.letterSpacing: uppercase ? 0.75 : 0
        color: textColor
        opacity: textOpacity
    }
}
