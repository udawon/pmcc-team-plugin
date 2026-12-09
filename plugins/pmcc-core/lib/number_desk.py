"""number_desk (pmcc-core 작은 판) — 숫자 단일 창구 + 「외 N건」 공통 서식 (읽기 전용).

원본: PMCC command-center/lib/number_desk.py. 이 판은 기본 흐름이 쓰는 함수만 원본에서
그대로 떼어 왔다(관리용 build.py 의 extract — 어느 줄에서 왔는지는 관리용 CHANGES.md · 둘 다 공유 저장소 밖). 원본에서 뺀 것:
소유자 업무 집계·트리플AI·second-me 연습·창고·말투 관문·담당 호출 집계·정정 주간표·화면 렌더.
새로 쓴 것: `_load_status`(원본은 lib/store 를 거쳤다 — store 가 second-me 부품을 맨 위에서 불러온다) ·
`desk`·`render`·`main`. 「사용자 차례」 함수는 원본 이름에 소유자 아이디가 있어 `user_turn` 으로 이름만 바꿨다.

사용: python3 <플러그인>/lib/number_desk.py [--json]   — PM 이 사용자께 숫자를 말할 때는 이 출력에서 인용한다.
주의: 맥 기본 python3 = 3.9 — 3.10+ 전용 문법 금지.
"""
from __future__ import annotations

import glob
import json
import os
import re
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
try:  # pmcc-core: 하위 폴더 세션이어도 위의 PM 폴더를 뿌리로(.git 경계에서 멈춤 · 검증 2026-11-27)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lib import pm_config as _pmc_root
    _pmc_root.adopt_root()
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 종전대로 지금 폴더
    pass
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

_CC = os.path.dirname(_HERE)
if _CC not in sys.path:
    sys.path.insert(0, _CC)


LIST_LIMIT = 5              # 목록을 보여 줄 기본 개수 — 넘으면 「외 N건」


_UNINTEGRATED_RE = re.compile(r"^integrated:\s*false", re.M)


_HEAD_BYTES = 2000


REVIEW_QUESTION = "승인 요청 — 이슈 상태가 in_review 입니다"


# ── ① 「외 N건」 공통 서식 ─────────────────────────────────────
def brief(items, limit: int = LIST_LIMIT, sep: str = " · ") -> str:
    """목록을 짧게 — **자른 만큼 반드시 밝힌다.**

        brief(["가","나"], 5)                 → "가 · 나"                (안 잘랐으니 꼬리 없음)
        brief(["가","나","다","라"], 2)        → "가 · 나 … 외 2건"

    자르지 않았는데 "외 0건"을 붙이지 않는 이유: 안 자른 것에 꼬리를 달면 그 표시가
    의미를 잃고, 그러면 진짜로 잘린 자리도 눈에 안 들어온다.
    상한이 0 이하로 들어와도 **1개는 보여 준다** — 목록이 통째로 사라지면 그게 더 나쁘다.
    """
    seq = [str(x) for x in (items or [])]
    if not seq:
        return ""
    n = max(1, int(limit or 0))
    text = sep.join(seq[:n])
    hidden = len(seq) - n
    if hidden > 0:
        text += " … 외 %d건" % hidden
    return text


# ── 재료 읽기 (전부 읽기 전용) ────────────────────────────────
def _root(root=None) -> str:
    return str(root or (os.environ.get("PMCC_ROOT") or "").strip() or ROOT)


def _status_map(issues) -> dict:
    """{id: status} 로 정규화 — 목록(store)·사전(graph) 어느 쪽으로 받아도 같게 본다."""
    out = {}
    if isinstance(issues, dict):
        for iid, v in issues.items():
            out[iid] = (v.get("status") if isinstance(v, dict) else v) or "?"
    else:
        for it in issues or []:
            if isinstance(it, dict) and it.get("id"):
                out[it["id"]] = it.get("status") or "?"
    return out


def _load_ledger(root: str) -> dict:
    """결정 대기 원장 — 판독은 lib/decisions 하나뿐(스키마 해석 두 벌 금지).

    뿌리는 **인자로** 넘긴다. 환경변수를 잠깐 갈아끼우는 방식으로 처음 짰다가 되물렸다 —
    대시보드는 스레드가 여럿이라 복원 순서가 엇갈리면 PMCC_ROOT 가 남거나 사라진다.
    """
    from lib import decisions
    return decisions.load(root=root)


