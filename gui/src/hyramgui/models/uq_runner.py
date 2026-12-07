#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Evaluate UQ QRA samples with GUI progress and cancellation.

The backend batch entry point returns every full result and cannot report progress or
observe cancellation between samples. This module evaluates the same backend study
one sample at a time and reduces ordinary results inside their worker processes. Only
the representative sample crosses the process boundary in full.

Study creation remains backend-owned through ``create_study`` and
``get_inputs_per_sample``. Component and dispenser defaults also come from backend
helpers so backend study behavior is not duplicated here.
"""
import logging
import multiprocessing as mp
from copy import deepcopy
from typing import Callable

from hyram.qra.uq import (conduct_uq_analysis, create_study, get_inputs_per_sample,
                          generate_dispenser_failure_parameters)
from hyram.qra.uq.input_checks import check_uncertain_parameter
from hyram.qra.fault_tree.component import valid_component_categories

from . import uq_cache
from .enums import UqStudyType
from .uq_result_inputs import trunc_lognormal_inputs
from .. import app_settings

log = logging.getLogger(app_settings.APPNAME)


class AnalysisCanceled(Exception):
    """Raised when the user cancels a run that is already under way."""


def _init_worker() -> None:
    """Install the per-process flow cache for a UQ worker."""
    uq_cache.install()


def _evaluate_sample(
        task: tuple[int, dict, dict, tuple[str, ...], bool]) -> tuple[int, dict]:
    """Evaluate one sample and reduce its result when detail is unnecessary.

    Parameters
    ----------
    task : tuple
        Sample index, sampled inputs, static parameters, retained metric names, and a
        flag requesting the full result.

    Returns
    -------
    tuple[int, dict]
        Sample index and either the full backend result or its retained scalar metrics.

    Notes
    -----
    Reduction in the worker keeps unused per-location effects off the process pipe.
    """
    index, sample_inputs, static_parameters, metrics, want_detail = task
    result = conduct_uq_analysis(sample_inputs, static_parameters)
    if want_detail:
        return index, result
    return index, {metric: float(result[metric]) for metric in metrics}


def build_study(study_type: str, num_samples: int, uncertain_parameters: list,
                static_parameters: dict, random_seed: int | None = None,
                include_defaults: bool = True) -> tuple[object, list[dict]]:
    """Build a backend study and expand its per-sample inputs.

    Parameters
    ----------
    study_type : str
        Backend sampling method.
    num_samples : int
        Number of samples to generate.
    uncertain_parameters : list
        Backend uncertainty variables supplied by the form.
    static_parameters : dict
        Parameters held fixed across samples.
    random_seed : int or None
        Seed passed to backend study creation.
    include_defaults : bool
        Whether to place component leak-frequency variables after other variables.

    Returns
    -------
    tuple[object, list[dict]]
        Backend study and one input dictionary per sample.

    Raises
    ------
    ValueError
        If no uncertain parameters are supplied or LHS is requested with an
        unsupported truncated lognormal distribution.

    Notes
    -----
    Component leak frequencies move to the end when defaults are included, preserving
    the backend sample-variable order pinned by the GUI tests. The form supplies every
    component frequency, so the backend's species-keyed default table is not needed.
    """
    if len(uncertain_parameters) == 0:
        raise ValueError("Missing Probabilistic Parameters")

    if include_defaults:
        included = [param for param in uncertain_parameters
                    if param.name.lower() in valid_component_categories]
        others = [param for param in uncertain_parameters
                  if param.name.lower() not in valid_component_categories]
        # The form supplies all five leak sizes for every component it includes -- it
        # refuses to submit a component whose quantity is above zero and whose
        # frequencies are blank -- so the backend's per-fuel default table was overwritten
        # entry for entry and contributed nothing. Asking for it anyway cost a blend the
        # whole analysis: that table is keyed by fuel name, and a mixture arrives as a
        # composition, which its lookup cannot take.
        uncertain_parameters = others + included

    fs_idx = [idx for idx, param in enumerate(uncertain_parameters)
              if param.name == 'failure_set']
    if len(fs_idx):
        uncertain_parameters[fs_idx[0]] = generate_dispenser_failure_parameters(
            deepcopy(uncertain_parameters[fs_idx[0]]))

    for parameter in uncertain_parameters:
        check_uncertain_parameter(parameter, static_parameters)

    # A truncated lognormal is held as a truncated normal over the log of the variable,
    # and LHS draws it without bringing it back out of log space: an input bounded
    # [0.4, 1.2] returns values near -0.3. Refused rather than run, until the backend's
    # sampler handles the pair. Checked here, after the component and dispenser
    # parameters have been generated, so it sees every distribution the study samples.
    if study_type == UqStudyType.lhs:
        unsupported = trunc_lognormal_inputs(uncertain_parameters)
        if unsupported:
            raise ValueError(
                "LHS cannot draw a truncated lognormal correctly, so these inputs "
                f"would be sampled orders of magnitude out: {', '.join(unsupported)}. "
                "Choose Random as the sampling method, or give those inputs a "
                "different distribution.")

    study = create_study(study_type=study_type, num_samples=num_samples,
                         variables=uncertain_parameters, random_seed=random_seed)
    return study, get_inputs_per_sample(study)




# Processor-seconds one sample costs, for the form's before-you-run estimate.
#
# Measured at 1.72 s/sample: 30 samples over 9 occupant positions took 12.9 s of wall
# clock on 4 workers with the flow-solution cache cold. It is a single number standing
# in for a cost that moves with occupant count, leak sizes and the machine, so what it
# supports is "seconds or minutes or an afternoon", not a countdown -- which is the
# question someone typing a sample count is actually asking.
SECONDS_PER_SAMPLE = 1.72
MAX_UQ_WORKERS = 4


def worker_count(num_samples: int) -> int:
    """Return the bounded worker count for a study.

    Parameters
    ----------
    num_samples : int
        Number of samples available for parallel evaluation.

    Returns
    -------
    int
        At most one worker per sample, four workers, and all but one CPU.
    """
    available = max(1, mp.cpu_count() - 1)
    return min(available, MAX_UQ_WORKERS, max(1, num_samples))


def median_index(values: list[float]) -> int:
    """Return the original index of the lower-middle value.

    Parameters
    ----------
    values : list[float]
        Metric values in sample order.

    Returns
    -------
    int
        Index of an evaluated sample representing the median.
    """
    order = sorted(range(len(values)), key=lambda index: values[index])
    return order[(len(order) - 1) // 2]


def evaluate_samples(inputs_per_sample: list[dict], static_parameters: dict,
                     metrics: tuple[str, ...], detail_metric: str | None = None,
                     on_progress: Callable[[int, int], None] | None = None,
                     is_canceled: Callable[[], bool] | None = None,
                     ) -> tuple[dict, list[dict], int]:
    """Evaluate a sample set with progress reporting and cancellation.

    Parameters
    ----------
    inputs_per_sample : list[dict]
        Backend input dictionary for each sample.
    static_parameters : dict
        Parameters held fixed across samples.
    metrics : tuple[str, ...]
        Scalar result keys retained from every sample.
    detail_metric : str or None
        Metric used to select the representative sample. Defaults to the first retained
        metric.
    on_progress : callable or None
        Callback receiving completed and total sample counts.
    is_canceled : callable or None
        Callback returning whether cancellation was requested.

    Returns
    -------
    tuple[dict, list[dict], int]
        Full representative result, retained metrics for every sample, and the
        representative sample index.

    Raises
    ------
    AnalysisCanceled
        If cancellation is requested during sample or detail evaluation.

    Notes
    -----
    Workers return only scalar metrics. Once their median is known, the representative
    sample is evaluated again for display detail. A single sample retains detail on its
    first pass.
    """
    total = len(inputs_per_sample)
    metrics = tuple(metrics)
    detail_metric = detail_metric if detail_metric is not None else metrics[0]
    # A single sample is its own median: keep its detail on the one pass rather than
    # evaluate it twice to learn that.
    single = total == 1
    steps = total if single else total + 1

    tasks = [(index, sample, static_parameters, metrics, single)
             for index, sample in enumerate(inputs_per_sample)]

    results = [None] * total
    completed = 0
    if on_progress is not None:
        on_progress(0, total)

    def report() -> None:
        """Publish progress in requested samples rather than internal steps."""
        if on_progress is not None:
            # Reported against the sample count, not the step count: the detail pass is
            # work the run does, not a sample the user asked for, and a 50-sample study
            # that announced 51 steps read as though it had drawn one too many. Progress
            # holds at the sample count while that last step runs. It stays a step
            # internally, so a Cancel during it is still noticed.
            on_progress(min(completed, total), total)

    def check_canceled() -> None:
        """Raise when the caller has requested cancellation."""
        if is_canceled is not None and is_canceled():
            log.info("UQ analysis canceled after %d of %d steps", completed, steps)
            raise AnalysisCanceled()

    with mp.Pool(worker_count(total), initializer=_init_worker) as pool:
        try:
            # imap_unordered rather than map: a sample's result is wanted as it lands, so
            # progress moves while the run is going and a cancellation is noticed within one
            # sample rather than at the end of the whole set.
            for index, result in pool.imap_unordered(_evaluate_sample, tasks):
                results[index] = result
                completed += 1
                report()
                check_canceled()

            sample_metrics = [{metric: float(result[metric]) for metric in metrics}
                              for result in results]
            detail_index = median_index([sample[detail_metric]
                                         for sample in sample_metrics])
            if single:
                detailed = results[0]
            else:
                handle = pool.apply_async(_evaluate_sample, (
                    (detail_index, inputs_per_sample[detail_index], static_parameters,
                     metrics, True),))
                # Polled rather than waited on: this last step is a whole QRA, and a
                # Cancel pressed during it should stop the run rather than be noticed
                # once there is nothing left to stop.
                while True:
                    try:
                        detailed = handle.get(timeout=0.25)[1]
                        # Close the race between the last sample/detail poll and a
                        # fast detail result becoming available. Without this check,
                        # cancellation depended on the detail pass lasting longer
                        # than the polling timeout.
                        check_canceled()
                        break
                    except mp.TimeoutError:
                        check_canceled()
                completed += 1
                report()
        finally:
            # terminate() rather than the context manager's close(): a cancellation
            # should not wait for the samples already dispatched to finish.
            pool.terminate()

    return detailed, sample_metrics, detail_index
