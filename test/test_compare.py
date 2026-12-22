"""compare.py 门禁语义测试：硬拦／软拦／三态诚实标注／基线更新。"""

import importlib.util
import json
import tempfile
import unittest
from pathlib import Path


_SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "compare.py"
_spec = importlib.util.spec_from_file_location("paper_agent_compare", _SCRIPT)
compare = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(compare)


def _ci_metrics(failed=0, errors=0, tests_run=230):
    return {
        "kind": "unittest",
        "branch": "dev",
        "commit": "abc123456789",
        "version": "0.1.0",
        "tests_run": tests_run,
        "passed": tests_run - failed - errors - 4,
        "failed": failed,
        "errors": errors,
        "skipped": 4,
        "duration_s": 40.6,
        "timestamp": "2026-12-21T10:00:00+00:00",
    }


def _snapshot(total_tokens=120000, duration_ms=480000, topic="时间序列预测", standard=True):
    return {
        "kind": "run",
        "branch": "dev",
        "commit": "abc123456789",
        "version": "0.1.0",
        "run_id": "run-1",
        "topic": topic,
        "standard": standard,
        "total_tokens": total_tokens,
        "input_tokens": total_tokens - 20000,
        "output_tokens": 20000,
        "duration_ms": duration_ms,
        "llm_call_count": 30,
        "llm_failed_count": 0,
        "recorded_at": "2026-12-21T10:00:00+00:00",
    }


def _baseline(run=None):
    return {
        "branch": "main",
        "commit": "faddd5e",
        "version": "0.1.0",
        "unittest": {"tests_run": 230, "passed": 226, "failed": 0, "errors": 0, "skipped": 4, "duration_s": 40.6},
        "run": run,
        "thresholds": {"token_increase_pct": 20, "latency_increase_pct": 25},
    }


def _base_run(total_tokens=100000, duration_ms=480000, topic="时间序列预测"):
    return {"total_tokens": total_tokens, "duration_ms": duration_ms, "topic": topic, "settings": {}}


class GateSemanticsTest(unittest.TestCase):
    def test_unittest_failure_hard_fails(self):
        report, code, regs = compare.build_report(
            _baseline(), _ci_metrics(failed=2), None, None, ["src/llm/base.py"]
        )
        self.assertEqual(code, 1)
        self.assertTrue(regs["hard"])
        self.assertIn("硬拦", report)

    def test_pass_no_snapshot_model_paths_warns_but_passes(self):
        report, code, regs = compare.build_report(
            _baseline(), _ci_metrics(), None, None, ["src/agents/readAgent.py"]
        )
        self.assertEqual(code, 0)
        self.assertIn("未实测", report)
        self.assertFalse(regs["hard"])

    def test_pass_no_snapshot_non_model_paths(self):
        report, code, _ = compare.build_report(
            _baseline(), _ci_metrics(), None, None, ["front/src/App.vue", "README.md"]
        )
        self.assertEqual(code, 0)
        self.assertIn("不涉及模型调用路径", report)

    def test_no_baseline_run_records_only(self):
        report, code, _ = compare.build_report(
            _baseline(run=None), _ci_metrics(), _snapshot(), "metrics/runs/x.json", None
        )
        self.assertEqual(code, 0)
        self.assertIn("基线暂无真实 run 数据", report)

    def test_same_workload_over_threshold_soft_regression(self):
        report, code, regs = compare.build_report(
            _baseline(run=_base_run()),
            _ci_metrics(),
            _snapshot(total_tokens=125000),
            "metrics/runs/x.json",
            None,
        )
        self.assertEqual(code, 0)  # 软拦绝不挂 check
        self.assertTrue(regs["soft"])
        self.assertIn("超过阈值", report)

    def test_latency_over_threshold_soft_regression(self):
        _, code, regs = compare.build_report(
            _baseline(run=_base_run(duration_ms=400000)),
            _ci_metrics(),
            _snapshot(duration_ms=520000),
            "metrics/runs/x.json",
            None,
        )
        self.assertEqual(code, 0)
        self.assertEqual(len(regs["soft"]), 1)
        self.assertIn("latency", regs["soft"][0])

    def test_within_threshold_no_regression(self):
        _, code, regs = compare.build_report(
            _baseline(run=_base_run()),
            _ci_metrics(),
            _snapshot(total_tokens=110000, duration_ms=500000),
            "metrics/runs/x.json",
            None,
        )
        self.assertEqual(code, 0)
        self.assertFalse(regs["soft"])

    def test_different_workload_reference_only(self):
        report, code, regs = compare.build_report(
            _baseline(run=_base_run(topic="主题A")),
            _ci_metrics(),
            _snapshot(total_tokens=200000, topic="主题B"),
            "metrics/runs/x.json",
            None,
        )
        self.assertEqual(code, 0)
        self.assertIn("仅供参考", report)
        self.assertFalse(regs["soft"])

    def test_missing_ci_metrics_local_mode(self):
        report, code, _ = compare.build_report(_baseline(), None, None, None, None)
        self.assertEqual(code, 0)
        self.assertIn("未提供 unittest 数据", report)


class UpdateBaselineTest(unittest.TestCase):
    def test_update_writes_unittest_and_latest_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            runs = Path(tmp) / "runs"
            runs.mkdir()
            (runs / "a.json").write_text(json.dumps(_snapshot(), ensure_ascii=False), encoding="utf-8")
            baseline_path = Path(tmp) / "baseline.json"
            new = compare.update_baseline(baseline_path, _ci_metrics(), runs)
            self.assertEqual(new["unittest"]["tests_run"], 230)
            self.assertEqual(new["run"]["total_tokens"], 120000)
            self.assertTrue(str(new["run"]["source_run"]).endswith("a.json"))
            self.assertTrue(baseline_path.exists())

    def test_update_requires_ci_metrics(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                compare.update_baseline(Path(tmp) / "b.json", None, Path(tmp) / "runs")

    def test_update_keeps_old_run_when_no_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "baseline.json"
            old_run = _base_run()
            baseline_path.write_text(json.dumps(_baseline(run=old_run), ensure_ascii=False), encoding="utf-8")
            new = compare.update_baseline(baseline_path, _ci_metrics(), Path(tmp) / "empty-runs")
            self.assertEqual(new["run"], old_run)

    def test_update_skips_when_only_volatile_fields_differ(self):
        """防循环：仅 commit/耗时/更新时间变化时不写盘、不开 PR。"""

        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "baseline.json"
            old = _baseline()
            old["updated_at"] = "2026-01-01T00:00:00+00:00"
            old["commit"] = "oldcommit"
            old["unittest"]["duration_s"] = 40.0
            baseline_path.write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
            before = baseline_path.read_text(encoding="utf-8")
            metrics = _ci_metrics()
            metrics["commit"] = "newcommit"
            metrics["duration_s"] = 13.1
            returned = compare.update_baseline(baseline_path, metrics, Path(tmp) / "empty-runs")
            self.assertEqual(baseline_path.read_text(encoding="utf-8"), before)
            self.assertEqual(returned["commit"], "oldcommit")

    def test_update_writes_when_counts_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            baseline_path = Path(tmp) / "baseline.json"
            baseline_path.write_text(json.dumps(_baseline(), ensure_ascii=False), encoding="utf-8")
            metrics = _ci_metrics(tests_run=260)
            compare.update_baseline(baseline_path, metrics, Path(tmp) / "empty-runs")
            saved = json.loads(baseline_path.read_text(encoding="utf-8"))
            self.assertEqual(saved["unittest"]["tests_run"], 260)


if __name__ == "__main__":
    unittest.main()