# ── ② 「사용자 차례」 — 단일 산식 ───────────────────────────────
def user_turn(issues=None, ledger=None, root=None) -> dict:
    """사용자가 답해야 끝나는 것 — 원장 질문 + (질문 없는) in_review 일감.

    반환:
      items             — 답할 항목 목록(그래프 대기함·홈 결정 카드가 그대로 그린다)
      total             — 답할 **항목** 수  ← 「사용자 차례」 정본 숫자
      questions/reviews — 그 안의 **출처별** 수 (원장 질문 / in_review 승인 대기)
      decisions/confirms— 원장 질문의 **갈래별** 수 (결정 / 확인 요청). 합 == questions
      issues            — 항목이 걸린 **일감** 수(중복 제거)
      in_review_issues  — in_review 상태 일감 수 (옛 홈 계기판 산식 — 대조용으로 남긴다)
      ledger_only       — 원장에는 있는데 in_review 가 아닌 일감 (옛 산식이 놓치던 것)
      diverged          — 두 산식이 갈라졌는가
      broken            — 원장을 읽을 수 없다(0건이 아니라 '모른다')
      waiting           — 「사용자 신호 기다림」 수 (원장 waiting 칸 · DEC-20261127-219) — **total 에 안 넣는다**
      waiting_due       — 그중 깨울 조건이 전부 채워져 「다시 여쭐 때」가 된 수
      waiting_items     — [{id, issue, question, waiting_since, wait_note, ask_after, wake, left}]
                          wake = none/ready/waiting/signal/broken (lib/ask_after.evaluate)

    ★「사용자 신호 기다림」을 total 에 안 넣는 이유: total 은 「지금 답하실 것」이고 계기판·결정 대기 판단이 읽는다.
      사용자가 「때가 되면 알려줄게」라 하신 것은 지금 답하실 수 없는 것이라, 넣으면 숫자가 부풀어 신호가 죽는다
      (헌법 §4 두 갈래 — 브레이크를 영구히 켜는 것이 바로 그 실패). 대신 따로 세어 **사라지지 않게** 한다 —
      예전에는 resolved 로 빠져 어느 숫자에도 안 나왔다.

    ★항목의 `kind` 는 **출처 축**(question/review)이고 화면이 라벨을 고르는 값이다
      (static/graph-v2.js:592 · static/home.js:749-752). 원장의 **갈래 축**(decision/confirm)은
      같은 이름에 덮어쓰지 않고 `ask_kind` 에 싣는다 — 덮어쓰면 두 화면의 「질문/승인」 라벨이
      조용히 사라진다. 두 축은 서로 다른 것을 가리키므로 한 칸에 뭉개지 않는다.
    """
    from lib import decisions as _dec
    r = _root(root)
    status = _status_map(issues) if issues is not None else _load_status(r)
    state = ledger if ledger is not None else _load_ledger(r)

    items, seen = [], set()
    for it in (state.get("items") or []):
        issue = it.get("issue") or ""
        items.append({
            "id": it.get("id") or "",
            "issue": issue,
            "question": it.get("question") or "",
            "asked_at": it.get("asked_at") or "",
            "kind": "question",
            "ask_kind": _dec.item_kind(it),          # decision / confirm (헌법 §4 두 갈래)
            "options": _dec.item_options(it),        # 선택지 라벨 — 없으면 빈 목록
            "briefing": _dec.item_briefing(it),      # 각 안 전문 — 없으면 빈 글자
            "has_node": issue in status,
        })
        seen.add(issue)
    for iid in sorted(status):
        if status[iid] == "in_review" and iid not in seen:
            items.append({
                "id": "IR-" + iid,
                "issue": iid,
                "question": REVIEW_QUESTION,
                "asked_at": "",
                "kind": "review",
                "ask_kind": "",          # in_review 는 원장 갈래가 아니라 **상태**다
                "options": [],
                "briefing": "",
                "has_node": True,
            })

    questions = sum(1 for i in items if i["kind"] == "question")
    reviews = len(items) - questions
    # 갈래는 '확인 요청'만 세고 나머지를 결정으로 돌린다 — 모르는 값이 결정(멈춤형)에 남게
    # 하려는 것이고, 그래야 decisions + confirms == questions 가 어떤 원장에서도 깨지지 않는다.
    confirms = sum(1 for i in items
                   if i["kind"] == "question" and i["ask_kind"] == _dec.KIND_CONFIRM)
    in_review = sum(1 for st in status.values() if st == "in_review")
    ledger_only = sorted({i["issue"] for i in items
                          if i["kind"] == "question" and status.get(i["issue"]) != "in_review"})
    waiting_items = _waiting_view(state, r)
    return {
        "items": items,
        "total": len(items),
        "questions": questions,
        "reviews": reviews,
        "decisions": questions - confirms,
        "confirms": confirms,
        "issues": len({i["issue"] for i in items}),
        "in_review_issues": in_review,
        "ledger_only": ledger_only,
        "diverged": len(items) != in_review,
        "broken": bool(state.get("broken")),
        "waiting": len(waiting_items),
        "waiting_due": sum(1 for w in waiting_items if w["wake"] == "ready"),
        "waiting_items": waiting_items,
    }


