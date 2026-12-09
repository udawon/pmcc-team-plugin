#!/usr/bin/env python3
"""session_backstop — 세션 시작 표면화 (SessionStart).

**구 시스템 최대의 조용한 결함이 "이 훅의 원형(session_start_heartbeat)이 설계·구현되고도
어디에도 배선되지 않은 것"이었다. PMCC 에서는 이 훅이 반드시 배선되며, doctor 가 배선을 대조 검증한다.**

세션이 새로 뜰 때마다 "사람이 기억하지 않아도 시스템이 들이미는" 미결 목록을 stdout 으로 주입한다:
  ① outbox 미정산 run (결과 도착했는데 이슈에 미반영)  ② outbox/_unlinked (이슈ID 미확인 결과)
  ③ candidates 미처분 (파생 후보 — 승격/기각 대기)      ④ done 인데 활성 폴더 잔류 (아카이브 미이동)
  ⑤ outbox 훅 오류 로그                                  ⑥ 활성 이슈 현황 1줄
  ②-2 결과 안 온 위임 (이전 창이 닫히며 끊겼을 수 있는 것)  ②-3 지난 창 기록 (자리 비움 감시가 남긴 것)
  ②-4 재개할 대본 (세션 한도로 끊겨 재개를 기다리는 것 — 예약은 그 세션과 함께 죽는다)
  ⑥-1-2 second-me 갱신 요청 (사용자가 화면 단추로 올리신 것)
  ⑥-0 second-me 알리기 스위치가 꺼짐이면 ⑥ 밀림 두 줄 대신 조용한 한 줄 (ISS-2026-11-30)

전부 깨끗하면 한 줄만. 어떤 실패에도 exit 0.
"""
import glob
import json
import os
import re
import select
import sys

# env PMCC_BACKSTOP_ROOT 는 테스트 주입용 — 평소엔 이 파일 위치로 repo 루트를 잡는다.
ROOT = os.environ.get("PMCC_BACKSTOP_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 「외 N건」 서식은 한 곳에서만 정한다 (ISS-2026-08-14-number-desk) — 이 훅은 "미결 N건"이라
# 말해 놓고 목록은 앞 5개만 보여 주던 자리가 셋이었다(사용자가 실제로 지적한 그 화면).
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
try:
    from lib import number_desk as _desk
except Exception:  # noqa: BLE001 — 표면화 계층은 남의 모듈 없이도 뜬다
    _desk = None


# 발화 장부 — 판정·동작에는 관여하지 않는다 (ISS-2026-09-07-guard-activity-ledger).
try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001 — 장부가 없어도 이 훅 본연의 일은 그대로 돈다
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None) -> None:
    """장부에 판정을 적어 둔다 — 줄은 `__main__` 이 한 번에 쓴다."""
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool)

# 결과 안 온 위임 (ISS-2026-09-05-away-session-record) — 산식은 그 모듈이 정본이다.
# 훅이 장부를 다시 해석하면 검진·계기판과 셋째 산식이 생긴다(헌법 §1-2 ②).
try:
    from lib import delegation_watch as _deleg
except Exception:  # noqa: BLE001
    _deleg = None

# pmcc-core: 감시 데몬·소유자 업무 도구·창고·second-me·압축 저장본·말투 카드·대본 재개 모듈을 부르는 자리는 뺐다.


def _payload() -> dict:
    """세션 시작 stdin 을 **한 번만** 읽어 통째로 돌려준다.

    ★ 한 번만 읽는 이유: stdin 은 두 번 못 읽는다. 예전에는 `source` 하나만 꺼내 버렸는데,
      압축 복구가 `session_id` 를 함께 필요로 해서 payload 통째로 들고 있게 바꿨다.

    ★ 왜 그냥 `sys.stdin.read()` 를 안 쓰나: 이 훅은 **세션이 뜨는 길목**이다. 읽을 것이
      영영 안 오면 세션 시작이 통째로 멈춘다. 그래서 0.25초만 기다려 보고 없으면 포기한다 —
      이 훅의 실패는 언제나 「덜 말함」이어야 한다.
    """
    try:
        if sys.stdin is None or sys.stdin.closed or sys.stdin.isatty():
            return {}
        ready, _, _ = select.select([sys.stdin], [], [], 0.25)
        if not ready:
            return {}
        raw = sys.stdin.read()
        if not raw.strip():
            return {}
        data = json.loads(raw)
        return data if isinstance(data, dict) else {}
    except Exception:  # noqa: BLE001 — 못 읽으면 판정하지 않는다(새 창으로 본다)
        return {}


def _start_source(payload=None) -> str:
    """이 창이 **새로 열린 것인지 이어 연 것인지**. 모르면 "" (= 새 창으로 본다).

    Claude Code 는 SessionStart 훅 stdin 에 JSON 을 준다(`source`: startup·resume·clear·compact
    로 **문서 지식**이다 — 이 저장소에서 값을 실측한 적은 없다 → 값 자체는 [모름]).
    그래서 **관대하게** 읽는다: startup 이 아닌 값이면 「이어 연 것」으로 보고, 못 읽으면 새 창.
    """
    try:
        data = payload if isinstance(payload, dict) else _payload()
        return str(data.get("source") or "")
    except Exception:  # noqa: BLE001 — 못 읽으면 판정하지 않는다(새 창으로 본다)
        return ""


def _brief(items, limit: int = 5) -> str:
    """목록 한 줄 — 자르면 「외 N건」이 붙는다. 창구가 없으면 **안 자른다**."""
    if _desk is not None:
        return _desk.brief(items, limit)
    return " · ".join(str(x) for x in (items or []))


