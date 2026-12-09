#!/usr/bin/env python3
"""done_gate — 이슈 상태 전이 게이트 (PostToolUse, Edit/Write 매처).

두 가지를 한 자리에서 한다 — 둘 다 "이슈 파일이 저장되는 순간"이 유일한 관측점이라서다.

(A) 종결 정산 **경고** (차단 아님 — 설계 확정: fail-loud, 자물쇠가 아니라 시끄러운 종.
    차단형 게이트는 복구 불능 위험이 커서 기각됨). 점검 3종 (헌법 §4·§6):
      ① 이 이슈의 outbox run 중 integrated: false 가 남았는가 (결과 미정산)
      ② Outcome 요약이 비었는가 (구 시스템: done 이슈 9건이 Outcome 빈칸이었다)
      ③ 활성 폴더에 남아 있는가 — done 은 같은 턴에 issues/archive/YYYY-MM/ 이동

(B) 「사용자 차례」 전이 1회 알림 (빠짐 77·79·81 — 구 hooks/notify_in_review.py 이식)
      · in_review 가 **아니었다가 되는 순간** 1회. 데몬의 "결정 대기 N건이 2시간째"는
        건수만 말한다 — 정작 *그때* 알려주는 것이 없었다.
      · 알림 본문에 **결정 요지 한 줄**(79). 알림만 봐도 무슨 결정인지 알아야 한다.
      · 상태 기록이 없으면(최초·유실·손상) **조용히 현 상태만 스냅샷**(81). 구 주석 원문:
        "오발화 폭주 방지" — 이게 없으면 첫 실행에 재고 전부가 한꺼번에 터진다.

알림은 lib/notify 한 곳에서만 나간다(원본 PMCC). pmcc-core 에는 그 부품이 없다 — 아래 「경고 전달」.
훅은 매 편집마다 **새 프로세스**라 스로틀을 메모리에 둘 수 없다 → 상태 파일이 그 역할을 한다.

경고 전달: stdout JSON additionalContext(모델에게). pmcc-core: 데스크톱 알림은 터미널·앱 어디서도 나가지 않는다
(lib/notify 를 싣지 않아 아래 _notify·_transition_notice 는 조용히 끝난다). 사용자에게는 PM 이 이 경고를 읽고 말로 전한다.
어떤 실패에도 exit 0.
"""
import json
import os
import re
import sys

# PMCC_ROOT 는 시험 주입용 — 평소엔 이 파일 위치로 repo 루트를 잡는다(백스톱 훅과 같은 방식).
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
try:
    from lib import notify as _notify_lib
except Exception:  # noqa: BLE001 — 알림 계층이 없어도 게이트 본체는 돈다
    _notify_lib = None
try:
    from lib import number_desk as _desk
except Exception:  # noqa: BLE001 — 창구가 없어도 나머지 점검은 돈다
    _desk = None


try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001 — 장부가 없어도 이 훅 본연의 일은 그대로 돈다
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None) -> None:
    """장부에 판정을 적어 둔다 — 줄은 `__main__` 이 한 번에 쓴다 (ISS-2026-09-07)."""
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool)


def _unsettled_count(issue_id: str) -> int:
    """이 일감의 미정산 결과 건수 — 산식은 창구(number_desk.unsettled_runs)가 정본이다.

    검진·게이트·백스톱·store·데몬과 **같은 함수**를 쓴다. 이 자리도 예전에는 제 손으로
    `integrated: false` 를 읽었다 (P7 · ISS-2026-08-14-foundation-audit · DEC-20260903-49).
    ★못 세면 0 을 돌려준다 — 이 값은 종결을 **막는** 것이 아니라 경고를 붙일 뿐이라,
      셀 수 없을 때 없는 경고를 지어내지 않는 쪽을 택했다(경고 문구는 아래 목록에 남는다).
    """
    if _desk is None:
        return 0
    return len(_desk.unsettled_runs(ROOT, issue_id=issue_id))

DONE_GATE_MIN_INTERVAL = 600      # 같은 이슈 반복 편집 도배 방지(10분). 이슈가 다르면 각각 알린다
GIST_MAX = 120
MAX_TRACKED = 500                 # 상태 추적 이슈 상한 — 넘으면 활성 폴더 기준으로 재수집


def _notify(msg: str, category: str, min_interval: int = DONE_GATE_MIN_INTERVAL) -> str:
    """상태 파일 경로는 lib/notify 가 정한다 (PMCC_NOTIFY_STATE > PMCC_ROOT > 코드 위치).

    여기서 경로를 직접 넘기면 환경변수 오버라이드가 조용히 무력화된다 — 실제로 그렇게 짰다가
    검증용 임시 경로를 지정했는데도 **실 상태 파일에 썼다**(2026-08-13 이 작업 중 실측)."""
    if _notify_lib is None:
        return "failed"
    try:
        return _notify_lib.notify(category, msg, title="PMCC done_gate",
                                  min_interval=min_interval)
    except Exception:  # noqa: BLE001
        return "failed"


def _status_of(text: str) -> str:
    m = re.search(r"^status:\s*(\S+)", text, re.M)
    return m.group(1) if m else ""


def _active_issue_status() -> dict:
    """활성 폴더의 현재 상태 스냅샷 — 최초 실행 시 조용히 기록할 재료 (81)."""
    import glob
    out = {}
    for p in glob.glob(os.path.join(ROOT, "issues", "ISS-*.md")):
        try:
            with open(p, encoding="utf-8") as f:
                out[os.path.splitext(os.path.basename(p))[0]] = _status_of(f.read(1200))
        except OSError:
            continue
    return out


