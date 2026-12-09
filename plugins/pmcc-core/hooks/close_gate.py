#!/usr/bin/env python3
"""close_gate — 닫기 관문 입구 (PreToolUse · Write|Edit|MultiEdit · `run.py close_gate` 로 불린다).

판정 본체는 lib/close_gate.py — PMCC 원본과 **같은 파일**이다(헌법 §4 「끝난 메인 밑에 도는 서브를 남기지 않는다」).
이슈 파일 저장이 「끝난 메인 밑 살아 있는 가지」를 새로 만들면 저장 전에 막고(permissionDecision=deny),
세 선택지(① 가지도 닫기 ② 떼어 내기 ③ 메인 안 닫기)를 알려 준다. 어떤 실패에도 종료코드 0 — 관문 고장이
저장을 막지 않는다. 끄려면 `.pmcc/config.json` 의 parts.close_gate 를 false 로(파일을 지우지 않는다).
"""
import json
import os
import sys

# run.py 가 찾은 PM 폴더를 CLAUDE_PROJECT_DIR·PMCC_ROOT 로 넣어 준다.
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
    if isinstance(payload, dict):
        _lg(session=str(payload.get("session_id", "") or ""), tool=str(payload.get("tool_name", "") or ""))
    try:
        from lib import close_gate
    except Exception as e:  # noqa: BLE001
        sys.stderr.write("[닫기 관문] 본체를 못 불러와 통과시킴: %s\n" % e)
        return 0
    out = close_gate.decide(payload, root=ROOT)
    if out:
        reason = out["hookSpecificOutput"]["permissionDecisionReason"]
        _lg("block", rule="close_gate", detail=reason.split("\n", 1)[0][:200])
        sys.stdout.write(json.dumps(out, ensure_ascii=False) + "\n")
    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("close_gate")
    try:
        _rc = main()
    except Exception:  # noqa: BLE001
        _rc = 0
    if _gl is not None:
        _gl.flush()
    sys.exit(_rc)
