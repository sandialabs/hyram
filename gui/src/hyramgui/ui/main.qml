/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../hygu/ui/utils.js" as Utils
import hygu.ui
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.parameters
import hygu.ui.pages
import "components"
import "physics"


ApplicationWindow {
    id: main
    // Cap the virtual-desktop dimensions to keep the window on one typical monitor.
    width: Math.min(1800, Screen.desktopAvailableWidth * 0.9)
    height: Math.min(1150, Screen.desktopAvailableHeight * 0.9)

    // Result pages need 1130 px sections without horizontal scrolling.
    minimumWidth: 1200
    minimumHeight: 800

    visible: true
    title: "Hydrogen Plus Other Alternative Fuels Risk Assessment Models (HyRAM+)"

    // ===========================
    // ==== Global Properties ====
    // Both hygu and HyRAM's own QML read the Globals.qml token singleton directly.
    // HyRAM-wide token overrides are applied in Component.onCompleted below.
    property bool isWindows: Globals.isWindows;
    property bool isDebug: app_form.is_debug_mode;

    property string appDir: Qt.resolvedUrl("../");

    Material.theme: Material.Light
    // The window's own ground. Without this it stays Material's surface color, and the
    // section wrappers -- which paint themselves formBgColor to disappear into the page --
    // would show as faint boxes against it.
    Material.background: Globals.formBgColor
    // Text that Qt's own controls paint -- a checkbox label, a menu entry -- comes from
    // Material.foreground, which is black. Point it at the body ink like everything else.
    Material.foreground: Globals.color_primary
    Material.primary: Material.Teal
    Material.accent: Globals.color_accent

    // HyRAM-only state and tokens
    property string oldSampleType: ""
    property int oldNumEpi: -1
    property int oldNumAle: -1
    property int qraFormImageH: 170
    property double fadeVal: 0.3;

    property string activeFormId: "state";
    property string stateFormId: "state";
    property string plumeFormId: "plume";
    property string flameFormId: "flame";
    property string accumFormId: "accum";
    property string uoFormId: "uo";
    property string poolingFormId: "pooling";

    property string qraFormId: "qra";
    property string qraUqFormId: "qraUq";

    property string densityFormId: "density";
    property string tankMassFormId: "tank";
    property string massFlowFormId: "mass";

    property FormPage activeForm;

    function refreshAlerts(msg, level)
    {
        let excluded = [qraFormId, qraUqFormId, accumFormId, densityFormId, tankMassFormId, massFlowFormId, poolingFormId];
        // skip forms that handle their own alerts
        if (excluded.includes(activeFormId))
        {
            return;
        }

        activeForm.alertRef.level = level;
        activeForm.alertRef.msg = msg
    }


    Connections {
        target: app_form
        function onAlertChanged(msg, level) {refreshAlerts(msg, level);}

        function onNewMessageEvent(msg) {handleNewMessageEvent(msg);}

        function onHistoryChanged() {refreshForm();}
    }

    onClosing: function(close) {
        close.accepted = false;
        doShutdown();
    }

    Component.onCompleted: {
        // HyRAM-wide overrides of hygu tokens (the supported mechanism; see Globals.qml):
        // HyRAM's param labels and distribution selector names run longer than HELPR's.
        // Control heights are deliberately NOT overridden — hygu's controlHeight keeps
        // inputs, selectors and buttons the same height.
        Globals.paramLabelWidth = 145;
        Globals.distributionInputW = 135;

        // HyRAM's accent, sampled from the deepest blue of the banner logo and darkened
        // until white text sits on it legibly (4.97:1). See the Theme notes in Globals.
        Globals.color_accent = "#00799e";
        Globals.color_accent_hover = "#005e7a";
        Globals.color_accent_tint = "#d1f0fa";

        refreshForm();

        if (Globals.isMac)
        {
            macMenuLoader.setSource("MacMenuBar.qml", {"appWindow": main});
        }

        changeForm(activeFormId);
    }

    /// Shutdown application by first opening dialog, then calling shutdown.
    function doShutdown()
    {
        shutdownPopup.open();
    }

    function openAbout()
    {
        aboutPopup.open();
    }

    function openFileDialog()
    {
        loadFileDialog.open();
    }

    function saveFile()
    {
        if (app_form.save_file_exists)
        {
            app_form.save_file();
        }
        else
        {
            saveFileDialog.open();
        }
    }

    function openSaveFileDialog()
    {
        saveFileDialog.open();
    }

    function openSettings()
    {
        settingsPage.open();
    }

    function refreshForm()
    {
        if (formLoader.item)
        {
            formLoader.item.refreshForm();
        }

        undoBtn.enabled = app_form.can_undo;
        redoBtn.enabled = app_form.can_redo;

        var showPhase = rel_phase_c.value !== "fluid";
        var phaseDisp = showPhase ? rel_phase_c.value_display : "";
        phaseDisp = phaseDisp.toLowerCase();

        // update displayed fuel
        if (fuel_mix_c.value === 'h2')
        {
            fuelDisp.text = showPhase ? "Hydrogen (" + phaseDisp + ")" : "Hydrogen";
            fuelDisp.color = Globals.color_accent;
        }
        else if (fuel_mix_c.value === 'ch4')
        {
            fuelDisp.text = showPhase ? "Methane (" + phaseDisp + ")" : "Methane";
            fuelDisp.color = Material.color(Material.DeepPurple, Material.Shade400);
        }
        else if (fuel_mix_c.value === 'c3h8')
        {
            fuelDisp.text = showPhase ? "Propane (" + phaseDisp + ")" : "Propane";
            fuelDisp.color = Globals.color_success;
        }
        else if (['nist1', 'nist2', 'rg2', 'gu1', 'gu2'].indexOf(fuel_mix_c.value) >= 0)
        {
            if (showPhase)
            {
                fuelDisp.text = "Blend (" + fuel_mix_c.value_display + ", " + phaseDisp + ")";
            }
            else
            {
                fuelDisp.text = "Blend (" + fuel_mix_c.value_display + ")";
            }
            fuelDisp.color = Material.color(Material.DeepOrange, Material.Shade200);
        }
        else
        {
            fuelDisp.text = showPhase ? "Blend (manual, " + phaseDisp + ")" : "Blend (manual)";
            fuelDisp.color = Material.color(Material.Brown, Material.Shade400);
        }
    }

    function changeForm(formId, subFormId)
    {
        activeFormId = formId;

        if (formId === plumeFormId)
        {
            formLoader.source = "physics/PlumeForm.qml";
        }
        else if (formId === flameFormId)
        {
            formLoader.source = "physics/FlameForm.qml";
        }
        else if (formId === accumFormId)
        {
            formLoader.source = "physics/AccumForm.qml";
        }
        else if (formId === uoFormId)
        {
            formLoader.source = "physics/UnconfOverpForm.qml";
        }
        else if (formId === poolingFormId)
        {
            formLoader.source = "physics/PoolingForm.qml";
        }
        else if (formId === densityFormId)
        {
            formLoader.source = "physics/DensityForm.qml";
        }
        else if (formId === tankMassFormId)
        {
            formLoader.source = "physics/TankMassForm.qml";
        }
        else if (formId === massFlowFormId)
        {
            formLoader.source = "physics/MassFlowForm.qml";
        }

        else if (formId === qraFormId)
        {
            formLoader.source = "QraForm.qml";

            if (formLoader.item)
            {
                if (subFormId === 2) formLoader.item.scrollToSection2();
                else if (subFormId === 3) formLoader.item.scrollToSection3();
                else formLoader.item.scrollToSection1();
            }
        }
        else if (formId === qraUqFormId)
        {
            formLoader.source = "QraUqForm.qml";

            if (formLoader.item)
            {
                if (subFormId === 0) formLoader.item.scrollToSampling();
                else if (subFormId === 2) formLoader.item.scrollToSection2();
                else if (subFormId === 3) formLoader.item.scrollToSection3();
                else formLoader.item.scrollToSection1();
            }
        }
        else
        {
            formLoader.source = "StateForm.qml";
        }
        activeForm = formLoader.item;

        // refresh alerts after switch
        var resp = app_form.check_valid_shared_state();
        refreshAlerts("" + resp[1], parseInt(resp[0]));
    }

    /// Top-level function that restores deleted analysis queue item onto listview queue
    function restoreAnalysis(analysis_id)
    {
        queue.restore_item(ac_id);
    }


    /// Displays generic message events
    function handleNewMessageEvent(msg)
    {
        // post temp message to allow undo
        let ctx = {
            "msg": msg,
            "callback": function() { ; }
        };
        messagesView.model.append(ctx);
        resultContainer.close();
    }

    function expo(x, f) {
        return Utils.localize(Number.parseFloat(x).toExponential(f));
    }


    MessageDialog {
        id: shutdownPopup
        allowClose: false
        isCentered: true
        header: "Closing HyRAM+"
        content: "Please wait while HyRAM+ shuts down..."
        onOpened: app_form.shutdown()
    }

    // ======================
    // ==== File Dialogs ====
    FileDialog {
        id: saveFileDialog
        onAccepted: {
            app_form.save_file_as(selectedFile);
        }
        fileMode: FileDialog.SaveFile
        nameFilters: ["HyRAM+ files (*.hrm)", "JSON files (*.JSON *.json)"]
        defaultSuffix: "hrm"
    }

    FileDialog {
        id: loadFileDialog
        onAccepted: {
            app_form.load_save_file(selectedFile);
        }
        fileMode: FileDialog.OpenFile
        nameFilters: ["HyRAM+ files (*.hrm)", "JSON files (*.JSON *.json)"]
        defaultSuffix: "hrm"
    }

    // ==== App settings ====
   SettingsPage {
       id: settingsPage
   }


    // =======================
    // ==== RESULTS Popup ====
    AnalysisStatusPopup {
        id: analysisStatusPopup
        objectName: "analysisStatusPopup"
    }

    ModalCard {
        id: resultContainer
        objectName: "resultContainer"
        showClose: false  // the result page carries its own close button
        width: parent.width * 0.94
        height: parent.height * 0.96

        Loader {
            id: resultPageLoader
            anchors.fill: parent

            // Open the card only after its asynchronously loaded page exists.
            asynchronous: true

            onStatusChanged: {
                if (resultPageLoader.status === Loader.Ready)
                {
                    resultPageLoader.item.updateContent();
                    resultContainer.open();
                }
                else if (resultPageLoader.status === Loader.Error)
                {
                    app_form.do_log("Failed to load result page: " + resultPageLoader.source);
                }
            }
        }

        function show(resultForm, qIndex) {
            if (!resultForm.finished || resultForm.has_error || resultForm.canceled)
            {
                analysisStatusPopup.show(resultForm, qIndex);
                return;
            }

            let analysisType = resultForm.analysis_type;

            if (analysisType === 'plume')
            {
                resultPageLoader.setSource("physics/PlumeResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'accum')
            {
                resultPageLoader.setSource("physics/AccumResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'flame')
            {
                resultPageLoader.setSource("physics/FlameResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'uo')
            {
                resultPageLoader.setSource("physics/UnconfOverpResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'pooling')
            {
                resultPageLoader.setSource("physics/PoolingResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'qra')
            {
                resultPageLoader.setSource("QraResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else if (analysisType === 'uq_qra')
            {
                resultPageLoader.setSource("QraUqResultPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }
            else
            {
                // Fall back for analysis types without a dedicated result page.
                resultPageLoader.setSource("AnalysisStatusPage.qml", {"qIndex": qIndex, "pyform": resultForm});
            }

        }
    }

    AboutPage {
        id: aboutPopup
        objectName: "aboutHyRAMDialog"
        logoSrc: "assets/logo/banner_slim_lg.jpg"
        heading: "About HyRAM+"
        urlDescrip: '<html><style type="text/css"></style><a href="https://hyram.sandia.gov">HyRAM+ Website</a></html>'
        url: "https://hyram.sandia.gov"
        height: parent.height * 0.9
    }

    // =====================================
    // ==== Main Contents: form & queue ====
    RowLayout {
        anchors.fill: parent
        spacing: 0

        // ==============================================
        // ==== Left Section (Menu & Parameter Form) ====
        Pane {
            id: inputSection
            Layout.fillHeight: true
            Layout.fillWidth: true
            topPadding: 0
            leftPadding: 0
            bottomPadding: 0
            rightPadding: 0

            ColumnLayout {
                anchors.fill: parent
                spacing: 0

                // Keep the toolbar outside MenuBar because macOS promotes menus to the
                // native system bar.
                Item {
                    id: headerStrip
                    Layout.fillWidth: true
                    Layout.preferredHeight: Globals.headerBarHeight

                    HeaderBar { anchors.fill: parent }

                    Loader { id: macMenuLoader }

                    Loader {
                        id: windowMenuLoader
                        active: !Globals.isMac
                        anchors.left: parent.left
                        anchors.top: parent.top
                        anchors.bottom: parent.bottom
                        width: item ? item.implicitWidth : 0

                        sourceComponent: MenuBar {
                            id: mainMenu
                            objectName: "mainMenu"
                            anchors.fill: parent
                            background: null

                            Component.onCompleted: {
                                if (!isDebug) removeMenu(devMenu);
                            }

                             Menu {
                                 id: fileMenu
                                 objectName: "fileMenu"
                                 title: "File"
                                 Action {
                                     text: "New..."
                                     onTriggered: app_form.load_new_form()
                                 }
                                 Action {
                                     text: "Open..."
                                     onTriggered: main.openFileDialog()
                                 }
                                 Action {
                                     text: "Save"
                                     onTriggered: main.saveFile()
                                 }

                                 Action {
                                     text: "Save As..."
                                     onTriggered: main.openSaveFileDialog()
                                 }
                                 MenuSeparator { }

                                 Action {
                                     text: "Open Settings"
                                     icon.source: '../hygu/resources/icons/gear-solid.svg'
                                     onTriggered: main.openSettings()
                                 }
                                 Action {
                                     text: "Open Data Directory"
                                     icon.source: '../hygu/resources/icons/folder-open-solid.svg'
                                     onTriggered: app_form.open_data_directory()
                                 }

                                 MenuSeparator { }
                                 Action {
                                     text: "Quit"
                                     onTriggered: doShutdown()
                                 }
                             }
                            Menu {
                                id: helpMenu
                                objectName: "helpMenu"
                                title: "Help"
                                Action {
                                    objectName: "documentationAction"
                                    text: "Documentation ↗"
                                    onTriggered: Qt.openUrlExternally(app_form.documentation_url)
                                }
                                Action {
                                    objectName: "aboutHyRAMAction"
                                    text: "About HyRAM+"
                                    onTriggered: main.openAbout()
                                }
                            }
                             Menu {
                                 id: devMenu
                                 title: "Dev"
                                 Action {
                                     text: "Print state"
                                     onTriggered: app_form.print_state()
                                 }
                                 Action {
                                     text: "Print history"
                                     onTriggered: app_form.print_history()
                                 }
                             }
                        }
                    }

                    RowLayout {
                        id: buttonBar
                        height: Globals.headerBarHeight
                        anchors.top: parent.top
                        // Windows menu titles take space in the toolbar; macOS titles
                        // live in the system bar and the loader has zero width.
                        anchors.left: windowMenuLoader.right
                        anchors.right: parent.right
                        anchors.leftMargin: Globals.headerBarGap
                        anchors.rightMargin: Globals.headerBarPadding
                        spacing: 4

                        IconButton {
                            id: openSettingsBtn
                            tabStop: false  // toolbar chrome
                            img: 'gear-solid'
                            tooltip: "View HyRAM+ settings"
                            onClicked: {
                                settingsPage.open();
                            }
                        }

                         IconButton {
                             id: topSaveBtn
                             tabStop: false  // toolbar chrome
                             img: 'floppy-disk-solid'
                             tooltip: "Save changes"
                             onClicked: {
                                 if (app_form.save_file_exists)
                                 {
                                     app_form.save_file();
                                 }
                                 else
                                 {
                                     saveFileDialog.open();  // no existing save-file
                                 }
                             }

                         }

                         IconButton {
                             id: undoBtn
                             tabStop: false  // toolbar chrome
                             img: 'rotate-left-solid'
                             tooltip: "Undo last change"
                             onClicked: app_form.undo()

                         }

                         IconButton {
                             id: redoBtn
                             tabStop: false  // toolbar chrome
                             img: 'rotate-right-solid'
                             tooltip: "Revert last undo"
                             onClicked: app_form.redo()
                         }

                        Item {
                            height: 32
                            // width: 20
                            Layout.fillWidth: true
                        }

                        Text {
                            color: Globals.color_primary
                            height: 32
                            font.pixelSize: Globals.labelFontSize
                            font.bold: true
                            text: "Active fuel: "
                            horizontalAlignment: Text.AlignRight
                        }

                        Text {
                            id: fuelDisp
                            color: Globals.color_primary
                            height: 32
                            // Layout.preferredWidth:
                            font.pixelSize: Globals.labelFontSize
                            font.bold: true
                            horizontalAlignment: Text.AlignRight
                        }
                    }
                }

//                Rectangle {   height: 10 Layout.fillWidth: true color: "blue" }  // layout guide

                RowLayout {
                    spacing: 4

                    // Side menu
                    Rectangle {
                        id: sideMenuRect
                        color: Globals.sideMenuColor
                        Layout.preferredWidth: 170
                        Layout.fillHeight: true

                        // The nav is taller than the window at small sizes, so it scrolls
                        // rather than clipping its last item.
                        Flickable {
                        id: sideMenuFlick
                        anchors.fill: parent
                        clip: true
                        contentWidth: width
                        contentHeight: sideMenuLayout.implicitHeight
                        boundsBehavior: Flickable.StopAtBounds
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        ColumnLayout {
                            id: sideMenuLayout
                            spacing: 0
                            width: sideMenuFlick.width

                            SideMenuButton {
                                id: stateFormBtn
                                tooltip: "Fuel, ambient and release conditions shared by every analysis"
                                active: activeFormId === stateFormId
                                btnText: "Shared State"
                                img: "gauge-solid"
                                onClicked: { changeForm(stateFormId); }
                            }

                            // QRA FORM LINKS
                            SideMenuButton {
                                id: qraFormBtn
                                tooltip: "Quantitative risk assessment of a hydrogen fueling system"
                                active: activeFormId === qraFormId
                                btnText: "QRA"
                                Layout.topMargin: 0
                                Layout.bottomMargin: 0
                                img: "person-solid"
                                onClicked: { changeForm(qraFormId, 1); }
                            }
                            SideMenuButton {
                                id: qraSubFormBtn1
                                tooltip: "System components, piping, occupants and refueling demands"
                                expanded: activeFormId === qraFormId
                                compact: true
                                btnText: "System Description"
                                // img: "circle-regular"
                                img: "building-user-solid"
                                onClicked: { changeForm(qraFormId, 1); }
                            }
                            SideMenuButton {
                                id: qraSubFormBtn2
                                tooltip: "Leak frequencies, fault trees and outcome probabilities"
                                expanded: activeFormId === qraFormId
                                compact: true
                                btnText: "Frequencies / Probabilities"
                                img: "scroll-solid"
                                onClicked: { changeForm(qraFormId, 2); }
                            }
                            SideMenuButton {
                                id: qraSubFormBtn3
                                tooltip: "Physical consequence and harm model options"
                                expanded: activeFormId === qraFormId
                                compact: true
                                btnText: "Consequence Models"
                                img: "fire-solid"
                                onClicked: { changeForm(qraFormId, 3); }
                            }

                            // UQ QRA FORM LINKS
                            SideMenuButton {
                                id: qraUqFormBtn
                                tooltip: "Quantitative risk assessment with uncertainty quantification"
                                active: activeFormId === qraUqFormId
                                btnText: "QRA (UQ)"
                                Layout.topMargin: 0
                                Layout.bottomMargin: 0
                                img: "chart-simple-solid"
                                onClicked: { changeForm(qraUqFormId, 0); }
                            }
                            SideMenuButton {
                                objectName: "uqSamplingNavigation"
                                tooltip: "Sampling method, sample count, and random seed"
                                expanded: activeFormId === qraUqFormId
                                compact: true
                                btnText: "Sampling"
                                img: "dice-solid"
                                onClicked: { changeForm(qraUqFormId, 0); }
                            }
                            SideMenuButton {
                                id: qraUqSubFormBtn1
                                tooltip: "System components, piping, occupants and refueling demands"
                                expanded: activeFormId === qraUqFormId
                                compact: true
                                btnText: "System Description"
                                // img: "circle-regular"
                                img: "building-user-solid"
                                onClicked: { changeForm(qraUqFormId, 1); }
                            }
                            SideMenuButton {
                                id: qraUqSubFormBtn2
                                tooltip: "Leak frequencies, fault trees and outcome probabilities"
                                expanded: activeFormId === qraUqFormId
                                compact: true
                                btnText: "Frequencies / Probabilities"
                                img: "scroll-solid"
                                onClicked: { changeForm(qraUqFormId, 2); }
                            }
                            SideMenuButton {
                                id: qraUqSubFormBtn3
                                tooltip: "Physical consequence and harm model options"
                                expanded: activeFormId === qraUqFormId
                                compact: true
                                btnText: "Consequence Models"
                                img: "fire-solid"
                                onClicked: { changeForm(qraUqFormId, 3); }
                            }

                            SideMenuButton {
                                id: plumeFormBtn
                                tooltip: "Concentration field of an unignited jet release"
                                active: activeFormId === plumeFormId
                                btnText: "Plume Dispersion"
                                img: "wind-solid"
                                onClicked: { changeForm(plumeFormId); }
                            }
                            SideMenuButton {
                                id: accumFormBtn
                                tooltip: "Fuel accumulation and overpressure in an enclosure"
                                active: activeFormId === accumFormId
                                btnText: "Accumulation"
                                img: "warehouse-solid"
                                onClicked: { changeForm(accumFormId); }
                            }
                            SideMenuButton {
                                id: flameFormBtn
                                tooltip: "Temperature and radiative heat flux of an ignited jet"
                                active: activeFormId === flameFormId
                                btnText: "Jet Flame"
                                img: "fire-solid"
                                onClicked: { changeForm(flameFormId); }
                            }
                            SideMenuButton {
                                id: uoFormBtn
                                tooltip: "Overpressure and impulse from an unconfined deflagration"
                                active: activeFormId === uoFormId
                                btnText: "Unconfined Overpressure"
                                img: "explosion-solid"
                                onClicked: { changeForm(uoFormId); }
                            }
                            SideMenuButton {
                                id: poolingFormBtn
                                tooltip: "Pool size from a cryogenic liquid spill"
                                active: activeFormId === poolingFormId
                                btnText: "Cryogenic Pooling"
                                img: "droplet-solid"
                                onClicked: { changeForm(poolingFormId); }
                            }

                            SideMenuButton {
                                id: densityFormBtn
                                tooltip: "Convert between density, temperature and pressure"
                                active: activeFormId === densityFormId
                                btnText: "Density Calculations"
                                img: "gauge-high-solid"
                                onClicked: { changeForm(densityFormId); }
                            }
                            SideMenuButton {
                                id: tankMassFormBtn
                                tooltip: "Fuel mass in a tank at given conditions"
                                active: activeFormId === tankMassFormId
                                btnText: "Tank Mass Calculations"
                                img: "fill-solid"
                                onClicked: { changeForm(tankMassFormId); }
                            }
                            SideMenuButton {
                                id: massFlowFormBtn
                                tooltip: "Mass flow rate (and blowdown time) through an orifice"
                                active: activeFormId === massFlowFormId
                                btnText: "Mass Flow Rate"
                                img: "arrow-up-from-ground-water-solid"
                                onClicked: { changeForm(massFlowFormId); }
                            }
                            Item { Layout.preferredHeight: 12 }
                        }

//                            Rectangle {
//                                color: "blue"
//                                Layout.preferredHeight: 10
//                                Layout.preferredWidth: 50
//                                Layout.fillHeight: true
//                            }
                        }
                    }

                    Item {
                        id: formContainer
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        Layout.topMargin: 20

                        Loader {
                            id: formLoader
                            anchors.fill: parent
                        }
                    }
                }
            }
        }

        // ========================================
        // ==== RIGHT SECTION (ANALYSIS QUEUE) ====
        CollapsiblePanel {
            id: resultQueuePane
            expanded: true
            expandedWidth: 320
            title: "Analyses"
            collapseTip: "Hide the analysis queue"
            expandTip: "Show the analysis queue"

            Image {
                id: queueHeaderImage
                source: "../assets/logo/icon_banner.jpg"
                width: parent.width
                fillMode: Image.PreserveAspectFit
            }

            SectionHeader {
                level: 1
                id: queueHeaderId
                title: "Analyses"
                anchors.top: queueHeaderImage.bottom
                topPadding: 4
                bottomPadding: 2
                titleRef.bottomPadding: 2
                titleRef.font.italic: true
                rectRef.color: Globals.color_border
                rectRef.height: 1
                titleRef.horizontalAlignment: Text.AlignHCenter
                titleRef.width: parent.width
            }

            ListView {
                id: queueListView
                anchors.horizontalCenter: parent.horizontalCenter
                width: parent.width
                anchors.top: queueHeaderId.bottom
                anchors.topMargin: 2
                height: parent.height - queueHeaderImage.height - queueHeaderId.height - 4

                // Reveal the queue when an analysis is added so results are not hidden.
                onCountChanged: if (count > 0) resultQueuePane.expanded = true
                ScrollBar.vertical: ScrollBar { id: vbar; }

                boundsBehavior: Flickable.StopAtBounds
                boundsMovement: Flickable.FollowBoundsBehavior
                flickDeceleration: 10000
                clip: true

                spacing: 4
                model: queue  // refer to displays.py
                delegate:  QueueItem {
                    fm: model.item
                    qIndex: index
                }

                // called from list elem (delete btn clicked)
                function removeItem(idx)
                {
                    // save refs to ac before deleting elem
                    var elem = queueListView.itemAtIndex(idx);
                    var fm = elem.fm;

                    queue.remove_item(idx);

                    // post temp message to allow undo
                    let ctx = {
                        "msg": "Analysis deleted. to undo, click here.",
                        "callback": function() { restoreItem(fm.analysis_id) }
                    };
                    messagesView.model.append(ctx);
                }

                // called from queue item (cancel btn clicked)
                function analysisCanceled(idx)
                {
                    queue.remove_item(idx);

                    let ctx = {
                        "msg": "Analysis canceled",
                        "callback": function() { ; }
                    };
                    messagesView.model.append(ctx);

                }

                // restores deleted AC list element
                function restoreItem(ac_id)
                {
                    queue.restore_item(ac_id);
                }

                remove: Transition {
                    ParallelAnimation {
                        NumberAnimation { property: "opacity"; to: 0; duration: 100 }
                        NumberAnimation { properties: "height"; to: 0; duration: 200 }
                    }
                }
                removeDisplaced: Transition {
                    NumberAnimation { properties: "y"; duration: 200 }
                }

            }
        }

    }

    // ===========================
    // ==== Notification Area ====
    // Temporary top msg display. Messages can include a callback function which is executed when the message is clicked.
    // Messages disappear after 5s.

    ListView {
        id: messagesView
        model: ListModel { dynamicRoles: true }
        orientation: Qt.Vertical
        verticalLayoutDirection: ListView.BottomToTop
        width: 240
        height: 150
        spacing: 4
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 5
        anchors.right: parent.right
        interactive: false

        remove: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; to: 0; duration: 100 }
                NumberAnimation { properties: "height"; to: 0; duration: 200 }
            }
        }
        removeDisplaced: Transition {
            NumberAnimation { properties: "y"; duration: 200 }
        }

        // TODO: add transitions don't work because analysis item is added via backend(?)
        add: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; to: 1; duration: 100 }
                NumberAnimation { properties: "height"; to: 30; duration: 200 }
            }
        }
        addDisplaced: Transition {
            NumberAnimation { properties: "y"; duration: 200 }
        }

        delegate:  Rectangle {
            color: Globals.color_accent_tint
            // width: messagesView.width
            width: msgLabel.width
            anchors.right: parent?.right
            anchors.rightMargin: 4
            radius: 5
            height: 30

            Component.onCompleted: {
                tmr.start();
            }

            Label {
                id: msgLabel
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                leftPadding: 5
                rightPadding: 5
                horizontalAlignment: Text.AlignRight
                font.pixelSize: Globals.contentFontSize
                font.weight: 500
                font.italic: true
                text: msg
                color: Globals.color_text_secondary
            }

            MouseArea {
                id: msgArea
                anchors.fill: parent
                anchors.centerIn: parent
                onClicked: function(mouse) {
                    if (typeof callback === "function")
                    {
                        callback();
                        // immediately remove msg
                        messagesView.model.remove(index);
                        mouse.accepted = true;  // don't propagate
                    }
                }
            }

            Timer {
                id: tmr
                interval: 4000
                running: true
                repeat: false
                onTriggered: messagesView.model.remove(index)
            }

        }
    }
 }
