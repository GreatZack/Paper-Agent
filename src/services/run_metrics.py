"""Run 级指标账本：token 成本与 latency 汇总（三指标中的"贵不贵、快不快"）。

中文注释：
- 本模块是"抄表员"：从已持久化的会话事件（llm_call trace ＋ runtime_event）
  聚合 run 级 token 用量与阶段耗时，不新造埋点、不估算 token；
- 账本默认跟随会话存储根目录（生产即 data/metrics.db，gitignore 内；测试的临时
  存储根则落临时目录，不污染真实账本）；代表性成绩由 scripts/export_run_metrics.py
  导出为 metrics/runs/ 下的快照（只含数字与元信息）提交进仓库，供跨版本对比；
- 每条记录带 (branch, commit, version)；容器等无 .git 环境用环境变量覆盖（P2 预留）；
- 记账失败绝不能影响主流程：调用方（session_runs）以 try/except 包裹。
"""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import tomllib
from contextlib import closing
from datetime import datetime
from pathlib import Path
from typing import Any

from src.models.sessions import utc_now
from src.utils import get_logger


JsonObject = dict[str, Any]
logger = get_logger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_METRICS_DB = _REPO_ROOT / "data" / "metrics.db"

# 中文注释：与 graph.runtime._DONE_STATUSES 保持一致；阶段到达这些状态才算结束。
_TERMINAL_STATUSES = {"completed", "failed", "cancelled", "skipped", "discarded"}


def resolve_code_identity() -> JsonObject:
    """读取 (branch, commit, version)；环境变量覆盖优先，供无 .git 的容器使用。"""

    branch = os.environ.get("PAPER_AGENT_GIT_BRANCH", "").strip()
    commit = os.environ.get("PAPER_AGENT_GIT_COMMIT", "").strip()
    version = os.environ.get("PAPER_AGENT_VERSION", "").strip()
    if not branch:
        branch = _git_output("rev-parse", "--abbrev-ref", "HEAD") or "unknown"
    if not commit:
        commit = _git_output("rev-parse", "HEAD") or "unknown"
    if not version:
        version = _project_version() or "unknown"
    return {"branch": branch, "commit": commit, "version": version}


def _git_output(*args: str) -> str | None:
    """容错地读一条 git 信息；没有 git、不在仓库或超时都返回 None。"""

    try:
        result = subprocess.run(
            ["git", *args],
            cwd=_REPO_ROOT,
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if result.returncode != 0:
        return None
    return result.stdout.strip() or None


def _project_version() -> str | None:
    try:
        with (_REPO_ROOT / "pyproject.toml").open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return str(data.get("project", {}).get("version") or "") or None


def aggregate_run_events(events: list[JsonObject]) -> JsonObject:
    """从持久化事件行聚合 token 用量与阶段耗时（纯函数，便于测试）。

    token 口径（防双计）：
    - 只累加 llm_call trace 事件里逐次离散的 tokens（chat ＋ embedding）；
    - runtime_event 上的 input/output_tokens 是累计展示值，绝不参与求和。
    """

    input_tokens = 0
    output_tokens = 0
    llm_call_count = 0
    llm_failed_count = 0
    spans: dict[str, JsonObject] = {}
    for row in events:
        event_type = str(row.get("event_type") or "")
        metadata = row.get("metadata") if isinstance(row.get("metadata"), dict) else {}
        if event_type == "llm_call":
            tokens = metadata.get("tokens") if isinstance(metadata.get("tokens"), dict) else {}
            input_tokens += _non_negative_int(tokens.get("input_tokens"))
            output_tokens += _non_negative_int(tokens.get("output_tokens"))
            llm_call_count += 1
            if str(metadata.get("status") or "") == "failed":
                llm_failed_count += 1
        elif event_type == "runtime_event":
            _collect_stage_span(spans, row, metadata)
    stage_latencies = []
    for span in spans.values():
        stage_latencies.append(
            {**span, "duration_ms": _duration_ms(span.get("started_at"), span.get("finished_at"))}
        )
    stage_latencies.sort(key=lambda item: str(item.get("started_at") or ""))
    return {
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": input_tokens + output_tokens,
        "llm_call_count": llm_call_count,
        "llm_failed_count": llm_failed_count,
        "stage_latencies": stage_latencies,
    }


def _collect_stage_span(spans: dict[str, JsonObject], row: JsonObject, metadata: JsonObject) -> None:
    """把同一稳定事件 id 的多次更新收敛成一个阶段区间：首次出现→终态。"""

    event_id = str(metadata.get("id") or "")
    if not event_id:
        return
    created_at = str(row.get("created_at") or metadata.get("created_at") or "")
    inner = metadata.get("metadata") if isinstance(metadata.get("metadata"), dict) else {}
    status = str(metadata.get("status") or "")
    span = spans.get(event_id)
    if span is None:
        span = {
            "event_key": str(inner.get("event_key") or ""),
            "stage": inner.get("stage"),
            "node_key": inner.get("node_key"),
            "title": str(metadata.get("title") or ""),
            "type": str(metadata.get("type") or ""),
            "status": status,
            "started_at": created_at,
            "finished_at": None,
        }
        spans[event_id] = span
    if status:
        span["status"] = status
    if status in _TERMINAL_STATUSES:
        span["finished_at"] = str(metadata.get("completed_at") or "") or created_at


def _non_negative_int(value: Any) -> int:
    try:
        return max(0, int(value or 0))
    except (TypeError, ValueError):
        return 0


def _duration_ms(started_at: Any, finished_at: Any) -> int | None:
    """两个 ISO 时间戳的毫秒差；缺失或非法返回 None，负值钳到 0。"""

    if not started_at or not finished_at:
        return None
    try:
        start = datetime.fromisoformat(str(started_at))
        end = datetime.fromisoformat(str(finished_at))
    except ValueError:
        return None
    return max(0, int((end - start).total_seconds() * 1000))


class RunMetricsStore:
    """run 级指标的 sqlite 账本（data/metrics.db，不进 git）。"""

    def __init__(self, db_path: Path | str = DEFAULT_METRICS_DB):
        self._db_path = Path(db_path)
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        with closing(self._connect()) as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS run_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    session_key TEXT NOT NULL,
                    run_id TEXT NOT NULL,
                    turn_id TEXT NOT NULL,
                    status TEXT NOT NULL,
                    branch TEXT,
                    commit_sha TEXT,
                    version TEXT,
                    topic TEXT,
                    started_at TEXT,
                    finished_at TEXT,
                    duration_ms INTEGER,
                    input_tokens INTEGER NOT NULL DEFAULT 0,
                    output_tokens INTEGER NOT NULL DEFAULT 0,
                    total_tokens INTEGER NOT NULL DEFAULT 0,
                    llm_call_count INTEGER NOT NULL DEFAULT 0,
                    llm_failed_count INTEGER NOT NULL DEFAULT 0,
                    stage_latencies_json TEXT NOT NULL DEFAULT '[]',
                    created_at TEXT NOT NULL
                )
                """
            )
            connection.commit()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self._db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def insert(self, record: JsonObject) -> int:
        with closing(self._connect()) as connection:
            cursor = connection.execute(
                """
                INSERT INTO run_metrics (
                    session_key, run_id, turn_id, status, branch, commit_sha, version, topic,
                    started_at, finished_at, duration_ms,
                    input_tokens, output_tokens, total_tokens,
                    llm_call_count, llm_failed_count, stage_latencies_json, created_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record.get("session_key"),
                    record.get("run_id"),
                    record.get("turn_id"),
                    record.get("status"),
                    record.get("branch"),
                    record.get("commit"),
                    record.get("version"),
                    record.get("topic"),
                    record.get("started_at"),
                    record.get("finished_at"),
                    record.get("duration_ms"),
                    record.get("input_tokens", 0),
                    record.get("output_tokens", 0),
                    record.get("total_tokens", 0),
                    record.get("llm_call_count", 0),
                    record.get("llm_failed_count", 0),
                    json.dumps(record.get("stage_latencies") or [], ensure_ascii=False),
                    record.get("created_at") or utc_now(),
                ),
            )
            connection.commit()
            return int(cursor.lastrowid or 0)

    def latest(self, limit: int = 20) -> list[JsonObject]:
        with closing(self._connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM run_metrics ORDER BY id DESC LIMIT ?", (limit,)
            ).fetchall()
        return [self._row_to_record(row) for row in rows]

    def get_by_run_id(self, run_id: str) -> JsonObject | None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT * FROM run_metrics WHERE run_id = ? ORDER BY id DESC LIMIT 1", (run_id,)
            ).fetchone()
        return self._row_to_record(row) if row is not None else None

    @staticmethod
    def _row_to_record(row: sqlite3.Row) -> JsonObject:
        record = dict(row)
        record["commit"] = record.pop("commit_sha", None)
        try:
            record["stage_latencies"] = json.loads(record.pop("stage_latencies_json", "[]"))
        except (TypeError, ValueError):
            record["stage_latencies"] = []
        return record


