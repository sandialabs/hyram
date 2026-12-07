/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */

import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

import hygu.classes
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons


/** Compact status and error presentation for queue entries without results to show. */
ModalCard {
    id: root

    property ResultsForm pyform
    property int qIndex: -1
    property bool detailsExpanded: false
    property bool detailsCopied: false
    readonly property bool failed: pyform ? pyform.has_error : false
    readonly property bool canceled: pyform ? pyform.canceled : false
    readonly property string technicalDetails: failed ? pyform.error_message : ""
    readonly property bool actionableInputError:
        technicalDetails.indexOf("Invalid input.") === 0

    title: failed ? "Analysis error" : (canceled ? "Analysis canceled" : "Analysis status")
    width: failed ? 620 : 460
    height: failed ? (detailsExpanded ? 480 : 330) : 220
    modal: failed
    dim: failed
    closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside

    function show(resultForm, index) {
        pyform = resultForm;
        qIndex = index;
        detailsExpanded = false;
        detailsCopied = false;
        open();
    }

    Timer {
        id: copiedTimer
        interval: 1800
        onTriggered: root.detailsCopied = false
    }

    ColumnLayout {
        anchors.fill: parent
        spacing: Globals.spaceMd

        RowLayout {
            Layout.fillWidth: true
            spacing: Globals.spaceMd

            AppIcon {
                source: root.failed ? "circle-exclamation-solid" : "spinner"
                iconColor: root.failed ? Globals.color_danger : Globals.color_progress
                size: 28
            }

            ColumnLayout {
                Layout.fillWidth: true
                spacing: Globals.spaceXs

                Text {
                    Layout.fillWidth: true
                    text: root.pyform ? root.pyform.name_str : "Analysis"
                    color: Globals.color_primary
                    font.pixelSize: Globals.fontH1
                    font.bold: true
                    elide: Text.ElideRight
                }

                BodyText {
                    Layout.fillWidth: true
                    w: parent.width
                    text: root.failed
                          ? "The analysis could not be completed. Its submitted inputs are preserved."
                          : "The analysis is still running. Results will be available when it finishes."
                }
            }
        }

        BodyText {
            Layout.fillWidth: true
            visible: root.failed && root.actionableInputError
            w: parent.width
            text: root.technicalDetails
        }

        Item { Layout.fillHeight: true }

        ColumnLayout {
            Layout.fillWidth: true
            visible: root.failed && !root.actionableInputError
            spacing: Globals.spaceSm

            RowLayout {
                Layout.fillWidth: true

                IconTextButton {
                    btnText: root.detailsExpanded ? "Hide technical details" : "Show technical details"
                    img: root.detailsExpanded ? "chevron-up-solid" : "chevron-down-solid"
                    onClicked: root.detailsExpanded = !root.detailsExpanded
                }

                Item { Layout.fillWidth: true }

                IconTextButton {
                    btnText: root.detailsCopied ? "Copied" : "Copy details"
                    img: ""
                    onClicked: {
                        root.pyform.copy_error_details();
                        root.detailsCopied = true;
                        copiedTimer.restart();
                    }
                }
            }

            ScrollView {
                Layout.fillWidth: true
                Layout.preferredHeight: 140
                visible: root.detailsExpanded
                clip: true

                SelectableText {
                    width: parent.width
                    text: root.technicalDetails || "No technical details were provided."
                    color: Globals.color_text_muted
                }
            }
        }

        RowLayout {
            Layout.fillWidth: true
            spacing: Globals.spaceSm

            IconTextButton {
                visible: root.failed
                btnText: "Restore submitted inputs"
                img: "rotate-left-solid"
                onClicked: {
                    root.pyform.overwrite_form_data();
                    root.close();
                }
            }

            Item { Layout.fillWidth: true }

            IconTextButton {
                visible: root.failed
                btnText: "Delete"
                img: "trash-solid"
                bgColor: Globals.color_danger_soft
                onClicked: {
                    queueListView.removeItem(root.qIndex);
                    root.close();
                }
            }

            IconTextButton {
                visible: !root.failed && !root.canceled
                btnText: "Cancel analysis"
                img: "xmark-solid"
                bgColor: Globals.color_danger_soft
                onClicked: {
                    app_form.cancel_analysis(root.pyform.analysis_id);
                    queueListView.analysisCanceled(root.qIndex);
                    root.close();
                }
            }

            IconTextButton {
                btnText: "Close"
                img: ""
                onClicked: root.close()
            }
        }
    }
}