def _waiting_view(state, root) -> list:
    """원장 waiting 칸 → 화면·창구용 줄. 깨울 조건 판정은 lib/ask_after 하나뿐(이슈 창과 같은 함수)."""
    rows = [w for w in (state.get("waiting") or []) if isinstance(w, dict)]
    if not rows:
        return []
    from lib import ask_after as _aa
    statuses = None
    out = []
    for w in rows:
        conds = [str(c) for c in (w.get("ask_after") or [])]
        if statuses is None and any(_aa.kind_of(c) == "issue" for c in conds):
            statuses = _aa.issue_statuses(os.path.join(root, "issues"))
        ev = _aa.evaluate(conds, statuses or {}, state)
        out.append({
            "id": w.get("id") or "",
            "issue": w.get("issue") or "",
            "question": w.get("question") or "",
            "waiting_since": w.get("waiting_since") or "",
            "wait_note": w.get("wait_note") or "",
            "ask_after": conds,
            "wake": ev["state"],
            "left": ev["left"],
        })
    return out


# outbox 아래에서 `_` 로 시작하는 폴더는 **기계 보관함**이다(일감이 아니다):
#   _unlinked(부하 보고 미분류) · _unlinked-workflow(대본 결과 미분류) ·
#   _staging(발주 부산물) · _workflow_subagents(대본 하위 호출 격리).
#   앞으로 새 보관함이 생겨도 이름만 `_` 로 시작하면 자동으로 빠진다 —
#   목록을 손으로 늘리다 한 곳만 빠뜨린 것이 이번 사고의 모양이었다.
UNLINKED_DIRS = ("_unlinked", "_unlinked-workflow")


def _is_issue_folder(name: str) -> bool:
    """일감 폴더인가 — `_` 로 시작하지 않고, 경로 구분자·상위 이동이 섞이지 않은 이름."""
    if not name or name.startswith("_"):
        return False
    if name in (".", "..") or "/" in name or "\\" in name:
        return False       # 부르는 쪽이 넘긴 이름으로 outbox 밖을 읽지 않는다
    return True


def _reads_unsettled(path: str) -> bool:
    """머리말에 `integrated: false` 가 있는가 — 이 판정은 저장소에서 여기 한 곳뿐이다."""
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            head = fh.read(_HEAD_BYTES)
    except OSError:
        return False
    return bool(_UNINTEGRATED_RE.search(head))


def unsettled_runs(root=None, issue_id=None, older_than_sec=None, now=None) -> list:
    """미정산 결과 = **일감 폴더**의 run 중 `integrated: false`. 저장소 공통 정본.

    issue_id       — 한 일감만 (종결 게이트가 쓰는 물음: 「이 일감의 미정산」)
    older_than_sec — 마지막 수정이 이만큼 지난 것만 (데몬의 방치 재촉)
    미분류 폴더는 **여기 안 들어온다** — `unlinked_pending()` 이 따로 낸다.
    """
    r = _root(root)
    if issue_id is not None and not _is_issue_folder(str(issue_id)):
        return []          # 기계 보관함은 일감 이름으로도 열리지 않는다
    # 일감 이름에 별표·대괄호가 섞여도 **그 폴더 하나만** 본다(glob 특수문자 무력화).
    folder = glob.escape(str(issue_id)) if issue_id is not None else "*"
    cutoff = None
    if older_than_sec is not None:
        cutoff = (now if now is not None else time.time()) - float(older_than_sec)
    out = []
    for p in sorted(glob.glob(os.path.join(r, "outbox", folder, "run-*.md"))):
        if not _is_issue_folder(os.path.basename(os.path.dirname(p))):
            continue
        if cutoff is not None:
            try:
                if os.path.getmtime(p) > cutoff:
                    continue
            except OSError:
                continue
        if _reads_unsettled(p):
            out.append(os.path.relpath(p, r))
    return out


