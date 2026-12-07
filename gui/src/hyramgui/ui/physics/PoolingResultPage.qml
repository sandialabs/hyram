/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Dialogs
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material
import Qt.labs.qmlmodels

import "../../hygu/ui/utils.js" as Utils
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.pages
import "../components"
import "../charts"
import hygu.classes

ResultPage
{
    id: resultPage

    property ResultsForm pyform
    property list<var> poolingChartData: []
    property list<var> poolingSummaryData: []
    property list<var> gaspChartData: []
    property bool showInteractiveRadius: true

    function parsePlotData(data) {
        return data ? JSON.parse(data) : [];
    }

    function gaspMetricKey(index) {
        if (index === 1) return 'velocity';
        if (index === 2) return 'mass';
        if (index === 3) return 'vaporization_flow';
        return 'height';
    }

    function gaspMetricUnit(index) {
        if (index === 1) return 'm/s';
        if (index === 2) return 'kg';
        if (index === 3) return 'kg/s';
        return 'm';
    }

    function poolingSummaryRtf() {
        let html = '<table cellspacing="5" cellpadding="8"><tr>';
        for (let i = 0; i < poolingSummaryData.length; i++) {
            let row = poolingSummaryData[i];
            html += '<td width="250" bgcolor="' + Globals.color_surface_alt + '">' +
                    '<span style="font-size:' + Globals.fontSizeSm + 'px; color:' +
                    Globals.color_text_muted + '">' + row.label + '</span><br>' +
                    '<b><span style="font-size:' + Globals.fontSizeLg + 'px; color:' +
                    Globals.color_primary + '">' + row.value + '</span></b></td>';
        }
        return html + '</tr></table>';
    }

    /**
     * Updates result data conditionally, based on analysis type. Also displays error/warning if found.
     */
    function updateContent()
    {
        poolingChartData = [];
        poolingSummaryData = [];
        gaspChartData = [];
        showInteractiveRadius = true;
        poolPlot.source = "";
        poolPlot.filename = "";
        paramSection.visible = false;
        errorSection.visible = false;
        cancellationSection.visible = false;

        descrip.text = "";

        if (pyform === null)
        {
            title.text = "Submit an analysis";
            return;
        }

        title.text = "" + pyform.name_str;
        if (!pyform.finished)
        {
            status.text = "in-progress";
            status.color = Globals.color_progress;
            return;
        }

        // Analysis complete
        Utils.showChoiceParam(fuel_mix, pyform.fuel_mix);
        Utils.showParam(amb_t, pyform.amb_t);
        Utils.showParam(amb_p, pyform.amb_p);

        Utils.showParam(rel_t, pyform.rel_t);
        Utils.showReleasePressureParam(rel_p, pyform.rel_p, pyform.rel_p_abs);
        Utils.showChoiceParam(rel_phase, pyform.rel_phase);

        Utils.showParam(pool_mass_flow, pyform.pool_flow);
        Utils.showParam(pool_r_inflow, pyform.pool_r_inflow);
        Utils.showParam(pool_t_sim, pyform.pool_t_sim);
        Utils.showChoiceParam(pool_model, pyform.pool_model);
        Utils.showParam(pool_conductivity, pyform.pool_conductivity);
        Utils.showParam(pool_diffusivity, pyform.pool_diffusivity);
        Utils.showParam(pool_t_init, pyform.pool_t_init);

        paramSection.visible = true;

        if (pyform.has_error)
        {
            status.text = "error";
            status.color = Globals.color_danger;
            errorMessage.text = pyform.error_message;
            errorSection.visible = true;
            return;
        }

        if (pyform.was_canceled)
        {
            cancellationSection.visible = true;
            return;
        }

        status.text = "complete";
        status.color = Globals.color_success;

        poolingChartData = parsePlotData(pyform.pooling_chart_data);
        poolingSummaryData = parsePlotData(pyform.pooling_summary_data);
        gaspChartData = parsePlotData(pyform.pooling_gasp_chart_data);
        if (pyform.pooling_plot) {
            poolPlot.source = 'file:' + pyform.pooling_plot;
            poolPlot.filename = pyform.pooling_plot;
        }
    }

    Pane {
        anchors.fill: parent

        Column {  // main positioner
            anchors.fill: parent
            spacing: 10

            // Top section with title, buttons
            Item {
                width: parent.width
                height: title.height

                Text {
                    id: title
                    color: Globals.color_primary
                    font.pixelSize: Globals.fontDisplay
                    text: ""
                    elide: Text.ElideRight
                }
                Text {
                    id: status
                    color: Globals.color_primary
                    font.pixelSize: Globals.labelFontSize
                    font.italic: true
                    text: ""
                    anchors.left: title.right
                    anchors.leftMargin: 5
                }

                Row {
                    id: buttonBar
                    visible: pyform && pyform.finished && !pyform.has_error
                    height: 40
                    anchors.right: parent.right
                    anchors.top: parent.top
                    anchors.rightMargin: 100
                    spacing: 4

                    IconButton {
                        id: restoreParamsBtn
                        img: 'tent-arrows-down-solid'
                        tooltip: ("Overwrites form parameter values to match this analysis")
                        onClicked: pyform.overwrite_form_data()
                    }

                    IconButton {
                        id: openOutputBtn
                        img: 'folder-open-solid'
                        tooltip: ("Open directory containing analysis results")
                        onClicked: pyform.open_output_directory()
                    }

                    IconButton {
                        id: deleteBtn
                        img: 'trash-solid'
                        tooltip: ("Delete analysis results")
                        bgColor: Globals.color_danger_soft
                        onClicked: function() {
                            queueListView.removeItem(qIndex);
                            resultContainer.close();
                        }
                    }
                }

                AppIcon {
                    source: 'xmark-solid'
                    anchors.right: parent.right
                    anchors.top: parent.top

                    MouseArea {
                        anchors.fill: parent
                        onClicked: resultContainer.close()
                    }
                }
            }

            Text {
                id: descrip
                color: Globals.color_primary
                font.pixelSize: Globals.fontH1
                font.italic: true
                text: ""
            }
            Text {
                id: inProgressMessage
                color: Globals.color_primary
                visible: pyform && !pyform.finished
                font.pixelSize: Globals.fontH1
                font.italic: true
                width: parent.width
                horizontalAlignment: Text.AlignHCenter
                text: "Analysis in-progress - reopen once analysis is complete"
            }

            VSpacer { height: 5 }

            Column {
                id: errorSection

                Text {
                    id: errorHeader
                    font.pixelSize: Globals.fontH1
                    font.italic: true
                    color: Globals.color_danger
                    text: "Error during analysis"
                }
                Text {
                    id: errorMessage
                    font.pixelSize: Globals.labelFontSize
                    color: Globals.color_danger
                    text: ""
                }
                VSpacer { height: 10 }
            }

            // Note: this section rarely visible since queue item removed immediately.
            Column {
                id: cancellationSection

                Row {
                    spacing: 2

                    AppIcon {
                        anchors.verticalCenter: parent.verticalCenter
                        source: 'circle-exclamation-solid'
                        iconColor: Globals.color_text_warning
                    }

                    Text {
                        anchors.verticalCenter: parent.verticalCenter
                        id: cancellationHeader
                        font.pixelSize: Globals.fontH1
                        font.italic: true
                        color: Globals.color_text_warning
                        text: " Analysis canceled"
                    }
                }

                Text {
                    id: cancelMessage
                    font.pixelSize: Globals.labelFontSize
                    color: Globals.color_text_warning
                    text: "Analysis successfully canceled"
                }
                VSpacer { height: 10 }
            }

            // Scrollable results display
            Flickable
            {
                id: resultSection
                clip: true
                // Keep contentHeight a binding — assigning it imperatively breaks the
                // binding and freezes the scroll extent at its last value.
                contentHeight: paramSection.height + plotSection.height
                contentWidth: parent.width
                height: parent.height - y
                width: parent.width
                visible: pyform && pyform.finished

                Layout.fillHeight: true
                Layout.fillWidth: true

                boundsBehavior: Flickable.StopAtBounds
                boundsMovement: Flickable.FollowBoundsBehavior
                flickDeceleration: 15000
                ScrollMouseArea {container: resultSection}

                ScrollBar.vertical: ScrollBar {policy: ScrollBar.AlwaysOn; }

                Section {
                    id: paramSection
                    title: "Analysis Parameters"
                    iconSrc: "vials-solid"
                    bottomPad: 8
                    w: barWidth

                    Row {
                        id: paramRow
                        spacing: 35
                        Column {
                            ResultParamText { id: fuel_mix; }
                            ResultParamText { id: amb_t;  }
                            ResultParamText { id: amb_p;  }
                            ResultParamText { id: rel_t;  }
                            ResultParamText { id: rel_p;  }
                        }
                        Column {
                            ResultParamText { id: rel_phase;  }
                            ResultParamText { id: pool_mass_flow;  }
                            ResultParamText { id: pool_r_inflow;  }
                            ResultParamText { id: pool_t_sim;  }
                        }
                        Column {
                            ResultParamText { id: pool_model;  }
                            ResultParamText { id: pool_conductivity; objectName: "poolConductivityResult" }
                            ResultParamText { id: pool_diffusivity; objectName: "poolDiffusivityResult" }
                            ResultParamText { id: pool_t_init;  }
                        }
                    }
                }

                Section {
                    id: plotSection
                    title: "Analysis Results"
                    iconSrc: "chart-line-solid"
                    bottomPad: 8
                    w: barWidth
                    anchors.top: paramSection.bottom

                    ColumnLayout {
                        spacing: 20

                        Text {
                            color: Globals.color_primary
                            text: "Pool radius over time"
                            font.bold: true
                            font.pixelSize: Globals.contentFontSize + 1
                        }

                        ChartModePills {
                            objectName: "poolRadiusModePills"
                            interactive: resultPage.showInteractiveRadius
                            onModeSelected: function(interactiveMode) {
                                resultPage.showInteractiveRadius = interactiveMode;
                            }
                        }

                        PoolRadiusChart {
                            objectName: "poolRadiusChart"
                            width: barWidth
                            height: 500
                            visible: resultPage.showInteractiveRadius
                            plotData: resultPage.poolingChartData
                        }

                        SimImage {
                            id: poolPlot
                            objectName: "poolRadiusStaticPlot"
                            w: barWidth
                            height: 500
                            visible: !resultPage.showInteractiveRadius && filename !== ""
                        }

                        Text {
                            color: Globals.color_primary
                            text: "Result summary"
                            font.bold: true
                            font.pixelSize: Globals.contentFontSize + 1
                        }

                        SelectableText {
                            id: poolingSummary
                            objectName: "poolingSummary"
                            text: resultPage.poolingSummaryRtf()
                            textFormat: TextEdit.RichText
                            wrapMode: TextEdit.NoWrap
                            w: 790
                        }

                        Column {
                            visible: resultPage.gaspChartData.length > 0
                            spacing: 10

                            Text {
                                color: Globals.color_primary
                                text: "GASP time series"
                                font.bold: true
                                font.pixelSize: Globals.contentFontSize + 1
                            }

                            Row {
                                spacing: 10

                                Text {
                                    anchors.verticalCenter: parent.verticalCenter
                                    color: Globals.color_primary
                                    text: "Quantity"
                                    font.pixelSize: Globals.labelFontSize
                                }
                                ComboBox {
                                    id: gaspMetric
                                    objectName: "gaspMetricSelector"
                                    width: 250
                                    model: ["Pool height", "Spreading velocity", "Liquid mass",
                                            "Vaporization mass flow rate"]
                                }
                            }

                            GaspPoolChart {
                                objectName: "gaspPoolChart"
                                plotData: resultPage.gaspChartData
                                metricKey: resultPage.gaspMetricKey(gaspMetric.currentIndex)
                                metricLabel: gaspMetric.currentText
                                unitLabel: resultPage.gaspMetricUnit(gaspMetric.currentIndex)
                            }
                        }

                        ColumnLayout {
                            Text {
                                color: Globals.color_primary
                                text: "Pool spreading data";
                                font.bold: true;
                                font.pixelSize: Globals.contentFontSize + 1;
                            }

                            DataTable {
                                objectName: "poolingDataTable"
                                tableW: 600;
                                tableH: 400;
                                nCols: 2;
                                headers: [ "Time (s)", "Radius (m)"]
                                keys: ['time', 'radius']
                                tableModelRef: tableModel
                                dataSourceCallback: function() { return pyform.pooling_data; };

                                tableViewRef.model: TableModel {
                                    id: tableModel
                                    TableModelColumn { display: "time" }
                                    TableModelColumn { display: "radius" }
                                }

                            }
                        }
                    }
                    VSpacer { height: 20 }
                }
            }
        }
    }

}
