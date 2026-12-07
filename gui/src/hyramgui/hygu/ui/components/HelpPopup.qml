/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */

import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12

import "buttons"
import "../"

// Small "?" affordance that opens a help card on the shared ModalCard surface.
// `w`/`h` are the *requested* content size; both are clamped to the application window so
// the card can never open partly offscreen, and the content scrolls when it doesn't fit.
IconButton {
    id: root
    flat: true
    property alias contentRef: popupContent
    property string tipText: "";
    property int w: 720;
    property int h: 600;

    // Match the glyph to the small button box (a 24px icon overflowed a 16px button).
    iconSize: 15
    width: 18
    height: 18
    Layout.preferredWidth: 18
    Layout.preferredHeight: 18
    Layout.leftMargin: Globals.spaceXxs
    tooltip: tipText
    img: "circle-question-solid"
    onClicked: popup.open()

    ModalCard {
        id: popup
        scrollable: true

        // `parent` is Overlay.overlay (set by ModalCard); keep a margin around the card.
        readonly property int maxW: parent ? parent.width - 40 : root.w
        readonly property int maxH: parent ? parent.height - 40 : root.h

        width: Math.min(root.w, maxW)
        height: Math.min(root.h + chromeHeight, maxH)

        // Content is added by parenting it here: `parent: buttonPopup.contentRef`
        Item {
            id: popupContent
            width: parent.width
            height: childrenRect.height
        }
    }
}
