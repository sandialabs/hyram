/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import Qt.labs.qmlmodels

import hygu.ui
import hygu.ui.components
import "../charts"

/* Shared scenario ranking, details, and cut-set content for both QRA pages. */
Column {
    id: riskRoot

    property var pyform
    property var scenarioRankingData
    property var leakFrequencyData
    property var outcomeProbabilityData
    property var componentLeakData
    property string eventFrequencyHeader: "Average Events / Year"

    property int sectionW: 1130
    // Shared chart geometry for deterministic and UQ pages.
    property int plotW: 760
    property int plotH: 360
    property int plotAnimDuration: 0

    readonly property bool twoUpLayout: sectionW >= 1180
    readonly property int halfColW: twoUpLayout ? (sectionW - 40) / 2 : sectionW - 20

    spacing: 10

    Section {
        collapsible: true
        w: riskRoot.sectionW
        title: "Scenario Ranking"
        level: 1
        startOpen: true

        ColumnLayout {
            Layout.leftMargin: 5
            spacing: 10

            GridLayout {
                id: rankingCharts
                readonly property int colW: riskRoot.halfColW
                columns: riskRoot.twoUpLayout ? 2 : 1
                columnSpacing: 20
                rowSpacing: 10
                // Propagate nested layout height to the enclosing Section.
                Layout.preferredHeight: riskRoot.twoUpLayout
                    ? Math.max(stackedBlock.implicitHeight, paretoBlock.implicitHeight)
                    : stackedBlock.implicitHeight + paretoBlock.implicitHeight + rowSpacing

                ColumnLayout {
                    id: stackedBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4
                    BodyText { text: "<b>Risk contribution by leak size</b>"; rich: true }
                    ScenarioRankingChart {
                        plotData: riskRoot.scenarioRankingData
                        Layout.preferredWidth: rankingCharts.colW
                        Layout.preferredHeight: naturalH
                    }
                }

                ColumnLayout {
                    id: paretoBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4
                    BodyText { text: "<b>Scenario ranking, highest contribution first</b>"; rich: true }
                    ScenarioRankingChart {
                        objectName: "scenarioParetoChart"
                        plotData: riskRoot.scenarioRankingData
                        pareto: true
                        Layout.preferredWidth: rankingCharts.colW
                        Layout.preferredHeight: naturalH
                    }
                }
            }

            DataTable {
                objectName: "riskRankingTable"
                tableW: 710;
                maxH: 400;
                tableH: 400;
                headerH: 40
                nCols: 4;
                tableModelRef: rankingTableModel
                headers: [ "Scenario", "Scenario Outcome", riskRoot.eventFrequencyHeader, "Risk (PLL) Contribution"]
                keys: ['scenario', 'outcome', 'events', 'pll']
                dataSourceCallback: function() { return riskRoot.pyform ? riskRoot.pyform.qra_scenario_ranking_data : '[]'; };

                tableViewRef.model: TableModel {
                    id: rankingTableModel
                    TableModelColumn { display: "scenario" }
                    TableModelColumn { display: "outcome" }
                    TableModelColumn { display: "events" }
                    TableModelColumn { display: "pll" }
                }
            }

        }
    }

    Section {
        collapsible: true
        w: riskRoot.sectionW
        title: "Scenario Details"
        level: 1
        startOpen: true

        ColumnLayout {
            Layout.leftMargin: 5
            spacing: 16

            // Each table and the chart beside it are the same numbers twice, so they
            // pair rather than stack: the exact values sit next to the shape they
            // describe, at half the scrolling.
            GridLayout {
                columns: riskRoot.twoUpLayout ? 2 : 1
                columnSpacing: 20
                rowSpacing: 8
                Layout.preferredHeight: riskRoot.twoUpLayout
                    ? Math.max(leakDetailBlock.implicitHeight, leakFreqBlock.implicitHeight)
                    : leakDetailBlock.implicitHeight + leakFreqBlock.implicitHeight + rowSpacing

                ColumnLayout {
                    id: leakDetailBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4

                    BodyText { italic: true; text: "Leak scenario details" }

                    DataTable {
                        objectName: "riskLeakDetailTable"
                        tableW: 620;
                        tableH: 40 + 5 * 25 + 10;
                        headerH: 40;
                        nCols: 4;
                        tableModelRef: leakTableModel
                        headers: [ "Leak Size", "Mass Flow Rate (kg/s)", "Leak Diameter (m)", "Annual Leak
                         Frequency"]
                        keys: ['leak', 'flow', 'leak_d', 'f_release']
                        dataSourceCallback: function() { return riskRoot.pyform ? riskRoot.pyform.qra_scenario_details_data : '[]'; };

                        tableViewRef.model: TableModel {
                            id: leakTableModel
                            TableModelColumn { display: "leak" }
                            TableModelColumn { display: "flow" }
                            TableModelColumn { display: "leak_d" }
                            TableModelColumn { display: "f_release" }
                        }
                    }

                }

                ColumnLayout {
                    id: leakFreqBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4
                    BodyText { italic: true; text: "Annual leak frequency by leak size" }
                    LeakFrequencyChart {
                        plotData: riskRoot.leakFrequencyData
                        Layout.preferredWidth: Math.min(riskRoot.halfColW, riskRoot.plotW)
                        Layout.preferredHeight: riskRoot.plotH
                    }
                }
            }

            GridLayout {
                columns: riskRoot.twoUpLayout ? 2 : 1
                columnSpacing: 20
                rowSpacing: 8
                Layout.preferredHeight: riskRoot.twoUpLayout
                    ? Math.max(outcomeTableBlock.implicitHeight, outcomeChartBlock.implicitHeight)
                    : outcomeTableBlock.implicitHeight + outcomeChartBlock.implicitHeight + rowSpacing

                ColumnLayout {
                    id: outcomeTableBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4

                    BodyText {
                        italic: true
                        text: "Leak outcome probabilities"
                    }

                    DataTable {
                        objectName: "riskOutcomeTable"
                        // Six 100px columns plus the scrollbar; at 620 the last
                        // release column was clipped behind it.
                        tableW: 660;
                        tableH: 40 + 5 * 25;
                        headerH: 40;
                        nCols: 6;
                        tableModelRef: outcomeTableModel
                        headers: [ "Scenario Outcome", "0.01% Release", "0.10% Release", "1% Release",
                            "10% Release", "100% Release"]
                        keys: ['outcome', 'r0d01', 'r0d1', 'r1', 'r10', 'r100']
                        dataSourceCallback: function() { return riskRoot.pyform ? riskRoot.pyform.qra_scenario_outcome_data : '[]'; };

                        tableViewRef.model: TableModel {
                            id: outcomeTableModel
                            TableModelColumn { display: "outcome" }
                            TableModelColumn { display: "r0d01" }
                            TableModelColumn { display: "r0d1" }
                            TableModelColumn { display: "r1" }
                            TableModelColumn { display: "r10" }
                            TableModelColumn { display: "r100" }
                        }
                    }

                }

                ColumnLayout {
                    id: outcomeChartBlock
                    Layout.alignment: Qt.AlignTop
                    spacing: 4
                    BodyText { italic: true; text: "Outcome probability by leak size" }
                    OutcomeProbabilityChart {
                        plotData: riskRoot.outcomeProbabilityData
                        Layout.preferredWidth: Math.min(riskRoot.halfColW, riskRoot.plotW)
                        Layout.preferredHeight: riskRoot.plotH
                    }
                }
            }

        }
    }

    Section {
        collapsible: true
        w: riskRoot.sectionW
        title: "Cut Sets"
        level: 1
        startOpen: true

        ColumnLayout {
            Layout.leftMargin: 5

            BodyText { italic: true; text: "Annual frequencies for specific components or failures for each leak size" }

            BodyText {
                objectName: "riskCutSetCaption"
                italic: true
                text: "Only components with specified input leak frequencies are shown"
            }

            DataTable {
                objectName: "riskCutSetTable"
                tableW: 800;
                // Height is fixed rather than auto-sized because the dispenser
                // failure labels wrap to two and three lines.
                tableH: 530;
                maxH: 530;
                autoSizeHeight: false
                nCols: 6;
                allowSort: false
                tableViewRef.columnWidthProvider: function (column) {
                    var columnWidths = [200, 120, 120, 120, 120, 120];
                    return columnWidths[column];
                }

                headers: [ "Cut Set", "0.01% Release", "0.10% Release", "1% Release",
                            "10% Release", "100% Release"]
                keys: ['cutSet', 'r0d01', 'r0d1', 'r1', 'r10', 'r100']

                columnAlignments: [Text.AlignLeft, Text.AlignHCenter, Text.AlignHCenter,
                                    Text.AlignHCenter, Text.AlignHCenter, Text.AlignHCenter]

                dataSourceCallback: function() { return riskRoot.pyform ? riskRoot.pyform.qra_cut_set_data : '[]'; };
                tableModelRef: cutModel

                tableViewRef.model: TableModel {
                    id: cutModel
                    TableModelColumn { display: "cutSet" }
                    TableModelColumn { display: "r0d01" }
                    TableModelColumn { display: "r0d1" }
                    TableModelColumn { display: "r1" }
                    TableModelColumn { display: "r10" }
                    TableModelColumn { display: "r100" }
                }
            }

            BodyText {
                italic: true
                Layout.topMargin: 16
                visible: !!riskRoot.componentLeakData
                text: "Component leak frequency by leak size (log scale). " +
                      "The dispenser failure cut sets above are not plotted: they " +
                      "apply only to the 100% release and are orders of magnitude larger."
                w: riskRoot.sectionW - 30
            }

            ComponentLeakChart {
                plotData: riskRoot.componentLeakData
                Layout.preferredWidth: Math.min(riskRoot.sectionW - 30, 1000)
                Layout.preferredHeight: naturalH
            }

        }
    }
}
