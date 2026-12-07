/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import "../"


Text {
    color: Globals.color_primary
    property int w: 780;

    font.pixelSize: Globals.contentFontSize + 1
    Layout.preferredWidth: w
    Layout.topMargin: Globals.spaceXs
    Layout.bottomMargin: Globals.spaceSm
    wrapMode: Text.WordWrap
    text: ''
    font.italic: true
}