def unlinked_pending(root=None, dirs=None) -> dict:
    """미분류 결과 = 어느 일감의 것인지 모르는 run. **미정산과 합쳐 세지 않는다.**

    두 폴더를 함께 보되 `by_folder` 로 갈라 낸다 — 부하 보고 미분류(`_unlinked`)와
    대본 결과 미분류(`_unlinked-workflow`)는 원인도 처방도 다르다.
    """
    r = _root(root)
    dirs = tuple(dirs) if dirs is not None else UNLINKED_DIRS
    items, unsettled, by_folder = [], [], {}
    for d in dirs:
        paths = sorted(glob.glob(os.path.join(r, "outbox", d, "run-*.md")))
        if paths:
            by_folder[d] = len(paths)
        for p in paths:
            items.append(os.path.relpath(p, r))
            if _reads_unsettled(p):
                unsettled.append(os.path.relpath(p, r))
    return {"count": len(items), "items": items,
            "unsettled": len(unsettled), "by_folder": by_folder}


def unlinked_runs(root=None) -> dict:
    """`outbox/_unlinked` 만 — 예전부터 쓰던 이름·범위(부르는 곳 호환).

    대본 미분류까지 보려면 `unlinked_pending()` 을 쓴다.
    """
    return unlinked_pending(root, dirs=("_unlinked",))


def pending_cands(root=None) -> list:
    """미처분 파생 후보 — 읽을 수 없는 것도 대기로 센다(조용히 넘기지 않는다)."""
    r = _root(root)
    out = []
    for p in sorted(glob.glob(os.path.join(r, "issues", "candidates", "CAND-*.json"))):
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                c = json.load(fh)
            if not isinstance(c, dict) or c.get("status", "candidate") == "candidate":
                out.append(c.get("title") or os.path.basename(p))
        except Exception:  # noqa: BLE001 — 손상도 '대기'다(사라진 것으로 세지 않는다)
            out.append(os.path.basename(p))
    return out



# ── pmcc-core 새로 씀 ─────────────────────────────────────────────
_STATUS_RE = re.compile(r"^status:\s*(\S+)", re.M)


def _load_status(root: str) -> dict:
    """활성 폴더 이슈의 상태 — 머리말 `status:` 만 읽는다(원본은 lib/store 를 거쳤다)."""
    out = {}
    for p in sorted(glob.glob(os.path.join(root, "issues", "*.md"))):
        base = os.path.basename(p)
        if base.startswith("_") or not base[:-3].startswith(("ISS-", "MISC-")):
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                m = _STATUS_RE.search(fh.read(1500))
        except OSError:
            continue
        out[base[:-3]] = m.group(1) if m else "?"
    return out


def desk(root=None) -> dict:
    """PM 이 사용자께 말하는 숫자 — 한 번에, 읽기만 한다 (작은 판)."""
    r = _root(root)
    status = _load_status(r)
    turn = user_turn(issues=status, root=r)
    by_status = {}
    for st in status.values():
        if st in ("done", "cancelled"):
            continue
        by_status[st] = by_status.get(st, 0) + 1
    runs = unsettled_runs(r)
    cands = pending_cands(r)
    return {
        "at": time.strftime("%Y-%m-%d %H:%M"),
        "root": r,
        "user_turn": turn,
        "unsettled_runs": {"count": len(runs), "items": runs},
        "unlinked_pending": unlinked_pending(r),
        "pending_cands": {"count": len(cands), "items": cands},
        "active_issues": {"count": sum(by_status.values()), "by_status": by_status},
    }


def render(d: dict) -> str:
    t = d["user_turn"]
    lines = [
        "숫자 창구 (pmcc-core) — " + d["at"],
        "  사용자 차례 %d건 (질문 %d · 승인 대기 %d)%s" % (
            t["total"], t["questions"], t["reviews"], " · 결정 장부를 못 읽음" if t["broken"] else ""),
        "  미정산 결과 %d건%s" % (d["unsettled_runs"]["count"],
                               (" — " + brief(d["unsettled_runs"]["items"])) if d["unsettled_runs"]["count"] else ""),
        "  어느 이슈 것인지 모르는 결과 %d건" % d["unlinked_pending"]["count"],
        "  미처분 후보 %d건" % d["pending_cands"]["count"],
        "  활성 이슈 %d건 %s" % (d["active_issues"]["count"],
                             " · ".join("%s %d" % kv for kv in sorted(d["active_issues"]["by_status"].items()))),
    ]
    return "\n".join(lines)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    d = desk()
    print(json.dumps(d, ensure_ascii=False, indent=1) if "--json" in argv else render(d))
    return 0


if __name__ == "__main__":
    sys.exit(main())
