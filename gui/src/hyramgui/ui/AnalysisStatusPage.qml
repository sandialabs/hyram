/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Controls.Material

import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.pages
import hygu.classes

/**
 * Status of an analysis whose results have no display of their own (QRA UQ).
 * Its queue item is clickable like any other, so it must be able to say what happened:
 * an analysis that failed has nothing to show but its error.
 */
ResultPage
{
    property ResultsForm pyform

    function updateContent()
    {
        errorSection.visible = false;
        cancellationSection.visible = false;
        completionSection.visible = false;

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
        completionSection.visible = true;
    }

    Pane {
        anchors.fill: parent

        Column {
            anchors.fill: parent
            spacing: 10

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
                    width: parent.width
                    wrapMode: Text.WordWrap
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
                        font.pixelSize: Globals.fontH1
                        font.italic: true
                        color: Globals.color_text_warning
                        text: " Analysis canceled"
                    }
                }

                Text {
                    font.pixelSize: Globals.labelFontSize
                    color: Globals.color_text_warning
                    text: "Analysis successfully canceled"
                }
                VSpacer { height: 10 }
            }

            Column {
                id: completionSection

                Text {
                    font.pixelSize: Globals.fontH1
                    font.italic: true
                    color: Globals.color_success
                    text: "Analysis complete"
                }
                Text {
                    font.pixelSize: Globals.labelFontSize
                    color: Globals.color_primary
                    text: "Results were written to the analysis output directory."
                }
            }
        }
    }
}
