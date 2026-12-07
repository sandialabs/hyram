/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick 2.12
import QtQuick.Layouts
import QtQuick.Controls 2.12
import QtQuick.Dialogs
import QtQuick.Window
import QtQuick.Controls.Material 2.12

import "../components"
import "../parameters"
import hygu.classes
import "../"


Item {
    property AppForm appForm

    Connections {
        target: appForm
        function onAlertChanged(msg, level)
        {
            refreshAlerts(msg, level);
        }
    }


    // `alertSection` is the subclass's shared Alert banner; it dresses itself from level.
    function refreshAlerts(msg, level)
    {
        alertSection.level = level;
        alertSection.message = level === 1 ? "" : msg;
    }

    // Mark the jump button for the section the form is scrolled to. The rail buttons are
    // flat, so their Material background is transparent and painting opacity onto it showed
    // nothing after the flat restyle; drive the icon color instead. `opac > 0` is the old
    // "active" signal from the callers.
    function changeButtonTextColor(btn, opac = 0)
    {
        btn.btnIconColor = opac > 0 ? Globals.color_accent : Globals.color_text_muted;
    }

    function refreshForm()
    {
    }

}
