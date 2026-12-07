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

// Standalone scalar input supporting integer and nullable modes.
 TextInputBase {
     id: input
     numeric: true
     min: isInt ? 0 : -Infinity
     max: isInt ? 2147483647 : Infinity

     // non-nullable value holder
     property double val;
     // nullable value holders
     property double value;
     property bool isNull: true;

     // Default hint when the parent form supplies none.
     tipText: nullable ? (useLimits ? "Enter a value between " + Utils.formatNum(min) + " and " + Utils.formatNum(max) : "Enter a value") : ""

     function storedText() {
         return nullable ? (isNull ? "" : Utils.formatNum(value)) : Utils.formatNum(val);
     }

     function store(v) {
         if (!nullable) { val = v; return; }
         isNull = v === null;
         if (v !== null) value = v;
     }

     // A commit assigns text directly, so model refresh cannot rely on its initial binding.
     Connections {
         target: input
         function onValChanged() { input.text = input.storedText(); }
         function onValueChanged() { input.text = input.storedText(); }
         function onIsNullChanged() { input.text = input.storedText(); }
     }
     text: storedText()

     validator: nullable ? null : (isInt ? intVdtr : dblVdtr)
     StrictDoubleValidator { id: dblVdtr; bottom: min; top: max }
     StrictIntValidator { id: intVdtr; bottom: isInt ? min : 0; top: isInt ? max : 2147483647 }
}
