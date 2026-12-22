# 真实 run 成绩单快照目录

本目录存放 `scripts/export_run_metrics.py` 导出的真实 run 成绩单（JSON，只含数字与元信息）。
CI 的 metrics-compare 用这里最新的成绩单与 `baseline.json` 做 token/latency 跨版本对比。
目录为空时对比报告如实标注"未实测"，不挡 PR。
