"""实测来源登记表里每一条 URL 的 HTTP 状态码。

用法：python tools/check_sources.py [--csv sources/source-register.csv] [--timeout 20] [--retries 2]

只做匿名 GET（不带任何凭据），逐条打印 序号 状态码 URL，最后汇总。
任一 URL 不是 2xx/3xx 时退出码为 1，网络异常重试后仍失败同样计为失败。
"""

from __future__ import annotations

import argparse
import csv
import pathlib
import sys
import time
import urllib.error
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
USER_AGENT = "clawhunt-memo-source-check/1.0 (+anonymous, read-only)"


def probe(url: str, timeout: float, retries: int) -> tuple[int | None, str]:
    last = ""
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, method="GET", headers={"User-Agent": USER_AGENT})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                code = resp.status
                resp.read(2048)
                return code, f"attempt={attempt + 1}"
        except urllib.error.HTTPError as exc:
            return exc.code, f"attempt={attempt + 1} HTTPError"
        except Exception as exc:  # noqa: BLE001 - 网络异常统一记录
            last = f"{type(exc).__name__}: {exc}"
            if attempt < retries:
                time.sleep(2 * (attempt + 1))
    return None, last


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="实测来源 URL 状态码")
    parser.add_argument("--csv", default=str(ROOT / "sources" / "source-register.csv"))
    parser.add_argument("--timeout", type=float, default=20.0)
    parser.add_argument("--retries", type=int, default=2)
    args = parser.parse_args(argv)

    path = pathlib.Path(args.csv)
    if not path.exists():
        print(f"[FAIL] CSV 不存在 :: {path}")
        return 1
    with path.open(encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        print("[FAIL] CSV 没有数据行")
        return 1

    print(f"SOURCES file={path.name} count={len(rows)}")
    failed = 0
    for row in rows:
        seq = row.get("序号", "?")
        url = row.get("URL", "").strip()
        code, note = probe(url, args.timeout, args.retries)
        ok = code is not None and 200 <= code < 400
        if not ok:
            failed += 1
        status = f"{code}" if code is not None else "ERR"
        print(f"[{'OK' if ok else 'FAIL'}] seq={seq} status={status} {note} {url}")
    print(f"SUMMARY total={len(rows)} ok={len(rows) - failed} fail={failed}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
