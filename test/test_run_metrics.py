"""run 级指标账本测试：聚合防双计、阶段计时、身份解析、存储与挂钩容错。"""

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from src.services.run_metrics import (
    RunMetricsStore,
    aggregate_run_events,
    record_run_metrics,
    resolve_code_identity,
)


def _llm_event(seq, input_tokens, output_tokens, status="completed", created_at="2026-12-21T10:00:01+00:00"):
    return {
        "seq_no": seq,
        "created_at": created_at,
        "event_type": "llm_call",
        "metadata": {
            "type": "llm_call",
            "status": status,
            "tokens": {"input_tokens": input_tokens, "output_tokens": output_tokens},
            "duration_ms": 1200,
            "stage": "read",
            "payload": {"operation": "chat"},
        },
    }


def _runtime_event(seq, event_id, status, created_at, completed_at=None, stage="plan_search", tokens=None):
    metadata = {
        "id": event_id,
        "type": "workflow_step",
        "title": "检索计划",
        "status": status,
        "created_at": created_at,
        "updated_at": created_at,
        "completed_at": completed_at,
        "metadata": {"node_key": "search", "stage": stage, "event_key": stage},
    }
    if tokens is not None:
        metadata["input_tokens"], metadata["output_tokens"] = tokens
    return {"seq_no": seq, "created_at": created_at, "event_type": "runtime_event", "metadata": metadata}


class AggregateRunEventsTest(unittest.TestCase):
    def test_tokens_only_from_llm_call_events(self):
        """runtime_event 上的累计展示值绝不参与求和（防双计核心断言）。"""

        events = [
            _llm_event(1, 100, 40),
            _llm_event(2, 200, 60),
            _runtime_event(3, "t:search:plan_search", "running", "2026-12-21T10:00:00+00:00", tokens=(9999, 9999)),
            _runtime_event(
                4,
                "t:search:plan_search",
                "completed",
                "2026-12-21T10:00:02+00:00",
                completed_at="2026-12-21T10:00:02+00:00",
                tokens=(9999, 9999),
            ),
        ]
        result = aggregate_run_events(events)
        self.assertEqual(result["input_tokens"], 300)
        self.assertEqual(result["output_tokens"], 100)
        self.assertEqual(result["total_tokens"], 400)
        self.assertEqual(result["llm_call_count"], 2)
        self.assertEqual(result["llm_failed_count"], 0)

    def test_failed_llm_calls_counted(self):
        result = aggregate_run_events([_llm_event(1, 10, 5, status="failed")])
        self.assertEqual(result["llm_failed_count"], 1)
        self.assertEqual(result["total_tokens"], 15)

    def test_stage_latency_first_start_to_terminal(self):
        events = [
            _runtime_event(1, "t:search:plan_search", "running", "2026-12-21T10:00:00+00:00"),
            _runtime_event(2, "t:search:plan_search", "running", "2026-12-21T10:00:01+00:00"),
            _runtime_event(
                3,
                "t:search:plan_search",
                "completed",
                "2026-12-21T10:00:03+00:00",
                completed_at="2026-12-21T10:00:03+00:00",
            ),
        ]
        spans = aggregate_run_events(events)["stage_latencies"]
        self.assertEqual(len(spans), 1)
        self.assertEqual(spans[0]["duration_ms"], 3000)
        self.assertEqual(spans[0]["status"], "completed")
        self.assertEqual(spans[0]["stage"], "plan_search")

    def test_unfinished_stage_has_no_duration(self):
        spans = aggregate_run_events(
            [_runtime_event(1, "t:read:abstract", "running", "2026-12-21T10:00:00+00:00")]
        )["stage_latencies"]
        self.assertIsNone(spans[0]["duration_ms"])

    def test_empty_events(self):
        result = aggregate_run_events([])
        self.assertEqual(result["total_tokens"], 0)
        self.assertEqual(result["stage_latencies"], [])


class ResolveCodeIdentityTest(unittest.TestCase):
    def test_env_override(self):
        with mock.patch.dict(
            os.environ,
            {"PAPER_AGENT_GIT_BRANCH": "dev", "PAPER_AGENT_GIT_COMMIT": "abc123", "PAPER_AGENT_VERSION": "9.9.9"},
        ):
            identity = resolve_code_identity()
        self.assertEqual(identity, {"branch": "dev", "commit": "abc123", "version": "9.9.9"})


class RunMetricsStoreTest(unittest.TestCase):
    def test_insert_and_read_back(self):
        record = {
            "session_key": "s",
            "run_id": "run-1",
            "turn_id": "t",
            "status": "completed",
            "branch": "dev",
            "commit": "abc",
            "version": "0.1.0",
            "topic": "x",
            "started_at": "2026-12-21T10:00:00+00:00",
            "finished_at": "2026-12-21T10:00:02+00:00",
            "duration_ms": 2000,
            "input_tokens": 300,
            "output_tokens": 100,
            "total_tokens": 400,
            "llm_call_count": 2,
            "llm_failed_count": 0,
            "stage_latencies": [{"stage": "read", "duration_ms": 10}],
            "created_at": "2026-12-21T10:00:02+00:00",
        }
        with tempfile.TemporaryDirectory() as tmp:
            store = RunMetricsStore(Path(tmp) / "metrics.db")
            row_id = store.insert(record)
            self.assertGreater(row_id, 0)
            latest = store.latest(1)[0]
            self.assertEqual(latest["run_id"], "run-1")
            self.assertEqual(latest["commit"], "abc")
            self.assertEqual(latest["stage_latencies"], [{"stage": "read", "duration_ms": 10}])
            fetched = store.get_by_run_id("run-1")
            self.assertEqual(fetched["total_tokens"], 400)
            self.assertIsNone(store.get_by_run_id("missing"))


class _StubRepo:
    def __init__(self, events, messages=None):
        self._events = events
        self._messages = messages or []

    def list_events(self, key, turn_id):
        return self._events

    def list_messages(self, key, turn_id):
        return self._messages


class RecordRunMetricsTest(unittest.TestCase):
    def test_record_writes_ledger(self):
        repo = _StubRepo(
            [_llm_event(1, 100, 40), _llm_event(2, 200, 60)],
            [{"role": "user", "content": "时间序列预测综述"}],
        )
        with tempfile.TemporaryDirectory() as tmp:
            record = record_run_metrics(
                repo,
                session_key="s",
                run_id="r",
                turn_id="t",
                status="completed",
                started_at="2026-12-21T10:00:00+00:00",
                finished_at="2026-12-21T10:00:02+00:00",
                db_path=Path(tmp) / "m.db",
            )
        self.assertEqual(record["total_tokens"], 400)
        self.assertEqual(record["duration_ms"], 2000)
        self.assertEqual(record["topic"], "时间序列预测综述")
        self.assertEqual(record["status"], "completed")


class HookToleranceTest(unittest.TestCase):
    def test_metrics_failure_does_not_break_finalize(self):
        """账本故障只告警：_record_run_metrics 绝不向收口流程抛异常。"""

        from src.services.session_runs import SessionRunService

        class _BrokenRepo:
            def list_events(self, *args, **kwargs):
                raise RuntimeError("db down")

            def list_messages(self, *args, **kwargs):
                return []

        service = SessionRunService(repo=_BrokenRepo())
        service._record_run_metrics("s", "r", "t", "completed")


if __name__ == "__main__":
    unittest.main()
