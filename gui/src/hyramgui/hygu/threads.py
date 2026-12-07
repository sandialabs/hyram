"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import logging
import threading
import time
from collections.abc import Callable
from concurrent.futures import ProcessPoolExecutor as Pool
from datetime import datetime
from multiprocessing import get_context

from .config import get_config
from .models import models


log = logging.getLogger(get_config().app_name)


def progress_key(a_id: int) -> str:
    """Return the shared-status key for an analysis's progress tuple.

    Parameters
    ----------
    a_id : int
        Analysis identifier. Its bare key remains reserved for cancellation.
    """
    return f'{a_id}_progress'


class AnalysisThread(threading.Thread):
    """
    Long-running thread manages analysis multiprocessing pool.

    Attributes
    ----------
    pool : ProcessPoolExecutor
        Pool variant which allows children to initialize new sub-processes.

    state : models.ModelBase
        Model representing current form parameters.

    is_shutdown : bool
        Flag indicating whether pool has finished shutting down.

    manager : Manager
        Enables access to shared status_dict of analysis statuses (i.e. for canceling)

    Notes
    -----
    New analyses are activated on a polling basis, wherein Submit Button activates new_analysis flag.
    Thread.run polls for this flag and initiates new analysis when set.

    """
    pool: Pool
    state: type(models.ModelBase)
    # max number of analyses allowed in queue at a time
    _max_active: int = 4

    def __init__(self, state: type(models.ModelBase), num_processes=None):
        """Initializes pool with specified process count.

        Parameters
        ----------
        state : type(models.ModelBase)
            model object representing parameters in form.
        num_processes : int or None
            Sets number of processes. If none, pool will be created with # of processes matching system processor count.

        Notes
        -----
        pool is stored in settings so backend can access it as needed.

        """
        self._log("Initializing AnalysisThread with pool.")
        super().__init__()

        self._num_active = 0
        self._num_complete = 0
        self._current_id = 0
        self._do_shutdown = False
        self.is_shutdown = False
        self._queue = []
        self._active_analysis_map = {}
        self._state_map = {}
        self._future_map = {}

        # Analyses are submitted from this polling thread. On POSIX, allowing
        # either helper process to use ``fork`` would therefore fork an already
        # multi-threaded Qt process, which can deadlock in imported native
        # libraries (and is explicitly deprecated on Python 3.12). ``spawn``
        # is also the native Windows behavior, so use it consistently.
        pool_context = get_context('spawn')
        self.manager = pool_context.Manager()
        self.status_dict = self.manager.dict()

        self.pool = Pool(max_workers=num_processes, mp_context=pool_context)

        self.state = state
        get_config().mp_pool = self.pool
        self._log("AnalysisThread initialized.")

    def run(self):
        """
        Polls for new analysis requests and executes analyses via processing pool.

        Notes
        -----
        Analysis state objects are QObjects which CANNOT be pickled so data management is done with dicts.
        Called upon thread creation. Ends thread when it returns.

        """
        self._log("Begin thread polling.")

        while True:
            if self._queue and not self._do_shutdown:  # process one at a time

                if self._num_active >= self._max_active:
                    # pool is full
                    time.sleep(1.0)
                    continue

                (analysis_id, analysis_func, state_copy, started_callback, finished_callback) = self._queue.pop(0)

                self._num_active += 1
                params = state_copy
                # save copy of analysis state object for later use as results display model
                # OR, if it's already a dict, as is the case with post-process analyses, just pass-through
                if not isinstance(state_copy, dict):
                    state_copy.set_id(analysis_id)
                    state_copy.started_at = datetime.now()
                    self._state_map[analysis_id] = state_copy
                    if self.status_dict.get(analysis_id, False):
                        params = self._prep_params(analysis_id, state_copy,
                                                   started_callback, finished_callback)
                        if params is None:
                            continue

                # A completed Future can invoke its callback immediately. Register
                # and announce the analysis before either execution path can finish.
                self._active_analysis_map[analysis_id] = finished_callback
                started_callback(analysis_id)

                if not self.status_dict.get(analysis_id, False):
                    self._process_results(future=None, results={
                        'analysis_id': analysis_id,
                        'status': 2,
                        'message': 'Analysis canceled successfully',
                    })
                elif get_config().use_subprocess:
                    future = self.pool.submit(analysis_func, analysis_id, params, self.status_dict)
                    # map to easily retrieve id, even if critical error
                    self._future_map[future] = analysis_id
                    future.add_done_callback(self._process_results)

                else:
                    log.info("Pool disabled. Attempting analysis in same process.")
                    try:
                        res = analysis_func(analysis_id, params, self.status_dict)
                        self._process_results(future=None, results=res)
                    except Exception as err:
                        log.exception("Exception occurred during non-pool analysis call")
                        self._dev_process_exception(err=err, analysis_id=analysis_id)

                time.sleep(1.0)

            if self._do_shutdown:
                self._log("shutdown flag set - halting pool and workers")
                if self.pool is not None:
                    # wait=True to ensure child processes aren't orphaned
                    self.pool.shutdown(wait=True)
                    self._log("Pool shutdown complete")
                self.is_shutdown = True
                break

            time.sleep(1.0)

        self._log("Halting thread.")
        return

    def request_new_analysis(self,
                             state_data,
                             analysis_func,
                             started_callback: callable,
                             finished_callback: callable,
                             *,
                             registered_callback: Callable[[int], None] | None = None,
                             ) -> int or None:
        """Begins flow for new analysis by obtaining id and adding it to queue with callbacks.

        Parameters
        ----------
        state_data : type(models.ModelBase) or dict
            Deep copy of state model backing the analysis.
        analysis_func : function
            Reference to analysis function to call
        started_callback : func
            Function to call once analysis processing begins.
        finished_callback : func
            Function to call once analysis processing finishes.
        registered_callback : func, optional
            Called synchronously on the submitting thread with the allocated ID,
            before workers can start, to register result forms and queue displays.

        Returns
        -------
        int
            Unique analysis id.

        """
        self._log(f'new analysis requested ({self._num_active} / {self._max_active} active)')

        # If post-process analysis, don't increment IDs
        if isinstance(state_data, dict):
            analysis_id = state_data['analysis_id']
        else:
            analysis_id = self._get_next_id()

        # Queue displays can cancel synchronously during registration. Startup
        # must preserve this flag instead of resetting a canceled job to running.
        self.status_dict[analysis_id] = True
        try:
            if registered_callback is not None:
                registered_callback(analysis_id)
        except Exception:
            self.status_dict.pop(analysis_id, None)
            raise

        # Publish only after the caller has registered everything callbacks need.
        self._queue.append((analysis_id, analysis_func, state_data, started_callback, finished_callback))
        return analysis_id

    def get_progress(self, a_id: int) -> tuple[int, int]:
        """Return completed and total work units for an analysis.

        Parameters
        ----------
        a_id : int
            Analysis identifier.

        Returns
        -------
        tuple[int, int]
            Progress tuple, or ``(0, 0)`` when none is reported.
        """
        return self.status_dict.get(progress_key(a_id), (0, 0))

    def cancel_analysis(self, a_id):
        """Sets cancellation flag for in-progress analysis, which a long analysis polls
        so it can stop partway rather than run to completion unseen. """
        if a_id in self.status_dict:
            self.status_dict[a_id] = False

    def shutdown(self):
        """Set shutdown flag to tell thread it's time to shut down. """
        # Integer keys are cancellation flags; string siblings hold progress tuples.
        for a_id in list(self.status_dict.keys()):
            if isinstance(a_id, int):
                self.status_dict[a_id] = False
        self._do_shutdown = True

    def _prep_params(self, analysis_id, state_copy, started_callback, finished_callback):
        """Build backend parameters, converting preparation errors to failed results.

        Preparation errors must not escape and terminate the polling thread.
        """
        try:
            return state_copy.get_prepped_param_dict()

        except Exception as err:
            log.exception("Exception occurred while preparing analysis parameters")
            self._active_analysis_map[analysis_id] = finished_callback
            started_callback(analysis_id)
            self._process_results(future=None, results={
                'analysis_id': analysis_id,
                'status': -1,
                'error': err,
                'message': f"Analysis could not be started - verify inputs: {err}",
            })
            return None

    def _process_results(self, future, results=None):
        """Updates pending state object with results of analysis.

        Parameters
        ----------
        future : Future or None
            Result function which returns dict of analysis results. Will only be None if multiprocessing off.
        results : dict
            Analysis results passed directly when multiprocessing disabled.

        """
        analysis_id = self._future_map[future] if future is not None else results['analysis_id']

        self._log(f"processing results for analysis {analysis_id}")
        self._num_active -= 1
        self._num_complete += 1

        try:
            if results is None:
                results = future.result(timeout=None)

        except Exception as err:
            # Unhandled exception during analysis so manually set result data for GUI.
            msg = "Critical error encountered during analysis call - check log for details."
            results = {
                'status': -1,
                'error': err,
                'message': msg
            }
            self._log(msg)
            log.exception(err)

        # Update status of cloned state object, if available (not present for dict-based analyses)
        state = self._state_map.pop(analysis_id, None)
        if state is not None:
            state.is_finished = True
            state.finished_at = datetime.now()

        if 'error' in results:
            log.error(results['error'])
        else:
            log.info("Analysis complete - processing data from sub-process.")

        # Ensure analysis_id is in results for dict-based (post-process) analyses
        results['analysis_id'] = analysis_id

        # A finished analysis has no further use for its cancel flag or progress
        # entry, and a session that runs many analyses would otherwise grow the
        # shared dict (and the shutdown cancel-all sweep) without bound.
        self.status_dict.pop(analysis_id, None)
        self.status_dict.pop(progress_key(analysis_id), None)

        analysis_finished_callback = self._active_analysis_map.pop(analysis_id, None)
        if analysis_finished_callback is None:
            log.error(f"Analysis ID {analysis_id} not found when processing results")
            return

        analysis_finished_callback(state, results)

    def _dev_process_exception(self, err, analysis_id=None):
        """Handles exception when pooling is not active. """
        self._num_active -= 1
        self._log(f"Analysis task failed with error: {err}")

        if analysis_id is not None:
            self._state_map.pop(analysis_id, None)
            callback = self._active_analysis_map.pop(analysis_id, None)
            if callback is not None:
                error_results = {
                    'status': -1,
                    'error': err,
                    'message': f"Analysis failed: {err}"
                }
                callback(None, error_results)

    def _get_next_id(self):
        """Returns unique int id for next submitted analysis. """
        self._current_id += 1
        return self._current_id

    def get_curr_id(self):
        return self._current_id

    def _log(self, msg: str):
        log.info(f"Thread - {msg}")
