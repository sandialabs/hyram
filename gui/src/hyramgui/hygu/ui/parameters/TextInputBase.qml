/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Controls.Material 2.12

import "../utils.js" as Utils
import "../components"
import "../"


// Shared appearance, accessibility, tooltip, and focus behavior for text inputs.
TextField {
    id: control

    // Red error affordance. Param-bound subclasses default this to their field's
    // validation status; standalone inputs leave it false and drive it explicitly.
    property bool hasError: false

    // Hover tooltip. Subclasses or parent forms set the text (directly, or via the
    // `tooltip` alias); the tip shows only when hovered AND non-empty, so an input
    // with nothing to say shows nothing.
    property string tipText: ""
    property alias tooltip: ttip

    // Announced to screen readers. The visible label is a sibling item, so without
    // this the input announces nothing; param-bound subclasses bind it to the label.
    property string accessibleName: ""

    // Common width; subclasses override where they need a different one.
    property int w: 100

    // Shared numeric commit rule; subclasses provide storedText() and store().
    property bool numeric: false
    property bool nullable: false
    property bool isInt: false
    property bool useLimits: true
    property double min: -Infinity
    property double max: Infinity
    function storedText() { return ""; }
    function store(value) {}

    // Briefly marks a rejected entry after reverting it.
    property bool rejected: false
    signal inputRejected()
    Timer { id: rejectTimer; interval: Globals.inputRejectFlashMs; onTriggered: control.rejected = false }

    function commit()
    {
        // Focus alone must not write a rounded unit conversion back to the model.
        if (text === storedText()) return;
        var entry = text.trim();
        if (entry === "")
        {
            if (nullable) store(null);
        }
        else
        {
            var value = Utils.parseNum(entry);
            var wholeNumber = !isInt || value === Math.trunc(value);
            var inRange = !useLimits || (value >= min && value <= max);
            if (isFinite(value) && wholeNumber && inRange && (!validator || acceptableInput))
            {
                store(value);
            }
            else
            {
                rejected = true;
                rejectTimer.restart();
                inputRejected();
            }
        }
        text = storedText();
    }

    // Validators suppress editingFinished for intermediate text, including on Enter.
    Keys.onReturnPressed: function(event) {
        if (numeric && !acceptableInput) commit();
        event.accepted = false;
    }
    Keys.onEnterPressed: function(event) {
        if (numeric && !acceptableInput) commit();
        event.accepted = false;
    }
    onEditingFinished: if (numeric) commit()
    // Text a validator rates intermediate never reaches editingFinished; commit it here.
    onActiveFocusChanged: if (numeric && !activeFocus && text !== storedText()) commit()

    Material.containerStyle: Material.Filled
    implicitHeight: Globals.inputFieldHeight
    topPadding: Globals.inputFieldPadding
    bottomPadding: Globals.inputFieldPadding
    leftPadding: Globals.inputFieldPaddingH
    rightPadding: Globals.inputFieldPaddingH
    Layout.alignment: Qt.AlignCenter
    Layout.maximumWidth: w
    horizontalAlignment: Text.AlignHCenter

    // Value text is on the type scale, and shrinks to a floor when a value is too long for
    // the box (numeric inputs are fixed-width) instead of clipping or scroll-hiding it.
    property int baseFontPx: Globals.inputFontSize
    property int minFontPx: Globals.inputFontSizeMin
    // Measure at the base size without binding back to control.font. Pinning implicitWidth
    // to these metrics prevents a pixelSize/width feedback loop.
    TextMetrics {
        id: fitMetrics
        font.pixelSize: control.baseFontPx
        text: control.text
        Component.onCompleted: font.family = control.font.family
    }
    implicitWidth: Math.min(w, fitMetrics.advanceWidth + leftPadding + rightPadding)
    readonly property real availableTextWidth: width - leftPadding - rightPadding
    font.pixelSize: (fitMetrics.advanceWidth > availableTextWidth && availableTextWidth > 0)
                    ? Math.max(minFontPx, Math.floor(baseFontPx * availableTextWidth / fitMetrics.advanceWidth))
                    : baseFontPx

    Material.accent: (hasError || rejected) ? Globals.color_danger : Globals.color_accent
    color: readOnly ? Globals.color_text_muted : Globals.color_primary
    // Explicit, not inherited from Qt.styleHints.useHoverEffects -- see DenseComboBox.
    hoverEnabled: true
    background: InputBackground {
        error: control.hasError || control.rejected
        focused: control.activeFocus
        readOnly: control.readOnly
        hovered: control.hovered
    }

    Tip {
        id: ttip
        delay: Globals.tooltipDelay
        text: control.tipText
        visible: (control.hovered || control.rejected) && text !== ""
    }

    // The visible label is a sibling item, so without this the input announces nothing.
    Accessible.role: Accessible.EditableText
    Accessible.name: accessibleName
    Accessible.description: ttip.text

    // Tab traversal: form data-entry controls take keyboard focus in declaration order.
    activeFocusOnTab: true
}