def _unsettled() -> list:
    """미정산 결과 — 산식은 창구(lib/number_desk.unsettled_runs)가 정본이다.

    창구를 못 불러오면 **0 이 아니라 빈 목록 + 위 안내문**으로 말한다
    (P7 · ISS-2026-08-14-foundation-audit · DEC-20260903-49).
    """
    if _desk is None:
        return []
    return _desk.unsettled_runs(ROOT)




def main() -> int:
    lines = []
    payload = _payload()
    # 새 창인가 이어 연 창인가 — 「결과 안 온 위임」의 말투가 갈린다(같은 창이면 이 창 것일 수 있다)
    resumed = _start_source(payload) not in ("", "startup")


    # ① 미정산 + ② 미연결
    unintegrated = _unsettled()
    if unintegrated:
        lines.append(f"‼ outbox 미정산 run {len(unintegrated)}건 — 정산(§6)부터: " + _brief(unintegrated, 5))
    elif _desk is None:
        lines.append("‼ 숫자 창구(lib/number_desk)를 못 불러와 미정산을 셀 수 없습니다 — 0건이 아닙니다")
    if _desk is not None:
        unl = _desk.unlinked_pending(ROOT)
        if unl["count"]:
            where = " · ".join("%s %d건" % kv for kv in sorted(unl["by_folder"].items()))
            lines.append(f"‼ 어느 일감의 것인지 모르는 결과 {unl['count']}건 — 수동 분류 필요 ({where})")

    # ②-2 결과 안 온 위임 — **창이 죽기 직전 띄운 것**이 여기 아니면 6시간 동안 아무 화면에도 안 뜬다
    #     (scout 실측 2026-09-05: 검진은 6시간 뒤에야 잡고, 화면 배지는 이 창 밖의 것을 모른다).
    #     판정도 문장도 그 모듈이 한다 — 훅이 장부를 다시 해석하면 산식이 셋이 된다.
    if _deleg is not None:
        try:
            lines.extend(_deleg.backstop_lines(root=ROOT, resumed=resumed))
        except Exception:  # noqa: BLE001 — 이 한 종이 죽어도 나머지 표면화는 뜬다
            lines.append("‼ 결과 안 온 위임을 읽지 못했습니다 — "
                         "command-center/lib/delegation_watch.py 확인")


    # ③ 파생 후보
    pending = []
    for p in glob.glob(os.path.join(ROOT, "issues", "candidates", "CAND-*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                c = json.load(f)
            if c.get("status", "candidate") == "candidate":
                pending.append(c.get("title") or os.path.basename(p))
        except Exception:
            pending.append(os.path.basename(p))
    if pending:
        lines.append(f"‼ 파생 후보 미처분 {len(pending)}건 — 사용자께 승격/기각 확인(§5): " + _brief(pending, 5))

    # ④ done 잔류 + ⑥ 활성 현황
    counts = {}
    stale_done = []
    for p in glob.glob(os.path.join(ROOT, "issues", "ISS-*.md")):
        try:
            with open(p, encoding="utf-8") as f:
                head = f.read(1200)
        except OSError:
            continue
        m = re.search(r"^status:\s*(\S+)", head, re.M)
        st = m.group(1) if m else "?"
        counts[st] = counts.get(st, 0) + 1
        if st in ("done", "cancelled"):
            stale_done.append(os.path.basename(p))
    if stale_done:
        lines.append(f"‼ 종결됐는데 활성 폴더 잔류 {len(stale_done)}건 — archive/YYYY-MM/ 이동(§4): " + _brief(stale_done, 5))

    # ⑤ 훅 오류
    errlog = os.path.join(ROOT, "outbox", "_errors.log")
    if os.path.exists(errlog) and os.path.getsize(errlog) > 0:
        lines.append(f"‼ outbox 훅 오류 기록 있음 — {os.path.relpath(errlog, ROOT)} 확인")


    active = {k: v for k, v in counts.items() if k not in ("done", "cancelled")}
    status = " · ".join(f"{k} {v}" for k, v in sorted(active.items())) if active else "활성 이슈 없음"

    if lines:
        # 「몇 종인가」는 **머리줄만** 센다. 신호 하나가 여러 줄을 쓰는 경우가 생겼기
        # 때문이다(재개할 대본은 머리·항목·재개 명령으로 나뉜다 —
        # ISS-2026-09-06-workflow-limit-resume). 딸린 줄은 들여쓰기로 시작한다는 약속이고,
        # 그 약속은 command-center/tests/test_workflow_pending.py 가 잠근다.
        kinds = sum(1 for ln in lines if not ln.startswith((" ", "\t"))) or len(lines)
        print("[PMCC 백스톱] 미결 " + str(kinds) + "종 — 아래부터 처리:")
        for ln in lines:
            print("  " + ln)
        print("  (활성: " + status + ")")
        _lg("pass", rule="surfaced", detail="%d종" % kinds)
    else:
        print(f"[PMCC 백스톱] 이상 없음 — {status}")
        _lg("silent", rule="all_clear")

    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("session_backstop")
    try:
        _rc = main()
        if _gl is not None:
            _gl.flush()
        sys.exit(_rc)
    except Exception as e:  # 표면화 계층 자신의 실패도 표면화한다 (감사 교정 — 조용한 죽음 금지)
        try:
            import time as _t
            state_dir = os.path.join(ROOT, ".pmcc", "state")
            os.makedirs(state_dir, exist_ok=True)
            with open(os.path.join(state_dir, "backstop_errors.log"), "a", encoding="utf-8") as f:
                f.write(f"{_t.strftime('%Y-%m-%d %H:%M:%S')} {type(e).__name__}: {e}\n")
        except Exception:
            pass
        if _gl is not None:
            _gl.note("silent", rule="backstop_error", detail=type(e).__name__)
            _gl.flush()
        sys.exit(0)