def _decision_gist(issue_id: str, text: str) -> str:
    """결정 요지 한 줄 (79). 우선순위 = 기계 원장 → 명시 필드 → 진행 로그 마커.

    구 시스템은 frontmatter `decision_needed` 를 1순위로 봤다. PMCC 는 그 자리에
    **결정 원장**(.pmcc/state/decisions_pending.json)이 있고 그쪽이 기계 단일 출처다."""
    try:
        p = os.path.join(ROOT, ".pmcc", "state", "decisions_pending.json")
        with open(p, encoding="utf-8") as f:
            led = json.load(f)
        picked = ""
        for it in (led.get("items") or []):
            if str(it.get("issue") or "") == issue_id and (it.get("question") or "").strip():
                picked = str(it["question"]).strip()      # 같은 이슈가 여럿이면 마지막 질문
        if picked:
            return picked[:GIST_MAX]
    except Exception:  # noqa: BLE001 — 원장이 없거나 깨져도 아래 폴백이 있다
        pass

    m = re.search(r"^decision_needed:\s*(.+)$", text, re.M)
    if m and m.group(1).strip() not in ("", "null", "~"):
        return m.group(1).strip().strip("\"'")[:GIST_MAX]

    # 마커 **뒤**를 자른다. 첫 콜론으로 자르면 진행 로그의 시각([10:30])에서 잘려 나간다
    # (구 시스템도 `line.split(marker, 1)[1]` 이었다 — 그 이유가 이것이다).
    last = ""
    for line in text.split("\n"):
        for mk in ("→사용자:", "→ 사용자:"):
            if mk in line:
                last = line.split(mk, 1)[1]
                break
    if last.strip():
        return last.lstrip("*`_- ").strip()[:GIST_MAX]

    # 마지막 폴백은 이슈 제목 — 실측(2026-08-13): 활성 in_review 8건 중 결정 원장에 요지가
    # 있는 것은 1건뿐이었다. 나머지에 "미기재"만 띄우면 알림을 봐도 여전히 파일을 열어야 한다.
    m = re.search(r"^title:\s*(.+)$", text, re.M)
    if m and m.group(1).strip():
        return m.group(1).strip().strip("\"'")[:GIST_MAX]
    return "결정 요지 미기재 — 이슈 파일 확인"


def _transition_notice(issue_id: str, status: str, text: str) -> None:
    """in_review 전이 감시. 상태 기록 자체가 없으면 조용히 스냅샷만 남긴다(81)."""
    if _notify_lib is None:
        return

    def _apply(st):
        seen = st.setdefault("issue_status", {})
        if not seen or len(seen) > MAX_TRACKED:
            # 씨앗(최초·유실·손상) 또는 무한 성장 정리 — 활성 폴더의 현 상태로 다시 잡는다.
            # 이번 편집은 발화하지 않는다: 없으면 재고 전부가 한꺼번에 터진다(구 '오발화 폭주 방지').
            seen.clear()
            seen.update(_active_issue_status())
            seen[issue_id] = status
            return False
        prev = seen.get(issue_id, "")
        seen[issue_id] = status
        return status == "in_review" and prev != "in_review"

    try:
        fire = _notify_lib.update_state(_apply)
    except Exception:  # noqa: BLE001
        return
    if not fire:
        return
    # 전이 알림은 스로틀 없음 — 상태 기록이 이미 중복을 막는다. 여기서 2시간 스로틀을 걸면
    # 두 이슈가 연달아 사용자 차례가 될 때 두 번째가 조용히 사라진다.
    _notify(f"{issue_id} · 사용자 결정 대기 — {_decision_gist(issue_id, text)}",
            f"in_review:{issue_id}", min_interval=0)


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        fp = str((data.get("tool_input") or {}).get("file_path", "") or "")
        _lg(session=str(data.get("session_id", "") or ""),
            tool=str(data.get("tool_name", "") or ""))
    except Exception:
        return 0

    issues_root = os.path.join(ROOT, "issues")
    if not fp.startswith(issues_root + os.sep):
        return 0
    base = os.path.basename(fp)
    if not (base.startswith("ISS-") and base.endswith(".md")):
        return 0
    in_active_root = os.path.dirname(fp) == issues_root  # archive/·candidates/ 하위 제외

    try:
        with open(fp, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return 0
    issue_id = os.path.splitext(base)[0]
    status = _status_of(text)
    if not status:
        return 0

    if in_active_root:
        _transition_notice(issue_id, status, text)   # (B) 사용자 차례 전이

    if status not in ("done", "cancelled"):
        return 0

    warnings = []

    unintegrated = _unsettled_count(issue_id)
    if unintegrated:
        warnings.append(f"outbox 미정산 run {unintegrated}건 — §6 정산(요약+링크+integrated 마킹) 후 종결하세요")

    if re.search(r"^-\s*요약:\s*$", text, re.M):
        warnings.append("Outcome 요약이 빈칸 — 구 시스템에서 done 이슈 9건이 빈 Outcome으로 읽을 수 없는 자산이 됐습니다")

    if in_active_root:
        warnings.append(f"{status} 이슈는 같은 턴에 issues/archive/YYYY-MM/ 으로 이동하세요 (헌법 §4)")

    if warnings:
        msg = f"[done_gate · {issue_id}] " + " / ".join(warnings)
        print(json.dumps({
            "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": msg}
        }, ensure_ascii=False))
        _notify(f"{issue_id} 종결 점검 {len(warnings)}건", f"done_gate:{issue_id}")
        _lg("pass", rule="close_warnings", detail=f"{issue_id} · {len(warnings)}건")
    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("done_gate")
    try:
        _rc = main()
    except Exception:
        _rc = 0
    if _gl is not None:
        _gl.flush()
    sys.exit(_rc)
