#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Statistical reduction of UQ QRA risk metrics for display."""

import numpy as np

# Display order and single owner for per-sample rows and summary statistics.
UQ_RISK_METRICS: tuple[str, ...] = ('total_pll', 'far', 'air')

# A percentile estimated from fewer samples than this rests on one or two draws in the
# tail, so it carries no more information than the minimum and maximum beside it.
MIN_SAMPLES_FOR_PERCENTILES = 20

# The statistics _summarize_metric reports for every metric. These keys cross the
# process pool and are read back by name in forms/results.py, so the producer owns
# the spelling and the GUI test suite pins both sides to this tuple.
UQ_SUMMARY_STATS: tuple[str, ...] = (
    'mean', 'std', 'min', 'p5', 'median', 'p95', 'max')


def _summarize_metric(values: np.ndarray) -> dict[str, float]:
    """Return descriptive statistics for one metric as plain floats."""
    count = values.size
    mean = float(np.mean(values))
    # A single sample has no spread; ddof=1 would be a divide-by-zero.
    std = float(np.std(values, ddof=1)) if count > 1 else 0.0
    return {
        'mean': mean,
        'std': std,
        'min': float(np.min(values)),
        'p5': float(np.percentile(values, 5)),
        'median': float(np.median(values)),
        'p95': float(np.percentile(values, 95)),
        'max': float(np.max(values)),
    }


def summarize_uq_results(uq_results: list[dict], detail_index: int = 0,
                         detail_metric: str = UQ_RISK_METRICS[0]) -> dict:
    """Reduce sample metrics to rows, summaries, and representative-sample context."""
    samples = [{'idx': idx, **{metric: float(result[metric]) for metric in UQ_RISK_METRICS}}
               for idx, result in enumerate(uq_results)]
    summary = {metric: _summarize_metric(np.array([sample[metric] for sample in samples], dtype=float))
               for metric in UQ_RISK_METRICS}
    return {'num_samples': len(samples), 'samples': samples, 'summary': summary,
            'detail': _describe_detail_sample(samples, detail_index, detail_metric)}


def _describe_detail_sample(samples: list[dict], detail_index: int,
                            detail_metric: str) -> dict:
    """Describe where the sample kept in full sits in its distribution."""
    values = sorted(sample[detail_metric] for sample in samples)
    value = samples[detail_index][detail_metric]
    # Mid-rank, so the median of an odd-sized set comes out at 50 rather than a little
    # over it, and a value several samples share is placed at the middle of that run
    # rather than at one end.
    below = sum(1 for other in values if other < value)
    at = sum(1 for other in values if other == value)
    percentile = 100.0 * (below + at / 2) / len(values)
    return {'index': detail_index, 'metric': detail_metric, 'value': value,
            'percentile': percentile}
