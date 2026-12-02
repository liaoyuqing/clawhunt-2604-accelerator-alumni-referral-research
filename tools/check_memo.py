"""校验研究备忘录是否满足本单验收标准。

用法：python tools/check_memo.py [--memo memo.md] [--flow referral-flow.md] [--sources sources/source-register.csv]

默认检查仓库根目录下的三个文件。全部通过退出码 0，任一失败退出码 1。
"""

from __future__ import annotations

import argparse
import csv
import datetime
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

MIN_CHARS = 3000
MAX_CHARS = 5000
CJK = re.compile(r"[\u4e00-\u9fff]")

SECTIONS = ["对象", "做法", "可借鉴点", "不适用点", "公开来源链接"]
OBJECTS = ["Y Combinator", "Techstars"]

QUESTIONS = {
    "1批次节奏": ["申请", "面试", "营期", "Demo Day", "毕业"],
    "2校友网络": ["校友", "引荐", "服务商"],
    "3导师": ["office hours", "导师"],
    "4投资人": ["Demo Day", "投资人"],
    "5公开知识": ["知识", "文库"],
    "6价值表述": ["价值", "量化"],
}
UNPUBLISHED = "未公开"

MODULES = ["资源对接与商机流转", "知识库与 SOP 工作台", "会员数据中台与 CRM"]
REQUIRED_NOT_APPLICABLE = ["股权投资", "批次"]

SOURCE_HEADER = ["序号", "对象", "来源标题", "URL", "来源类型", "访问日期", "支撑问题"]
MIN_SOURCES = 8
MIN_OFFICIAL = 4
QUESTION_IDS = ["1", "2", "3", "4", "5", "6"]

MIN_FLOW_STEPS = 6


def cjk_count(text: str) -> int:
    """按中文字符计数：空格、标点与拉丁字母不计入。"""
    return len(CJK.findall(text))


class Report:
    def __init__(self) -> None:
        self.rows: list[tuple[str, bool, str]] = []

    def check(self, name: str, ok: bool, detail: str = "") -> bool:
        self.rows.append((name, ok, detail))
        return ok

    def dump(self) -> int:
        failed = 0
        for name, ok, detail in self.rows:
            flag = "PASS" if ok else "FAIL"
            if not ok:
                failed += 1
            line = f"[{flag}] {name}"
            if detail:
                line += f" :: {detail}"
            print(line)
        total = len(self.rows)
        print(f"SUMMARY total={total} pass={total - failed} fail={failed}")
        return 0 if failed == 0 else 1


def split_sections(text: str) -> dict[str, str]:
    """按二级标题切分，返回 段名 -> 正文。"""
    parts: dict[str, str] = {}
    current = None
    buf: list[str] = []
    for line in text.splitlines():
        m = re.match(r"^##\s+(.+)$", line.strip())
        if m:
            if current is not None:
                parts[current] = "\n".join(buf)
            current = m.group(1).strip()
            buf = []
            continue
        buf.append(line)
    if current is not None:
        parts[current] = "\n".join(buf)
    out: dict[str, str] = {}
    for key in SECTIONS:
        for title, body in parts.items():
            if key in title:
                out[key] = body
                break
    return out


def check_structure(report: Report, text: str) -> dict[str, str]:
    sections = split_sections(text)
    for key in SECTIONS:
        report.check(f"结构:存在「{key}」段", key in sections, "按二级标题匹配")
    return sections


def check_length(report: Report, text: str) -> int:
    n = cjk_count(text)
    report.check("字数:3000-5000 中文字符", MIN_CHARS <= n <= MAX_CHARS, f"实测 {n}")
    return n


def check_objects(report: Report, sections: dict[str, str]) -> None:
    body = sections.get("做法", "")
    for name in OBJECTS:
        pattern = re.compile(r"^###\s+.*" + re.escape(name), re.M)
        report.check(f"对象:{name} 有独立做法小节", bool(pattern.search(body)), "匹配做法段内的 ### 标题")


def check_questions(report: Report, sections: dict[str, str]) -> None:
    body = sections.get("做法", "")
    lower = body.lower()
    for q, keywords in QUESTIONS.items():
        hit = all(k.lower() in lower for k in keywords)
        marked = UNPUBLISHED in body or UNPUBLISHED in " ".join(keywords)
        report.check(f"研究问题:{q} 已回答或标注未公开", hit or marked, "关键词 " + "/".join(keywords))


def split_blocks(section: str, prefix: str) -> list[str]:
    """把某一段按「可借鉴点 N：」或「不适用点 N：」切成条目正文。"""
    pattern = re.compile(r"^###\s+" + re.escape(prefix) + r"\s*\d+", re.M)
    starts = [m.start() for m in pattern.finditer(section)]
    blocks = []
    for i, start in enumerate(starts):
        end = starts[i + 1] if i + 1 < len(starts) else len(section)
        blocks.append(section[start:end])
    return blocks


def check_borrowable(report: Report, sections: dict[str, str]) -> None:
    blocks = split_blocks(sections.get("可借鉴点", ""), "可借鉴点")
    report.check("可借鉴点:不少于 5 条", len(blocks) >= 5, f"实测 {len(blocks)} 条")
    for idx, block in enumerate(blocks, start=1):
        has_how = "对方做法" in block
        has_module = "映射模块" in block
        has_landing = "怎么落地" in block
        mapped = [m for m in MODULES if m in block]
        ok = has_how and has_module and has_landing and bool(mapped)
        detail = f"做法={has_how} 映射={has_module} 落地={has_landing} 模块={mapped or '无'}"
        report.check(f"可借鉴点 {idx}:三段齐全且映射平台模块", ok, detail)


