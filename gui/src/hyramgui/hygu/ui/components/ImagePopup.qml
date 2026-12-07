/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../"


// Lightweight, non-modal image preview (typically shown on hover) on the shared
// ModalCard surface: no dim, no close button, and always inside the window. `h` is the
// preferred image height.
//
// Set `anchorItem` to the control that opens it (the hovered button, say) and the card
// opens BESIDE that control instead of centred on the window. That matters for a
// hover-triggered preview: a centred card lands under the pointer, hover ends, the card
// closes, hover resumes -- and it flickers. Without an anchorItem it stays centred.
ModalCard {
    id: root
    property bool isCentered: false
    property string fpath
    property int h: 400
    property Item anchorItem: null
    // Gap between the anchor and the card, and between the card and the window edge.
    property int gap: Globals.spaceSm

    modal: false
    dim: false
    focus: false
    showClose: false
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    width: Math.min(img.implicitWidth + 32, parent ? parent.width - 40 : 800)
    height: Math.min(root.h + chromeHeight, parent ? parent.height - 40 : 600)

    // Prefer the right of the anchor; flip to its left when there is no room there.
    // Assigning x/y replaces ModalCard's centring bindings, so this only runs when an
    // anchorItem was given.
    function positionBesideAnchor() {
        if (!anchorItem || !parent) return;
        let pt = anchorItem.mapToItem(parent, 0, 0);
        let toRight = pt.x + anchorItem.width + gap;
        root.x = (toRight + width <= parent.width - gap) ? toRight
                                                         : Math.max(gap, pt.x - width - gap);
        root.y = Math.min(Math.max(gap, pt.y + anchorItem.height / 2 - height / 2),
                          Math.max(gap, parent.height - height - gap));
    }

    onAboutToShow: positionBesideAnchor()
    // The card resizes once the image resolves; keep it beside the anchor when it does.
    onWidthChanged: if (opened) positionBesideAnchor()
    onHeightChanged: if (opened) positionBesideAnchor()

    Image {
        id: img
        anchors.fill: parent
        fillMode: Image.PreserveAspectFit
        source: fpath ? 'file:' + fpath : ""
        // Render at the requested height; implicitWidth then follows the aspect ratio,
        // which is what sizes the card.
        sourceSize.height: root.h
    }
}
