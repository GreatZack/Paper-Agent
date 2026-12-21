"""跑全量 unittest 并产出正确性指标 JSON（三指标之一，CI 与本地同一命令）。

用法（在仓库根目录）：
    uv run python scripts/ci_unittest_metrics.py --out ci-metrics.json

退出码：0=全部通过（允许跳过）；1=存在失败/错误（CI 硬拦）。
live 测试由环境变量门禁（RUN_LIVE_MODEL_TEST / RUN_MODEL_CONNECTIVITY_TEST），
默认跳过，CI 无密钥也不会真实请求模型。
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import unittest
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT))

from src.models.sessions import utc_now
from src.services.run_metrics import resolve_code_identity


def main() -> int:
    parser = argparse.ArgumentParser(description="运行 unittest 并输出正确性指标 JSON")
    parser.add_argument("--out", default="ci-metrics.json", help="指标 JSON 输出路径")
    parser.add_argument("--start-dir", default="test", help="unittest 发现目录")
    args = parser.parse_args()

    suite = unittest.defaultTestLoader.discover(args.start_dir)
    runner = unittest.TextTestRunner(verbosity=2)
    started = time.perf_counter()
    result = runner.run(suite)
    duration_s = round(time.perf_counter() - started, 3)

    failed = len(result.failures)
    errors = len(result.errors)
    skipped = len(result.skipped)
    expected_failures = len(result.expectedFailures)
    unexpected_successes = len(result.unexpectedSuccesses)
    tests_run = result.testsRun
    metrics = {
        "kind": "unittest",
        "timestamp": utc_now(),
        **resolve_code_identity(),
        "tests_run": tests_run,
        "passed": tests_run - failed - errors - skipped - expected_failures - unexpected_successes,
        "failed": failed,
        "errors": errors,
        "skipped": skipped,
        "expected_failures": expected_failures,
        "unexpected_successes": unexpected_successes,
        "duration_s": duration_s,
        "successful": bool(result.wasSuccessful()),
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(metrics, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"\n[ci-unittest-metrics] {tests_run} tests, {failed} failures, {errors} errors, "
        f"{skipped} skipped, {duration_s}s -> {out_path}"
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
