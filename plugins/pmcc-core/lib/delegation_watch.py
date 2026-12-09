"""delegation_watch — 「결과가 아직 안 온 위임」 한 벌 산식 (장부 ↔ outbox 대조).

무엇을 답하나
  위임 장부(`outbox/_delegations.jsonl`)에 적혔는데 그 뒤로 결과 파일(`outbox/<이슈ID>/run-*.md`)이
  안 온 위임을 찾는다. 나이로 두 갈래다 —
    recent (6시간 안)  = **아직 도는 중일 수 있다.** 창이 닫히며 끊겼을 수도 있다
    stale  (6시간 밖)  = 유실 또는 중단으로 본다(검진이 경고하는 자리)

왜 모듈로 뽑았나 (ISS-2026-09-05-away-session-record)
  같은 산식이 이미 **두 곳**에 손으로 복제돼 있었다 — `doctor.check_ledger_orphans`(6시간 **밖**)과
  `lib/store.strip_counts` 의 「작업 중」(6시간 **안**). 세 번째 사본(새 창 시작 안내)을 만들면
  같은 값을 세 곳에서 세게 된다. 헌법 §1-2 ② 가 금지하는 자리다 — 같은 값을 하루에 네 번 다르게
  센 사고의 처방이 「창구 한 곳」이었다. 그래서 둘을 이 모듈로 모으고 새 화면도 여기서 읽는다.

정확도의 한계는 정직하게
  ① **장부에 어느 대화창이 띄웠는지가 없다.** 그래서 「이 창이 띄운 것」은 알 수 없고
     「최근 6시간 안 전체」까지가 사실이다(hooks/resume_guard.py:36-39 가 같은 이유로 이 장부를
     안 쓴다 — 그 훅은 창 경계가 필요해 전사를 읽는다).
  ② **결과 도착 판정은 run 파일이 기준**이라 훅이 늦으면 잠깐 어긋난다.
  ③ 그래서 문구도 「도는 중」이 아니라 **「결과가 아직 안 왔다」**로 쓴다.

안전 기울기: 못 읽는 줄은 **세어서 밝히고** 건너뛴다. 불량 한 줄이 이후 집계를 끊으면
계기판이 조용히 과소 표시된다(그 실증이 store.py 의 줄 단위 방어 주석이다).
"""
from __future__ import annotations

import datetime as _dt
import glob
import json
import os
import re
import time

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 「아직 도는 중일 수 있다」의 경계. 6시간을 고른 이유는 이 저장소가 같은 질문에 이미 쓰는 값이라서다
# (doctor.check_ledger_orphans · lib/graph.DELEG_WINDOW_SEC · lib/store.strip_counts 셋 다 6시간).
# 새 경계를 지어내면 같은 것을 두 산식으로 재는 자리가 하나 더 생긴다(헌법 §1-2 ②).
WINDOW_SEC = 6 * 3600

LEDGER_NAME = os.path.join("outbox", "_delegations.jsonl")
_RUN_STAMP_RE = re.compile(r"run-(\d{8}-\d{6})")
_TS_FMT = "%Y-%m-%d %H:%M:%S"

# 새 창 시작 안내에 펴 보이는 최대 건수 — 나머지는 「외 N건」
SHOW = 3
DESC_CHARS = 40
TODO = "이슈 파일의 (bg) 줄을 보고 다시 맡길지 정하십시오"

# ★ 문구를 낮춘 근거 — 실측(반증 라운드 1 · 2026-09-05 · 실 장부 최근 3일 · 10분 간격 표본):
#   이 줄이 켜지는 비율이 전체 19.9%(표본 433 중 86), 근무시간(08~19시)만 보면 **36.2%**였다.
#   즉 근무시간에 새 창을 열면 3번 중 1번 뜨는데, 그 대부분은 **다른 창에서 멀쩡히 도는 위임**이다
#   (위임 90건 중 89건이 결과 도착 · 도착까지 중앙 11분 · 90% 28분 · 최대 46분).
#   그래서 「이전 창이 닫히며 끊겼을 수 있습니다」라는 단정을 버리고 사실까지만 말한다.
HEAD = "결과가 아직 안 왔습니다. 다른 창에서 도는 중일 수 있습니다"
# 같은 창을 이어 연 경우(resume·clear·compact)에는 그 위임이 **이 창의 것**일 수 있다.
RESUMED_NOTE = "(같은 창을 이어 연 것이라 이 창의 위임일 수 있습니다)"


def _root(root=None) -> str:
    return str(root) if root else ROOT