def _default_db_path(repo: Any) -> Path:
    """账本默认跟随会话存储根目录：生产落 data/metrics.db，测试落临时目录。

    中文注释：这样既有测试触发 run 收口时不会污染真实账本；
    拿不到存储根（裸脚本/桩 repo）时回退到仓库默认路径。
    """

    backend = getattr(repo, "backend", None)
    root = getattr(backend, "storage_root", None) or getattr(repo, "storage_root", None)
    if root is not None:
        return Path(root) / "metrics.db"
    return DEFAULT_METRICS_DB


def record_run_metrics(
    repo: Any,
    *,
    session_key: str,
    run_id: str,
    turn_id: str,
    status: str,
    started_at: str | None,
    finished_at: str | None = None,
    db_path: Path | str | None = None,
) -> JsonObject:
    """run 收尾时聚合本回合事件并写入账本；返回写入的记录。

    中文注释：这里只读已持久化的事件，不碰运行中的状态；任何异常向上抛，
    由调用方（session_runs._record_run_metrics）统一吞掉并告警。
    """

    finished_at = finished_at or utc_now()
    events = repo.list_events(session_key, turn_id)
    aggregated = aggregate_run_events(events)
    record: JsonObject = {
        "session_key": session_key,
        "run_id": run_id,
        "turn_id": turn_id,
        "status": status,
        **resolve_code_identity(),
        "topic": _run_topic(repo, session_key, turn_id),
        "started_at": started_at,
        "finished_at": finished_at,
        "duration_ms": _duration_ms(started_at, finished_at),
        **aggregated,
        "created_at": utc_now(),
    }
    store = RunMetricsStore(db_path or _default_db_path(repo))
    record["id"] = store.insert(record)
    logger.info(
        "run 指标已记账",
        extra={
            "session_key": session_key,
            "run_id": run_id,
            "status": status,
            "total_tokens": record["total_tokens"],
            "duration_ms": record["duration_ms"],
        },
    )
    return record


def _run_topic(repo: Any, session_key: str, turn_id: str) -> str:
    """取本回合首条用户消息作为主题（工况标识）；读不到时为空串。"""

    try:
        messages = repo.list_messages(session_key, turn_id)
    except Exception:
        return ""
    for message in messages:
        if str(message.get("role") or "") == "user":
            return str(message.get("content") or "")[:200]
    return ""
