/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Controls.Material

import hygu.classes
import "../"

import "buttons/"

Rectangle {
    property string name
    property ResultsForm fm
    property int qIndex
    property int a_id: fm ? fm.analysis_id : 0
    property double startTime

    id: queueItem
    radius: 5.0
    width: parent?.width ?? 0
    height: 38
    // Running rows use the accent tint; queued and finished rows remain neutral.
    readonly property bool _running: fm ? fm.started && !fm.finished : false
    color: _running ? Globals.color_accent_tint : Globals.color_border

    // Progress from 0 to 1, or -1 when the analysis does not report it.
    property real progressFraction: -1
    readonly property bool _hasProgress: _running && progressFraction >= 0

    function updateIcons()
    {
        iconWaiting.visible = false;
        iconProgressing.visible = false;
        iconFinished.visible = false;
        iconError.visible = false;
        let tipText = "";

        if (!fm) {
            tooltip.text = tipText;
            return;
        }

        if (!fm.started)
        {
            iconWaiting.visible = true;
            tipText = "Analysis queued";
        }
        else if (fm.started && !fm.finished)
        {
            iconProgressing.visible = true;
            tipText = "Analysis in-progress";
        }
        else if (fm.finished && !fm.has_error)
        {
            iconFinished.visible = true;
            tipText = "Analysis complete - click to view results";
        }
        else if (fm.finished && fm.has_error)
        {
            iconError.visible = true;
            tipText = "Error during analysis - click to view more info";
        }

        tooltip.text = tipText;
    }

    Connections {
        target: fm
        function onStartedChanged(val) { updateIcons(); }
        function onFinishedChanged(val) {
            updateIcons();
            timer.stop();
            // Clear progress when polling stops.
            progressLabel.text = '';
            queueItem.progressFraction = -1;
        }
    }

    Component.onCompleted: {
        startTime = new Date().getTime();
    }

    // Remain hovered over drawer children so their buttons stay reachable.
    HoverHandler {
        id: mouse
    }

    MouseArea {
        id: ma
        anchors.fill: parent
        onClicked: {
            resultContainer.show(fm, qIndex);
        }
        hoverEnabled: true
        propagateComposedEvents: true

    }

    Tip {
        id: tooltip
        delay: Globals.tooltipDelay
        visible: ma.containsMouse
        text: "Analysis in queue"
    }

    // Paint progress behind the row content.
    Rectangle {
        id: progressFill
        objectName: "progressFill"
        anchors.left: parent.left
        anchors.top: parent.top
        anchors.bottom: parent.bottom
        width: queueItem._hasProgress ? parent.width * queueItem.progressFraction : 0
        visible: queueItem._hasProgress
        radius: queueItem.radius
        color: Globals.color_accent_fill
        // Smooth discrete progress steps.
        Behavior on width {
            NumberAnimation { duration: 250; easing.type: Easing.OutCubic }
        }

        // Give the completed/remaining boundary a high-contrast edge.
        Rectangle {
            anchors.right: parent.right
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: 3
            radius: width / 2
            color: Globals.color_accent
            // Hide the edge before progress begins and after completion.
            visible: parent.width > width && queueItem.progressFraction < 1
        }
    }

    Text {
        id: nameLabel
        color: Globals.color_primary
        anchors.verticalCenter: parent.verticalCenter
        anchors.left: parent.left
        leftPadding: Globals.spaceSm
        horizontalAlignment: Text.AlignLeft
        font.pixelSize: Globals.fontSizeMd
        text: fm ? '' + fm.name_str : ''
        // Reserve space for progress, time, and status readouts.
        anchors.right: progressLabel.left
        elide: "ElideRight"
    }


    Text {
        color: Globals.color_primary
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: statusIcon.left

        id: timeLabel
        rightPadding: Globals.spaceSm
        horizontalAlignment: Text.AlignLeft
        font.pixelSize: Globals.fontSizeSm
        text: ''
    }

    // An analysis that runs many steps says how far along it is; one that does not
    // report leaves this empty and the item reads as it always did.
    Text {
        id: progressLabel
        color: Globals.color_primary
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: timeLabel.left
        rightPadding: Globals.spaceSm
        horizontalAlignment: Text.AlignRight
        font.pixelSize: Globals.fontSizeSm
        font.italic: true
        text: ''
    }

    Timer {
        id: timer
        interval: 1000; running: true; repeat: true
        onTriggered: {
            var currTime = new Date().getTime();
            var diff = currTime - startTime;  // milliseconds
            var diffStr = new Date(diff).toISOString().slice(11,19);
            timeLabel.text = diffStr;
            if (_running && app_form) {
                progressLabel.text = app_form.analysis_progress(a_id);
                queueItem.progressFraction = app_form.analysis_progress_fraction(a_id);
            } else {
                progressLabel.text = '';
                queueItem.progressFraction = -1;
            }
        }
    }


    Item {
        id: statusIcon
        anchors.verticalCenter: parent.verticalCenter
        anchors.right: parent.right
        // Include the glyph and its right margin.
        width: 24 + Globals.spaceMd


        AppIcon {
            id: iconWaiting
            visible: fm ? !fm.started : false
            source: 'ellipsis-solid'
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            anchors.rightMargin: Globals.spaceMd
        }

        BusyIndicator {
            id: iconProgressing
            visible: fm ? fm.started && !fm.finished : false
            height: queueItem.height - 10
            running: true
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
        }

        AppIcon {
            id: iconFinished
            visible: fm ? fm.finished && !fm.has_error : false
            source: 'check-solid'
            iconColor: Globals.color_success
            anchors.rightMargin: Globals.spaceMd
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
        }

        AppIcon {
            id: iconError
            visible: fm ? fm.finished && fm.has_error : false
            source: 'circle-exclamation-solid'
            iconColor: Globals.color_danger
            anchors.rightMargin: Globals.spaceMd
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
        }
    }

    Rectangle {
        id: progressDrawer
        parent: queueItem
        width: parent.width
        height: parent.height
        color: Globals.color_border
        // Preserve the drawer while its button owns hover.
        visible: fm ? !fm.finished && (mouse.hovered || cancelBtn.hovered) : false

        // Mirror the row's progress fill beneath the drawer.
        Rectangle {
            anchors.left: parent.left
            anchors.top: parent.top
            anchors.bottom: parent.bottom
            width: progressFill.width
            visible: progressFill.visible
            radius: queueItem.radius
            color: Globals.color_accent_fill
        }

        Label {  // same as above
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            leftPadding: Globals.spaceSm
            horizontalAlignment: Text.AlignLeft
            font.pixelSize: Globals.fontSizeMd
            text: fm ? '' + fm.name_str : ''
            width: 260
            elide: "ElideRight"
        }
        IconButton {
            id: cancelBtn
            anchors.rightMargin: Globals.spaceMd
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            img: 'xmark-solid'
            tooltip: ("Cancel analysis")
            bgColor: Globals.color_danger_soft

            // Use the control's native pointer and keyboard activation path.
            onClicked: {
                if (!fm) return;
                // tell backend to cancel analysis, then update frontend immediately.
                app_form.cancel_analysis(fm.analysis_id);
                queueListView.analysisCanceled(qIndex);
            }
        }

    }

    Rectangle {
        id: completionDrawer
        parent: queueItem
        width: parent.width
        height: parent.height
        color: Globals.color_border
        visible: fm ? fm.finished && (mouse.hovered || deleteBtn.hovered) : false

        Label {
            text: "View results"
            font.italic: true
            anchors.centerIn: parent
            anchors.verticalCenter: parent.verticalCenter
            anchors.left: parent.left
            leftPadding: Globals.spaceSm
            horizontalAlignment: Text.AlignLeft
            font.pixelSize: Globals.fontSizeLg
        }
        IconButton {
            id: deleteBtn
            anchors.rightMargin: Globals.spaceMd
            anchors.verticalCenter: parent.verticalCenter
            anchors.right: parent.right
            img: 'trash-solid'
            tooltip: ("Delete analysis results")
            bgColor: Globals.color_danger_soft

            onClicked: queueListView.removeItem(qIndex)
        }

    }


}
