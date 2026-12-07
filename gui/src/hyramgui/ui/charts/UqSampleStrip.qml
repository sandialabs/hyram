/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import hygu.ui
import "../../hygu/ui/utils.js" as Utils


/*
 * Every sample of one risk metric as a tick on an axis, with the summary statistics
 * marked on the same axis.
 *
 * Shown instead of a histogram for a short run. Binning a dozen samples describes
 * nothing the dozen numbers do not, and the bars -- all of height 0 or 1 -- read as a
 * shape the run has not established. A strip shows the draws themselves and where they
 * cluster, and putting the median, mean and percentiles on the same axis ties the
 * summary table to the picture.
 *
 * Handed one entry of the result form's qra_uq_distribution_chart_data:
 *   { label, values: [...], markers: [{key, label, value}], log_scale }
 *
 * Drawn directly rather than through Chart.js: this is an axis, a row of ticks and
 * four labels, and the categorical-axis bar chart next to it cannot place a value at a
 * real position along the axis, which is the whole point here.
 */
Item {
    id: root

    property var plotData;
    // Axis geometry. The left inset leaves room for the first tick label, the right for
    // the last; both are drawn centered on their tick.
    readonly property int axisMargin: 46;
    readonly property int axisY: height - 46;
    readonly property int tickTop: 40;

    property color tickColor: Globals.color_accent;

    readonly property var values: (plotData && plotData['values']) ? plotData['values'] : [];
    readonly property var markers: (plotData && plotData['markers']) ? plotData['markers'] : [];
    readonly property bool logScale: !!(plotData && plotData['log_scale']);

    // The axis spans the samples themselves, padded so the extreme draws are not drawn
    // on top of the axis ends.
    readonly property real rawLow: values.length ? values[0] : 0;
    readonly property real rawHigh: values.length ? values[values.length - 1] : 1;

    function project(value) {
        let low = logScale ? Math.log10(rawLow) : rawLow;
        let high = logScale ? Math.log10(rawHigh) : rawHigh;
        let at = logScale ? Math.log10(value) : value;
        // A set whose values are all identical has no span to place anything along;
        // put everything in the middle rather than divide by zero.
        if (high <= low)
            return width / 2;
        let pad = (high - low) * 0.08;
        low -= pad;
        high += pad;
        return axisMargin + (at - low) / (high - low) * (width - 2 * axisMargin);
    }

    function format(value) {
        return Utils.localize(Number(value).toExponential(2));
    }

    enabled: values.length > 0
    visible: enabled

    onPlotDataChanged: canvas.requestPaint()
    onWidthChanged: canvas.requestPaint()

    Canvas {
        id: canvas
        anchors.fill: parent
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate

        onPaint: {
            let ctx = getContext("2d");
            ctx.reset();
            ctx.fillStyle = String(Globals.color_chart_bg);
            ctx.fillRect(0, 0, width, height);
            if (!root.values.length)
                return;

            // Axis line.
            ctx.strokeStyle = String(Globals.color_chart_axis);
            ctx.lineWidth = 1;
            ctx.beginPath();
            ctx.moveTo(root.axisMargin - 10, root.axisY + 0.5);
            ctx.lineTo(width - root.axisMargin + 10, root.axisY + 0.5);
            ctx.stroke();

            // Markers first, so a sample tick is never hidden behind one.
            ctx.strokeStyle = String(Globals.color_chart_annotation);
            ctx.fillStyle = String(Globals.color_chart_annotation);
            ctx.font = "11px sans-serif";
            ctx.textAlign = "center";
            for (let m = 0; m < root.markers.length; m++) {
                let marker = root.markers[m];
                let mx = root.project(marker['value']);
                ctx.setLineDash([3, 3]);
                ctx.beginPath();
                ctx.moveTo(mx + 0.5, root.tickTop - 14);
                ctx.lineTo(mx + 0.5, root.axisY);
                ctx.stroke();
                ctx.setLineDash([]);
                // Alternate the label height so a mean sitting on top of the median
                // does not overprint it.
                ctx.fillText(marker['label'], mx, root.tickTop - 18 - (m % 2) * 13);
            }

            // One tick per sample. Semi-transparent, so a cluster of draws reads darker
            // than an isolated one even where the ticks overlap.
            ctx.strokeStyle = root.tickColor;
            ctx.globalAlpha = 0.65;
            ctx.lineWidth = 2;
            for (let i = 0; i < root.values.length; i++) {
                let x = root.project(root.values[i]);
                ctx.beginPath();
                ctx.moveTo(x, root.tickTop);
                ctx.lineTo(x, root.axisY - 1);
                ctx.stroke();
            }
            ctx.globalAlpha = 1.0;

            // Axis end labels, and how many draws are on the axis. The metric is named
            // by the heading directly above, so it is not repeated here.
            ctx.fillStyle = String(Globals.color_chart_ink);
            ctx.font = "12px sans-serif";
            ctx.fillText(root.format(root.rawLow), root.project(root.rawLow), root.axisY + 16);
            if (root.rawHigh > root.rawLow)
                ctx.fillText(root.format(root.rawHigh), root.project(root.rawHigh), root.axisY + 16);
            ctx.fillStyle = String(Globals.color_chart_annotation);
            ctx.font = "italic 12px sans-serif";
            ctx.fillText(root.values.length + " samples, one tick each",
                         width / 2, root.axisY + 34);
        }
    }
}
