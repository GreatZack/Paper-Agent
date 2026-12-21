"""从本地指标账本导出一张真实 run 成绩单到 metrics/runs/（可提交的快照）。

中文注释：
- 快照只含数字与元信息（含主题文本；导出前自行确认无敏感信息），
  不含密钥、论文内容、模型输出，可放心提交进公开仓库；
- 正式跨版本对比只认"标准任务"（--standard，主题见 metrics/standard_task.json）；
  日常 run 也可导出，但对比报告会标注"工况不同，仅供参考"。

用法（仓库根目录）：
    uv run python scripts/export_run_metrics.py --latest
    uv run python scripts/export_run_metrics.py --run-id <run_id> --standard
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path


_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT))

from src.models.sessions import utc_now
from src.services.run_metrics import DEFAULT_METRICS_DB, RunMetricsStore


_SNAPSHOT_FIELDS = (
    "branch",
    "commit",
    "version",
    "session_key",
    "run_id",
    "turn_id",
    "status",
    "topic",
    "started_at",
    "finished_at",
    "duration_ms",
    "input_tokens",
    "output_tokens",
    "total_tokens",
    "llm_call_count",
    "llm_failed_count",
    "stage_latencies",
)


def main() -> int:
    parser = argparse.ArgumentParser(description="导出真实 run 成绩单快照")
    parser.add_argument("--db", default=str(DEFAULT_METRICS_DB), help="指标账本 sqlite 路径")
    parser.add_argument("--run-id", default=None, help="指定 run_id（缺省取最新一条）")
    parser.add_argument("--latest", action="store_true", help="显式取最新一条（默认行为）")
    parser.add_argument("--standard", action="store_true", help="标记为标准任务成绩（参与严格对比）")
    parser.add_argument("--out-dir", default=str(_REPO_ROOT / "metrics" / "runs"))
    args = parser.parse_args()

    store = RunMetricsStore(args.db)
    if args.run_id:
        record = store.get_by_run_id(args.run_id)
    else:
        recent = store.latest(1)
        record = recent[0] if recent else None
    if record is None:
        print("[export-run-metrics] 账本里没有可导出的 run 记录", file=sys.stderr)
        return 1

    snapshot = {
        "schema": 1,
        "kind": "run",
        "recorded_at": utc_now(),
        "standard": bool(args.standard),
        **{key: record.get(key) for key in _SNAPSHOT_FIELDS},
        "source": f"data/metrics.db#{record.get('id')}",
    }
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    stamp = re.sub(r"[^0-9]", "", snapshot["recorded_at"])[:14]
    commit8 = re.sub(r"[^0-9a-f]", "", str(snapshot.get("commit") or ""))[:8] or "nocommit"
    run8 = re.sub(r"[^0-9a-zA-Z]", "", str(snapshot.get("run_id") or ""))[:8] or "norun"
    out_path = out_dir / f"{stamp}_{commit8}_{run8}.json"
    out_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(
        f"[export-run-metrics] 已导出 {out_path}\n"
        f"  run={snapshot.get('run_id')} status={snapshot.get('status')} "
        f"tokens={snapshot.get('total_tokens')} duration_ms={snapshot.get('duration_ms')} "
        f"standard={snapshot['standard']}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
