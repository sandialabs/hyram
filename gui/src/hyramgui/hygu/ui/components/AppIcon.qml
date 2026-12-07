/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls 2.12
import "../"

// Renders a (recolorable) SVG icon at a target HEIGHT, with the width following the
// glyph's natural aspect ratio. FontAwesome solid glyphs are height-512 with varying
// widths (e.g. xmark is 384x512), so forcing a square box stretched narrow glyphs ~33%
// wider. A hidden probe reads the SVG's viewBox so the icon box matches the glyph.
Item
{
    id: appIcon

    property string source
    property string iconColor
    // Target icon height in px; the width is derived from the glyph's aspect ratio.
    property int size: 24

    implicitWidth: btn.icon.width
    implicitHeight: btn.icon.height

    // Invisible: loads the SVG at its natural (viewBox) size purely to read its aspect.
    Image {
        id: aspectProbe
        source: appIcon.source !== "" ? Qt.resolvedUrl('../../resources/icons/' + appIcon.source + '.svg') : ""
        visible: false
        asynchronous: false
    }

    Button
    {
        id: btn
        anchors.centerIn: parent

        readonly property real glyphAspect: (aspectProbe.implicitWidth > 0 && aspectProbe.implicitHeight > 0)
                                            ? aspectProbe.implicitWidth / aspectProbe.implicitHeight : 1

        // Material's default vertical padding (14px each side) consumes the whole
        // icon-sized height, leaving a zero-height content item - the icon never draws.
        // The style sets verticalPadding explicitly, so generic `padding: 0` loses to it;
        // zero the directional paddings and insets so the content item fills the button.
        verticalPadding: 0
        horizontalPadding: 0
        topInset: 0
        bottomInset: 0

        icon.source: (source !== "") ?  '../../resources/icons/' + parent.source + '.svg' : ""
        icon.color: iconColor ? iconColor : Globals.color_primary
        // Size the icon box to the glyph's aspect so it is not stretched.
        icon.height: appIcon.size
        icon.width: Math.max(1, Math.round(appIcon.size * glyphAspect))

        // disable button functionality
        enabled: false
        flat: true
        MouseArea {
            enabled: false
            hoverEnabled: false
            scrollGestureEnabled: false
        }
    }
}