def check_not_applicable(report: Report, sections: dict[str, str]) -> None:
    blocks = split_blocks(sections.get("不适用点", ""), "不适用点")
    report.check("不适用点:不少于 3 条", len(blocks) >= 3, f"实测 {len(blocks)} 条")
    titles = []
    for idx, block in enumerate(blocks, start=1):
        title_line = block.splitlines()[0]
        titles.append(title_line)
        report.check(f"不适用点 {idx}:有正文说明", len(block.strip().splitlines()) >= 2, title_line.strip())
    joined = " ".join(titles)
    for need in REQUIRED_NOT_APPLICABLE:
        report.check(f"不适用点:覆盖「{need}」主题", need in joined, joined)


def parse_date(value: str) -> bool:
    for fmt in ("%Y-%m-%d", "%Y/%m/%d"):
        try:
            datetime.datetime.strptime(value.strip(), fmt)
            return True
        except ValueError:
            continue
    return False


def check_sources_csv(report: Report, path: pathlib.Path) -> list[dict[str, str]]:
    if not path.exists():
        report.check("来源:CSV 文件存在", False, str(path))
        return []
    with path.open(encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)
        header = reader.fieldnames or []
    report.check("来源:CSV 表头与约定一致", header == SOURCE_HEADER, ",".join(header))
    report.check("来源:不少于 8 条", len(rows) >= MIN_SOURCES, f"实测 {len(rows)} 条")
    official = [r for r in rows if (r.get("来源类型") or "").strip() == "官方"]
    report.check("来源:官方来源不少于 4 条", len(official) >= MIN_OFFICIAL, f"实测 {len(official)} 条")
    dated = [r for r in rows if parse_date(r.get("访问日期") or "")]
    report.check("来源:每条都有可解析的访问日期", len(dated) == len(rows), f"{len(dated)}/{len(rows)}")
    ok_url = [r for r in rows if (r.get("URL") or "").startswith("https://")]
    report.check("来源:每条都是 https 绝对地址", len(ok_url) == len(rows), f"{len(ok_url)}/{len(rows)}")
    covered = set()
    for r in rows:
        for part in (r.get("支撑问题") or "").split(";"):
            part = part.strip()
            if part and part[0] in QUESTION_IDS:
                covered.add(part[0])
    report.check("来源:六个研究问题都有来源支撑", covered >= set(QUESTION_IDS), "覆盖 " + ",".join(sorted(covered)))
    return rows


def check_references(report: Report, text: str, rows: list[dict[str, str]]) -> None:
    refs = set(re.findall(r"\[S(\d+)\]", text))
    report.check("引用:正文至少引用 8 条来源", len(refs) >= MIN_SOURCES, f"实测 {len(refs)} 个编号")
    known = {r["序号"] for r in rows}
    report.check("引用:正文引用编号都能在登记表找到", refs <= known, f"缺失 {sorted(refs - known)}")
    unused = known - refs
    report.check("引用:登记表每条来源都被正文引用", not unused, f"未引用 {sorted(unused)}")


def check_flow(report: Report, path: pathlib.Path) -> None:
    if not path.exists():
        report.check("流程:文件存在", False, str(path))
        return
    text = path.read_text(encoding="utf-8")
    rows = [line for line in text.splitlines() if line.strip().startswith("|")]
    data_rows = []
    for line in rows:
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if cells and cells[0].isdigit():
            data_rows.append(cells)
    report.check("流程:步骤不少于 6 步", len(data_rows) >= MIN_FLOW_STEPS, f"实测 {len(data_rows)} 步")
    has_initiator = all(len(c) >= 5 and c[2] and c[3] for c in data_rows)
    report.check("流程:每步都有发起方与确认方", has_initiator, "第 3、4 列非空")
    numbers = [int(c[0]) for c in data_rows]
    report.check("流程:步骤号从 1 连续递增", numbers == list(range(1, len(numbers) + 1)), str(numbers))
    joined = text
    for word in ("双向确认", "反馈"):
        report.check(f"流程:包含「{word}」环节", word in joined)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="校验研究备忘录与配套文件")
    parser.add_argument("--memo", default=str(ROOT / "memo.md"))
    parser.add_argument("--flow", default=str(ROOT / "referral-flow.md"))
    parser.add_argument("--sources", default=str(ROOT / "sources" / "source-register.csv"))
    args = parser.parse_args(argv)

    memo_path = pathlib.Path(args.memo)
    if not memo_path.exists():
        print(f"[FAIL] 文件不存在 :: {memo_path}")
        return 1
    text = memo_path.read_text(encoding="utf-8")

    report = Report()
    sections = check_structure(report, text)
    n = check_length(report, text)
    check_objects(report, sections)
    check_questions(report, sections)
    check_borrowable(report, sections)
    check_not_applicable(report, sections)
    rows = check_sources_csv(report, pathlib.Path(args.sources))
    if rows:
        check_references(report, text, rows)
    check_flow(report, pathlib.Path(args.flow))
    print(f"MEMO file={memo_path.name} cjk_chars={n}")
    return report.dump()


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
