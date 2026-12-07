/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import hygu.ui.charts
import "palette.js" as Palette
import "../../hygu/ui/utils.js" as Utils


/*
 * Interactive occupant-position scatter for one leak size: a top-down X-Z plot
 * with the leak source at the origin and each occupant colored by the effect
 * magnitude at that position (dark = low, yellow = high, log-scaled). Hover a
 * point for its position number, full (x, y, z), and exact value. Replaces the
 * five static per-leak-size images with one chart plus a leak-size selector.
 * Fed the parsed JSON from a QraResultForm.qra_*_chart_data property:
 *   { positions: [[x,y,z],...], leak_labels: [...], values: [[per pos] per leak] }
 *
 * The source carries an arrow off the origin showing which way the release is pointed
 * across the ground, so a reader can tell the occupants standing in front of it from
 * those behind. It says nothing about how far the jet reaches.
 *
 * The plot is a plan view and the release angle raises the jet along Y, normal to the
 * page, so the angle shortens the arrow rather than turning it -- to nothing for a
 * vertical release, which is marked as a vector out of the page instead.
 *
 * The static plots beside these draw an arrow of their own, always horizontal and
 * always full length: they are the backend's and are left alone, so on an angled
 * release the two disagree, and this one is the one that knows the angle.
 */
Rectangle {
    id: root

    property var plotData;
    property int leakIndex: 0;      // which leak size to show
    property string unitLabel: "";  // may carry HTML; stripped for chart text
    enabled: plotData !== null && plotData !== undefined
    visible: enabled
    color: "white"
    height: plotH
    width: plotW

    // Whether one color scale covers every leak size, or each is scaled to itself.
    //
    // Both readings are real. A shared scale keeps the darkest shade meaning the same
    // magnitude on every tab -- per-size, the darkest point of the 0.01% tab and of
    // the 100% tab are the same shade for values orders apart, and only the
    // colorbar's numbers say so. But the sizes run six orders of magnitude apart, so
    // a shared scale flattens the small sizes into one dark field and hides where the
    // effect actually falls within a tab. The result section exposes the choice as a
    // checkbox defaulting to a shared scale for comparison across leak sizes.
    property bool scaleAcrossLeaks: true;

    // Positive value range driving point colors and the companion colorbar: across every
    // leak size, or just the selected one.
    property real valueMin: 0
    property real valueMax: 0

    // The plot box in pixels, measured from the laid-out chart. Needed because the two
    // axes are made to share a scale, which cannot be decided without knowing the shape
    // of the box they are drawn in. Zero until the first layout.
    property real areaW: 0;
    property real areaH: 0;
    // Re-fitting changes the tick labels, which changes the box, which asks for another
    // fit. It settles in one or two passes; this stops a pathological case looping.
    property int aspectPasses: 0;

    // Occupants sharing a spot, keyed by index. Height is not drawn here, so two people
    // at the same place on the ground at different heights land on one marker.
    property var stackedAt: ({});

    onPlotDataChanged: {
        aspectPasses = 0;
        findStacks();
        refreshRange();
        chartCanvas.rebuildFromSource();
    }
    onLeakIndexChanged: { refreshRange(); chartCanvas.rebuildFromSource(); }
    onScaleAcrossLeaksChanged: { refreshRange(); chartCanvas.rebuildFromSource(); }
    // A resized chart is a differently shaped box, so it has to be squared up again.
    onWidthChanged: aspectPasses = 0;
    onHeightChanged: aspectPasses = 0;

    function plainUnit() { return unitLabel.replace(/<[^>]*>/g, ""); }

    // The values for the selected leak size, or null if there is no usable
    // selection yet. The leak selector is a TabBar driven by a Repeater over the
    // data's own labels, so on a fresh result the data lands one frame before the
    // tabs are rebuilt and leakIndex is still -1 from the empty bar. Indexing the
    // array on that frame yields undefined and every caller then walks it.
    function currentValues() {
        if (!plotData || !plotData['values']) return null;
        var vals = plotData['values'][leakIndex];
        return (vals === undefined || vals === null) ? null : vals;
    }

    // Which occupants stand on the same spot as which others, so a marker hiding several
    // people can say so rather than passing for one.
    function findStacks() {
        var groups = {};
        var pos = plotData ? plotData['positions'] : null;
        for (var i = 0; pos && i < pos.length; i++) {
            var key = pos[i][0].toFixed(3) + ',' + pos[i][2].toFixed(3);
            if (!groups[key]) groups[key] = [];
            groups[key].push(i);
        }
        var byIndex = {};
        for (var k in groups) {
            if (groups[k].length > 1) {
                for (var j = 0; j < groups[k].length; j++) byIndex[groups[k][j]] = groups[k];
            }
        }
        stackedAt = byIndex;
    }

    function refreshRange() {
        var sets = [];
        if (scaleAcrossLeaks && plotData && plotData['values']) {
            sets = plotData['values'];
        } else {
            var vals = currentValues();
            if (vals) sets = [vals];
        }
        var lo = Infinity, hi = -Infinity;
        for (var s = 0; s < sets.length; s++) {
            var set = sets[s];
            for (var i = 0; set && i < set.length; i++) {
                if (set[i] > 0) { lo = Math.min(lo, set[i]); hi = Math.max(hi, set[i]); }
            }
        }
        valueMin = (lo === Infinity) ? 0 : lo;
        valueMax = (hi === -Infinity) ? 0 : hi;
    }

    // How each point is drawn: log-normalized color over the positive range, and the two
    // cases that ramp cannot express.
    //
    // A position with no effect at all is not the bottom of the scale -- it is off it --
    // so it is drawn hollow rather than in the darkest color the smallest real value
    // also gets. And a set whose values are all equal has no range to normalize against;
    // every point took the darkest color, reading as uniformly minimal when it is simply
    // uniform, so it sits at the middle of the ramp instead.
    function pointStyling() {
        var style = {fill: [], border: [], borderWidth: [], radius: [], hoverRadius: []};
        var vals = currentValues();
        if (!vals) return style;
        var llo = Math.log(valueMin), lhi = Math.log(valueMax), span = lhi - llo;
        var uniform = valueMax > 0 && span <= 0;
        var base = pointRadius(vals.length);
        for (var j = 0; j < vals.length; j++) {
            var stacked = stackedAt[j] !== undefined;
            if (vals[j] > 0) {
                var t = uniform ? 0.5 : (Math.log(vals[j]) - llo) / span;
                style.fill.push(Palette.heatColor(t));
                style.border.push('#333333');
            } else {
                style.fill.push('rgba(255,255,255,0.85)');
                style.border.push('#9a9a9a');
            }
            // A ring around anything standing for more than one occupant.
            style.borderWidth.push(stacked ? 3 : 1);
            style.radius.push(stacked ? base + 2 : base);
            style.hoverRadius.push((stacked ? base + 2 : base) + 2);
        }
        return style;
    }

    // Marker size against occupant count: six is comfortable for the handful a QRA
    // usually places and a solid mass of overlap for a facility that places fifty.
    function pointRadius(count) {
        if (count <= 20) return 6;
        return Math.max(3, 6 - (count - 20) * 0.05);
    }

    // The axis ranges: the occupants and the source, padded so nothing is drawn half
    // over the frame, then squared up so a meter across the plot is a meter up it.
    //
    // Without the padding the source marker sat on the corner and the furthest occupant
    // on the right edge, both clipped by their own radius. Without the squaring the two
    // axes scaled independently, so the same layout came out stretched differently on
    // the deterministic page and the UQ one -- and neither matched the static plots
    // beside them, which are drawn to equal aspect. On a plot whose whole subject is
    // where people are standing, that is a lie about distance.
    function paddedRanges() {
        var pos = plotData ? plotData['positions'] : null;
        // The source is at the origin and is always drawn, so it always counts.
        var xMin = 0, xMax = 0, zMin = 0, zMax = 0;
        for (var i = 0; pos && i < pos.length; i++) {
            xMin = Math.min(xMin, pos[i][0]); xMax = Math.max(xMax, pos[i][0]);
            zMin = Math.min(zMin, pos[i][2]); zMax = Math.max(zMax, pos[i][2]);
        }
        // A minimum pad in meters, so a layout that is a single point or a straight line
        // along one axis still gets a box to sit in.
        xMin = Math.min(xMin, arrowReach());
        xMax = Math.max(xMax, arrowReach());
        var xPad = Math.max((xMax - xMin) * 0.06, 0.5);
        var zPad = Math.max((zMax - zMin) * 0.06, 0.5);
        xMin -= xPad; xMax += xPad; zMin -= zPad; zMax += zPad;

        if (areaW > 0 && areaH > 0) {
            // Expand the tighter axis to the looser one's meters-per-pixel; never shrink,
            // or points would fall outside the box.
            var perPx = Math.max((xMax - xMin) / areaW, (zMax - zMin) / areaH);
            var cx = (xMin + xMax) / 2, cz = (zMin + zMax) / 2;
            xMin = cx - perPx * areaW / 2; xMax = cx + perPx * areaW / 2;
            zMin = cz - perPx * areaH / 2; zMax = cz + perPx * areaH / 2;
        }
        return {xMin: xMin, xMax: xMax, zMin: zMin, zMax: zMax};
    }



    function buildChartData() {
        var result = {'datasets': []};
        if (plotData && plotData['positions']) {
            var pos = plotData['positions'];
            var pts = [];
            for (var i = 0; i < pos.length; i++) {
                pts.push({x: pos[i][0], y: pos[i][2]});   // X horizontal, Z vertical
            }
            var style = pointStyling();
            result['datasets'].push({
                label: 'Occupants',
                data: pts,
                pointRadius: style.radius,
                pointHoverRadius: style.hoverRadius,
                pointBackgroundColor: style.fill,
                pointBorderColor: style.border,
                pointBorderWidth: style.borderWidth
            });
            result['datasets'].push({
                label: 'Leak source',
                data: [{x: 0, y: 0}],
                pointStyle: 'rectRot',
                pointRadius: 8,
                pointHoverRadius: 9,
                pointBackgroundColor: '#1f77b4',
                pointBorderColor: '#12455f',
                pointBorderWidth: 1
            });
        }
        return result;
    }

    // A string rather than a color: this is handed straight to a canvas context. Matches
    // the border of the source marker it grows out of.
    readonly property string arrowColor: '#12455f';

    // The release angle, radians from horizontal, as the displayed run was calculated
    // with. Zero for a result stored before it was recorded.
    readonly property real relAngle: (plotData && plotData['rel_angle'] !== undefined)
                                     ? plotData['rel_angle'] : 0;

    // How far along X the arrow reaches, in meters: a quarter of the furthest occupant,
    // which is what the static plots use, and their 4 m when there is nobody to measure
    // against. Magnitude rather than the largest signed x, so a layout that sits behind
    // the source still gives a distance to scale against.
    //
    // Then foreshortened by the release angle. This is a plan view -- X across the
    // ground, Z across the ground -- and the release angle lifts the jet along Y, which
    // is normal to the page. So the angle does not swing the arrow round; it shortens
    // the jet's shadow on the ground, to nothing when the release is vertical. Turning
    // the arrow within this view would draw an elevation as though it were a bearing.
    function arrowReach() {
        var positions = plotData ? plotData['positions'] : null;
        var furthest = 0;
        for (var i = 0; positions && i < positions.length; i++) {
            furthest = Math.max(furthest, Math.abs(positions[i][0]));
        }
        return (furthest > 0 ? furthest : 4) / 4 * Math.cos(relAngle);
    }

    function arrowGeometry(xScale, area) {
        var origin = xScale.getPixelForValue(0);
        var projection = Math.cos(relAngle);
        var direction = projection >= 0 ? 1 : -1;
        // Direction is physical; a short on-screen arrow does not mean vertical.
        var vertical = Math.abs(projection) < 1e-9;
        var reach = Math.abs(xScale.getPixelForValue(arrowReach()) - origin);
        var available = direction > 0 ? area.right - origin - 1 : origin - area.left - 1;
        return {origin: origin, tip: origin + direction * Math.min(Math.max(reach, 27), available),
                vertical: vertical, rising: Math.sin(relAngle) >= 0};
    }

    // The release-direction arrow, drawn by Chart.js rather than added as a dataset.
    //
    // It has to be an annotation and not data: the two axes are scaled independently
    // here, so an arrowhead built from data coordinates comes out sheared whenever the
    // occupants span a different distance across than they do up the plot -- which is
    // most of the time. Drawing it in pixels off the laid-out scales keeps it square
    // at every window size. Ahead of the datasets, so an occupant standing near the
    // source is drawn over it rather than under it.
    readonly property var directionArrowPlugin: ({
        id: 'sourceDirectionArrow',

        // The axis ranges are decided from the shape of the plot box, and the box is only
        // known once Chart.js has laid the axes out -- which it cannot do before it has
        // the ranges. So the box is measured here and fed back for the next build. Fixing
        // the ranges moves the tick labels, which moves the box a little, so this settles
        // over a pass or two rather than at once; the tolerance and the pass count stop it
        // chasing its own tail.
        afterLayout: function(chart) {
            var area = chart.chartArea;
            var w = area.right - area.left, h = area.bottom - area.top;
            if (w <= 0 || h <= 0 || root.aspectPasses >= 3) return;
            if (Math.abs(w - root.areaW) <= 2 && Math.abs(h - root.areaH) <= 2) return;
            root.areaW = w;
            root.areaH = h;
            root.aspectPasses += 1;
            // Not straight into a rebuild: this is running inside the update it would be
            // rebuilding.
            Qt.callLater(chartCanvas.rebuildFromSource);
        },

        beforeDatasetsDraw: function(chart) {
            var xScale = null, yScale = null;
            for (var id in chart.scales) {
                var scale = chart.scales[id];
                if (scale.isHorizontal()) xScale = scale;
                else yScale = scale;
            }
            if (!xScale || !yScale) return;

            var area = chart.chartArea;
            var x0 = xScale.getPixelForValue(0);
            var y0 = yScale.getPixelForValue(0);
            // The origin is always in range in practice, since the source is one of
            // the plotted points; a chart that has not been laid out yet is not.
            if (!isFinite(x0) || !isFinite(y0)) return;
            if (x0 < area.left || x0 > area.right || y0 < area.top || y0 > area.bottom) return;

            // Length in data units, so it is the same quarter of the occupied
            // distance the static plots draw; the head stays in pixels, so it is a
            // triangle rather than the sheared wedge a data-space one would be.
            var head = 9;
            var geometry = root.arrowGeometry(xScale, area);
            var tip = geometry.tip;
            var span = tip - x0;

            var ctx = chart.ctx;
            ctx.save();
            ctx.strokeStyle = root.arrowColor;
            ctx.fillStyle = root.arrowColor;
            ctx.lineWidth = 2;

            if (geometry.vertical) {
                // A vertical release has no direction across the ground. Mark it the
                // way a vector normal to the page is always marked: dot for one coming
                // toward the reader, cross for one going away.
                var radius = 7;
                ctx.beginPath();
                ctx.arc(x0, y0, radius, 0, 2 * Math.PI);
                ctx.stroke();
                ctx.beginPath();
                if (geometry.rising) {
                    ctx.arc(x0, y0, 2.2, 0, 2 * Math.PI);
                    ctx.fill();
                } else {
                    var arm = radius * 0.5;
                    ctx.moveTo(x0 - arm, y0 - arm);
                    ctx.lineTo(x0 + arm, y0 + arm);
                    ctx.moveTo(x0 + arm, y0 - arm);
                    ctx.lineTo(x0 - arm, y0 + arm);
                    ctx.stroke();
                }
                ctx.restore();
                return;
            }

            // A release angle past vertical points the jet back over the source, so the
            // shadow it casts runs the other way.
            var dir = span > 0 ? 1 : -1;
            var neck = tip - dir * head;
            ctx.beginPath();
            ctx.moveTo(x0, y0);
            ctx.lineTo(neck, y0);
            ctx.stroke();
            ctx.beginPath();
            ctx.moveTo(tip, y0);
            ctx.lineTo(neck, y0 - head * 0.6);
            ctx.lineTo(neck, y0 + head * 0.6);
            ctx.closePath();
            ctx.fill();
            ctx.restore();
        }
    });

    // Pinning an axis to an exact range makes Chart.js label that range's ends, and the
    // ends of a padded, squared-up range are arbitrary numbers ("21.5", "-0.6") sitting
    // right beside the round ones. Keep the gridline, drop the label.
    function edgeTickLabel(lo, hi) {
        var eps = Math.abs(hi - lo) * 0.001;
        return function(value) {
            if (Math.abs(value - lo) < eps || Math.abs(value - hi) < eps) return '';
            return value;
        };
    }

    // Equal physical scale also needs equal tick spacing for square grid cells.
    function gridStep(bounds) {
        var target = Math.max((bounds.xMax - bounds.xMin) / Math.max(areaW, width),
                              (bounds.zMax - bounds.zMin) / Math.max(areaH, height)) * 70;
        var magnitude = Math.pow(10, Math.floor(Math.log(target) / Math.LN10));
        var scaled = target / magnitude;
        return (scaled <= 1 ? 1 : scaled <= 2 ? 2 : scaled <= 5 ? 5 : 10) * magnitude;
    }

    function buildChartOptions() {
        var bounds = paddedRanges();
        var step = gridStep(bounds);
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                // intersect false: nearest-point still decides which point is meant, but
                // the cursor no longer has to land inside a marker a few pixels across.
                enabled: true, mode: 'nearest', intersect: false,
                callbacks: {
                    label: function(item, data) {
                        if (item.datasetIndex !== 0) return 'Leak source (0, 0, 0)';
                        var vals = currentValues();
                        if (!plotData || !plotData['positions'] || !vals) return '';
                        var p = plotData['positions'][item.index];
                        var v = vals[item.index];
                        var text = 'Position ' + (item.index + 1) + ':  (' +
                                   Utils.localize(p[0].toFixed(1)) + ', ' + Utils.localize(p[1].toFixed(1)) + ', ' +
                                   Utils.localize(p[2].toFixed(1)) + ') m  =  ' +
                                   (v > 0 ? Utils.localize(Number(v).toExponential(3)) + '  ' + plainUnit()
                                          : 'no effect');
                        // Height is not drawn, so say who else is under this marker.
                        var group = root.stackedAt[item.index];
                        if (group !== undefined && group.length > 1) {
                            var others = group.filter(function(idx) { return idx !== item.index; })
                                              .map(function(idx) { return idx + 1; });
                            text += '   (' + group.length + ' occupants here: also position '
                                    + others.join(', ') + ')';
                        }
                        return text;
                    }
                }
            },
            legend: {
                position: 'bottom',
                labels: { fontSize: 13, fontColor: "#000", usePointStyle: true }
            },
            scales: {
                xAxes: [{
                    ticks: { fontSize: 13, fontColor: "#000",
                             min: bounds.xMin, max: bounds.xMax, stepSize: step,
                             callback: edgeTickLabel(bounds.xMin, bounds.xMax) },
                    scaleLabel: { display: true, labelString: 'X (m)',
                                  fontSize: 15, fontColor: "#000" }
                }],
                yAxes: [{
                    ticks: { fontSize: 13, fontColor: "#000",
                             min: bounds.zMin, max: bounds.zMax, stepSize: step,
                             callback: edgeTickLabel(bounds.zMin, bounds.zMax) },
                    scaleLabel: { display: true, labelString: 'Z (m)',
                                  fontSize: 15, fontColor: "#000" }
                }]
            }
        };
    }

    Chart {
        id: chartCanvas
        objectName: "effectPositionCanvas"
        buildData: buildChartData
        buildOptions: buildChartOptions
        chartType: 'scatter'
        chartPlugins: [root.directionArrowPlugin]
        animationDuration: plotAnimDuration
        anchors.fill: parent
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
