/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../components"
import "../utils.js" as Utils

import hygu.classes
import "../"


Item {
    id: paramContainer

    property UncertainFormField param;
    property alias labelRef: paramLabel
    property string tipText;
    property bool isReadOnly: false
    property bool hasError: false
    property bool showUnits: true
    property string errorMsg: ""

    // must match backend string values from distributions.DistributionParam. Note that the property names can't be uppercased!
    property string param_nominal: "nominal"
    property string param_mean: "mean"
    property string param_std: "std"
    property string param_mu: "mu"
    property string param_sigma: "sigma"
    property string param_lower: "lower"
    property string param_upper: "upper"
    // Beta distribution
    property string param_alpha: "alpha"
    property string param_beta: "beta"

    property string distr_det: "det"
    property string distr_uniform: "uni"
    property string distr_normal: "nor"
    property string distr_lognormal: "log"
    property string distr_beta: "beta"
    property string distr_trunc_normal: "tnor"
    property string distr_trunc_lognormal: "tlog"

    // track sub-parameter error states
    property var subparamErrorStates: ({
        param_nominal: { status: 1, message: "" },
        param_mean: { status: 1, message: "" },
        param_std: { status: 1, message: "" },
        param_mu: { status: 1, message: "" },
        param_sigma: { status: 1, message: "" },
        param_lower: { status: 1, message: "" },
        param_upper: { status: 1, message: "" },
        param_alpha: { status: 1, message: "" },
        param_beta: { status: 1, message: "" }
    })

    Behavior on opacity {NumberAnimation { duration: 100 }}

    // Expose the fixed-column row width so enclosing sections can size and scroll correctly.
    implicitWidth: paramInputRow.implicitWidth
    Layout.preferredHeight: paramInputRow.height + alertDisplayRow.height;

    Component.onCompleted:
    {
        refresh();

        // Initialize/force validation for all parameters to populate error states
        if (param)
        {
            param.update_all_validation_states();
        }
    }

    function updateSubparamError(paramName, status, message) {
        subparamErrorStates[paramName] = {
            status: status,
            message: message
        };

        updateErrorState();
    }

    function updateErrorState() {
        let hasAnyError = false;
        let errorMessages = [];

        // status 0 is ERROR
        for (let key in subparamErrorStates)
        {
            let error = subparamErrorStates[key];
            if (error.status === 0 && error.message) {
                hasAnyError = true;
                errorMessages.push(error.message);
            }
        }

        hasError = hasAnyError;
        errorMsg = errorMessages.length > 0 ? errorMessages[0] : "";  // first error only

        refresh();
    }

    function refresh()
    {
        for (let key in subparamErrorStates)
        {
            let error = subparamErrorStates[key];

            if (key === param_nominal && param.use_nominal)
            {
                nominalInput.toggleAlert(error.status, error.message);
                // if (param.input_type === distr_det)
                // {
                //     valueInput.toggleAlert(error.status, error.message);
                // }
                // else
                // {
                // }
            }

            else if (key === param_mean)
            {
                meanInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_std)
            {
                stdInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_mu)
            {
                muInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_sigma)
            {
                sigmaInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_lower)
            {
                lowerBoundInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_upper)
            {
                upperBoundInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_alpha)
            {
                alphaInput.toggleAlert(error.status, error.message);
            }
            else if (key === param_beta)
            {
                betaInput.toggleAlert(error.status, error.message);
            }
        }

        if (hasError)
        {
            // paramContainer.Layout.preferredHeight = 80;
            paramLabel.color = Globals.color_danger;
            // alertDisplayRow.visible = true;
        }
        else
        {
            // paramContainer.Layout.preferredHeight = 40;
            paramLabel.color = Globals.color_primary;
            // alertDisplayRow.visible = false;
        }

        // valueLabel.visible = false;
        // valueInput.visible = false;

        meanSlot.visible = false;
        stdSlot.visible = false;
        muSlot.visible = false;
        sigmaSlot.visible = false;
        lowerSlot.visible = false;
        upperSlot.visible = false;

        alphaSlot.visible = false;
        betaSlot.visible = false;

        unitSelector.currentIndex = param.get_unit_index();
        unitSelector.visible = showUnits;
        unitLabel.visible = showUnits;

        if (isReadOnly)
        {
            nominalLabel.visible = true;
            // Dormant: no call site sets isReadOnly.
            nominalLabel.font.italic = true;

            nominalInput.visible = true;
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.readOnly = true;

            inputTypeSelector.visible = false;
            return;
        }

        let inputType = param.input_type;
        inputTypeSelector.currentIndex = param.get_input_type_index();

        let isProb = inputType !== distr_det;
        // valueLabel.visible = !isProb;
        // valueInput.visible = !isProb;

        uncertaintyLabel.visible = param.show_uncertainty_type;
        uncertaintySelector.visible = param.show_uncertainty_type;

        nominalLabel.visible = param.show_nominal;
        nominalInput.visible = param.show_nominal;
        // A deterministic field has no distribution for a nominal to stand in for, so the
        // same slot is simply its value.
        nominalLabel.text = isProb ? "Nominal value" : "Value";

        if (inputType === distr_det)
        {
            // value input only
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.tooltipText = param.nominal_tooltip;
        }
        else if (inputType === distr_normal || inputType === distr_trunc_normal)
        {
            // normal distributions use mean and std
            meanSlot.visible = true;
            stdSlot.visible = true;

            uncertaintySelector.currentIndex = param.get_uncertainty_index();
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.tooltipText = param.nominal_tooltip;
            meanInput.text = Utils.formatNum(param.mean);
            meanInput.tooltipText = param.mean_tooltip;
            stdInput.text = Utils.formatNum(param.std);
            stdInput.tooltipText = param.std_tooltip;
        }
        else if (inputType === distr_lognormal || inputType === distr_trunc_lognormal)
        {
            // lognormal distributions use mu and sigma
            muSlot.visible = true;
            sigmaSlot.visible = true;

            uncertaintySelector.currentIndex = param.get_uncertainty_index();
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.tooltipText = param.nominal_tooltip;
            muInput.refresh();
            muInput.tooltipText = param.mu_tooltip;
            sigmaInput.refresh();
            sigmaInput.tooltipText = param.sigma_tooltip;
        }
        else if (inputType === distr_uniform)
        {
            uncertaintySelector.currentIndex = param.get_uncertainty_index();
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.tooltipText = param.nominal_tooltip;
        }
        else if (inputType === distr_beta)
        {
            uncertaintySelector.currentIndex = param.get_uncertainty_index();
            nominalInput.text = Utils.formatNum(param.value);
            nominalInput.tooltipText = param.nominal_tooltip;

            alphaSlot.visible = true;
            betaSlot.visible = true;
            alphaInput.text = Utils.formatNum(param.alpha);
            alphaInput.tooltipText = param.alpha_tooltip;
            betaInput.text = Utils.formatNum(param.beta);
            betaInput.tooltipText = param.beta_tooltip;
        }

        if (inputType === distr_trunc_lognormal || inputType === distr_trunc_normal || inputType === distr_uniform)
        {
            lowerSlot.visible = true;
            upperSlot.visible = true;

            lowerBoundInput.refresh();
            lowerBoundInput.tooltipText = param.lower_tooltip;
            // upperBoundInput.text = param.upper;
            upperBoundInput.refresh();  // nullable
            upperBoundInput.tooltipText = param.upper_tooltip;
        }

        // valueInput.refreshLimits();
        nominalInput.refreshLimits();
        meanInput.refreshLimits();
        stdInput.refreshLimits();
        muInput.refreshLimits();
        sigmaInput.refreshLimits();
        lowerBoundInput.refreshLimits();
        alphaInput.refreshLimits();
        betaInput.refreshLimits();
        // upperBoundInput.refreshLimits();
    }

    Row
    {
        id: paramInputRow
        height: Globals.isWindows ? 48 : 48
        spacing: paramGrid.columnSpacing

        Component.onCompleted:
        {
            refresh();
        }

        GridLayout {
            id: paramGrid
            // Only the leading controls: they are shown or hidden per form, not per
            // distribution, so their columns are the same on every row. The distribution's
            // own sub-parameters live in subParamRow, below.
            rows: 2
            columns: 5
            flow: GridLayout.TopToBottom
            rowSpacing: Globals.isWindows ? 2 : 0

            Connections {
                target: param
                function onInputTypeChanged() { refresh(); }
                function onModelChanged() { refresh(); }
                function onUncertaintyChanged() { refresh(); }
                function onUnitChanged() { refresh(); }

                // Tooltip update connections
                function onNominalTooltipChanged(tooltip) {
                    nominalInput.tooltipText = tooltip;
                    // if (param.input_type === distr_det)
                    // {
                    //     valueInput.tooltipText = tooltip;
                    // }
                }
                function onMeanTooltipChanged(tooltip) {
                    meanInput.tooltipText = tooltip;
                }
                function onStdTooltipChanged(tooltip) { 
                    stdInput.tooltipText = tooltip;
                }
                function onMuTooltipChanged(tooltip) {
                    muInput.tooltipText = tooltip;
                }
                function onSigmaTooltipChanged(tooltip) { 
                    sigmaInput.tooltipText = tooltip;
                }
                function onLowerTooltipChanged(tooltip) {
                    lowerBoundInput.tooltipText = tooltip;
                }
                function onUpperTooltipChanged(tooltip) {
                    upperBoundInput.tooltipText = tooltip;
                }
                function onAlphaTooltipChanged(tooltip) {
                    alphaInput.tooltipText = tooltip;
                }
                function onBetaTooltipChanged(tooltip) {
                    betaInput.tooltipText = tooltip;
                }

                // Validation update connections
                function onSubparamValidationChanged(paramName, status, message)
                {
                    updateSubparamError(paramName, status, message);
                }
            }

            Item { }
            ParamLabel {
                id: paramLabel
                text: param?.label_rtf ?? ''
                tipText: paramContainer.tipText
                Layout.preferredWidth: Globals.paramLabelWidth
                font.pixelSize: Globals.labelFontSize
                textFormat: Text.RichText
            }

            Item {
                id: unitLabel
            }
            DenseComboBox {
                id: unitSelector
                objectName: paramContainer.objectName ? paramContainer.objectName + ".unit" : ""
                model: param?.unit_choices ?? null
                currentIndex: param?.get_unit_index() ?? 0
                onActivated: {
                    if (param !== null) param.unit = displayText;
                }
                Layout.maximumWidth: Globals.medInputW
            }

            InputTopLabel {
                id: inputTypeLabel
                text: ""
            }

            DenseComboBox {
                id: inputTypeSelector
                objectName: paramContainer.objectName ? paramContainer.objectName + ".distribution" : ""
                // textRole: "text"
                // valueRole: "value"
                model: param?.distr_choices ?? null
                // model: ListModel {
                //     ListElement { value: "det"; text: "Deterministic" }
                //     ListElement { value: "tnor"; text: "Normal" }
                //     ListElement { value: "tlog"; text: "Lognormal" }
                //     ListElement { value: "uni"; text: "Uniform" }
                // }
                currentIndex: param?.get_input_type_index() ?? 0
                onActivated: {
                    if (param !== null) param.set_input_type_from_index(currentIndex);
                }
                Layout.maximumWidth: Globals.distributionInputW
                Layout.preferredWidth: Globals.distributionInputW
            }

            // InputTopLabel {
            //     id: valueLabel
            //     text: ""
            // }
            // DoubleTextInput {
            //     id: valueInput
            //     field: 'value'
            //     Layout.maximumWidth: Globals.medInputW
            // }

            InputTopLabel {
                id: nominalLabel
                text: "Nominal value"
                visible: false
            }
            DoubleTextInput {
                id: nominalInput
                objectName: paramContainer.objectName ? paramContainer.objectName + ".value" : ""
                field: 'value'
                Layout.maximumWidth: Globals.medInputW
            }

            InputTopLabel {
                id: uncertaintyLabel
                text: "Uncertainty"
            }
            DenseComboBox {
                id: uncertaintySelector
                visible: false
                Layout.maximumWidth: Globals.uncertaintyInputW
                textRole: "text"
                valueRole: "value"
                model: ListModel {
                    ListElement { value: "ale"; text: "Aleatory" }
                    ListElement { value: "epi"; text: "Epistemic" }
                }
                currentIndex: param?.get_uncertainty_index() ?? 0
                onActivated: {
                    if (param !== null) param.uncertainty = currentValue;
                }
            }
        }

        // The distribution's sub-parameters. A Row, not more grid columns: it skips its
        // hidden children instead of reserving their cells, so whichever sub-parameters the
        // distribution shows pack left from the same x on every row. Each slot is one fixed
        // width, so the columns line up down the form regardless of what a row displays.
        Row {
            id: subParamRow
            spacing: paramGrid.columnSpacing

            // meanSlot
            Column {
                id: meanSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: meanLabel
                    width: parent.width
                    text: "Mean (\u03BC)"
                    tipText: "Mean of the distribution."
                }
                DoubleTextInput {
                    id: meanInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".mean" : ""
                    width: parent.width
                    field: 'mean'
                }
            }

            // stdSlot
            Column {
                id: stdSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: stdLabel
                    width: parent.width
                    text: "Std dev (\u03C3)"
                    tipText: "Standard deviation of the distribution."
                }
                DoubleTextInput {
                    id: stdInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".std" : ""
                    width: parent.width
                    field: 'std'
                    useLimits: false
                }
            }

            // muSlot
            Column {
                id: muSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: muLabel
                    width: parent.width
                    text: "\u03BC (log-space)"
                    tipText: "Mean of the underlying normal distribution — the mean of the variable's logarithm, not of the variable."
                }
                DoubleTextInput {
                    id: muInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".mu" : ""
                    width: parent.width
                    field: 'mu'
                    nullable: true
                }
            }

            // sigmaSlot
            Column {
                id: sigmaSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: sigmaLabel
                    width: parent.width
                    text: "\u03C3 (log-space)"
                    tipText: "Standard deviation of the underlying normal distribution — of the variable's logarithm, not of the variable."
                }
                DoubleTextInput {
                    id: sigmaInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".sigma" : ""
                    width: parent.width
                    field: 'sigma'
                    nullable: true
                    useLimits: false
                }
            }

            // lowerSlot
            Column {
                id: lowerSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: lowerBoundLabel
                    width: parent.width
                    text: "Lower bound"
                }
                DoubleTextInput {
                    id: lowerBoundInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".lower" : ""
                    width: parent.width
                    field: 'lower'
                    nullable: true
                }
            }

            // upperSlot
            Column {
                id: upperSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: upperBoundLabel
                    width: parent.width
                    text: "Upper bound"
                }
                DoubleTextInput {
                    id: upperBoundInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".upper" : ""
                    width: parent.width
                    field: 'upper'
                    nullable: true
                }
            }

            // alphaSlot
            Column {
                id: alphaSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: alphaLabel
                    width: parent.width
                    text: "\u03B1"
                }
                DoubleTextInput {
                    id: alphaInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".alpha" : ""
                    width: parent.width
                    field: 'alpha'
                }
            }

            // betaSlot
            Column {
                id: betaSlot
                width: Globals.distParamW
                spacing: paramGrid.rowSpacing

                InputTopLabel {
                    id: betaLabel
                    width: parent.width
                    text: "\u03B2"
                }
                DoubleTextInput {
                    id: betaInput
                    objectName: paramContainer.objectName ? paramContainer.objectName + ".beta" : ""
                    width: parent.width
                    field: 'beta'
                }
            }
        }
    }

    InlineAlert {
        id: alertDisplayRow
        anchors.top: paramInputRow.bottom
        message: errorMsg
        visible: hasError
        height: hasError ? 30 : 0
        clip: true
        Behavior on height {
            NumberAnimation { duration: 100 }
        }
    }
}
