/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Controls.Material 2.12

import "../components"
import "../"


// About dialog on the shared ModalCard surface. Named `heading`, not `title`, to avoid
// colliding with ModalCard's `title` bar property.
ModalCard {
    property string logoSrc
    property string heading
    property string urlDescrip
    property string url

    // The logo banner runs to the card's edge, so keep the ✕ in its own row above it.
    floatingClose: false

    width: Math.min(logoBanner.implicitWidth + 80, parent ? parent.width - 40 : 1000)
    height: Math.min(layout.implicitHeight + chromeHeight, parent ? parent.height * 0.9 : 800)
    scrollable: true

    ColumnLayout {
        id: layout
        spacing: Globals.spaceSm
        width: parent.width

        Image {
            id: logoBanner
            source: appDir + logoSrc
            fillMode: Image.PreserveAspectFit
            Layout.alignment: Qt.AlignHCenter
            Layout.maximumWidth: parent.width
        }

        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.fontDisplay
            text: heading
            Layout.leftMargin: Globals.spaceXl
        }

        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.contentFontSize
            wrapMode: Text.WordWrap
            Layout.maximumWidth: parent.width * 0.95
            Layout.leftMargin: Globals.spaceXl
            text: app_form?.about_str ?? ''
        }

        Item {
            height: 20
        }

        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.fontSizeLg
            text: "Copyright Statement"
            Layout.leftMargin: Globals.spaceXl
        }

        Text {
            color: Globals.color_primary
            font.pixelSize: Globals.contentFontSize
            wrapMode: Text.WordWrap
            Layout.maximumWidth: parent.width * 0.95
            text: app_form?.copyright_str ?? ''
            Layout.leftMargin: Globals.spaceXl
        }

        Item {
            Layout.fillHeight: true
        }

        RowLayout {
            spacing: Globals.spaceSm
            Layout.leftMargin: Globals.spaceXl

            Text {
                color: Globals.color_primary
                text: app_form?.version_str ?? ''
            }

            Text {
                color: Globals.color_primary
                text: urlDescrip
                // An unstyled <a> renders in Qt's own blue, which belongs to no palette.
                linkColor: Globals.color_accent
                onLinkActivated: Qt.openUrlExternally(url)
                MouseArea {
                    id: mouseArea
                    anchors.fill: parent
                    acceptedButtons: Qt.NoButton // Don't eat the mouse clicks
                    cursorShape: Qt.PointingHandCursor
                }
            }
        }
    }
}
