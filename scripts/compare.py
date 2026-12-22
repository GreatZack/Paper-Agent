"""跨版本三指标对比＋分级门禁（正确性／token 成本／latency 性能）。

门禁语义（定稿）：
- unittest 出现失败/错误 → 硬拦：exit 1，CI required check 红，PR 不能合并；
- token/latency 超阈值 → 软拦：报告标 ⚠️REGRESSION＋PR comment，exit 0，人工拍板；
- 没有新的真实 run 数据 → 如实标注"未实测"/"不涉及模型路径"，绝不编造 delta，不挡 PR。

诚实口径：CI 不跑 live 模型；token/latency 来自提交进仓库的真实 run 成绩单
（metrics/runs/*.json），报告永远注明数据出处（run_id/commit/时间/主题）。

用法（仓库根目录）：
    uv run python scripts/compare.py --ci-metrics ci-metrics.json --report compare-report.md
    uv run python scripts/compare.py --ci-metrics ci-metrics.json --update-baseline
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any


_REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(_REPO_ROOT))

from src.models.sessions import utc_now
from src.services.run_metrics import resolve_code_identity


JsonObject = dict[str, Any]

DEFAULT_THRESHOLDS = {"token_increase_pct": 20.0, "latency_increase_pct": 25.0}
# 中文注释：改动命中这些路径才算"涉及模型调用"，缺真实 run 数据时报告升级为 ⚠️未实测。
MODEL_PATH_PREFIXES = (
    "src/agents/",
    "src/llm/",
    "src/graph/",
    "src/repositories/chroma/",
    "src/services/settings.py",
    "config/system.yaml",
)
COMMENT_MARKER = "<!-- paper-agent-metrics-compare -->"


def load_json(path: Path | str) -> JsonObject | None:
    try:
        with Path(path).open("r", encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def latest_snapshot(runs_dir: Path | str) -> tuple[str, JsonObject] | None:
    """取成绩单目录里最新的一张（按 recorded_at，其次文件名）。"""

    directory = Path(runs_dir)
    if not directory.is_dir():
        return None
    best: tuple[str, JsonObject] | None = None
    best_key = ""
    for path in sorted(directory.glob("*.json")):
        data = load_json(path)
        if data is None or data.get("kind") != "run":
            continue
        key = f"{data.get('recorded_at') or ''}|{path.name}"
        if key >= best_key:
            best_key = key
            best = (str(path), data)
    return best


def touches_model_paths(changed_files: list[str]) -> bool:
    return any(_is_model_path(item) for item in changed_files)


def _is_model_path(path: str) -> bool:
    normalized = path.replace("\\", "/").strip()
    return any(normalized.startswith(prefix) for prefix in MODEL_PATH_PREFIXES)


def _fingerprint(run: JsonObject) -> str:
    """工况指纹：主题＋运行设置。指纹不同则 delta 仅供参考，不做回归判定。"""

    settings = run.get("settings") or {}
    return json.dumps(
        {"topic": str(run.get("topic") or "").strip(), "settings": settings},
        ensure_ascii=False,
        sort_keys=True,
    )


def _pct_delta(baseline_value: Any, current_value: Any) -> float | None:
    try:
        base = float(baseline_value)
        current = float(current_value)
    except (TypeError, ValueError):
        return None
    if base <= 0:
        return None
    return (current - base) / base * 100.0


def _fmt(value: Any) -> str:
    return "—" if value is None else str(value)


def _fmt_delta(old: Any, new: Any) -> str:
    try:
        delta = float(new) - float(old)
    except (TypeError, ValueError):
        return "—"
    if delta == 0:
        return "0"
    return f"{delta:+g}"


def build_report(
    baseline: JsonObject | None,
    ci_metrics: JsonObject | None,
    snapshot: JsonObject | None,
    snapshot_path: str | None,
    changed_files: list[str] | None,
) -> tuple[str, int, JsonObject]:
    """生成 markdown 报告；返回 (报告, exit_code, 回归清单)。

    exit_code 只由硬拦（unittest 失败/错误）决定；软拦永远 exit 0。
    """

    baseline = baseline or {}
    thresholds = {**DEFAULT_THRESHOLDS, **(baseline.get("thresholds") or {})}
    hard: list[str] = []
    soft: list[str] = []
    identity = ci_metrics or snapshot or resolve_code_identity()

    lines: list[str] = [
        COMMENT_MARKER,
        "# Paper-Agent 跨版本指标对比",
        "",
        f"- 分支 `{identity.get('branch', '?')}` · commit `{str(identity.get('commit', '?'))[:12]}`"
        f" · 版本 `{identity.get('version', '?')}`",
        f"- 生成时间：{utc_now()}",
        "",
        "## 1. unittest（正确性，每次现测）",
        "",
    ]
    if ci_metrics is None:
        lines.append("本次未提供 unittest 数据（本地模式），跳过该项对比。")
    else:
        base_u = baseline.get("unittest") or {}
        lines.append("| 指标 | 基线(main) | 本次 | delta |")
        lines.append("|---|---|---|---|")
        for key, label in (
            ("tests_run", "用例数"),
            ("passed", "通过"),
            ("failed", "失败"),
            ("errors", "错误"),
            ("skipped", "跳过"),
            ("duration_s", "耗时(s)"),
        ):
            lines.append(
                f"| {label} | {_fmt(base_u.get(key))} | {_fmt(ci_metrics.get(key))}"
                f" | {_fmt_delta(base_u.get(key), ci_metrics.get(key))} |"
            )
        lines.append("")
        failed = int(ci_metrics.get("failed") or 0)
        errors = int(ci_metrics.get("errors") or 0)
        if failed + errors > 0:
            hard.append(f"unittest 出现 {failed} 个失败 / {errors} 个错误")
            lines.append(f"> 🚫 **硬拦**：{failed} 个失败 / {errors} 个错误，PR 不能合并。")
        else:
            lines.append("> ✅ 测试全部通过。")
    lines.append("")

    lines.append("## 2. token 成本 ／ latency 性能（真实 run 成绩单）")
    lines.append("")
    base_run = baseline.get("run") or {}
    if snapshot is None:
        if changed_files is None:
            lines.append("未提供真实 run 成绩单，且未知改动范围：**未实测**，跳过对比（不挡）。")
        elif touches_model_paths(changed_files):
            touched = [item for item in changed_files if _is_model_path(item)]
            shown = ", ".join(touched[:5]) + ("…" if len(touched) > 5 else "")
            lines.append(
                f"⚠️ **未实测**：本次改动涉及模型调用路径（{shown}），"
                "建议合并前跑一次标准任务并导出成绩单（不挡，人工拍板）。"
            )
        else:
            lines.append("本次改动不涉及模型调用路径（前端/文档/CI 等），无需真实 run 实测（不挡）。")
    elif not base_run or base_run.get("total_tokens") is None:
        lines.append("基线暂无真实 run 数据：本次成绩单仅记录为参照，不做 delta 判定。")
        lines.extend(_snapshot_lines(snapshot, snapshot_path))
    else:
        token_delta = _pct_delta(base_run.get("total_tokens"), snapshot.get("total_tokens"))
        latency_delta = _pct_delta(base_run.get("duration_ms"), snapshot.get("duration_ms"))
        same_workload = _fingerprint(snapshot) == _fingerprint(base_run)
        lines.append("| 指标 | 基线(main) | 本次 | delta | 软拦阈值 |")
        lines.append("|---|---|---|---|---|")
        lines.append(
            f"| token 总量 | {_fmt(base_run.get('total_tokens'))} | {_fmt(snapshot.get('total_tokens'))}"
            f" | {_fmt_pct(token_delta)} | +{thresholds['token_increase_pct']:g}% |"
        )
        lines.append(
            f"| run 耗时(ms) | {_fmt(base_run.get('duration_ms'))} | {_fmt(snapshot.get('duration_ms'))}"
            f" | {_fmt_pct(latency_delta)} | +{thresholds['latency_increase_pct']:g}% |"
        )
        lines.append("")
        if not same_workload:
            lines.append("⚠️ **工况不同**（主题/配置与基线不一致）：以上 delta 仅供参考，不做回归判定。")
        else:
            if token_delta is not None and token_delta > thresholds["token_increase_pct"]:
                soft.append(
                    f"token 成本 +{token_delta:.1f}% 超过阈值 +{thresholds['token_increase_pct']:g}%"
                )
            if latency_delta is not None and latency_delta > thresholds["latency_increase_pct"]:
                soft.append(
                    f"latency +{latency_delta:.1f}% 超过阈值 +{thresholds['latency_increase_pct']:g}%"
                )
            if not soft:
                lines.append("> ✅ 同工况对比，未超阈值。")
        lines.extend(_snapshot_lines(snapshot, snapshot_path))
    lines.append("")

    lines.append("## 回归清单")
    lines.append("")
    if not hard and not soft:
        lines.append("本次未发现回归。")
    for item in hard:
        lines.append(f"- 🚫 硬拦：{item}")
    for item in soft:
        lines.append(f"- ⚠️ 软拦（仅警告，不挂 check）：{item}")
    lines.append("")
    lines.append("## 下钻")
    lines.append("")
    lines.append(f"- 基线：`baseline.json`（commit `{str(baseline.get('commit') or '?')[:12]}`，"
                 f"更新于 {baseline.get('updated_at') or '未知'}）")
    if ci_metrics is not None:
        lines.append(f"- unittest：本次 CI 实测（{ci_metrics.get('timestamp') or '未知'}）")
    if snapshot is not None:
        lines.append(
            f"- token/latency：`{snapshot_path or '外部提供'}` · run `{snapshot.get('run_id')}`"
            f" · commit `{str(snapshot.get('commit') or '?')[:12]}` · {snapshot.get('recorded_at') or '未知'}"
        )
    lines.append("")
    lines.append("## 口径声明")
    lines.append("")
    lines.append(
        "CI 不跑 live 模型；token/latency 来自提交进仓库的真实 run 成绩单，不是每个 PR 现测。"
        "质量（综述写作水平）回归不在本门禁范围，靠 Trace 抽查＋事后账本＋回滚兜底。"
    )
    report = "\n".join(lines) + "\n"
    return report, (1 if hard else 0), {"hard": hard, "soft": soft}


def _fmt_pct(value: float | None) -> str:
    return "—" if value is None else f"{value:+.1f}%"


def _snapshot_lines(snapshot: JsonObject, snapshot_path: str | None) -> list[str]:
    standard = "标准任务" if snapshot.get("standard") else "日常 run"
    return [
        "",
        f"> 成绩单：`{snapshot_path or '外部提供'}`（{standard}）· 主题「{snapshot.get('topic') or '未知'}」"
        f" · 模型调用 {snapshot.get('llm_call_count', 0)} 次（失败 {snapshot.get('llm_failed_count', 0)}）",
    ]


def update_baseline(
    baseline_path: Path | str,
    ci_metrics: JsonObject | None,
    runs_dir: Path | str,
) -> JsonObject:
    """push main 全绿后刷新基线：unittest 用本次实测；run 段用 main 上最新成绩单。"""

    if ci_metrics is None:
        raise ValueError("--update-baseline 需要 --ci-metrics 提供本次 unittest 实测数据")
    old = load_json(baseline_path) or {}
    run_section = old.get("run")
    found = latest_snapshot(runs_dir)
    if found is not None:
        snapshot_path, snapshot = found
        run_section = {
            key: snapshot.get(key)
            for key in (
                "input_tokens",
                "output_tokens",
                "total_tokens",
                "duration_ms",
                "topic",
                "settings",
                "run_id",
                "commit",
                "recorded_at",
                "standard",
            )
        }
        run_section["source_run"] = snapshot_path
    new_baseline: JsonObject = {
        "updated_at": utc_now(),
        "branch": ci_metrics.get("branch") or old.get("branch") or "main",
        "commit": ci_metrics.get("commit") or old.get("commit") or "unknown",
        "version": ci_metrics.get("version") or old.get("version") or "unknown",
        "unittest": {
            key: ci_metrics.get(key)
            for key in ("tests_run", "passed", "failed", "errors", "skipped", "duration_s")
        },
        "run": run_section,
        "thresholds": {**DEFAULT_THRESHOLDS, **(old.get("thresholds") or {})},
    }
    if run_section is None and old.get("run_note"):
        new_baseline["run_note"] = old["run_note"]
    # 中文注释：防循环——只有实质内容（用例计数/真实 run 成绩/阈值）变化才写盘；
    # 仅 updated_at/commit/耗时这类易变字段不同则保持原文件，bot 不会开无意义 PR。
    if old and _semantic_view(old) == _semantic_view(new_baseline):
        return old
    path = Path(baseline_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(new_baseline, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return new_baseline


def _semantic_view(baseline: JsonObject) -> JsonObject:
    """剥掉易变字段后的基线视图，用于判断"是否值得开一次 baseline PR"。"""

    view = {key: value for key, value in baseline.items() if key not in ("updated_at", "commit", "branch")}
    unittest_view = dict(view.get("unittest") or {})
    unittest_view.pop("duration_s", None)
    view["unittest"] = unittest_view
    return view


def main() -> int:
    parser = argparse.ArgumentParser(description="跨版本三指标对比＋分级门禁")
    parser.add_argument("--ci-metrics", default=None, help="本次 unittest 指标 JSON")
    parser.add_argument("--baseline", default="baseline.json")
    parser.add_argument("--runs-dir", default="metrics/runs", help="真实 run 成绩单目录")
    parser.add_argument("--current-run", default=None, help="显式指定本次成绩单（默认取最新）")
    parser.add_argument("--changed-files", default=None, help="改动文件清单（每行一个路径）")
    parser.add_argument("--report", default=None, help="markdown 报告输出路径（缺省打印到 stdout）")
    parser.add_argument("--update-baseline", action="store_true", help="刷新基线（push main 专用）")
    args = parser.parse_args()

    ci_metrics = load_json(args.ci_metrics) if args.ci_metrics else None
    if args.ci_metrics and ci_metrics is None:
        print(f"[compare] 无法读取 unittest 指标：{args.ci_metrics}", file=sys.stderr)
        return 2

    if args.update_baseline:
        new_baseline = update_baseline(args.baseline, ci_metrics, args.runs_dir)
        print(f"[compare] baseline 已更新：{args.baseline}（commit {str(new_baseline.get('commit'))[:12]}）")
        return 0

    baseline = load_json(args.baseline)
    snapshot: JsonObject | None = None
    snapshot_path: str | None = None
    if args.current_run:
        snapshot = load_json(args.current_run)
        snapshot_path = args.current_run
    else:
        found = latest_snapshot(args.runs_dir)
        if found is not None:
            snapshot_path, snapshot = found
    changed_files: list[str] | None = None
    if args.changed_files:
        try:
            changed_files = [
                line.strip()
                for line in Path(args.changed_files).read_text(encoding="utf-8").splitlines()
                if line.strip()
            ]
        except OSError:
            changed_files = None

    report, exit_code, regressions = build_report(baseline, ci_metrics, snapshot, snapshot_path, changed_files)
    if args.report:
        report_path = Path(args.report)
        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(report, encoding="utf-8")
        print(f"[compare] 报告已写入 {report_path}（exit={exit_code}，"
              f"硬拦 {len(regressions['hard'])} / 软拦 {len(regressions['soft'])}）")
    else:
        print(report)
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
