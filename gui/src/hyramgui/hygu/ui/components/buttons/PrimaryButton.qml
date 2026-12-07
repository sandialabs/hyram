/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.Material

import "../"
import "../../"


// Emphasized icon + label call-to-action button (Analyze, Calculate, ...). A single
// place for the accent/highlighted/bold-white-label style so every primary action
// looks identical. Set `accent` for a different color (blue vs blue-gray). Height is
// the shared lg button token; insets are zeroed so the painted pill fills that height
// and lines up with the inputs above it.
Button {
    id: root
    property color accent: Globals.color_accent
    property string img: 'bolt-solid'
    property string btnText: "Button";
    property int itemSpacing: 6
    property int iconSize: 16
    property int btnHeight: Globals.buttonHeightLg

    Material.roundedScale: Material.SmallScale
    Material.accent: accent
    highlighted: true
    topInset: 0
    bottomInset: 0
    leftInset: 0
    rightInset: 0
    leftPadding: Globals.spaceLg
    rightPadding: Globals.spaceLg
    implicitHeight: btnHeight
    // Size to the icon+label row (centered) plus padding, so the label never sits against
    // the edge. Callers wanting a fixed width (e.g. to match an input column) set
    // Layout.preferredWidth; the minimumWidth floor still keeps the button from shrinking
    // below its content+padding.
    implicitWidth: row.implicitWidth + leftPadding + rightPadding
    Layout.minimumWidth: implicitWidth

    Row {
        id: row
        anchors.centerIn: parent
        spacing: itemSpacing

        AppIcon {
            anchors.verticalCenter: parent.verticalCenter
            source: root.img
            size: root.iconSize
            iconColor: Globals.color_on_accent
        }

        Text {
            anchors.verticalCenter: parent.verticalCenter
            text: root.btnText
            font.pixelSize: Globals.fontSizeLg
            font.bold: true
            color: Globals.color_on_accent
        }
    }

    Accessible.role: Accessible.Button
    Accessible.name: btnText
    Accessible.onPressAction: clicked()

    // A raised, highlighted CTA -- Material handles its elevation from `highlighted`.
    // All this adds is the shared disabled treatment: fade as a whole.
    opacity: enabled ? 1.0 : Globals.disabledOpacity
}
