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
 * Annual leak frequency per component, grouped by leak size. Fed the parsed JSON
 * from QraResultForm.qra_component_leak_chart_data:
 *   { components: [...], leak_labels: [...], values: [[per leak size] per component] }
 *
 * Horizontal, so component names sit flat rather than rotated, and sorted by total
 * frequency upstream so the chart reads top-down as a ranking.
 *
 * The value axis is logarithmic: these frequencies span roughly 1e-6 to 1e-1, and on
 * a linear axis every component but the leading one collapses onto the zero line. A
 * log axis cannot plot zero or a gap, so both become null and Chart.js skips the bar.
 */
Rectangle {
    property var plotData;
    readonly property int componentCount: (plotData && plotData['components'])
                                          ? plotData['components'].length : 0
    // One group of five bars per component needs real vertical room, so the chart
    // grows with the component count instead of using a fixed plot height.
    readonly property int naturalH: Math.max(plotH, componentCount * 58 + 90)
    enabled: plotData !== null && plotData !== undefined && componentCount > 0
    visible: enabled
    color: "white"
    height: naturalH
    width: plotW




    function buildChartData() {
        var result = {'labels': [], 'datasets': []};
        if (!plotData || !plotData['components']) return result;

        result['labels'] = plotData['components'];
        var leaks = plotData['leak_labels'];
        var values = plotData['values'];
        for (var li = 0; li < leaks.length; li++) {
            var series = [];
            for (var ci = 0; ci < values.length; ci++) {
                var v = values[ci][li];
                // null, not 0: a log axis has no zero, and a 0 here would either
                // throw the scale to -Infinity or draw a full-width bar.
                series.push((v === null || v === undefined || v <= 0) ? null : v);
            }
            var color = Palette.leakColor(li);
            result['datasets'].push({
                label: leaks[li] + ' release',
                data: series,
                backgroundColor: color,
                borderColor: color,
                borderWidth: 1
            });
        }
        return result;
    }

    function buildChartOptions() {
        return {
            maintainAspectRatio: false,
            responsive: true,
            tooltips: {
                enabled: true, mode: 'nearest', intersect: true,
                callbacks: {
                    label: function(item, data) {
                        var name = data.datasets[item.datasetIndex].label;
                        return name + ": " + Utils.localize(Number(item.value).toExponential(3)) + " / year";
                    }
                }
            },
            legend: {
                position: 'bottom',
                labels: { fontSize: 13, fontColor: "#000", boxWidth: 18 }
            },
            scales: {
                xAxes: [{
                    type: 'logarithmic',
                    ticks: {
                        fontSize: 12, fontColor: "#000",
                        // Only decades carry a label, so they always fit flat; without
                        // this Chart.js rotates them as if every minor tick were labeled.
                        maxRotation: 0, minRotation: 0,
                        // Chart.js labels every minor log tick by default, which at
                        // this range is an unreadable smear; keep the decades only.
                        callback: function(v) {
                            var log = Math.log(v) / Math.LN10;
                            return (Math.abs(log - Math.round(log)) < 1e-6)
                                   ? Number(v).toExponential(0) : '';
                        }
                    },
                    scaleLabel: { display: true, labelString: 'Annual Leak Frequency',
                                  fontSize: 15, fontColor: "#000" }
                }],
                yAxes: [{
                    ticks: { fontSize: 12, fontColor: "#000", autoSkip: false },
                    gridLines: { drawOnChartArea: false }
                }]
            }
        };
    }

    Chart {
        id: chartCanvas
        chartSource: plotData
        buildData: buildChartData
        buildOptions: buildChartOptions
        chartType: 'horizontalBar'
        animationDuration: plotAnimDuration
        anchors.fill: parent
        // CPU raster target so the chart paints in headless/software-backend
        // contexts (screenshots, tests) as well as on the GPU.
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
