"""
Copyright 2023-2025 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

You should have received a copy of the BSD License along with HELPR.

"""
import unittest
from concurrent.futures import Future
from types import SimpleNamespace

import pytest

from ..threads import AnalysisThread, progress_key
from .. import threads


def test_result_registration_precedes_worker_access() -> None:
    thread = AnalysisThread.__new__(AnalysisThread)
    thread._num_active = 0
    thread.status_dict = {}
    events = []

    class ImmediateQueue(list):
        def append(self, task: tuple) -> None:
            analysis_id, _, _, started, _ = task
            started(analysis_id)
            super().append(task)

    thread._queue = ImmediateQueue()

    def started(analysis_id: int) -> None:
        assert events == [('registered', analysis_id)]
        events.append(('started', analysis_id))

    analysis_id = thread.request_new_analysis(
        state_data={'analysis_id': 7},
        analysis_func=lambda *args: None,
        started_callback=started,
        finished_callback=lambda *args: None,
        registered_callback=lambda analysis_id: events.append(('registered', analysis_id)),
    )
    assert analysis_id == 7
    assert events == [('registered', 7), ('started', 7)]


def test_failed_result_registration_does_not_enqueue_work() -> None:
    thread = AnalysisThread.__new__(AnalysisThread)
    thread._num_active = 0
    thread._queue = []
    thread.status_dict = {}

    def register(analysis_id: int) -> None:
        raise ValueError('Cannot create result form')

    with pytest.raises(ValueError, match='Cannot create result form'):
        thread.request_new_analysis(
            state_data={'analysis_id': 7}, analysis_func=lambda *args: None,
            started_callback=lambda *args: None, finished_callback=lambda *args: None,
            registered_callback=register,
        )
    assert thread._queue == []
    assert thread.status_dict == {}


class ShutdownTestCase(unittest.TestCase):
    def test_shutdown_cancels_analyses_without_corrupting_progress(self):
        thread = AnalysisThread.__new__(AnalysisThread)
        thread.status_dict = {1: True, progress_key(1): (3, 8)}
        thread._do_shutdown = False

        thread.shutdown()

        self.assertIs(thread.status_dict[1], False)
        self.assertEqual(thread.status_dict[progress_key(1)], (3, 8))
        self.assertTrue(thread._do_shutdown)


@pytest.mark.parametrize('use_subprocess', [False, True])
def test_immediate_completion_is_announced_before_results_are_delivered(monkeypatch, use_subprocess):
    thread = AnalysisThread.__new__(AnalysisThread)
    thread._num_active = thread._num_complete = 0
    thread._max_active = 4
    thread._do_shutdown = False
    thread._state_map = {}
    thread._active_analysis_map = {}
    thread._future_map = {}
    thread.status_dict = {1: True}
    events = []

    def analyze(analysis_id, params, status):
        return {'analysis_id': analysis_id, 'status': 1}

    def finished(state, results):
        events.append(('finished', results['analysis_id']))
        thread._do_shutdown = True

    def submit(*args):
        future = Future()
        future.set_result(args[0](*args[1:]))
        return future

    thread.pool = SimpleNamespace(submit=submit, shutdown=lambda **kwargs: None)
    thread._queue = [(1, analyze, {'analysis_id': 1},
                      lambda analysis_id: events.append(('started', analysis_id)), finished)]
    monkeypatch.setattr(threads, 'get_config', lambda: SimpleNamespace(use_subprocess=use_subprocess))
    # Fail promptly if a completion is lost instead of spinning the polling loop.
    def check_finished(_):
        assert thread._do_shutdown, 'Completion callback was lost'
    monkeypatch.setattr(threads.time, 'sleep', check_finished)
    thread.run()
    assert events == [('started', 1), ('finished', 1)]
    assert thread._num_complete == 1 and thread._num_active == 0
    assert thread._active_analysis_map == {}


class _FailingState:
    """Analysis state whose backend parameters cannot be built."""

    analysis_id = 1

    def get_prepped_param_dict(self):
        raise ValueError('lower bound must be positive')


