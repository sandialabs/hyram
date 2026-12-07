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
import Qt.labs.qmlmodels

import hygu.ui
import hygu.ui.parameters
import hygu.ui.components
import hygu.ui.components.buttons
import hygu.ui.pages
import hygu.classes
import "components"
import "charts"
import "charts/palette.js" as Palette

/** UQ ensemble results plus the representative sample's QRA detail. */
ResultPage
{
    id: uqPage

    property ResultsForm pyform

    property int sectionWCalc: resultContainer.width * 0.94;
    property int sectionW: 1130 > sectionWCalc ? 1130 : sectionWCalc;
    property int barWidth: sectionW - 40;
    property int datatableW: 1120;

    property int plotW: 500;
    property int plotH: 300;
    // Avoid redrawing every chart while the modal opens.
    property int plotAnimDuration: 0;

    readonly property int uqChartSpacing: 20;
    // Preserve enough width for rotated exponential tick labels.
    readonly property int uqChartMinW: 330;
    readonly property int uqChartCount: distributionData ? distributionData.length : 0;
    readonly property int uqChartCols: {
        if (uqChartCount <= 1) return 1;
        var fits = Math.floor((barWidth + uqChartSpacing) / (uqChartMinW + uqChartSpacing));
        return Math.max(1, Math.min(uqChartCount, fits));
    }
    readonly property int uqChartW:
        Math.floor((barWidth - uqChartSpacing * (uqChartCols - 1)) / uqChartCols);

    property string exportedSamplePath: '';

    property var distributionData: null;
    property var scenarioRankingData;
    property var leakFrequencyData;
    property var outcomeProbabilityData;
    property var componentLeakData;
    property int uncertainInputCount: 0;

    // Populated imperatively because analysis-thread properties cannot be bound safely.
    property var staticInputGroups: [];
    // Column width for a fixed-input row, matching the deterministic result page's.
    readonly property int staticInputColW: 275;
    readonly property int staticInputCols:
        Math.max(1, Math.min(3, Math.floor((barWidth + 20) / (staticInputColW + 20))));


    function parsePlotData(data) {
        return (!data) ? null : JSON.parse(data);
    }

    /**
     * Primes the Effects tab, which is built on first view rather than on open (see
     * effectsLoader). Called both from updateContent, for a tab that is already
     * there, and by the loader itself when the tab is opened afterwards.
     */
    function refreshEffects() {
        if (!effectsLoader.item) return;
        effectsLoader.item.clearEffectPlots();
        if (pyform && pyform.finished && !pyform.has_error && !pyform.was_canceled
                && pyform.qra_is_uq) {
            effectsLoader.item.updateEffectPlots();
        }
    }

    function updateContent()
    {
        refreshEffects();

        errorSection.visible = false;
        cancellationSection.visible = false;
        resultsSection.visible = false;
        distributionData = null;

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

        // Older saved analyses may not contain retained UQ samples.
        if (!pyform.qra_is_uq)
        {
            noDistributionMessage.visible = true;
            return;
        }
        noDistributionMessage.visible = false;

        sampleCount.text = "" + pyform.qra_uq_num_samples
                + (pyform.qra_uq_num_samples === 1 ? " sample" : " samples") + " evaluated";

        let detail = pyform.qra_uq_detail_summary;
        detailSampleNote.text = detail !== "" ? detail
                : "This result predates the median-sample selection, so its detail is sample 1.";
        sampleCount2.text = pyform.qra_uq_study_summary;

        distributionData = parsePlotData(pyform.qra_uq_distribution_chart_data);
        uncertainInputCount = JSON.parse(pyform.qra_uq_input_data).length;
        staticInputGroups = JSON.parse(pyform.qra_uq_static_input_groups);

        scenarioRankingData = parsePlotData(pyform.qra_scenario_ranking_chart_data);
        leakFrequencyData = parsePlotData(pyform.qra_leak_frequency_chart_data);
        outcomeProbabilityData = parsePlotData(pyform.qra_scenario_outcome_chart_data);
        componentLeakData = parsePlotData(pyform.qra_component_leak_chart_data);

        repSamplePll.text = pyform.qra_pll;
        repSampleFar.text = pyform.qra_far;
        repSampleAir.text = pyform.qra_air;

        resultsSection.visible = true;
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
                        id: exportSamplesBtn
                        img: 'file-export-solid'
                        tooltip: ("Save every sample's risk metrics as a CSV, in the analysis output directory")
                        onClicked: exportedSamplePath = pyform.export_uq_samples()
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
                    font.pixelSize: Globals.fontH1
                    font.italic: true
                    color: Globals.color_danger
                    text: "Error during analysis"
                }
                SelectableText {
                    id: errorMessage
                    color: Globals.color_danger
                    width: parent.width
                    text: ""
                }
                VSpacer { height: 10 }
            }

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

            SelectableText {
                id: noDistributionMessage
                visible: false
                color: Globals.color_text_warning
                font.italic: true
                width: parent.width
                text: "This analysis has no sample distributions stored, so only its output directory is available."
            }

            ColumnLayout {
                id: resultsSection
                visible: false
                width: parent.width
                height: parent.height - y - 10
                spacing: 0

                TabBar {
                    id: resultTabs
                    objectName: "uqResultTabs"
                    Layout.fillWidth: false

                    TabButton { text: "Uncertainty"; width: 160 }
                    TabButton { objectName: "uqInputsTab"; text: "Inputs"; width: 160 }
                    TabButton { text: "Samples"; width: 160 }
                    TabButton { text: "Effects"; width: 160 }
                }

                StackLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    currentIndex: resultTabs.currentIndex

                    // ===== Tab 0: Uncertainty =====
                    Flickable {
                        id: uncertaintyScroll
                        clip: true
                        contentHeight: uncertaintyCol.height + 15
                        contentWidth: width
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        Column {
                            id: uncertaintyCol
                            width: uncertaintyScroll.width
                            spacing: 10

                            SectionHeader {
                                title: "Risk Metric Distributions"
                                rWidth: barWidth
                                bottomPad: 5
                            }

            SelectableText {
                id: sampleCount
                text: ""
            }

            VSpacer { height: 5 }

            // DataTable sizes itself through Layout.preferredWidth/Height,
            // which only apply inside a Layout. In a plain Column it
            // collapses to zero height and renders as blank space.
            ColumnLayout {
                width: barWidth

                DataTable {
                    id: summaryTable
                    objectName: "uqSummaryTable"
                    // Widths sum to this and it has to fit barWidth,
                    // which is 1090 at the narrowest window the app
                    // opens at; a wider table clips its last header.
                    tableW: 940
                    // Exactly one row per metric: any taller and the
                    // table renders a trailing empty row.
                    tableH: 40 + 3 * 25
                    nCols: 8
                    allowSort: false
                    tableViewRef.columnWidthProvider: function (column) {
                        if (column === 0) return 240;
                        return 100;
                    }
                    headers: ["Risk Metric", "Mean", "Median", "Std. Dev.",
                              "5th %ile", "95th %ile", "Minimum", "Maximum"]
                    keys: ['label', 'mean_str', 'median_str', 'std_str',
                           'p5_str', 'p95_str', 'min_str', 'max_str']
                    // Guarded: the table populates itself when the component
                    // completes, which is before pyform is assigned unless the
                    // host passes it as an initial property.
                    dataSourceCallback: function() { return pyform ? pyform.qra_uq_summary_data : '[]'; };
                    tableModelRef: summaryModel
                    tableViewRef.model: TableModel {
                        id: summaryModel
                        TableModelColumn { display: "label" }
                        TableModelColumn { display: "mean_str" }
                        TableModelColumn { display: "median_str" }
                        TableModelColumn { display: "std_str" }
                        TableModelColumn { display: "p5_str" }
                        TableModelColumn { display: "p95_str" }
                        TableModelColumn { display: "min_str" }
                        TableModelColumn { display: "max_str" }
                    }
                }
            }

            VSpacer { height: 15 }

            // One chart per metric, filling the row: the column count and
            // the width come from how much room there is, so a row is
            // either full or wraps evenly. A narrow window drops to fewer
            // columns rather than clipping the last chart.
            Grid {
                width: barWidth
                columns: uqChartCols
                spacing: uqChartSpacing

                Repeater {
                    model: uqChartCount

                    Column {
                        spacing: 2
                        width: uqChartW

                        readonly property var series: distributionData[index];
                        // A short run is drawn as its individual draws
                        // rather than binned: bars of height 0 and 1 are
                        // the sampling noise, not the distribution.
                        readonly property bool sparse: !!series['sparse'];

                        SelectableText {
                            font.bold: true
                            text: series['label']
                        }
                        // Each hides itself when handed null, so only one
                        // of the two is ever in the Column.
                        UqDistributionChart {
                            width: uqChartW
                            plotData: sparse ? null : series
                            barColor: Palette.metricColor(index)
                        }
                        UqSampleStrip {
                            width: uqChartW
                            height: 200
                            plotData: sparse ? series : null
                            tickColor: Palette.metricColor(index)
                        }
                    }
                }
            }

            VSpacer { height: 15 }

            SectionHeader {
                level: 2
                title: "Per-Sample Values"
                rWidth: barWidth
                bottomPad: 5
            }

            // The table rounds to four figures, which is enough to read
            // and not enough to carry anywhere. Say where the full set
            // went, since the button that writes it is at the top of the
            // page and the file lands somewhere else entirely.
            // Wrapped rather than elided: the path is the one thing on
            // this page someone needs verbatim, and an elided one can
            // be neither read nor copied.
            SelectableText {
                width: barWidth
                visible: exportedSamplePath !== ''
                color: Globals.color_text_secondary
                font.pixelSize: Globals.fontSizeSm
                font.italic: true
                text: "Sample set saved to " + exportedSamplePath
            }

            ColumnLayout {
                width: barWidth

                DataTable {
                    id: sampleTable
                    objectName: "uqSampleTable"
                    tableW: 640
                    // Tall enough to page through a long run without the whole
                    // page growing to the sample count.
                    tableH: 40 + 12 * 25
                    nCols: 4
                    allowSort: true
                    tableViewRef.columnWidthProvider: function (column) {
                        return column === 0 ? 100 : 180;
                    }
                    headers: ["Sample", "PLL", "FAR", "AIR"]
                    keys: ['idx', 'total_pll_str', 'far_str', 'air_str']
                    dataSourceCallback: function() { return pyform ? pyform.qra_uq_samples_data : '[]'; };
                    tableModelRef: sampleModel
                    tableViewRef.model: TableModel {
                        id: sampleModel
                        TableModelColumn { display: "idx" }
                        TableModelColumn { display: "total_pll_str" }
                        TableModelColumn { display: "far_str" }
                        TableModelColumn { display: "air_str" }
                    }
                }
            }

            VSpacer { height: 20 }
                        }
                    }

                    // ===== Tab 1: Inputs =====
                    Flickable {
                        id: inputsScroll
                        clip: true
                        contentHeight: inputsCol.height + 15
                        contentWidth: width
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        Column {
            id: inputsCol
            width: inputsScroll.width
            spacing: 10

            SectionHeader {
                title: "Uncertain Inputs"
                rWidth: barWidth
                bottomPad: 5
            }

            SelectableText {
                id: sampleCount2
                text: ""
            }

            SelectableText {
                width: barWidth
                text: "Every input the run actually varied, as the sample set was drawn from "
                      + "it. Distribution parameters are shown in the standard unit named for "
                      + "each input rather than the unit it was entered in. An input offered "
                      + "as a distribution but left at a single value did not vary, so it is "
                      + "listed under Fixed Inputs below."
            }

            SelectableText {
                width: barWidth
                font.italic: true
                color: Globals.color_text_warning
                visible: uncertainInputCount === 0
                text: "Nothing in this run varied: every input it was given was left at a "
                      + "single value, so all of them are listed under Fixed Inputs and every "
                      + "sample evaluated the same scenario."
            }

            VSpacer { height: 5 }

            ColumnLayout {
                width: barWidth

                DataTable {
                    id: inputTable
                    objectName: "uqInputTable"
                    tableW: 1000
                    // Every component contributes five rows, one per leak
                    // size, so this is long: page it rather than grow to it.
                    tableH: 40 + 20 * 25
                    nCols: 4
                    allowSort: true
                    tableViewRef.columnWidthProvider: function (column) {
                        if (column === 0) return 280;
                        if (column === 1) return 160;
                        if (column === 2) return 480;
                        return 80;
                    }
                    headers: ["Input", "Distribution", "Parameters", "Unit"]
                    keys: ['label', 'distribution', 'parameters', 'unit']
                    dataSourceCallback: function() { return pyform ? pyform.qra_uq_input_data : '[]'; };
                    tableModelRef: inputModel
                    tableViewRef.model: TableModel {
                        id: inputModel
                        TableModelColumn { display: "label" }
                        TableModelColumn { display: "distribution" }
                        TableModelColumn { display: "parameters" }
                        TableModelColumn { display: "unit" }
                    }
                }
            }

            VSpacer { height: 20 }

            SectionHeader { title: "Sampled Input Values" }
            BodyText {
                width: barWidth
                text: sampledInputSelector.count > 0
                      ? "Select an input to inspect its actual value in every evaluated sample. Values use the units shown below."
                      : "This saved result does not contain sampled input values. Run the analysis again to record them."
            }
            DenseComboBox {
                id: sampledInputSelector
                objectName: "uqSampledInputSelector"
                model: pyform ? pyform.qra_uq_sampled_input_choices : []
                visible: count > 0
                width: 520
                onCurrentIndexChanged: if (sampledInputTable) sampledInputTable.refresh()
            }
            ColumnLayout {
                visible: sampledInputSelector.count > 0
                DataTable {
                    id: sampledInputTable
                    objectName: "uqSampledInputValues"
                    tableW: 720
                    tableH: 390
                    nCols: 3
                    headers: ["Sample", "Value", "Unit"]
                    keys: ["sample", "value", "unit"]
                    dataSourceCallback: function() {
                        return pyform ? pyform.qra_uq_sampled_values(sampledInputSelector.currentIndex) : "[]";
                    }
                    tableModelRef: sampledInputModel
                    tableViewRef.model: TableModel {
                        id: sampledInputModel
                        TableModelColumn { display: "sample" }
                        TableModelColumn { display: "value" }
                        TableModelColumn { display: "unit" }
                    }
                }
            }
            VSpacer { height: 20 }

            // The other half of what the run was given. Without it the
            // tab said which inputs varied but not what every sample was
            // then evaluated with, so two runs that differed only in
            // their probit models read as the same analysis.
            SectionHeader {
                title: "Fixed Inputs"
                rWidth: barWidth
                bottomPad: 5
            }

            SelectableText {
                width: barWidth
                visible: staticInputGroupList.visible
                text: "Every input the run held fixed, so that these rows and the "
                      + "varied ones above together account for everything the "
                      + "analysis was given. Inputs the form asks for as plain values "
                      + "are here, and so is anything offered as a distribution that "
                      + "was left at a single value."
            }

            SelectableText {
                width: barWidth
                font.italic: true
                color: Globals.color_text_warning
                visible: !staticInputGroupList.visible
                text: "This result predates the recording of fixed inputs, so only "
                      + "the inputs it varied can be listed."
            }

            VSpacer { height: 5 }

            // Laid out the way the deterministic result page lays its
            // inputs out -- headings, then label/value pairs in columns --
            // rather than as one flat table. The two pages describe the
            // same analysis, and a reader moving between them should find
            // an input under the same heading in both.
            Column {
                id: staticInputGroupList
                objectName: "uqStaticInputGroups"
                visible: pyform ? pyform.qra_uq_has_static_inputs : false
                width: barWidth
                spacing: 14

                Repeater {
                    model: staticInputGroups

                    Column {
                        id: staticInputGroup
                        property var groupData: modelData
                        width: barWidth
                        spacing: 4

                        SectionHeader {
                            level: 2
                            title: staticInputGroup.groupData.group
                            rWidth: barWidth
                            bottomPad: 5
                        }

                        // A row of columns filled top to bottom, rather
                        // than a grid filled left to right, so the rows
                        // read down each column as the deterministic
                        // page's do.
                        Row {
                            spacing: 20

                            Repeater {
                                model: staticInputCols

                                Column {
                                    id: staticInputColumn
                                    property int colIndex: index
                                    property int rowCount: staticInputGroup.groupData.rows.length
                                    // Spread the remainder one row per
                                    // column rather than filling each in
                                    // turn: four rows over three columns
                                    // is 2 + 1 + 1, where rounding up
                                    // gave 2 + 2 and an empty column,
                                    // which reads as a layout fault.
                                    property int base: Math.floor(rowCount / staticInputCols)
                                    property int remainder: rowCount % staticInputCols
                                    property int start: colIndex * base + Math.min(colIndex, remainder)
                                    property int count: base + (colIndex < remainder ? 1 : 0)
                                    width: staticInputColW

                                    Repeater {
                                        model: staticInputGroup.groupData.rows.slice(
                                                   staticInputColumn.start,
                                                   staticInputColumn.start + staticInputColumn.count)

                                        ResultParamText {
                                            width: staticInputColW
                                            text: "<strong>" + modelData.label + "</strong>: "
                                                  + modelData.value
                                                  + (modelData.unit ? " " + modelData.unit : "")
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }

            // A band's probabilities only mean anything beside the other
            // two for the same release rate, so they are a table here as
            // they are on the deterministic page, rather than a dozen
            // label and value pairs among the other fixed inputs.
            VSpacer { height: uqIgnitionTable.visible ? 15 : 0 }

            SectionHeader {
                level: 2
                title: "Ignition Probabilities"
                rWidth: barWidth
                bottomPad: 5
                visible: uqIgnitionTable.visible
            }

            ColumnLayout {
                width: barWidth

                DataTable {
                    id: uqIgnitionTable
                    objectName: "uqIgnitionTable"
                    visible: pyform ? pyform.qra_uq_has_ignition_bands : false
                    property bool poolingRelevant: pyform ? pyform.qra_pooling_relevant : false
                    // Sized to the bands it has rather than to a fixed
                    // eight rows, which left an empty strip below the
                    // three a default run uses.
                    property int bandCount: nRows
                    tableW: poolingRelevant ? 640 : 480
                    tableH: 40 + Math.max(bandCount, 1) * 25
                    nCols: poolingRelevant ? 4 : 3
                    allowSort: false
                    tableViewRef.columnWidthProvider: function (column) {
                        if (column === 3) return poolingRelevant ? 160 : 0;
                        return 160;
                    }
                    headers: [
                        "Release Rate (kg/s)",
                        "Immediate Ignition Probability",
                        "Delayed Ignition Probability",
                        poolingRelevant ? "Pooling Ignition Probability" : "",
                    ]
                    keys: ['rate', 'immed', 'delay', 'pooling']
                    dataSourceCallback: function() { return pyform ? pyform.qra_uq_ignition_data : '[]'; };
                    tableModelRef: uqIgnitionModel
                    tableViewRef.model: TableModel {
                        id: uqIgnitionModel
                        TableModelColumn { display: "rate" }
                        TableModelColumn { display: "immed" }
                        TableModelColumn { display: "delay" }
                        TableModelColumn { display: "pooling" }
                    }
                }
            }

            VSpacer { height: 20 }
                        }
                    }

                    // ===== Tab 2: Samples (representative sample) =====
                    Flickable {
                        id: riskScroll
                        clip: true
                        contentHeight: riskCol.height + 15
                        contentWidth: width
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        Column {
            id: riskCol
            width: riskScroll.width
            spacing: 10

            SectionHeader {
                title: "Median Sample"
                rWidth: barWidth
                bottomPad: 5
            }

            SelectableText {
                id: detailSampleNote
                font.bold: true
                width: barWidth
                text: ""
            }

            SelectableText {
                width: barWidth
                text: "Everything on this tab and the Effects tab describes that one sample, "
                      + "the only one whose per-leak-size detail is retained. Read it as the "
                      + "middle draw from the distributions, not as their mean: a scenario "
                      + "breakdown has to come from a single evaluation, and averaging one "
                      + "across samples would describe no release that can occur."
            }

            VSpacer { height: 5 }

            Row {
                spacing: 30

                Column {
                    SelectableText { text: "PLL" }
                    SelectableText {
                        id: repSamplePll
                        font.pixelSize: Globals.fontH1
                        text: ""
                    }
                }
                Column {
                    SelectableText { text: "FAR" }
                    SelectableText {
                        id: repSampleFar
                        font.pixelSize: Globals.fontH1
                        text: ""
                    }
                }
                Column {
                    SelectableText { text: "AIR" }
                    SelectableText {
                        id: repSampleAir
                        font.pixelSize: Globals.fontH1
                        text: ""
                    }
                }
            }

            VSpacer { height: 15 }

            QraRiskContent {
                width: parent.width
                pyform: uqPage.pyform
                sectionW: uqPage.sectionW
                scenarioRankingData: uqPage.scenarioRankingData
                leakFrequencyData: uqPage.leakFrequencyData
                outcomeProbabilityData: uqPage.outcomeProbabilityData
                componentLeakData: uqPage.componentLeakData
            }

            VSpacer { height: 20 }
                        }
                    }

                    // ===== Tab 3: Effects (representative sample) =====
                    Flickable {
                        id: effectsScroll
                        clip: true
                        contentHeight: effectsLoader.height + 15
                        contentWidth: width
                        ScrollBar.vertical: ScrollBar { policy: ScrollBar.AsNeeded }

                        // This tab is the expensive half of the page: five sections
                        // whose plot images each have to be decoded, while the modal
                        // opens on the Uncertainty tab. Built the first time the tab
                        // is actually opened, and kept from then on (same pattern as
                        // QraResultPage).
                        onVisibleChanged: if (visible) effectsLoader.active = true;

                        Loader {
            id: effectsLoader
            active: false
            // Width here, and nowhere else: a Loader given an explicit
            // width resizes its item to match, and a second writer on
            // that width sends the layout into a polish loop.
            width: effectsScroll.width
            sourceComponent: effectsTab
            onLoaded: refreshEffects()
                        }
                    }
                }
            }
        }
    }

    Component {
        id: effectsTab

        QraEffectsContent {
            allowStaticPlots: false
            pyform: uqPage.pyform
            sectionW: uqPage.sectionW
            introText: "Physical effects for the median sample named on the Samples tab."
        }
    }

}
