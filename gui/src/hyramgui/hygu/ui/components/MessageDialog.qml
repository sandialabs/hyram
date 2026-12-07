/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Controls.Material 2.12
import "../"


// Small header + body message / notice. Built on ModalCard for the shared surface and
// centering; renders its own header text (so `isCentered` can center both lines) rather
// than the ModalCard title bar, and shows no close button (dismiss via closePolicy).
ModalCard {
    property int w: 384
    property int h: 128
    property bool allowClose: true
    property bool isCentered: false
    property string header
    property string content

    width: w
    height: h
    showClose: false
    closePolicy: allowClose ? Popup.CloseOnEscape | Popup.CloseOnPressOutside : Popup.NoAutoClose

    ColumnLayout {
        anchors.fill: parent

        Text {
            color: Globals.color_primary
            Layout.fillWidth: true
            font.pixelSize: Globals.fontSizeXL
            text: header
            horizontalAlignment: isCentered ? Text.AlignHCenter : Text.AlignLeft
        }

        Text {
            color: Globals.color_primary
            Layout.fillWidth: true
            font.pixelSize: Globals.contentFontSize
            wrapMode: Text.WordWrap
            text: content
            horizontalAlignment: isCentered ? Text.AlignHCenter : Text.AlignLeft
        }
    }
}
