/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material
import QtQuick.Layouts

import "buttons"
import "../"


// Shared modal-dialog surface: an overlay-centered, rounded, elevated card with an
// optional title + close button and a padded content region. Replaces the hand-rolled
// Popups (MessageDialog, AboutPage, SettingsPage, ...) so every dialog shares one
// centering rule, close affordance, and tokenized surface.
//
// Usage: nest content directly (it is the default property `body`); the content fills
// the padded region. Set `width`/`height` (px, or bind to Overlay proportions) for
// fixed/proportional sizing. `title` shows a header; `showClose` adds the corner ✕.
Popup {
    id: root

    default property alias body: contentArea.data
    property string title: ""
    property bool showClose: true
    // When true the content region scrolls instead of overflowing the card. Scrollable
    // bodies must size themselves (`width: parent.width` + intrinsic height); they must
    // not `anchors.fill: parent`, which would bind height to the content it defines.
    property bool scrollable: false
    // With no title there is nothing to put in a header row, so the ✕ floats over the
    // content's top-right corner rather than pushing it down (the content's own first
    // line then lines up with the ✕). Cards whose content reaches the top-right corner
    // -- a full-bleed image, say -- should set this false to reserve the row.
    property bool floatingClose: title === ""

    readonly property bool _headerRow: showClose && !floatingClose || title !== ""

    // Height consumed by the header + content margins, so callers sizing the card from
    // their content height can add it: `height: contentHeight + card.chromeHeight`.
    // A constant (not a binding on `header`, which a closed Popup hasn't created yet).
    readonly property int chromeHeight: (_headerRow ? 44 : 0) + 32

    parent: Overlay.overlay
    x: parent ? Math.round((parent.width - width) / 2) : 0
    y: parent ? Math.round((parent.height - height) / 2) : 0
    modal: true
    dim: true
    focus: true
    padding: 0
    Material.elevation: 6

    background: Rectangle {
        color: Globals.color_input_bg
        radius: 10
        border.width: 1
        border.color: Globals.color_border
    }

    contentItem: Item {

        ColumnLayout {
            anchors.fill: parent
            spacing: 0

            // Title row. Only reserved when there is a title (or a caller that asked for
            // the ✕ to sit in its own row).
            RowLayout {
                id: header
                visible: root._headerRow
                Layout.fillWidth: true
                Layout.leftMargin: Globals.spaceLg
                Layout.rightMargin: Globals.spaceLg
                Layout.topMargin: Globals.spaceMd
                Layout.preferredHeight: 24
                spacing: Globals.spaceSm

                Text {
                    Layout.fillWidth: true
                    visible: root.title !== ""
                    text: root.title
                    font.pixelSize: Globals.fontTitle
                    font.bold: true
                    color: Globals.color_primary
                    elide: Text.ElideRight
                }
                // Reserve the ✕'s slot so a long title never runs under it.
                Item { Layout.preferredWidth: 24; visible: root.showClose }
            }

            // Padded content region; nested children (the default `body`) fill it. When
            // `scrollable`, the region flicks over a body taller than the card.
            Flickable {
                id: flick
                Layout.fillWidth: true
                Layout.fillHeight: true
                Layout.margins: Globals.spaceLg
                Layout.topMargin: header.visible ? Globals.spaceSm : Globals.spaceLg
                clip: true
                interactive: root.scrollable
                boundsBehavior: Flickable.StopAtBounds
                contentWidth: width
                contentHeight: contentArea.height
                ScrollBar.vertical: ScrollBar {
                    policy: root.scrollable ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
                }

                Item {
                    id: contentArea
                    width: flick.width
                    height: root.scrollable ? childrenRect.height : flick.height
                }
            }
        }

        // Close button. Sits in the title row's slot when there is one, otherwise floats
        // over the content's top-right corner -- either way at the same y as the first
        // line of content.
        Item {
            visible: root.showClose
            width: 24
            height: 24
            anchors.top: parent.top
            anchors.right: parent.right
            anchors.topMargin: Globals.spaceMd
            anchors.rightMargin: Globals.spaceLg

            // Keeps the ✕ legible when it floats over content (e.g. an image preview).
            Rectangle {
                anchors.fill: parent
                radius: width / 2
                visible: root.floatingClose
                color: Globals.color_input_bg
                opacity: 0.85
            }

            // A real button, not an icon with a MouseArea taped to it: it hovers, it is
            // reachable by keyboard, a screen reader can name it -- and it shows a pointer,
            // not the hand cursor, which in this app means a link (the About dialog's URL)
            // or a zoomable image, and never a button.
            IconButton {
                anchors.fill: parent
                flat: true
                img: 'xmark-solid'
                iconSize: 16
                tooltip: "Close"
                onClicked: root.close()
            }
        }
    }
}
