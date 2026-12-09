#!/usr/bin/env python3
"""run — pmcc-core 훅 분배기. hooks.json 의 모든 명령은 `run.py <훅 이름>` 꼴로 이 파일을 거친다.

왜 한 곳을 거치나 (공유본에서 새로 씀 · 2026-11-27)
  ① **PM 폴더에서만 일한다.** 설정 파일(.pmcc/config.json)이 없는 폴더면 아무것도 안 하고 끝난다.
     플러그인을 전역으로 켜도 제품 저장소에 outbox/ 가 생기지 않는다(앞 실험의 사고 처방).
  ② **골라 쓰기 부품은 설정으로 끈다.** 끈 부품의 훅은 여기서 바로 끝난다 — 파일을 지울 일이 없다.
  ③ **훅 파일이 빠져도 모든 저장이 막히지 않는다.** 원본처럼 `python3 <훅 파일>` 을 직접 부르면,
     파일이 사라졌을 때 파이썬이 종료코드 2 를 내고 PreToolUse 에서는 그것이 「막힘」이라
     **모든 저장이 막혔다**(2026-11-27 실측). 여기서는 파일이 없으면 오류 한 줄만 남기고 넘긴다.
     그 훅의 일은 멈추므로 자가진단(tools/doctor.py)과 세션 시작 점검(session_health)이 결함으로 알린다.
  ★ 대가: 이 파일 자신이 없으면 같은 사고가 난다(모든 훅 명령이 실패 → 저장 막힘). 그래서 이 파일은
     가능한 한 짧게 두고, 안전 가드가 플러그인 폴더 전체를 지운다/고친다 명령에서 막는다.

훅은 같은 프로세스 안에서 `runpy` 로 돌린다 — 훅 코드는 원본 그대로이고(`if __name__ == "__main__"`),
입력(stdin)은 한 번 읽어 임시 파일로 다시 넘긴다(세션 시작 훅이 select 로 stdin 을 기다리기 때문).
"""
import io
import json
import os
import re
import runpy
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PLUGIN_ROOT = os.path.dirname(HERE)


def _note(msg):
    try:
        sys.stderr.write("[pmcc-core] " + msg + "\n")
    except Exception:  # noqa: BLE001
        pass


def main(argv):
    name = argv[1] if len(argv) > 1 else ""
    if not re.fullmatch(r"[a-z_]+", name or ""):
        _note("훅 이름이 잘못됐습니다: %r" % name)
        return 0
    try:
        data = "" if sys.stdin is None or sys.stdin.isatty() else sys.stdin.read()
    except Exception:  # noqa: BLE001
        data = ""
    try:
        payload = json.loads(data) if data.strip() else {}
    except Exception:  # noqa: BLE001
        payload = {}

    if PLUGIN_ROOT not in sys.path:
        sys.path.insert(0, PLUGIN_ROOT)
    try:
        from lib import pm_config
    except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 판정을 못 한다 → 막지 않고 넘긴다
        _note("lib/pm_config.py 를 못 불러와 훅 %s 를 건너뜁니다 — 자가진단을 돌리십시오" % name)
        return 0

    start = pm_config.project_root(payload)
    root = pm_config.find_pm_root(start)          # 하위 폴더에서 연 세션이면 위로 올라가 찾는다(.git 경계에서 멈춤)
    if not root:
        return 0                                  # ① PM 폴더가 아니면 쉰다
    if not pm_config.hook_enabled(root, name):
        return 0                                  # ② 꺼 둔 부품
    if name == "safety_guard":
        why = pm_config.guard_toggle_violation(payload, root)
        if why:                                   # 안전 가드를 조용히 끄는 설정 고치기(검증 2026-11-27 ⑤ⓐ)
            sys.stderr.write("[안전 가드] " + why + "\n")
            return 2
    path = os.path.join(HERE, name + ".py")
    if not os.path.isfile(path):                  # ③ 등록은 남고 파일이 없다 → 막지 않고 알린다
        _note("훅 파일이 없습니다: hooks/%s.py — 이 부품의 일이 멈춰 있습니다. 파일을 지우지 말고 "
              ".pmcc/config.json 에서 끄십시오. 자가진단: python3 <플러그인>/tools/doctor.py" % name)
        return 0

    tf = tempfile.TemporaryFile(mode="w+b")
    tf.write(data.encode("utf-8"))
    tf.seek(0)
    sys.stdin = io.TextIOWrapper(tf, encoding="utf-8")
    sys.argv = [path]
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    # 훅들은 가져오는 순간 CLAUDE_PROJECT_DIR 로 뿌리를 정한다 — 찾은 PM 폴더로 **덮어쓴다**(하위 폴더 세션이면
    # Claude Code 가 준 값은 그 하위 폴더다). 이 프로세스 안에서만 바뀐다.
    os.environ["CLAUDE_PROJECT_DIR"] = root
    os.environ["PMCC_ROOT"] = root
    runpy.run_path(path, run_name="__main__")     # 훅의 sys.exit(rc) 가 그대로 이 프로세스의 종료코드가 된다
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
