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


TextEdit {
    id: root

    // Optional help text. A HoverHandler rather than a MouseArea, so the label stays
    // selectable underneath it.
    property string tipText: ""

    Layout.alignment: Qt.AlignCenter
    horizontalAlignment: Text.AlignHCenter
    font.italic: true
    font.pixelSize: Globals.inputTopLabelFontSize
    Layout.maximumHeight: 14
    Layout.maximumWidth: 100
    readOnly: true
    selectByMouse: true

    HoverHandler { id: hoverHandler }

    Tip {
        visible: root.tipText !== "" && hoverHandler.hovered
        text: root.tipText
    }
}
