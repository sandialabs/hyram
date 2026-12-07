/*
 * Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
 * Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

 * You should have received a copy of the GNU General Public License along with HyRAM+.
 * If not, see https://www.gnu.org/licenses/.
 *
 */
import QtQuick
import hygu.ui.charts
import hygu.ui


/*
 * Distribution of one risk metric across a UQ sample set, as a histogram.
 *
 * Binning is done in the result form's qra_uq_distribution_chart_data, so this is a
 * plain renderer: it is handed one entry of that list, already binned.
 *   { metric, label, counts: [...], bin_centers: [...], bin_labels: [...] }
 *
 * The x axis is categorical, one category per bin, so evenly spaced bars represent
 * whatever spacing the binning chose. Risk metrics are strongly right-skewed and the
 * form bins them in log space, which is why the bin labels step multiplicatively.
 */
Rectangle {
    id: root

    property var plotData;
    property color barColor: Globals.color_accent;

    enabled: plotData !== null && plotData !== undefined
    visible: enabled
    color: Globals.color_chart_bg
    height: plotH
    width: plotW

    readonly property var markers: (plotData && plotData['markers']) ? plotData['markers'] : [];

    onPlotDataChanged: markerOverlay.requestPaint()


    function buildChartData() {
        var result = {'labels': [], 'datasets': []};
        if (plotData) {
            result['labels'] = plotData['bin_labels'];
            result['datasets'].push({
                label: 'Samples',
                data: plotData['counts'],
                backgroundColor: barColor,
                borderColor: barColor,
                borderWidth: 1,
                // Histogram bars represent adjacent bins, so they should touch.
                categoryPercentage: 1.0,
                barPercentage: 1.0
            });
        }
        return result;
    }

    function buildChartOptions() {
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                enabled: true, mode: 'index', intersect: false,
                callbacks: {
                    title: function(items) {
                        return 'Value: ' + items[0].xLabel;
                    },
                    label: function(item) {
                        var n = Number(item.yLabel);
                        return n + (n === 1 ? ' sample' : ' samples');
                    }
                }
            },
            legend: { display: false },
            scales: {
                xAxes: [{
                    ticks: {
                        fontSize: Globals.fontSizeSm,
                        fontColor: String(Globals.color_chart_ink),
                        maxRotation: 45, minRotation: 45,
                        // A 20-bin histogram cannot show 20 exponential labels
                        // without them overlapping; thin them instead.
                        autoSkip: true, maxTicksLimit: 10
                    },
                    // No axis title: the metric is named by the heading directly
                    // above the chart, and an axis repeating it printed every
                    // metric's name twice on the page. The sample strip beside it
                    // has always left this off for the same reason.
                    scaleLabel: { display: false }
                }],
                yAxes: [{
                    ticks: {
                        fontSize: Globals.fontSizeMd,
                        fontColor: String(Globals.color_chart_ink),
                        beginAtZero: true,
                        // Sample counts are whole numbers; the default tick
                        // generator would offer 0.5 on a short run.
                        precision: 0
                    },
                    scaleLabel: { display: true, labelString: 'Number of Samples',
                                  fontSize: Globals.fontSizeLg,
                                  fontColor: String(Globals.color_chart_ink) }
                }]
            }
        };
    }

    Chart {
        id: chartCanvas
        chartSource: plotData
        buildData: buildChartData
        buildOptions: buildChartOptions
        chartType: 'bar'
        animationDuration: plotAnimDuration
        anchors.fill: parent
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }

    // The summary statistics, on the chart itself. The table below states them as
    // numbers; without them here there was nothing tying the shape to the figures, and
    // no way to see that a mean sits well right of the median on a skewed metric.
    //
    // Drawn over the chart rather than through it: the x axis is categorical, one slot
    // per bin, so Chart.js cannot place a value at its own magnitude. The form works out
    // where each statistic falls as a fraction of the axis (it did the binning, so it is
    // the only place that can), and this maps that onto the plot area Chart.js reports.
    Canvas {
        id: markerOverlay
        anchors.fill: parent
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate

        // Repaint whenever the chart has drawn: the plot area these markers are placed
        // against is not final until it has laid itself out, and it moves again on
        // every resize. Keyed to the chart actually painting rather than to its entry
        // animation, which the result page no longer runs.
        Connections {
            target: chartCanvas
            function onPainted() { markerOverlay.requestPaint(); }
        }

        onPaint: {
            let ctx = getContext("2d");
            ctx.reset();
            let chart = chartCanvas.jsChart;
            if (!chart || !chart.chartArea || !root.markers.length)
                return;

            let area = chart.chartArea;
            let span = area.right - area.left;
            if (span <= 0)
                return;

            ctx.font = Globals.fontSizeXS + "px sans-serif";
            ctx.textAlign = "center";
            for (let i = 0; i < root.markers.length; i++) {
                let marker = root.markers[i];
                let x = Math.round(area.left + marker['pos'] * span) + 0.5;

                ctx.strokeStyle = String(Globals.color_chart_annotation);
                ctx.lineWidth = 1;
                ctx.setLineDash([3, 3]);
                ctx.beginPath();
                ctx.moveTo(x, area.top);
                ctx.lineTo(x, area.bottom);
                ctx.stroke();
                ctx.setLineDash([]);

                // Stagger the labels: a mean landing on the median would otherwise
                // print one on top of the other.
                let text = marker['label'];
                let textW = ctx.measureText(text).width;
                // Held inside the plot area. The 5th percentile sits at the very left
                // of a right-skewed metric, where a centered label was half cut off.
                let labelX = Math.min(Math.max(x, area.left + textW / 2 + 2),
                                      area.right - textW / 2 - 2);
                let labelY = area.top + 10 + (i % 2) * 13;

                // A patch of the chart's own ground behind the text: these land on top
                // of the bars as often as not, and gray on a filled bar is unreadable.
                ctx.fillStyle = String(Globals.color_chart_bg);
                ctx.fillRect(labelX - textW / 2 - 3, labelY - 9, textW + 6, 12);
                ctx.fillStyle = String(Globals.color_chart_annotation);
                ctx.fillText(text, labelX, labelY);
            }
        }
    }
}
