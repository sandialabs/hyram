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
import hygu.classes
import "../components"
import "../"

// Numeric input bound to a form field; nullable inputs accept blank.
 TextInputBase {
     numeric: true
     property string field;  // reference to associated parameter field, e.g. 'value' or 'a'
     property var paramRef: param ?? null;
     property string errorMsg: ""
     property bool persistError: false  // When true, error state persists after focus is lost

     // Defaults to the bound field's validation status (0 = error); toggleAlert() below
     // overrides it imperatively for fields whose errors are raised by the parent form.
     hasError: (paramRef?.status ?? 1) === 0
     accessibleName: paramRef?.label ?? ""

     // To provide a custom tooltip, override tooltip.text (or these) in the parent form.
     property string defaultTooltipText: nullable
         ? "Enter a value between " + Utils.formatNum(min) + " and " + Utils.formatNum(max) + ". Leave blank to indicate infinity."
         : (useLimits ? "Enter a value between " + Utils.formatNum(min) + " and " + Utils.formatNum(max) : "Enter a value");
     property string tooltipText: ((nullable || useLimits) && paramRef !== null && paramRef.value_tooltip !== null) ? paramRef.value_tooltip : defaultTooltipText;
     tipText: tooltipText

     Layout.maximumWidth: 120
     Layout.preferredWidth: 80

     function toggleAlert(status, message)
     {
         errorMsg = status === 0 ? message : ""
         hasError = status === 0
         persistError = status === 0
     }

     function refreshLimits()
     {
         if (useLimits)
         {
             vdtr.bottom = paramRef?.min_value ?? min;
             vdtr.top = paramRef?.max_value ?? max;
         }
         else
         {
             vdtr.bottom = min;
             vdtr.top = max;
         }
     }

     // A sub-parameter carries its own null flag ('<field>_is_null'), because the value it
     // reads back is a QML-coerced 0. Fall back to the field-level is_null for the nominal
     // value, whose flag is just 'is_null'.
     function isNull() {
         if (!paramRef) return true;
         let flag = paramRef[field + '_is_null'];
         if (flag !== undefined) return flag;
         return Utils.isNullish(paramRef[field]) || paramRef.is_null;
     }

     function storedText() {
         if (!paramRef) return '';
         if (nullable && isNull()) return '';
         return Utils.formatNum(paramRef[field]);
     }

     function store(value) {
         if (value === null) paramRef.set_null(field);
         else paramRef[field] = value;
     }

     function refresh() {
         text = storedText();
         if (!nullable) refreshLimits();
     }

     text: storedText()

     // A nullable input accepts blank, so it carries no validator.
     validator: nullable ? null : vdtr
     StrictDoubleValidator {
         id: vdtr
         bottom: useLimits ? (paramRef?.min_value ?? -Infinity) : -Infinity
         top: useLimits ? (paramRef?.max_value ?? Infinity) : Infinity
     }
}
