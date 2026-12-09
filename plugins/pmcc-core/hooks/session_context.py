#!/usr/bin/env python3
"""session_context — 세션 시작 때 팀용 헌법(CONSTITUTION.md + 사용자 역할 절)을 대화 맥락으로 넣는다.

플러그인에는 CLAUDE.md 를 실을 칸이 없다. 그래서 이 훅이 헌법을 운반한다(앞 실험에서 실제로 들어가는 것을
확인함 · 팀 공용 설정의 오케스트레이터 설치기도 같은 방식이다). 끄는 법: .pmcc/config.json 의 parts.constitution.

함께 넣는 것
  · 사용자 역할 절 — 설정의 user_role(nondev|dev)에 맞는 roles/<역할>.md
  · **pmcc-core 도구 위치** — 플러그인 폴더의 절대경로. 모델은 플러그인 폴더 파일을 그냥 Read 하지 못할 수
    있고(헤드리스 실측: 권한 거부) 도구 경로도 모른다. 그래서 경로를 여기서 알려 주고, 이슈 서식은 파일을
    읽게 하지 않고 이슈 만들기 도구(tools/new_issue.py)가 PM 폴더 안에 바로 만들게 한다.
하위 담당 세션으로 보이는 입력이면 아무것도 출력하지 않는다.
"""
import json
import os
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)

#: 넣는 글의 상한(글자 수). 훅 출력이 아주 길면 잘리거나 파일로 빠질 수 있다(짐작 — 판마다 다를 수 있음).
#: 시험(test_constitution)이 이 값을 넘지 않는지 잰다.
MAX_CHARS = 9500


def tools_block():
    p = PLUGIN_ROOT
    rows = [
        ("이슈 만들기", 'python3 "%s/tools/new_issue.py" <영문-이름> --title "<한 줄 제목>"' % p),
        ("숫자 창구(숫자는 여기서만 인용)", 'python3 "%s/lib/number_desk.py"' % p),
        ("자가진단", 'python3 "%s/tools/doctor.py"' % p),
        ("설정 바꾸기(부품 켜고 끄기·창고 위치 · 설정 파일 손 편집 대신)",
         'python3 "%s/tools/pm_config_set.py" --off <부품> · --on <부품> · --vault "<폴더>" '
         '(안전 가드 끄기·창고 위치 바꾸기는 --reason "사용자 말")' % p),
        ("끝난 이슈 보관(사용자 확인 뒤 · mv 대신)", 'python3 "%s/tools/archive_issue.py" <이슈ID>' % p),
        ("결정 장부", 'python3 "%s/tools/decision_pending.py" add --issue <ID> --question "<질문>" [--kind confirm] · list' % p),
        ("안전 가드 오차단 신고", 'python3 "%s/tools/guard_misfire.py" --list' % p),
    ]
    out = ["## pmcc-core 도구 위치 (이 세션에서 그대로 쓴다 · 플러그인 폴더 파일은 고치지 않는다)"]
    out += ["- %s: `%s`" % r for r in rows]
    return "\n".join(out) + "\n"


def build_text(root):
    from lib import pm_config
    with open(os.path.join(PLUGIN_ROOT, "CONSTITUTION.md"), encoding="utf-8") as f:
        text = f.read()
    role = pm_config.user_role(root)
    role_path = os.path.join(PLUGIN_ROOT, "roles", role + ".md")
    try:
        with open(role_path, encoding="utf-8") as f:
            role_text = f.read()
    except OSError:
        role_text = "(사용자 역할 절을 못 읽음: roles/%s.md)\n" % role
    end = "PMCC-TEAM-CONSTITUTION-END"
    body = text.rstrip("\n") + "\n\n" + role_text.rstrip("\n") + "\n\n" + tools_block()
    return body + "\n(" + end + ")\n"


def main():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        payload = {}
    if isinstance(payload, dict) and (payload.get("agent_id") or payload.get("agent_type")):
        return 0
    from lib import pm_config
    root = pm_config.project_root(payload)
    try:
        sys.stdout.write(build_text(root))
    except Exception as e:  # noqa: BLE001
        print("[pmcc-core] 헌법을 넣지 못했습니다(%s) — 자가진단을 돌리십시오" % type(e).__name__)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # noqa: BLE001
        sys.exit(0)
