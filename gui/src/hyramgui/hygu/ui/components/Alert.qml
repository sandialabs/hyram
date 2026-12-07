/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls.Material

import "buttons"
import "../"


// The one status message in hygu, in two dresses:
//   pill: true  (default) - filled rounded chip: section alerts, form banner, file/dir selectors.
//   pill: false           - inline row under a param input: danger icon + italic text, indented
//                           to clear the label.
// `level` indexes the shared status arrays (0=error, 1=none, 2=info, 3=warning); level 1
// collapses the alert to zero height. Messages wrap; the alert sizes to content.
Rectangle {
    id: root

    property string message: ""
    property int level: 0
    property bool pill: true
    // Left inset. Inline alerts use it to line up under the input, past the label.
    property int indent: pill ? 0 : Globals.alertIndent
    // Pill text can be selected for copying (long backend error messages).
    property bool selectable: pill
    // 0 = size to content; otherwise wrap the message at this width.
    property int maxWidth: 0
    // Body copy, so it uses the shared content-size token.
    property int fontSizePx: Globals.contentFontSize
    property alias textRef: alertText

    readonly property bool hasMessage: message !== "" && level !== 1
    readonly property color _fg: pill ? Globals.color_text_levels[level] : Globals.color_levels[level]

    visible: hasMessage
    color: pill ? Globals.color_levels[level] : "transparent"
    radius: pill ? 5 : 0

    implicitWidth: contentRow.implicitWidth + indent
    implicitHeight: hasMessage ? Math.max(contentRow.implicitHeight + (pill ? 8 : 0), pill ? 28 : 24) : 0

    Row {
        id: contentRow
        x: root.indent
        anchors.verticalCenter: parent.verticalCenter
        spacing: Globals.spaceXs
        leftPadding: root.pill ? 6 : 0
        rightPadding: root.pill ? 10 : 0

        AppIcon {
            source: 'circle-exclamation-solid'
            iconColor: root._fg
            // Pill icons follow text size; inline alerts keep a stronger fixed signal.
            size: root.pill ? Math.round(root.fontSizePx * 1.25) : 24
            anchors.verticalCenter: parent.verticalCenter
        }

        TextEdit {
            id: alertText
            text: root.message
            color: root._fg
            readOnly: true
            selectByMouse: root.selectable
            anchors.verticalCenter: parent.verticalCenter
            font.pixelSize: root.fontSizePx
            font.bold: root.pill
            font.italic: !root.pill
            wrapMode: root.maxWidth > 0 ? Text.WordWrap : Text.NoWrap
            // An explicit width is what makes wrapping terminate. Without maxWidth the
            // alert is a single line as wide as its text (`contentWidth`, not
            // `implicitWidth`, which would bind width to itself and collapse to 0).
            width: root.maxWidth > 0 ? root.maxWidth : contentWidth
        }
    }
}
