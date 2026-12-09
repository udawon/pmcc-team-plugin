#!/usr/bin/env python3
"""close_watch — 닫기 감시 입구 (PostToolUse · Bash + Stop · `run.py close_watch` 로 불린다).

판정 본체는 lib/close_watch.py — PMCC 원본과 **같은 파일**이다. 명령줄로 메인을 닫아 「끝난 메인 밑 살아 있는 가지」가
새로 생기면 새로 생긴 것만 한 번 알리고(파일은 고치지 않는다), 안 풀린 채 턴을 끝내려 하면 Stop 에서 한 번 막는다.
기록 자리: .pmcc/state/close_watch.json (이 감시만 읽는 셀프 메모). 어떤 실패에도 종료코드 0.
끄려면 `.pmcc/config.json` 의 parts.close_gate 를 false 로(관문과 한 부품).
"""
import json
import os
import sys

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None) -> None:
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool)


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        return 0
    if not isinstance(payload, dict):
        return 0
    _lg(session=str(payload.get("session_id", "") or ""), tool=str(payload.get("tool_name", "") or ""))
    try:
        from lib import close_watch
    except Exception as e:  # noqa: BLE001
        sys.stderr.write("[닫기 감시] 본체를 못 불러와 넘어감: %s\n" % e)
        return 0
    out = close_watch.hook_output(payload, root=ROOT)
    if out:
        first = str(out.get("reason") or "").split("\n", 1)[0][:200]
        if payload.get("hook_event_name") == "Stop":
            _lg("block", rule="close_watch_stop", detail=first)
        else:
            _lg("pass", rule="close_watch_notice", detail=first)
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("close_watch")
    try:
        _rc = main()
    except Exception:  # noqa: BLE001
        _rc = 0
    if _gl is not None:
        _gl.flush()
    sys.exit(_rc)
