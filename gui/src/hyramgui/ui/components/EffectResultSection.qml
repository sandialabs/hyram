/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Qt.labs.qmlmodels

import "../../hygu/ui/utils.js" as Utils
import "../charts"
import hygu.ui
import hygu.ui.components


/**
 * A single QRA effect result section: five per-leak-size position plots and a
 * per-position table. Used for the thermal, overpressure, impulse, and pool
 * explosion effects, which differ only in their title, unit label, and data
 * sources.
 */
Section {
    id: root

    // Unit label used to build the per-leak-size column headers, e.g. "Overpressure (Pa)".
    property string unitLabel: ""
    // Callbacks return plot paths, table rows, and per-position chart data as JSON.
    property var plotSource
    property var tableSource
    property var chartSource
    property int datatableW: 1120
    property int plotW: 760
    property int plotH: 360
    property int plotAnimDuration: 0
    // Null gives chart visibility bindings a stable initial value.
    property var chartData: null
    property bool allowStaticPlots: true
    property bool hasStaticPlots: false
    property bool showInteractivePlots: true

    collapsible: true
    level: 1
    startOpen: true

    function clearPlots() {
        [plot1, plot2, plot3, plot4, plot5].forEach((img) => Utils.clearImage(img));
        chartData = null;
        hasStaticPlots = false;
    }

    function updatePlots() {
        var chartJson = chartSource ? chartSource() : "";
        chartData = chartJson ? JSON.parse(chartJson) : null;
        if (!allowStaticPlots || !plotSource) return;
        var paths = JSON.parse(plotSource());
        hasStaticPlots = paths.some(function(path) { return !!path; });
        [plot1, plot2, plot3, plot4, plot5].forEach((img, i) => Utils.updateImage(img, paths[i]));
    }

    ColumnLayout {
        Layout.leftMargin: 5
        spacing: 20

        RowLayout {
            visible: root.allowStaticPlots && !!root.chartData && root.hasStaticPlots
            spacing: 16

            BodyText { font.bold: true; text: "Position plots" }
            ChartModePills {
                interactive: root.showInteractivePlots
                onModeSelected: function(interactiveMode) {
                    root.showInteractivePlots = interactiveMode;
                }
            }
        }

        ColumnLayout {
            id: interactivePlots
            objectName: "interactivePositionPlots"
            visible: !!root.chartData && (!root.allowStaticPlots || root.showInteractivePlots || !root.hasStaticPlots)
            spacing: 20

            BodyText { italic: true; text: "Occupant positions" }

            TabBar {
                id: leakTabs
                Layout.preferredWidth: 100 * (root.chartData ? root.chartData.leak_labels.length : 5)
                Repeater {
                    model: root.chartData ? root.chartData.leak_labels : []
                    TabButton { text: modelData + " leak"; width: 100 }
                }
            }

            RowLayout {
                spacing: 10
                EffectPositionChart {
                    id: posChart
                    plotData: root.chartData
                    leakIndex: leakTabs.currentIndex
                    unitLabel: root.unitLabel
                    scaleAcrossLeaks: sharedScale.checked
                    Layout.preferredWidth: plotW
                    Layout.preferredHeight: plotH
                }
                HeatColorbar {
                    valueMin: posChart.valueMin
                    valueMax: posChart.valueMax
                    unitLabel: root.unitLabel
                    Layout.preferredHeight: plotH
                }
            }

            CheckBox {
                id: sharedScale
                objectName: "sharedEffectColorScale"
                checked: true
                text: "One color scale for every leak size"
                font.pixelSize: Globals.labelFontSize
                Layout.topMargin: -12

                Tip {
                    visible: sharedScale.hovered
                    text: ("Checked, a color means the same value on every leak size, so the tabs can " +
                           "be compared. Unchecked, each size is scaled to its own range, showing the " +
                           "spread within a size but not between sizes.")
                }
            }

            BodyText {
                italic: true
                Layout.preferredWidth: plotW + 140
                Layout.maximumWidth: plotW + 140
                text: ("Top-down view: X and Z are distances across the ground and height is not " +
                       "shown. The arrow marks the release direction; it shortens as the release " +
                       "angles upward, to a circle when the release is vertical. Hollow markers " +
                       "are positions with no effect; a ringed marker is more than one occupant " +
                       "standing on the same spot at different heights.")
            }

        }

        GridLayout {
            id: staticPlots
            objectName: "staticPositionPlots"
            visible: root.allowStaticPlots && root.hasStaticPlots && (!root.showInteractivePlots || !root.chartData)
            rows: 3
            columns: 2
            rowSpacing: 10
            columnSpacing: 8
            SimImage {id: plot1; height: 350; }
            SimImage {id: plot2; height: 350; }
            SimImage {id: plot3; height: 350; }
            SimImage {id: plot4; height: 350; }
            SimImage {id: plot5; height: 350; }
        }

        DataTable {
            id: table
            tableW: datatableW;
            tableH: 40 + 10 * 25;
            nCols: 9;
            tableViewRef.columnWidthProvider: function (column) {
                var columnWidths = [100, 100, 100, 100, 140, 140, 140, 140, 140];
                return columnWidths[column];
            }

            headers: [
                "Position", "X (m)", "Y (m)", "Z (m)",
                "0.01% Leak " + unitLabel,
                "0.1% Leak " + unitLabel,
                "1% Leak " + unitLabel,
                "10% Leak " + unitLabel,
                "100% Leak " + unitLabel,
            ]
            keys: ['idx', 'x', 'y', 'z', 'r0d01', 'r0d1', 'r1', 'r10', 'r100']

            dataSourceCallback: function() { return tableSource ? tableSource() : "[]"; }
            tableModelRef: tableModel

            tableViewRef.model: TableModel {
                id: tableModel
                TableModelColumn { display: "idx" }
                TableModelColumn { display: "x" }
                TableModelColumn { display: "y" }
                TableModelColumn { display: "z" }
                TableModelColumn { display: "r0d01" }
                TableModelColumn { display: "r0d1" }
                TableModelColumn { display: "r1" }
                TableModelColumn { display: "r10" }
                TableModelColumn { display: "r100" }
            }
        }
    }
}
