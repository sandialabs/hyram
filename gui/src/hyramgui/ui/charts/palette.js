// Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
// Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.
// You should have received a copy of the GNU General Public License along with HyRAM+.
// If not, see https://www.gnu.org/licenses/.
//
// Shared color mapping for QRA result charts so every chart uses the same
// color for a given scenario outcome.
.pragma library

var outcomeColors = {
    "Shutdown":       "#9aa7b5",
    "No Ignition":    "#4c78a8",
    "Jet Fire":       "#e8663b",
    "Jet Explosion":  "#7b52ab",
    "Pool Explosion": "#1b9e77"
};

var fallbackPalette = ["#e8663b", "#7b52ab", "#1b9e77", "#3b7dd8", "#d4a017", "#c0392b"];

function colorFor(outcome, idx) {
    return outcomeColors[outcome] !== undefined ? outcomeColors[outcome]
                                                : fallbackPalette[idx % fallbackPalette.length];
}

// One color per UQ risk metric (PLL, FAR, AIR), in UQ_RISK_METRICS order, so a
// metric keeps its color wherever it appears. Deliberately off the outcome hues
// above: a FAR histogram sharing Jet Fire's orange would read as that outcome's
// chart.
var metricColors = ["#3b7dd8", "#d4a017", "#b5578d"];

function metricColor(idx) {
    return metricColors[idx % metricColors.length];
}

// Categorical colors for the leak sizes (0.01% .. 100%), used to keep each
// leak size a consistent color across the Effects charts.
var leakColors = ["#4c78a8", "#54a24b", "#e8a33d", "#e8663b", "#b03a2e"];

function leakColor(idx) {
    return leakColors[idx % leakColors.length];
}

// Sequential magnitude ramp (plasma-like) for coloring points by effect
// intensity. t is clamped to [0, 1]; low = dark blue/purple, high = yellow.
var _rampStops = ["#0d0887", "#6a00a8", "#b12a90", "#e16462", "#fca636", "#f0f921"];

function heatColor(t) {
    if (t !== t) return _rampStops[0];           // NaN guard
    t = Math.max(0, Math.min(1, t));
    var scaled = t * (_rampStops.length - 1);
    var i = Math.floor(scaled);
    if (i >= _rampStops.length - 1) return _rampStops[_rampStops.length - 1];
    var f = scaled - i;
    var a = _hexToRgb(_rampStops[i]);
    var b = _hexToRgb(_rampStops[i + 1]);
    var r = Math.round(a[0] + (b[0] - a[0]) * f);
    var g = Math.round(a[1] + (b[1] - a[1]) * f);
    var bl = Math.round(a[2] + (b[2] - a[2]) * f);
    return "rgb(" + r + "," + g + "," + bl + ")";
}

function _hexToRgb(hex) {
    return [parseInt(hex.substr(1, 2), 16),
            parseInt(hex.substr(3, 2), 16),
            parseInt(hex.substr(5, 2), 16)];
}
