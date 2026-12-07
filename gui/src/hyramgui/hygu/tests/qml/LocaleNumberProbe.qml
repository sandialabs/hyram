/*
 * Copyright 2023-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick

import "../../ui/utils.js" as Utils


// Exposes the number conversions under the engine's locale. Driven by tests/test_locale_numbers.py.
QtObject {
    function decimalPoint() { return Qt.locale().decimalPoint; }

    function parse(text) { return Utils.parseNum(text); }

    function editorText(value) { return Utils.formatNum(value); }

    function display(value) { return Utils.hround(value); }

    function roundTrip(value) { return Utils.parseNum(Utils.hround(value)); }

    function localize(text) { return Utils.localize(text); }

    // A stand-in chart with one axis whose Chart.js formatter writes C notation.
    function tickLabel(value) {
        var chart = { scales: { y: { options: { ticks: {
            callback: function (v) { return v.toFixed(1) + " m"; } } } } } };
        Utils.localizeTicks(chart);
        return chart.scales.y.options.ticks.callback(value);
    }
}
