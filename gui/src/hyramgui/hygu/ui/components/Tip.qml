/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

import "../"


// The one tooltip in the framework. Use this, never a bare ToolTip.
//
// A bare Material ToolTip paints its label with `Material.foreground` (the near-black body
// ink both apps set on the root window) on its own dark pill: 2.85:1, against the 4.5:1 body
// text needs. So both colors are stated outright from tokens. Also carries the framework's
// one open delay and no auto-hide, so a tip persists while the pointer rests on its target.
ToolTip {
    id: control

    // Longest line before the text wraps. Material's tooltip never wraps on its own -- its
    // label is unconstrained -- so capping implicit width gives the label a width to wrap
    // against.
    property int maxWidth: 360

    delay: Globals.tooltipDelay
    timeout: -1

    // Stated, not inherited: Qt's default application font is a point size, which renders a
    // 33% platform split -- the same split the pixel type scale exists to eliminate.
    font.pixelSize: Globals.fontSizeSm

    Material.foreground: Globals.color_tooltip_text

    implicitWidth: Math.min(implicitContentWidth + leftPadding + rightPadding, maxWidth)

    contentItem: Text {
        text: control.text
        font: control.font
        color: Globals.color_tooltip_text
        wrapMode: Text.Wrap
    }

    background: Rectangle {
        color: Globals.color_tooltip_bg
        radius: 3
        opacity: 0.96
    }
}
