/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material
import "../"


Text {
    color: Globals.color_primary
    property int w: 100;
    property string tipText;

    Layout.preferredWidth: w
    width: w
    horizontalAlignment: Text.AlignLeft
    font.pixelSize: Globals.labelFontSize
    wrapMode: Text.WordWrap

    MouseArea {
        id: ma
        anchors.fill: parent
        hoverEnabled: true
    }

    Tip {
        delay: Globals.tooltipDelay
        visible: tipText ? ma.containsMouse : false
        text: tipText
    }
}
