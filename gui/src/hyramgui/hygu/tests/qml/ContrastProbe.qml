/*
 * Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
 * You should have received a copy of the BSD License along with HELPR.
 */
import QtQuick
import hygu.ui


// Computes WCAG 2.1 contrast ratios for the token pairings that actually appear on screen,
// and reports the ones that fall short. Driven by tests/test_color_contrast.py.
Item {
    // Several Globals colour tokens are typed `string`, not `color`, so they arrive as
    // "white" / "lightyellow" / "#020202". Round-trip them through a color property to get
    // real r/g/b channels.
    Item { id: ca; property color v }
    Item { id: cb; property color v }

    // Each entry: [description, foreground, background, required ratio].
    // 4.5 = WCAG AA for body text; 3.0 = AA for large text and for non-text UI boundaries.
    readonly property var checks: [
        ["error text on the page",            Globals.color_danger,         Globals.formBgColor,          4.5],
        ["error text on a failing input",     Globals.color_danger,         Globals.color_input_error_bg, 4.5],
        ["white label on the danger pill",    Globals.color_text_danger,    Globals.color_danger,         4.5],
        ["warning text on the warning pill",  Globals.color_text_warning,   Globals.color_warning,        4.5],
        ["body text on the page",             Globals.color_primary,        Globals.formBgColor,          4.5],
        ["secondary text on the page",        Globals.color_text_secondary, Globals.formBgColor,          4.5],
        ["muted text on the page",            Globals.color_text_muted,     Globals.formBgColor,          4.5],
        ["read-only value on its box",        Globals.color_primary,        Globals.color_input_readonly_bg, 4.5],
        ["muted text on a read-only box",     Globals.color_text_muted,     Globals.color_input_readonly_bg, 4.5],
        ["muted text on a sunken box",        Globals.color_text_muted,     Globals.color_surface_sunken, 4.5],
        ["accent on the page",                Globals.color_accent,         Globals.formBgColor,          4.5],
        ["white caption on the accent",       Globals.color_on_accent,      Globals.color_accent,         4.5],
        ["accent rule on the page",           Globals.color_accent,         Globals.formBgColor,          3.0],
        ["queue label on the running item",   Globals.color_primary,        Globals.color_accent_tint,    4.5],
        ["queue label on the progress fill",  Globals.color_primary,        Globals.color_accent_fill,    4.5],
        ["progress edge on the unfilled row", Globals.color_accent,         Globals.color_accent_tint,    3.0],
        ["link on the page",                  Globals.color_accent,         Globals.formBgColor,          4.5],
        ["section title on the page",         Globals.headerColor,          Globals.formBgColor,          4.5],
        ["success marker on the page",        Globals.color_success,        Globals.formBgColor,          3.0]
    ]

    // A `var` property arrives in Python as an opaque QJSValue, so report through plain
    // scalar types the test can read directly.
    property int failureCount: 0
    property string failureReport: ""
    property int checksRun: 0

    function _lum(c) {
        function f(v) { return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }
        return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b);
    }

    function ratio(fg, bg) {
        ca.v = fg; cb.v = bg;
        var la = _lum(ca.v), lb = _lum(cb.v);
        var hi = Math.max(la, lb), lo = Math.min(la, lb);
        return (hi + 0.05) / (lo + 0.05);
    }

    Component.onCompleted: {
        var bad = [];
        for (var i = 0; i < checks.length; i++) {
            var c = checks[i];
            var r = ratio(c[1], c[2]);
            if (r < c[3])
                bad.push(c[0] + ": " + r.toFixed(2) + ":1, needs " + c[3] + ":1"
                         + " (" + c[1] + " on " + c[2] + ")");
        }
        checksRun = checks.length;
        failureCount = bad.length;
        failureReport = bad.join("\n  ");
    }
}
