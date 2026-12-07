/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
/*!
 * Elypson's Chart.qml adaptor to Chart.js
 * (c) 2020 ChartJs2QML contributors (starting with Elypson, Michael A. Voelkel, https://github.com/Elypson)
 * Released under the MIT License
 */

import QtQuick 2.13
import "Chart.js" as Chart
import "../utils.js" as Utils

Canvas {
    id: root

    property var jsChart: undefined
    property string chartType
    property var chartData
    property var chartOptions

    // Declarative input without binding chartData/chartOptions by object identity.
    // Builders run when the source changes or rebuildFromSource() is called.
    property var chartSource
    property var buildData
    property var buildOptions

    onChartSourceChanged: rebuildFromSource()
    Component.onCompleted: rebuildFromSource()

    function rebuildFromSource() {
        if (!buildData) {
            return;
        }
        chartData = buildData(chartSource);
        if (buildOptions) {
            chartOptions = buildOptions(chartSource);
        }
        requestPaint();
    }
    // Inline plugins draw annotations against Chart.js's laid-out canvas and scales.
    property var chartPlugins: []
    property double chartAnimationProgress: 0.1
    property var animationEasingType: Easing.InOutExpo
    property double animationDuration: 500
    property var memorizedContext
    property var memorizedData
    property var memorizedOptions
    property var memorizedPlugins
    property alias animationRunning: chartAnimator.running

    signal animationFinished()

    // Check if context is valid before operations
    function hasValidContext() {
        var ctx = root.getContext('2d');
        return ctx !== null && root.visible && root.width > 0 && root.height > 0;
    }

    // A zero-duration animation must skip the frame-by-frame GUI-thread redraws.
    function runEntryAnimation()
    {
        if (animationDuration <= 0) {
            chartAnimationProgress = 1;
            return;
        }
        chartAnimator.restart();
    }

    function animateToNewData()
    {
        if (!hasValidContext() || !jsChart) {
            return;
        }
        chartAnimationProgress = 0.1;
        jsChart.update();
        runEntryAnimation();
    }

    function destroyChart()
    {
        if (!jsChart)
            return;
        // QML owns the Context2D lifetime. Chart.js may be asked to tear down
        // after Canvas has invalidated that wrapper, so never let destroy()
        // clear or release the stale context. The replacement chart repaints
        // the same canvas immediately when this is called from onPaint.
        jsChart.canvas = null;
        jsChart.destroy();
        jsChart = undefined;
    }

    MouseArea {
        id: event
        anchors.fill: root
        hoverEnabled: true
        enabled: true
        property var handler: undefined

        property QtObject mouseEvent: QtObject {
            property int left: 0
            property int top: 0
            property int x: 0
            property int y: 0
            property int clientX: 0
            property int clientY: 0
            property string type: ""
            property var target
        }

        function submitEvent(mouse, type) {
            // Chart.js installs only its configured events in a browser. Respect
            // that list here too: forwarding mouseup as well as click toggles
            // legend visibility twice for one pointer click.
            if (!root.jsChart || root.jsChart.options.events.indexOf(type) < 0) {
                return;
            }
            mouseEvent.type = type
            mouseEvent.clientX = mouse ? mouse.x : 0;
            mouseEvent.clientY = mouse ? mouse.y : 0;
            mouseEvent.x = mouse ? mouse.x : 0;
            mouseEvent.y = mouse ? mouse.y : 0;
            mouseEvent.left = 0;
            mouseEvent.top = 0;
            mouseEvent.target = root;

            if(handler) {
                handler(mouseEvent);
            }

            if (root.hasValidContext()) {
                root.requestPaint();
            }
        }

        onClicked: function(mouse) {
            submitEvent(mouse, "click");
        }
        onPositionChanged: function(mouse) {
            submitEvent(mouse, "mousemove");
        }
        onExited: {
            submitEvent(undefined, "mouseout");
        }
        onEntered: {
            submitEvent(undefined, "mouseenter");
        }
        onPressed: function(mouse) {
            submitEvent(mouse, "mousedown");
        }
        onReleased: function(mouse) {
            submitEvent(mouse, "mouseup");
        }
    }

    PropertyAnimation {
        id: chartAnimator
        target: root
        property: "chartAnimationProgress"
        alwaysRunToEnd: false
        to: 1
        duration: root.animationDuration
        easing.type: root.animationEasingType
        onFinished: {
            root.animationFinished();
        }
    }

    onChartAnimationProgressChanged: {
        if (hasValidContext()) {
            root.requestPaint();
        }
    }

    onVisibleChanged: {
        if (!visible) {
            chartAnimator.stop();
        } else {
            // Canvas only paints on resize or mouse events, so a chart shown for
            // the first time (tab switch, modal open) would stay blank until
            // hovered. Request a paint once layout settles.
            Qt.callLater(function() { root.requestPaint(); });
        }
    }

    onPaint: {
        var ctx = root.getContext('2d');

        if (ctx === null || !visible) {
            return;
        }

        if(memorizedContext != ctx || memorizedData != root.chartData || memorizedOptions != root.chartOptions
           || memorizedPlugins != root.chartPlugins) {
            // Destroy replaced instances so Chart.instances cannot retain their data.
            if (jsChart) {
                destroyChart();
            }
            jsChart = new Chart.build(ctx, {
                type: root.chartType,
                data: root.chartData,
                options: root.chartOptions,
                plugins: [{ beforeLayout: Utils.localizeTicks }].concat(root.chartPlugins)
                });

            memorizedData = root.chartData;
            memorizedContext = ctx;
            memorizedOptions = root.chartOptions;
            memorizedPlugins = root.chartPlugins;

            root.jsChart.bindEvents(function(newHandler) {event.handler = newHandler;});

            runEntryAnimation();
        }

        if (jsChart) {
            jsChart.draw(chartAnimationProgress);
        }
    }

    Component.onDestruction: {
        destroyChart();
    }

    onWidthChanged: {
        if(jsChart && hasValidContext()) {
            jsChart.resize();
        }
    }

    onHeightChanged: {
        if(jsChart && hasValidContext()) {
            jsChart.resize();
        }
    }
}
