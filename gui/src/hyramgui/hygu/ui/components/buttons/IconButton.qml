/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material


import "../"
import "../../"


Button {
    property alias tooltipRef: ttip;
    // `flat` is QQC2 Button's own property, and it says exactly this: an icon sitting on the
    // page with no button behind it -- a collapse chevron, a help "?", a scroll-to-section
    // button. It is the same button; it just wears no surface and takes no elevation.
    property color bgColor: Globals.btnColorDefault;
    property color btnIconColor: Globals.color_primary;
    property string img;
    property string tooltip;
    // Rendered glyph height.
    property int iconSize: 24;
    // Intrinsic height (default = standard/md); override with a Globals button-height
    // token for a different size. Width keeps the square-ish 9:8 aspect.
    //
    // Flat buttons size their hit target from the glyph plus click room.
    property int btnHeight: flat ? iconSize + Globals.spaceSm : Globals.buttonHeight
    // Set false for chrome (the toolbar) so Tab lands on the form's first field. In-form
    // actions -- add a row, delete a row -- stay in the ring.
    property bool tabStop: true

    font.pixelSize: Globals.fontSizeMd
    Material.background: flat ? "transparent" : bgColor;
    Material.roundedScale: Material.SmallScale
    // Zero the Material insets so the painted button fills its full height and lines
    // up with same-height inputs/selectors (Material insets otherwise cut ~12px).
    topInset: 0
    bottomInset: 0
    leftInset: 0
    rightInset: 0
    implicitHeight: btnHeight
    implicitWidth: flat ? btnHeight : btnHeight * 9/8

    AppIcon {
        id: btnIcon
        source: img
        size: iconSize
        anchors.verticalCenter: parent.verticalCenter
        anchors.horizontalCenter: parent.horizontalCenter
        iconColor: enabled ? btnIconColor : Globals.color_disabled
    }

    hoverEnabled: true
    Tip {
        id: ttip
        delay: Globals.tooltipDelay
        visible: parent.hovered && tooltip !== ""
        text: tooltip
    }

    // An icon-only button has no text for a screen reader to read; its tooltip is the
    // only human-readable description it carries.
    Accessible.role: Accessible.Button
    Accessible.name: tooltip
    Accessible.description: tooltip
    Accessible.onPressAction: clicked()

    // Shared interaction states: lift on hover, settle when pressed, fade when disabled. A
    // flat button has no surface to lift, so it only fades.
    opacity: enabled ? 1.0 : Globals.disabledOpacity
    Material.elevation: (flat || !enabled) ? 0
                                           : (down ? Globals.elevationPressed
                                                   : (hovered ? Globals.elevationHover
                                                              : Globals.elevationRest))

    activeFocusOnTab: tabStop
}
