/*
 * Copyright 2024 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.Material


import "../"
import "../../"


// The one general-purpose button: an optional leading icon and a label. Leave `img`
// empty for a text-only button (the icon is dropped from the row, not merely blanked).
// `minWidth` gives a text-only button a sensible footprint.
Button {
    id: buttonId
    property alias tooltipRef: ttip;
    property color bgColor: Globals.btnColorDefault;
    property color btnIconColor: Globals.color_primary;
    property string img;
    property string btnText: "Button";
    property string tooltip;
    property int itemSpacing: 6
    property int iconSize: 14
    // Pixels. A button caption is body copy, not a heading.
    property int fontSizePx: Globals.contentFontSize - 1
    // Floor on the button's width, so a short label still gets a clickable footprint.
    property int minWidth: 0
    // Intrinsic height (default = standard/md). Override with Globals.buttonHeightSm
    // or Globals.buttonHeightLg for a different size. See Globals button-height notes.
    property int btnHeight: Globals.buttonHeight

    // font.pixelSize: 14
    Material.background: bgColor;
    Material.roundedScale: Material.SmallScale
    // Zero the Material insets so the painted button fills its full height and lines
    // up with same-height inputs/selectors (Material insets otherwise cut ~12px).
    topInset: 0
    bottomInset: 0
    leftInset: 0
    rightInset: 0
    implicitHeight: btnHeight
    // Hug the icon+label row. Material's default padding is large and asymmetric (24/16),
    // leaving centered content in a too-wide, right-heavy box; modest symmetric padding
    // tracks content width. The row is centered manually, so the implicitWidth override is
    // still needed or the button keeps its default (empty-text) implicit width.
    leftPadding: Globals.spaceMd
    rightPadding: Globals.spaceMd
    implicitWidth: Math.max(minWidth, rowLayout.implicitWidth + leftPadding + rightPadding)

    RowLayout {
        id: rowLayout
        spacing: itemSpacing
        anchors.centerIn: parent

        AppIcon {
            id: btnIcon
            // Layouts skip invisible items, so a text-only button has no icon gutter.
            visible: img !== ""
            source: img
            Layout.alignment: Qt.AlignVCenter
            iconColor: enabled ? btnIconColor : Globals.color_disabled
            size: iconSize
        }

        Text {
            Layout.alignment: Qt.AlignVCenter
            text: btnText
            color: buttonId.hovered ? Globals.color_accent : Globals.color_primary
            font.pixelSize: buttonId.fontSizePx
        }
    }

    hoverEnabled: true
    Tip {
        id: ttip
        delay: Globals.tooltipDelay
        visible: parent.hovered && tooltip !== ""
        text: tooltip
    }

    Accessible.role: Accessible.Button
    Accessible.name: btnText
    Accessible.description: tooltip
    Accessible.onPressAction: clicked()

    // Shared interaction states: lift on hover, settle when pressed, fade when disabled.
    opacity: enabled ? 1.0 : Globals.disabledOpacity
    Material.elevation: !enabled ? 0
                                 : (down ? Globals.elevationPressed
                                         : (hovered ? Globals.elevationHover : Globals.elevationRest))
}
