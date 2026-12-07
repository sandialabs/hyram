/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12


// Shared scrolling viewport for form parameter rows.
Flickable {
    // Floor on the viewport height; it grows past this with the window.
    property int h: 500;
    // Width of the content laid out inside the viewport. -1 (the Flickable default)
    // means "no horizontal scrolling": content simply takes the viewport's width. A
    // form whose columns need more room than the narrowest supported window can give
    // sets this to that width, and gets a horizontal scrollbar only when squeezed
    // below it -- rather than a fixed column with dead space either side of it.
    property int contentW: -1;
    // Ignore minor layout slack when deciding whether horizontal scrolling is useful.
    property int hSlack: 24;

    readonly property bool scrollsSideways: contentW > 0 && contentW - width > hSlack

    id: form
    Layout.leftMargin: 15
    Layout.fillHeight: true
    Layout.fillWidth: true
    Layout.minimumWidth: 400
    height: parent.height
    Layout.minimumHeight: h

    contentWidth: scrollsSideways ? Math.max(contentW, width) : -1
    flickableDirection: scrollsSideways ? Flickable.HorizontalAndVerticalFlick
                                        : Flickable.VerticalFlick
    Behavior on contentY { NumberAnimation { duration: 200; } }
    boundsBehavior: Flickable.StopAtBounds
    boundsMovement: Flickable.FollowBoundsBehavior
    clip: true
    ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded; }
    ScrollBar.horizontal: ScrollBar {
        policy: form.scrollsSideways ? ScrollBar.AsNeeded : ScrollBar.AlwaysOff
    }

    // increase scroll speed
    flickDeceleration: 15000
    ScrollMouseArea {container: form}
}
