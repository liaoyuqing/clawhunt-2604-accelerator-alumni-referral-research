"""pytest 用例：把 check_memo.py 与 check_sources.py 当作被测对象。

只使用标准库，离线即可运行；来源探测的用例通过 monkeypatch 替换实现，
不在测试里访问外网，实测访问由 tools/check_sources.py 单独执行并留日志。
"""

from __future__ import annotations

import csv
import pathlib
import sys

import pytest

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_memo  # noqa: E402
import check_sources  # noqa: E402


def run_memo(tmp_path: pathlib.Path, memo_text: str, flow_text: str, rows: list[list[str]]) -> tuple[int, str]:
    (tmp_path / "memo.md").write_text(memo_text, encoding="utf-8")
    (tmp_path / "flow.md").write_text(flow_text, encoding="utf-8")
    csv_path = tmp_path / "sources.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(check_memo.SOURCE_HEADER)
        writer.writerows(rows)
    import io
    from contextlib import redirect_stdout

    buf = io.StringIO()
    with redirect_stdout(buf):
        code = check_memo.main(
            ["--memo", str(tmp_path / "memo.md"), "--flow", str(tmp_path / "flow.md"), "--sources", str(csv_path)]
        )
    return code, buf.getvalue()


def test_cjk_count_ignores_latin_and_punctuation() -> None:
    assert check_memo.cjk_count("中文 abc 123，。") == 2


def test_split_sections_requires_five_headings() -> None:
    text = "## 一、对象\n甲\n## 二、做法\n乙\n"
    sections = check_memo.split_sections(text)
    assert "对象" in sections and "做法" in sections
    assert "可借鉴点" not in sections


def test_repo_memo_passes_all_checks() -> None:
    report = check_memo.Report()
    text = (ROOT / "memo.md").read_text(encoding="utf-8")
    sections = check_memo.split_sections(text)
    check_memo.check_structure(report, text)
    n = check_memo.check_length(report, text)
    check_memo.check_objects(report, sections)
    check_memo.check_questions(report, sections)
    check_memo.check_borrowable(report, sections)
    check_memo.check_not_applicable(report, sections)
    rows = check_memo.check_sources_csv(report, ROOT / "sources" / "source-register.csv")
    check_memo.check_references(report, text, rows)
    check_memo.check_flow(report, ROOT / "referral-flow.md")
    assert 3000 <= n <= 5000
    failures = [r for r in report.rows if not r[1]]
    assert not failures, failures


def test_repo_flow_has_at_least_six_steps_with_actors() -> None:
    report = check_memo.Report()
    check_memo.check_flow(report, ROOT / "referral-flow.md")
    assert all(ok for _, ok, _ in report.rows), report.rows


def test_memo_too_short_is_rejected(tmp_path: pathlib.Path) -> None:
    text = "## 一、对象\n" + "字" * 10 + "\n## 二、做法\n\n## 三、可借鉴点\n\n## 四、不适用点\n\n## 五、公开来源链接\n"
    code, out = run_memo(tmp_path, text, "| 步骤号 | 动作 | 发起方 | 确认方 |\n| 1 | a | b | c |\n", [])
    assert code == 1
    assert "[FAIL] 字数:3000-5000 中文字符" in out


def test_borrowable_point_without_module_mapping_fails() -> None:
    section = "### 可借鉴点 1：缺模块\n**对方做法**：甲\n**怎么落地**：乙\n"
    report = check_memo.Report()
    check_memo.check_borrowable(report, {"可借鉴点": section})
    fails = [name for name, ok, _ in report.rows if not ok]
    assert fails


def test_not_applicable_requires_equity_and_batch(tmp_path: pathlib.Path) -> None:
    section = "### 不适用点 1：别的主题\n正文\n### 不适用点 2：另一个\n正文\n### 不适用点 3：再一个\n正文\n"
    report = check_memo.Report()
    check_memo.check_not_applicable(report, {"不适用点": section})
    fails = [name for name, ok, _ in report.rows if not ok]
    assert any("股权投资" in f for f in fails)
    assert any("批次" in f for f in fails)


def test_flow_with_five_steps_fails(tmp_path: pathlib.Path) -> None:
    flow = "| 步骤号 | 动作 | 发起方 | 确认方 |\n" + "".join(
        f"| {i} | a{i} | x | y |\n" for i in range(1, 6)
    )
    (tmp_path / "flow.md").write_text(flow, encoding="utf-8")
    report = check_memo.Report()
    check_memo.check_flow(report, tmp_path / "flow.md")
    assert any(not ok and "不少于 6 步" in name for name, ok, _ in report.rows)


def test_sources_require_official_quota(tmp_path: pathlib.Path) -> None:
    csv_path = tmp_path / "src.csv"
    with csv_path.open("w", encoding="utf-8", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(check_memo.SOURCE_HEADER)
        for i in range(1, 9):
            writer.writerow([i, "Y", "t", "https://example.test/x", "博客", "2026-12-02", "1批次"])
    report = check_memo.Report()
    check_memo.check_sources_csv(report, csv_path)
    assert any(not ok and "官方来源" in name for name, ok, _ in report.rows)


def test_source_date_must_be_parseable() -> None:
    assert check_memo.parse_date("2026-12-02")
    assert not check_memo.parse_date("去年")


def test_probe_marks_non_2xx_as_failure(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check_sources, "probe", lambda url, timeout, retries: (404, "mock"))
    code = check_sources.main(["--csv", str(ROOT / "sources" / "source-register.csv")])
    assert code == 1


def test_probe_success_path(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(check_sources, "probe", lambda url, timeout, retries: (200, "mock"))
    code = check_sources.main(["--csv", str(ROOT / "sources" / "source-register.csv")])
    assert code == 0
