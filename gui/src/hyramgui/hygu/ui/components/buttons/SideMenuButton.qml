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


// Left-nav item: full-width flat button, left icon + label. `compact` is the shorter
// sub-item variant; `active` marks the current page with an accent left bar + tint +
// bold accent label.
Button {
    id: root

    property bool compact: false
    property bool active: false
    // Sub-item groups collapse to zero height (animated) when their parent page isn't
    // active. Callers bind this rather than driving implicitHeight imperatively.
    property bool expanded: true
    property color btnIconColor: Globals.color_primary
    property string img: ""
    property string btnText: "Button"
    property string tooltip: ""

    property color baseColor: compact ? Globals.formBgColor : Globals.sideMenuColor
    readonly property color accentColor: Globals.color_accent

    // Vertical breathing room around a compact item's label; full items are fixed-height.
    readonly property int _compactPad: 5
    readonly property int _compactMinHeight: 30

    // Compact sub-items size to their (possibly two-line) label; a fixed box would clip
    // wrapped labels and let neighbouring rows collide.
    readonly property int naturalHeight: compact
        ? Math.max(_compactMinHeight, btnLabel.contentHeight + 2 * _compactPad)
        : 70

    flat: true
    hoverEnabled: true
    padding: 0
    clip: true
    Material.roundedScale: Material.NotRounded
    implicitWidth: parent ? parent.width : 200
    width: implicitWidth
    implicitHeight: expanded ? naturalHeight : 0
    visible: implicitHeight > 0.5
    topInset: compact ? 0 : 1
    bottomInset: compact ? 0 : 1

    Behavior on implicitHeight { NumberAnimation { duration: 200 } }

    background: Rectangle {
        color: root.active ? Globals.color_accent_tint
                           : (root.hovered ? Qt.darker(root.baseColor, 1.04) : root.baseColor)

        // Accent bar on the active item's left edge.
        Rectangle {
            width: 4
            anchors { left: parent.left; top: parent.top; bottom: parent.bottom }
            color: root.accentColor
            visible: root.active
        }
    }

    contentItem: Item {
        AppIcon {
            id: btnIcon
            enabled: root.img !== ""
            source: root.img
            size: root.compact ? (Globals.isWindows ? 15 : 18) : 24
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            anchors.leftMargin: root.compact ? 16 : 12
            iconColor: root.active ? root.accentColor
                                   : (enabled ? root.btnIconColor : Globals.color_disabled)
        }

        Text {
            id: btnLabel
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: btnIcon.right
            anchors.leftMargin: root.compact ? 6 : 8
            anchors.right: parent.right
            anchors.rightMargin: Globals.spaceSm
            text: root.btnText
            font.pixelSize: root.compact ? Globals.fontSizeBase : Globals.fontSizeLg
            font.bold: root.active
            color: root.active ? root.accentColor : Globals.color_primary
            horizontalAlignment: Text.AlignLeft
            verticalAlignment: Text.AlignVCenter
            wrapMode: Text.WordWrap
            elide: Text.ElideRight
            maximumLineCount: 2
        }
    }

    // The nav sits against the window's left edge, so the tooltip opens to the RIGHT of
    // the item (over the form) rather than above it, where it would cover the item above.
    Tip {
        id: navTip
        delay: Globals.tooltipDelay
        visible: root.tooltip !== "" && root.hovered
        text: root.tooltip
        x: root.width + Globals.spaceSm
        y: Math.round((root.height - navTip.implicitHeight) / 2)
    }

    Accessible.role: Accessible.Button
    Accessible.name: btnText
    Accessible.description: tooltip
    Accessible.onPressAction: clicked()

    // Flat (see `flat: true` above): no elevation at rest and no hover lift -- a nav item
    // that rose off the page would fight the form beside it. The shared disabled
    // treatment still applies: fade as a whole.
    opacity: enabled ? 1.0 : Globals.disabledOpacity

    // The nav is reachable by pointer and by its own shortcuts; putting seventeen items in
    // the Tab ring would mean walking all of them before reaching a form's first field.
    activeFocusOnTab: false
}
