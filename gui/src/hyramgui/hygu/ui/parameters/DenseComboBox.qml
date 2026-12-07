/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Controls
import QtQuick.Layouts
import QtQuick.Controls.Material 2.12
import "../components"
import "../"


ComboBox {
    property bool hasError: false

    id: control
    // Shared control-sizing token so selectors line up with text inputs and buttons. The
    // Material 'Filled' container adds vertical insets that shrink the painted box, so zero
    // them (see Globals.controlHeight).
    implicitHeight: Globals.choiceRowHeight
    topInset: 0
    bottomInset: 0
    rightPadding: Globals.spaceXs
    Layout.alignment: Qt.AlignCenter
    Layout.maximumWidth: 120
    Layout.preferredWidth: 120
    textRole: "display"

    // Set a pixelSize: Qt's default app font is a POINT size, which renders a third larger
    // off macOS. contentItem and popup delegates both read `control.font`, so set it here.
    font.pixelSize: Globals.fontSizeSm

    Material.containerStyle: Material.Filled
    Material.accent: hasError ? Globals.color_danger : Globals.color_accent
    // Set explicitly: Control.hoverEnabled otherwise defaults to
    // Qt.styleHints.useHoverEffects, false on some platforms, so the border never lights up.
    hoverEnabled: true
    // Share the text inputs' InputBackground so the focus/hover states match exactly.
    background: InputBackground {
        error: hasError
        focused: parent.activeFocus
        hovered: parent.hovered
    }

    // displayText is empty for a plain string-array model (textRole "display" can't resolve
    // against a bare string), so fall back to indexing the model. Role-based models keep
    // working via displayText.
    contentItem: Text {
        color: Globals.color_primary
        leftPadding: Globals.spaceSm
        // Keep long text (e.g. "Deterministic") off the dropdown arrow, which is centered in
        // a wide (~40px) hit-box: reserve half that box (the arrow's side) plus a small gap,
        // not the whole width, so the text is not pushed needlessly far from the arrow.
        rightPadding: (control.indicator ? control.indicator.width / 2 : Globals.spaceLg) + Globals.spaceXs
        text: control.currentIndex < 0 ? ""
              : (control.displayText !== "" ? control.displayText : ("" + control.model[control.currentIndex]))
        font: control.font
        verticalAlignment: Text.AlignVCenter
        elide: Text.ElideRight
        textFormat: Text.RichText
    }

    delegate: ItemDelegate {
        width: control.width
        contentItem: Text {
            color: Globals.color_primary
            // Fall back to modelData so plain string-array models render in the dropdown too.
            text: (typeof model[control.textRole] !== 'undefined' && model[control.textRole] !== null)
                  ? model[control.textRole] : modelData
            font: control.font
            elide: Text.ElideRight
            verticalAlignment: Text.AlignVCenter
            textFormat: Text.RichText
        }
        highlighted: control.highlightedIndex === index
    }

    // Set by the owning parameter row; a bare combo has no label for a screen reader.
    property string accessibleName: ""
    Accessible.role: Accessible.ComboBox
    Accessible.name: accessibleName || control.displayText

    // Tab traversal: form data-entry controls take keyboard focus in declaration order.
    activeFocusOnTab: true
}
