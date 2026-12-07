/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import "buttons"
import "../"


// A side panel that collapses to a thin rail and expands to reveal its content, so a
// wide panel (e.g. the analysis queue) can give its width back to the form on demand.
//
// The toggle lives in the rail, never over the content, so a header image or logo inside
// the panel is not covered. Put the panel in a RowLayout beside a Layout.fillWidth sibling;
// its own Layout.preferredWidth animates between the rail and the expanded width.
//
//   CollapsiblePanel { expandedWidth: 400; title: "Analyses"; Image {...} ListView {...} }
Pane {
    id: root

    // Panel content goes here; it is only shown while expanded.
    default property alias content: contentHolder.data
    property alias contentRef: contentHolder;

    property bool expanded: false;
    property int expandedWidth: 400;
    property int railWidth: Globals.controlHeight;
    // Shown rotated in the rail while collapsed, so the strip is not a bare handle.
    property string title: "";
    property string collapseTip: "Collapse panel";
    property string expandTip: "Expand panel";

    Layout.preferredWidth: expanded ? expandedWidth : railWidth
    Layout.fillHeight: true
    padding: 0
    clip: true
    Behavior on Layout.preferredWidth { NumberAnimation { duration: 160; easing.type: Easing.InOutQuad } }

    // The rail: the always-visible handle on the edge nearest the form.
    Item {
        id: rail
        width: root.railWidth
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        z: 2

        IconButton {
            id: toggle
            flat: true
            iconSize: 20
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: Globals.spaceXs
            btnIconColor: Globals.color_text_muted
            img: root.expanded ? 'chevron-right-solid' : 'chevron-left-solid'
            tooltip: root.expanded ? root.collapseTip : root.expandTip
            onClicked: root.expanded = !root.expanded
        }

        Text {
            visible: !root.expanded && root.title !== ""
            anchors.centerIn: parent
            rotation: -90
            text: root.title
            color: Globals.color_text_muted
            font.pixelSize: Globals.fontSizeSm
        }
    }

    // The content, to the right of the rail. Present only while expanded so its controls
    // (and any images) take no space and cannot be interacted with when collapsed.
    Item {
        id: contentHolder
        anchors.left: rail.right
        anchors.right: parent.right
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        visible: root.expanded
        clip: true
    }
}
