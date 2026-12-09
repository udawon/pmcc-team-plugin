#!/usr/bin/env python3
"""new_issue — PM 폴더 안에 이슈 파일을 서식대로 만든다. (pmcc-core 공유본에서 새로 씀)

왜 도구인가: 이슈 서식은 플러그인 폴더(templates/issue.md)에 있는데, 모델은 플러그인 폴더 파일을 그냥
읽지 못할 수 있다(헤드리스 실측 2026-11-27: Read 권한 거부로 1단계에서 멈춤). 이 도구는 서식을 읽어
**PM 폴더 안에** 파일을 만들어 준다 — 그다음 PM 은 그 파일을 평소처럼 고치면 된다.

사용:
  python3 <플러그인>/tools/new_issue.py <영문-이름> --title "<한 줄 제목>" [--date YYYY-MM-DD] [--misc]
  → issues/ISS-<날짜>-<이름>.md  (잡무는 --misc → MISC-<날짜>-<이름>)
지키는 것: 이름은 소문자·숫자·붙임표만 · 이미 있는 파일은 덮어쓰지 않는다 · PM 폴더가 아니면 만들지 않는다.
"""
import argparse
import datetime
import os
import re
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)

SLUG_RE = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")


def render(template, issue_id, title, date):
    text = template.replace("ISS-YYYY-MM-DD-<이슈명>", issue_id, 1)
    text = text.replace("<한 줄 제목>", title.replace("\n", " "), 1)
    text = re.sub(r"(?m)^(created|updated):\s*YYYY-MM-DD\s*$", r"\1: " + date, text)
    return text


def main(argv=None):
    ap = argparse.ArgumentParser(description="PM 폴더에 이슈 파일을 서식대로 만든다")
    ap.add_argument("slug", help="영문 소문자·숫자·붙임표 이름 (예: meeting-notes-cleanup)")
    ap.add_argument("--title", required=True, help="한 줄 제목")
    ap.add_argument("--date", default="", help="요청 날짜 YYYY-MM-DD (기본: 오늘)")
    ap.add_argument("--misc", action="store_true", help="잡무(MISC-) 이슈로 만든다")
    ap.add_argument("--root", default="", help="PM 폴더 (기본: CLAUDE_PROJECT_DIR 또는 지금 폴더)")
    a = ap.parse_args(argv)

    from lib import pm_config
    root = os.path.abspath(a.root or pm_config.find_pm_root(pm_config.project_root()) or pm_config.project_root())
    if not pm_config.is_pm_folder(root):
        print("이 폴더는 아직 PM 폴더가 아닙니다: %s — 먼저 /pmcc-core:setup 을 실행하십시오" % root, file=sys.stderr)
        return 2
    if not SLUG_RE.fullmatch(a.slug):
        print("이름은 영문 소문자·숫자·붙임표(-)만 됩니다: %r" % a.slug, file=sys.stderr)
        return 2
    date = a.date or datetime.date.today().isoformat()
    try:
        datetime.date.fromisoformat(date)
    except ValueError:
        print("날짜 형식이 아닙니다(YYYY-MM-DD): %r" % date, file=sys.stderr)
        return 2
    if not a.title.strip():
        print("제목이 비었습니다", file=sys.stderr)
        return 2
    issue_id = "%s-%s-%s" % ("MISC" if a.misc else "ISS", date, a.slug)
    path = os.path.join(root, "issues", issue_id + ".md")
    if os.path.exists(path):
        print("이미 있습니다(덮어쓰지 않음): issues/%s.md" % issue_id, file=sys.stderr)
        return 2
    with open(os.path.join(PLUGIN_ROOT, "templates", "issue.md"), encoding="utf-8") as f:
        template = f.read()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "x", encoding="utf-8") as f:
        f.write(render(template, issue_id, a.title.strip(), date))
    print("만듦: issues/%s.md  (이슈ID %s — 위임 description 맨 앞에 이 ID 를 붙인다)" % (issue_id, issue_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
