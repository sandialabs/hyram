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
import hygu.classes

ResultPage
{
    property ResultsForm pyform

    /**
     * Updates result data conditionally, based on analysis type. Also displays error/warning if found.
     */
    function updateContent()
    {
        // reset all sections
        let images = [plot1, plot2, plot3, plot4, plot5];
        images.forEach((img, i) => clearImage(img));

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
        releaseTypeDisp.text = pyform.is_blowdown.value ? "Blowdown" : "Steady";
        Utils.showChoiceParam(fuel_mix, pyform.fuel_mix);
        Utils.showChoiceParam(rel_phase, pyform.rel_phase);
        Utils.showParam(rel_t, pyform.rel_t);
        Utils.showReleasePressureParam(rel_p, pyform.rel_p, pyform.rel_p_abs);
        Utils.showParam(discharge, pyform.discharge);
        Utils.showChoiceParam(nozzle, pyform.nozzle);

        Utils.showParam(leak_d, pyform.leak_d);
        Utils.showParam(rel_h, pyform.rel_h);
        Utils.showParam(enclosure_h, pyform.enclosure_h);
        Utils.showParam(floor_ceil_a, pyform.floor_ceil_a);
        Utils.showParam(rel_wall_dist, pyform.rel_wall_dist);

        Utils.showParam(ceil_xarea, pyform.ceil_xarea);
        Utils.showParam(ceil_h, pyform.ceil_h);
        Utils.showParam(floor_xarea, pyform.floor_xarea);
        Utils.showParam(floor_h, pyform.floor_h);
        Utils.showParam(vent_flow, pyform.vent_flow);

        Utils.showParam(amb_t, pyform.amb_t);
        Utils.showParam(amb_p, pyform.amb_p);
        Utils.showParam(rel_angle, pyform.rel_angle);
        Utils.showParam(tank_v, pyform.tank_v);
        Utils.showBasicParam(seed, pyform.seed);

        Utils.showStrValue(maxOverpressure, "Maximum overpressure", pyform.acc_max_overp, "");
        Utils.showStrValue(overpressureTime, "Time this occurred", pyform.acc_overp_t, "");

        tank_v.visible = pyform.is_blowdown.value;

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

        // Analysis complete and successful
        status.text = "complete";
        status.color = Globals.color_success;

        updateImage(plot1, pyform.acc_pressure_plot);
        updateImage(plot2, pyform.acc_flam_plot);
        updateImage(plot3, pyform.acc_layer_plot);
        updateImage(plot4, pyform.acc_traj_plot);
        updateImage(plot5, pyform.acc_flow_plot);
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
                contentHeight: paramSection.height + plotSection.height + 100
                contentWidth: parent.width
                height: parent.height - y
                width: parent.width
                visible: pyform && pyform.finished

                Layout.fillHeight: true
                Layout.fillWidth: true

                boundsBehavior: Flickable.StopAtBounds
                boundsMovement: Flickable.FollowBoundsBehavior
                ScrollBar.vertical: ScrollBar {policy: ScrollBar.AlwaysOn; }

                // increase scroll speed
                flickDeceleration: 15000
                ScrollMouseArea {container: resultSection}

                Section {
                    id: paramSection
                    title: "Analysis Parameters"
                    iconSrc: "vials-solid"
                    bottomPad: 8
                    w: barWidth

                    Row {
                        Text {
                            color: Globals.color_primary
                            text: "Release type: "
                            font.pixelSize: Globals.labelFontSize + 2
                            font.bold: true
                        }
                        Text {
                            id: releaseTypeDisp
                            color: Globals.color_primary
                            text: "Blowdown"
                            font.pixelSize: Globals.labelFontSize + 2
                            font.italic: true
                        }
                    }
                    Item {
                        height: 5
                        width: 5
                    }

                    Row {
                        id: paramRow
                        spacing: 35
                        Column {
                            ResultParamText { id: rel_phase; }
                            ResultParamText { id: fuel_mix; }
                            ResultParamText { id: rel_t; }
                            ResultParamText { id: rel_p; }
                            ResultParamText { id: discharge; }
                            ResultParamText { id: nozzle; }
                        }
                        Column {
                            ResultParamText { id: leak_d; }
                            ResultParamText { id: rel_h; }
                            ResultParamText { id: enclosure_h; }
                            ResultParamText { id: floor_ceil_a; }
                            ResultParamText { id: rel_wall_dist; }
                        }
                        Column {
                            ResultParamText { id: ceil_xarea; }
                            ResultParamText { id: ceil_h; }
                            ResultParamText { id: floor_xarea; }
                            ResultParamText { id: floor_h; }
                            Row {
                                ResultParamText { id: vent_flow; }
                                Text {
                                    color: Globals.color_primary
                                    font: Globals.paramFont;
                                    text: "m<sup>3</sup>/s"
                                    textFormat: Text.RichText
                                }
                            }
                        }
                        Column {
                            ResultParamText { id: amb_t; }
                            ResultParamText { id: amb_p; }
                            ResultParamText { id: rel_angle; }
                            ResultParamText {id: tank_v; }
                            ResultParamText { id: seed; }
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

                    Row {
                        bottomPadding: 10
                        ResultParamText { id: maxOverpressure;}
                    }
                    Row {
                        bottomPadding: 10
                        ResultParamText { id: overpressureTime;}
                    }

                    GridLayout {
                        columns: 2

                        SimImage {id: plot1; Layout.preferredWidth: 500; }
                        SimImage {id: plot2; Layout.preferredWidth: 500; }
                        SimImage {id: plot3; Layout.preferredWidth: 500; }
                        SimImage {id: plot4; Layout.preferredWidth: 500; }

                        DataTable {
                            id: dataTable
                            tableW: 600;
                            tableH: 550;
                            headerH: 45;
                            nCols: 5;
                            tableModelRef: tableModel
                            headers: ["Time (s)",
                                    "Combined Overpressure (Pa)",
                                    "Depth (m)",
                                    "Concentration (%)",
                                    "Mass Flow Rate (kg/s)",]
                            keys: ['time', 'pres', 'depth', 'conc', 'flow' ]
                            dataSourceCallback: function() { return pyform.acc_data_dicts; };

                            tableViewRef.model: TableModel {
                                id: tableModel
                                TableModelColumn { display: "time" }
                                TableModelColumn { display: "pres" }
                                TableModelColumn { display: "depth" }
                                TableModelColumn { display: "conc" }
                                TableModelColumn { display: "flow" }
                            }
                        }

                        SimImage {id: plot5; Layout.preferredWidth: 500; }

                    }

                    VSpacer { height: 20 }
                }
            }
        }
    }

}
