/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import QtQuick.Layouts
import QtQuick.Controls
import QtQuick.Controls.Material 2.12
import hygu.classes
import "../utils.js" as Utils
import "../components"
import "../"

// Integer input bound to a form field; blank clears it when allowed.
TextInputBase {
    numeric: true
    isInt: true
    property bool allowNullVal: true
    nullable: allowNullVal
    min: 0
    max: 2e9
    property var paramRef: param ?? null
    accessibleName: paramRef?.label ?? ""

    Layout.preferredWidth: w

    function storedText() {
        if (!paramRef) return '';
        // QML converts None from Python to 0, so null is checked explicitly.
        if (allowNullVal && paramRef.is_null) return '';
        return String(Math.trunc(paramRef.value));
    }

    function store(value) {
        if (value === null) paramRef.set_null();
        else paramRef.value = value;
    }

    function refresh() { text = storedText(); }

    text: storedText()
}