def _ago_words(seconds: float) -> str:
    """「18분 전」 같은 사람 말. 문구 정본은 복귀 안내 훅이고 여기서는 그것을 빌려 쓴다.

    ★ 왜 import 인가: 같은 뜻의 문장을 두 곳에서 다르게 쓰면 사용자가 같은 사건을 다른 말로 읽는다.
      훅이 못 읽히는 환경(경로 문제)에서도 이 모듈은 살아야 하므로 실패하면 분 단위로 물러선다.
    """
    try:
        import sys
        hooks = os.path.join(_root(), "command-center", "hooks")
        if hooks not in sys.path:
            sys.path.insert(0, hooks)
        import resume_guard                                    # noqa: PLC0415
        return resume_guard.gap_words(seconds)
    except Exception:                                          # noqa: BLE001
        return "%d분" % int(max(0.0, seconds) // 60)


def latest_runs(root=None) -> dict:
    """이슈별 **가장 늦게 도착한** 결과 파일의 시각표(YYYYMMDD-HHMMSS)."""
    out = {}
    for p in glob.glob(os.path.join(_root(root), "outbox", "*", "run-*.md")):
        iid = os.path.basename(os.path.dirname(p))
        m = _RUN_STAMP_RE.search(os.path.basename(p))
        if m:
            out[iid] = max(out.get(iid, ""), m.group(1))
    return out


def _when(ts_str: str):
    """장부 시각(지역시각 문자열) → (초, 결과파일 이름꼴). 못 읽으면 (None, "").

    ★ 두 값을 한 자리에서 만드는 이유: 결과 도착 판정이 **파일 이름 문자열 비교**라
      시각 형식을 손으로 바꿔 쓰던 자리가 doctor·store 두 곳에 있었다. 어긋나면
      「결과가 왔는데 안 왔다고」 세는 조용한 오차가 된다.
    """
    try:
        dt = _dt.datetime.strptime(ts_str, _TS_FMT)
    except (TypeError, ValueError):
        return None, ""
    return time.mktime(dt.timetuple()), dt.strftime("%Y%m%d-%H%M%S")


def short_desc(row: dict, chars: int = DESC_CHARS) -> str:
    """무슨 일이었는지 짧게 — 앞의 이슈ID 는 따로 보여 주므로 뺀다(같은 말 두 번 금지)."""
    desc = " ".join(str(row.get("description") or "").split())
    iid = str(row.get("issue_id") or "")
    if iid and desc.startswith(iid):
        desc = desc[len(iid):].strip()
    if not desc:
        desc = str(row.get("agent_type") or "위임")
    return desc if len(desc) <= chars else desc[:chars] + "…"


def pending(root=None, now=None, window_sec=None) -> dict:
    """장부 ↔ outbox 대조 결과.

    반환:
      recent     — 6시간 **안**에 띄웠는데 결과가 없는 것 (시작이 이른 것부터)
      stale      — 6시간 **밖**인데 결과가 없는 것 (검진이 경고하는 자리)
      unreadable — 못 읽은 장부 줄 수 (0 과 「모른다」를 구분하려고 센다)
      ledger     — 장부 파일이 있었나 (없으면 「위임 이력 없음」이지 결함이 아니다)
    """
    r = _root(root)
    now = time.time() if now is None else float(now)
    cap = WINDOW_SEC if window_sec is None else float(window_sec)
    path = os.path.join(r, LEDGER_NAME)
    out = {"recent": [], "stale": [], "unreadable": 0, "ledger": os.path.exists(path)}
    if not out["ledger"]:
        return out
    runs = latest_runs(r)
    try:
        fh = open(path, encoding="utf-8", errors="replace")
    except OSError:
        out["ledger"] = False
        return out
    with fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                rec = json.loads(line)
            except Exception:                                  # noqa: BLE001
                out["unreadable"] += 1
                continue
            if not isinstance(rec, dict):
                out["unreadable"] += 1
                continue
            ts_str = str(rec.get("ts") or "")
            epoch, stamp = _when(ts_str)
            if epoch is None:
                out["unreadable"] += 1
                continue
            iid = str(rec.get("issue_id") or "")
            arrived = runs.get(iid, "")
            # 위임보다 **먼저** 온 결과는 이번 위임의 답이 아니다(지난 회차 것)
            if arrived and arrived >= stamp:
                continue
            age = now - epoch
            row = {"ts": ts_str, "epoch": epoch, "age_sec": age, "issue_id": iid,
                   "description": str(rec.get("description") or ""),
                   "agent_type": str(rec.get("agent_type") or ""),
                   "session_id": rec.get("session_id") or ""}
            (out["recent"] if age <= cap else out["stale"]).append(row)
    out["recent"].sort(key=lambda x: x["epoch"])
    out["stale"].sort(key=lambda x: x["epoch"])
    return out


def label(row: dict, now=None) -> str:
    """한 건을 사람 말 한 조각으로 — 「<이슈ID> <무슨 일> (N분 전 시작)」."""
    now = time.time() if now is None else float(now)
    return "%s %s (%s 전 시작)" % (row.get("issue_id") or "(일감 모름)",
                                   short_desc(row),
                                   _ago_words(now - float(row.get("epoch") or now)))


def backstop_lines(root=None, now=None, resumed: bool = False) -> list:
    """새 창 시작 안내 줄 — 결과가 안 온 위임이 **없으면 아무 말도 하지 않는다.**

    한 줄로 쓰는 이유: 줄이 여러 개면 백스톱 전체가 안 읽힌다(이웃 신호들도 전부 한 줄이다).
    `resumed` 는 **같은 창을 이어 연 것**(resume·clear·compact)인가 — 그러면 목록의 위임이
    이 창의 것일 수 있다고 덧붙인다. 판정 자체는 안 바꾼다(장부에 창 표시가 없어 못 가린다).
    """
    now = time.time() if now is None else float(now)
    rows = pending(root=root, now=now)["recent"]
    if not rows:
        return []
    try:
        from lib import number_desk as _desk                   # noqa: PLC0415
        brief = _desk.brief
    except Exception:                                          # noqa: BLE001
        def brief(items, limit=SHOW, sep=" · "):
            return sep.join(str(x) for x in items)
    body = brief([label(r, now) for r in rows], SHOW)
    head = ("%s %s" % (RESUMED_NOTE, HEAD)) if resumed else HEAD
    return ["‼ 결과 안 온 위임 %d건 — %s: %s · %s" % (len(rows), head, body, TODO)]
