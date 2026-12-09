#!/usr/bin/env python3
"""archive_issue — 끝난 이슈(done·cancelled)를 issues/archive/YYYY-MM/ 로 옮긴다. (pmcc-core 공유본에서 새로 씀)

왜 도구인가 (검증 2026-11-27 ⑦)
  헌법 §4 는 「끝나면 같은 턴에 보관 폴더로」를 요구한다. 그런데 팀 공용 설정은 `mv` 를 「묻기」로 둔다 —
  「묻기」는 허락 목록보다 먼저라, 대화창에서는 이슈를 끝낼 때마다 허락 창이 뜨고 헤드리스에서는 아예 막혔다
  (e2e 실측: 세션이 스스로 낸 마지막 자가진단이 결함 1). 이 도구는 **끝난 이슈 파일만, 보관 폴더로만** 옮긴다.
  넓은 `mv` 를 열어 주는 대신 할 수 있는 일을 하나로 좁힌 것이다.

사용:
  python3 <플러그인>/tools/archive_issue.py <이슈ID 또는 파일 이름> [--month YYYY-MM]
  python3 <플러그인>/tools/archive_issue.py --all-closed [--month YYYY-MM]   # 활성 폴더의 done·cancelled 전부
지키는 것: status 가 done·cancelled 가 아니면 옮기지 않는다 · 보관 폴더에 같은 이름이 있으면 덮어쓰지 않는다 ·
          PM 폴더가 아니면 아무것도 안 한다. 월(YYYY-MM)은 기본이 오늘이다.
종료코드: 0 옮김(또는 옮길 것 없음) · 2 거절(상태·덮어쓰기·PM 폴더 아님·이슈 없음).
"""
import argparse
import datetime
import os
import re
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)

CLOSED = ("done", "cancelled")
ID_RE = re.compile(r"^(?:ISS|MISC)-\d{4}-\d{2}-\d{2}-[A-Za-z0-9-]+$")
MONTH_RE = re.compile(r"^\d{4}-\d{2}$")


def status_of(path):
    """머리말(--- … ---)의 status 값 — 없으면 ""."""
    try:
        with open(path, encoding="utf-8") as f:
            head = f.read(4000)
    except OSError:
        return ""
    m = re.match(r"\A---\s*\n(.*?)\n---", head, re.S)
    if not m:
        return ""
    s = re.search(r"(?m)^status:\s*([A-Za-z_]+)\s*$", m.group(1))
    return s.group(1).strip() if s else ""


def move_one(root, name, month):
    """→ (rc, 메시지)."""
    base = os.path.basename(name)
    if base.endswith(".md"):
        base = base[:-3]
    if not ID_RE.match(base):
        return 2, "이슈ID 모양이 아닙니다: %s (ISS-YYYY-MM-DD-이름 · MISC-…)" % name
    src = os.path.join(root, "issues", base + ".md")
    if not os.path.isfile(src):
        return 2, "활성 폴더에 그 이슈가 없습니다: issues/%s.md" % base
    st = status_of(src)
    if st not in CLOSED:
        return 2, ("status 가 %r 입니다 — done 또는 cancelled 인 이슈만 옮깁니다. done 으로 바꾸는 것은 "
                   "사용자가 결과를 확인한 뒤입니다(헌법 §4)." % (st or "없음"))
    dst_dir = os.path.join(root, "issues", "archive", month)
    dst = os.path.join(dst_dir, base + ".md")
    if os.path.exists(dst):
        return 2, "보관 폴더에 같은 이름이 이미 있습니다(덮어쓰지 않음): issues/archive/%s/%s.md" % (month, base)
    os.makedirs(dst_dir, exist_ok=True)
    os.replace(src, dst)
    return 0, "옮김: issues/%s.md → issues/archive/%s/%s.md" % (base, month, base)


def main(argv=None):
    ap = argparse.ArgumentParser(description="끝난 이슈를 보관 폴더로 옮긴다")
    ap.add_argument("issue", nargs="?", default="", help="이슈ID 또는 issues/ 안의 파일 이름")
    ap.add_argument("--all-closed", action="store_true", help="활성 폴더의 done·cancelled 이슈 전부")
    ap.add_argument("--month", default="", help="보관 폴더 월 YYYY-MM (기본: 오늘)")
    ap.add_argument("--root", default="", help="PM 폴더 (기본: 지금 폴더에서 위로 찾음)")
    a = ap.parse_args(argv)

    from lib import pm_config
    root = os.path.abspath(a.root or pm_config.find_pm_root(pm_config.project_root()) or pm_config.project_root())
    if not pm_config.is_pm_folder(root):
        print("PM 폴더가 아닙니다: %s — /pmcc-core:setup 부터" % root, file=sys.stderr)
        return 2
    month = a.month or datetime.date.today().strftime("%Y-%m")
    if not MONTH_RE.match(month):
        print("--month 는 YYYY-MM 모양이어야 합니다: %s" % month, file=sys.stderr)
        return 2
    if a.all_closed:
        names = sorted(fn for fn in os.listdir(os.path.join(root, "issues"))
                       if fn.endswith(".md") and ID_RE.match(fn[:-3])
                       and status_of(os.path.join(root, "issues", fn)) in CLOSED)
        if not names:
            print("옮길 끝난 이슈가 없습니다.")
            return 0
        worst = 0
        for fn in names:
            rc, msg = move_one(root, fn, month)
            print(msg, file=sys.stderr if rc else sys.stdout)
            worst = max(worst, rc)
        return worst
    if not a.issue:
        ap.print_usage(sys.stderr)
        return 2
    rc, msg = move_one(root, a.issue, month)
    print(msg, file=sys.stderr if rc else sys.stdout)
    return rc


if __name__ == "__main__":
    sys.exit(main())
