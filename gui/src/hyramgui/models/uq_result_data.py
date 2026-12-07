#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Plain-data formatting for UQ QRA result tables, charts, and summaries."""

import math

import numpy as np

from ..hygu.utils.helpers import num_text
from .uq_result_inputs import STUDY_TYPE_LABELS


METRIC_LABELS = {
    'total_pll': 'Potential Loss of Life (PLL)',
    'far': 'Fatal Accident Rate (FAR)',
    'air': 'Average Individual Risk (AIR)',
}

METRIC_SHORT_LABELS = {'total_pll': 'PLL', 'far': 'FAR', 'air': 'AIR'}

CHART_MARKERS = (('p5', '5th'), ('median', 'median'),
                 ('mean', 'mean'), ('p95', '95th'))

STRIP_PLOT_MAX_SAMPLES = 30


def summary_rows(summary: dict) -> list[dict]:
    """Format per-metric statistics for the summary table."""
    return [
        {
            'metric': metric,
            'label': METRIC_LABELS.get(metric, metric),
            **stats,
            **{f'{stat}_str': ('-' if value is None else num_text(value, '.3e'))
               for stat, value in stats.items()},
        }
        for metric, stats in summary.items()
    ]


def sample_rows(samples: list[dict]) -> list[dict]:
    """Format each sample's risk metrics with a one-based display number."""
    return [
        {'idx': sample['idx'] + 1,
         **{f'{metric}_str': num_text(sample[metric], '.3e') for metric in METRIC_LABELS}}
        for sample in samples
    ]


def study_summary(result: dict) -> str:
    """Describe the sample count, method, and seed."""
    if not result:
        return ''
    method = STUDY_TYPE_LABELS.get(result.get('study_type', ''),
                                   result.get('study_type', ''))
    parts = [f"{result.get('num_samples', 0)} samples"]
    if method:
        parts.append(method)
    if result.get('seed') is not None:
        parts.append(f"seed {result['seed']}")
    return ', '.join(parts)


def detail_summary(result: dict) -> str:
    """Describe the representative sample and its rank."""
    detail = result.get('detail')
    count = int(result.get('num_samples', 0))
    if not detail or count < 2:
        return ''
    metric = detail.get('metric')
    short = METRIC_SHORT_LABELS.get(metric, metric)
    percentile = _ordinal(round(detail['percentile']))
    return (f"Sample {detail['index'] + 1}: the median-{short} draw of {count} samples, "
            f"at the {percentile} percentile of {short}.")


def distribution_series(result: dict) -> list[dict]:
    """Build chart-ready series for each risk metric."""
    samples = result.get('samples', [])
    if not samples:
        return []
    summary = result.get('summary', {})
    series = []
    for metric, label in METRIC_LABELS.items():
        values = np.array([sample[metric] for sample in samples], dtype=float)
        counts, centers = histogram(values)
        stats = summary.get(metric, {})
        log_scale = is_log_scaled(values)
        markers = [
            {'key': key, 'label': marker_label, 'value': stats[key],
             'pos': marker_axis_position(stats[key], centers, log_scale)}
            for key, marker_label in CHART_MARKERS if key in stats
        ]
        series.append({
            'metric': metric,
            'label': label,
            'counts': counts,
            'bin_centers': centers,
            'bin_labels': [num_text(center, '.2e') for center in centers],
            'log_scale': log_scale,
            'sparse': len(samples) < STRIP_PLOT_MAX_SAMPLES,
            'values': sorted(float(value) for value in values),
            'markers': markers,
        })
    return series


def _ordinal(number: int) -> str:
    if 10 <= number % 100 <= 20:
        suffix = 'th'
    else:
        suffix = {1: 'st', 2: 'nd', 3: 'rd'}.get(number % 10, 'th')
    return f"{number}{suffix}"


def is_log_scaled(values: np.ndarray) -> bool:
    """Use log space when positive samples span at least one order of magnitude."""
    if values.size == 0:
        return False
    low, high = float(np.min(values)), float(np.max(values))
    return low > 0 and high / low >= 10


def histogram(values: np.ndarray, max_bins: int = 20) -> tuple[list[int], list[float]]:
    """Bin samples for display, using log space for a wide positive range."""
    if values.size == 0:
        return [], []
    low, high = float(np.min(values)), float(np.max(values))
    if low == high:
        return [int(values.size)], [low]

    scaled = np.log10(values) if is_log_scaled(values) else values
    num_bins = max(1, len(np.histogram_bin_edges(scaled, bins='auto')) - 1)
    num_bins = int(min(num_bins, max_bins, values.size))
    counts, edges = np.histogram(scaled, bins=num_bins)
    if scaled is values:
        centers = [float((edges[i] + edges[i + 1]) / 2)
                   for i in range(len(edges) - 1)]
    else:
        centers = [float(10 ** ((edges[i] + edges[i + 1]) / 2))
                   for i in range(len(edges) - 1)]
    return [int(count) for count in counts], centers


def marker_axis_position(value: float, centers: list[float], log_scale: bool) -> float:
    """Place a statistic along the chart's categorical bin axis."""
    count = len(centers)
    if count < 2:
        return 0.5

    def scale(number: float) -> float:
        return math.log10(number) if (log_scale and number > 0) else number

    at = scale(value)
    scaled = [scale(center) for center in centers]
    if at <= scaled[0]:
        index = 0.0
    elif at >= scaled[-1]:
        index = float(count - 1)
    else:
        index = float(count - 1)
        for position in range(count - 1):
            low, high = scaled[position], scaled[position + 1]
            if low <= at <= high:
                span = high - low
                index = position + ((at - low) / span if span else 0.0)
                break
    return (index + 0.5) / count