class PrepFailureTestCase(unittest.TestCase):
    """Parameter-preparation failures become completed error results."""

    def setUp(self):
        # Bypass __init__ — it starts a process pool and a multiprocessing manager, and
        # neither is involved in preparing parameters.
        self.thread = AnalysisThread.__new__(AnalysisThread)
        self.thread._num_active = 1
        self.thread._num_complete = 0
        self.thread._state_map = {1: _FailingState()}
        self.thread._active_analysis_map = {}
        self.thread._future_map = {}
        # A plain dict is sufficient for this single-process unit test.
        self.thread.status_dict = {}

        self.started = []
        self.finished = []

    def _prep(self):
        return self.thread._prep_params(1, self.thread._state_map[1],
                                        self.started.append,
                                        lambda state, results: self.finished.append(results))

    def test_a_failure_to_prepare_parameters_returns_no_parameters(self):
        self.assertIsNone(self._prep())

    def test_the_analysis_is_reported_as_failed(self):
        self._prep()

        self.assertEqual(len(self.finished), 1)
        results = self.finished[0]
        self.assertEqual(results['status'], -1)
        self.assertIsInstance(results['error'], ValueError)
        self.assertIn('lower bound must be positive', results['message'])

    def test_the_analysis_is_started_before_it_is_failed(self):
        """The results display is keyed off the started callback, so an analysis that
        fails during preparation must still be announced before its failure arrives."""
        self._prep()

        self.assertEqual(self.started, [1])

    def test_the_slot_is_released(self):
        """Otherwise a run of failures fills the pool and no analysis can start."""
        self._prep()

        self.assertEqual(self.thread._num_active, 0)
        self.assertNotIn(1, self.thread._state_map)
        self.assertNotIn(1, self.thread._active_analysis_map)


@pytest.mark.parametrize('use_subprocess', [False, True])
@pytest.mark.parametrize('cancel_when', ['registered', 'queued', 'preparing', 'started'])
def test_canceled_jobs_skip_execution_and_release_the_queue(
        monkeypatch: pytest.MonkeyPatch, use_subprocess: bool, cancel_when: str) -> None:
    thread = AnalysisThread.__new__(AnalysisThread)
    thread._num_active = thread._num_complete = thread._current_id = 0
    thread._max_active = 1
    thread._do_shutdown = False
    thread._state_map = {}
    thread._active_analysis_map = {}
    thread._future_map = {}
    thread.status_dict = {}
    thread._queue = []
    prepared, executed, finished = [], [], []

    class State:
        def set_id(self, analysis_id: int) -> None:
            self.analysis_id = analysis_id

        def get_prepped_param_dict(self) -> dict:
            prepared.append(self.analysis_id)
            if cancel_when == 'preparing':
                thread.cancel_analysis(self.analysis_id)
            return {}

    state = State()

    def analyze(analysis_id: int, params: dict, status: dict) -> dict:
        executed.append(analysis_id)
        assert status[analysis_id] is True
        return {'analysis_id': analysis_id, 'status': 1}

    def complete(result_state: object, results: dict) -> None:
        finished.append((result_state, results))
        if len(finished) == 2:
            thread._do_shutdown = True

    def submit(*args: object) -> Future:
        future = Future()
        future.set_result(args[0](*args[1:]))
        return future

    def started(analysis_id: int) -> None:
        if cancel_when == 'started':
            thread.cancel_analysis(analysis_id)

    thread.pool = SimpleNamespace(submit=submit, shutdown=lambda **kwargs: None)
    monkeypatch.setattr(threads, 'get_config', lambda: SimpleNamespace(use_subprocess=use_subprocess))
    monkeypatch.setattr(threads.time, 'sleep', lambda _: None)
    analysis_id = thread.request_new_analysis(
        state_data=state, analysis_func=analyze, started_callback=started,
        finished_callback=complete,
        registered_callback=thread.cancel_analysis if cancel_when == 'registered' else None,
    )
    if cancel_when == 'queued':
        thread.cancel_analysis(analysis_id)
    thread.request_new_analysis(
        state_data={'analysis_id': 2}, analysis_func=analyze,
        started_callback=lambda _: None, finished_callback=complete,
    )
    thread.run()

    assert prepared == ([] if cancel_when in ('registered', 'queued') else [analysis_id])
    assert executed == [2]
    assert finished[0][0] is state and state.is_finished
    assert [result['status'] for _, result in finished] == [2, 1]
    assert thread._num_active == 0 and thread._num_complete == 2
    assert thread.status_dict == {}
    assert thread._state_map == {} and thread._active_analysis_map == {}
