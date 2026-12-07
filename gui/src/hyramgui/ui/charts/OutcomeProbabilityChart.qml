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
 * Event-tree outcome probabilities: one 100%-stacked horizontal bar per leak
 * size, segmented by outcome (each bar sums to 100%). Fed the parsed JSON from
 * QraResultForm.qra_scenario_outcome_chart_data:
 *   { leak_labels: [...], datasets: [{ outcome: str, probs: [fraction per leak] }] }
 */
Rectangle {
    property var plotData;
    enabled: plotData !== null && plotData !== undefined
    visible: enabled
    color: "white"
    height: plotH
    width: plotW



    function buildChartData() {
        var result = {'labels': [], 'datasets': []};
        if (plotData) {
            result['labels'] = plotData['leak_labels'];
            var sets = plotData['datasets'];
            for (var i = 0; i < sets.length; i++) {
                var ds = sets[i];
                var color = Palette.colorFor(ds['outcome'], i);
                result['datasets'].push({
                    label: ds['outcome'],
                    data: ds['probs'].map(function(v) { return v * 100; }),
                    backgroundColor: color,
                    borderColor: color,
                    borderWidth: 1
                });
            }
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
                    label: function(item, data) {
                        var name = data.datasets[item.datasetIndex].label;
                        return name + ": " + Utils.localize(Number(item.value).toFixed(2)) + "%";
                    }
                }
            },
            legend: {
                position: 'bottom',
                labels: { fontSize: 14, fontColor: "#000", boxWidth: 18 }
            },
            scales: {
                xAxes: [{
                    stacked: true,
                    ticks: { beginAtZero: true, max: 100, fontSize: 14, fontColor: "#000",
                             callback: function(value) { return value + "%"; } },
                    scaleLabel: { display: true, labelString: 'Outcome Probability',
                                  fontSize: 16, fontColor: "#000" }
                }],
                yAxes: [{
                    stacked: true,
                    ticks: { fontSize: 14, fontColor: "#000" },
                    scaleLabel: { display: true, labelString: 'Leak Size',
                                  fontSize: 16, fontColor: "#000" }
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
        renderTarget: Canvas.Image
        renderStrategy: Canvas.Immediate
    }
}
