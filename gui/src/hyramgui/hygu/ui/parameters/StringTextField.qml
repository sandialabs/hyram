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
import "../components"
import "../"


// Inner free-text input bound to a form field (no validator). Chrome comes from
// TextInputBase.
 TextInputBase {
     property string field;  // reference to associated parameter field, e.g. 'value' or 'a'
     hasError: (param?.status ?? 1) === 0
     accessibleName: param?.label ?? ""

     text: param ? param[field] : ''

     property bool allowBlank: false

     onEditingFinished: {
         if (allowBlank || length > 0) param[field] = text;
         text = param[field];
     }
 }
