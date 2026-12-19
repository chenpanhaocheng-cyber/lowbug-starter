"""Lint a Markdown bug report against a small, deterministic quality checklist."""
import argparse
import json
import re
from pathlib import Path
from typing import Dict, List

REQUIRED = {
    "环境": ("环境", "运行环境"),
    "复现步骤": ("复现步骤", "重现步骤"),
    "期望行为": ("期望行为", "预期行为"),
    "实际行为": ("实际行为", "实际结果"),
    "证据": ("证据", "日志", "测试证据"),
    "验收状态": ("验收状态", "验证状态"),
}
STATUSES = {"PASS", "FAIL", "BLOCKED", "NOT_RUN"}
UNKNOWN = {"", "未知", "待补充", "待填写", "未提供", "无", "n/a", "tbd", "unknown", "-", "—", "[]"}


def sections(text: str) -> Dict[str, str]:
    blocks: Dict[str, List[str]] = {}
    current = None
    fence = None
    for line in text.splitlines():
        marker = re.match(r"^\s*(\x60{3,}|~{3,})", line)
        if marker:
            char = marker.group(1)[0]
            if fence is None:
                fence = char
            elif fence == char:
                fence = None
        elif fence is None:
            header = re.match(r"^\s*#{1,6}\s+(.+?)\s*#*\s*$", line)
            if header:
                label = re.sub(r"^\s*\d+[.、)]\s*", "", header.group(1)).strip()
                current = label
                blocks.setdefault(current, [])
                continue
        if current is not None:
            blocks[current].append(line)
    return {name: "\n".join(lines).strip() for name, lines in blocks.items()}


def is_placeholder(value: str) -> bool:
    cleaned = value.strip().strip("：:[]（）()。").strip().lower()
    return cleaned in UNKNOWN


def lint(text: str) -> dict:
    parts = sections(text)
    values = {
        field: "\n".join(parts[x] for x in aliases if x in parts).strip()
        for field, aliases in REQUIRED.items()
    }
    issues = []
    for field, value in values.items():
        if is_placeholder(value):
            issues.append(f"{field} 缺失或仅为占位内容")
    status = values["验收状态"].strip().upper()
    if status not in STATUSES:
        issues.append("验收状态必须是 PASS / FAIL / BLOCKED / NOT_RUN 之一")
    if status == "PASS" and values["证据"] and any(
        word in values["证据"] for word in ("未执行", "未测试", "未验证", "NOT_RUN")
    ):
        issues.append("PASS 与证据中的未执行或未验证表述冲突")
    return {
        "valid": not issues,
        "issues": issues,
        "note": "只检查报告结构与部分文本矛盾，不验证证据真实性或代码正确性。",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="检查 Markdown Bug 报告完整性")
    parser.add_argument("report", type=Path)
    parser.add_argument("--json", action="store_true", help="输出 JSON")
    args = parser.parse_args()
    try:
        result = lint(args.report.read_text(encoding="utf-8"))
    except (OSError, UnicodeError) as exc:
        parser.exit(2, f"无法读取报告：{exc}\n")
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print("结构检查通过" if result["valid"] else "结构检查未通过")
        for issue in result["issues"]:
            print(f"- {issue}")
        print(result["note"])
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
