"""ask_after — 깨울 조건 판정. 「무엇이 끝나면 사용자께 다시 묻는다」를 한 곳에서 읽는다.

ISS-2026-11-27-issue-sticky-tracker · 본 구현 B · 사용자 결정 DEC-20261127-219 「둘 다 바꾼다」.
두 자리가 **같은 칸 이름·같은 값 문법**을 쓴다 — 판정이 두 벌이면 장부와 이슈 창이 어긋난다.
  ① 이슈 머리말    `ask_after: [...]` · `ask_what: <다시 여쭐 것 한 줄>`      (issues/_template.md)
  ② 결정 장부      waiting 항목의 `ask_after`                              (lib/decisions.wait)

값 네 종류 (조건이 여럿이면 **모두** 채워져야 깨운다 — 사용자 말씀 「A-1, A-2 가 처리되는 것을 보고」):
  ISS-… / MISC-…   그 이슈가 done·cancelled 가 되면
  DEC-…            결정 장부에서 그 질문이 풀리면(resolved)
  YYYY-MM-DD       그날이 되면(당일 포함)
  signal           사용자가 먼저 알려 주실 때 — 기계는 판정 못 한다(「그건 내가 때가 되면 알려줄게」)
값 뒤에 설명을 붙여도 된다 — 첫 낱말만 본다(`ISS-… (A-1 결과)`). 11/27 시안은 이 꼴을 고장으로 떨어뜨렸다.

판정 state:
  none     조건이 없다
  ready    전부 채워짐 → 「다시 여쭐 때」
  waiting  아직 안 채워진 조건이 있다
  signal   signal 이 들어 있고 나머지는 채워졌다 → 「사용자 신호 기다림」
  broken   가리키는 이슈·결정이 없거나 자기 자신·읽을 수 없는 날짜 → 영원히 안 깨는 것을 숨기지 않는다

표준 라이브러리만 · python 3.9 · 쓰기 0줄.
"""
from __future__ import annotations

import datetime as _dt
import glob
import os
import re

try:
    from lib import issue_links as _il
except ImportError:                      # pragma: no cover
    import issue_links as _il  # type: ignore

SIGNAL = "signal"
CLOSED = ("done", "cancelled")
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
_DEC = re.compile(r"^DEC-[0-9A-Za-z][0-9A-Za-z-]*$")
_ISSUE = re.compile(r"^(?:ISS|MISC)-\d{4}-\d{2}-\d{2}-[A-Za-z0-9][A-Za-z0-9-]*$")


def _first(ref) -> str:
    parts = str(ref or "").split()
    return parts[0].strip(",;") if parts else ""


def kind_of(ref) -> str:
    """값 → 'issue' | 'decision' | 'date' | 'signal' | ''(못 읽음)."""
    f = _first(ref)
    if f.lower() == SIGNAL:
        return "signal"
    if _DATE.match(f):
        return "date"
    if _DEC.match(f):
        return "decision"
    if _ISSUE.match(f):
        return "issue"
    return ""


def valid(ref) -> bool:
    return bool(kind_of(ref))


def _status_word(raw) -> str:
    s = str(raw or "").split("#", 1)[0].strip().strip("\"'` ")
    m = re.match(r"[A-Za-z_]+", s)
    return (m.group(0) if m else s).lower()


def issue_statuses(issues_dir) -> dict:
    """issues 폴더(활성 + archive/** · ISS+MISC) → {id: status}. 같은 id 는 활성이 이긴다.

    머리말은 닫기 관문과 **같은 해석기**(issue_links.parse_meta)로 읽는다 — 예전엔 `^status:` 정규식이라
    ` status: done`(앞 공백)을 못 봤다(반증 2026-11-30 깨짐 A). 앞 2KB 에 머리말이 다 안 들어오면 파일 전체를 읽는다."""
    out, where = {}, {}
    for p in sorted(glob.glob(os.path.join(issues_dir, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(p, issues_dir).split(os.sep)
        name = os.path.basename(p).upper()
        if rel[0].lower() == "candidates" or not name.endswith(".MD") \
                or not name.startswith(("ISS-", "MISC-")):
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                head = fh.read(2048)
                meta = _il.parse_meta(head)
                if not meta and len(head) == 2048:          # 머리말이 2KB 를 넘는다 → 전체를 읽는다
                    meta = _il.parse_meta(head + fh.read())
        except OSError:
            continue
        words = str(meta.get("id") or "").split()
        iid = words[0] if words else os.path.splitext(os.path.basename(p))[0]
        status = meta.get("status")
        active = len(rel) == 1
        if iid in out and where.get(iid) and not active:
            continue
        out[iid] = _status_word(status) if isinstance(status, str) else "?"
        where[iid] = active
    return out


def _today(today):
    if today is None:
        return _dt.date.today()
    if isinstance(today, _dt.datetime):
        return today.date()
    if isinstance(today, _dt.date):
        return today
    return _dt.date.fromisoformat(str(today)[:10])


def _ids(rows):
    return {str(x.get("id")) for x in (rows or []) if isinstance(x, dict)}


def _one(ref, statuses, ledger, today, self_id):
    r = str(ref).strip()
    k = kind_of(r)
    f = _first(r)
    if k == "signal":
        return {"ref": r, "kind": k, "status": "사용자가 알려 주실 때", "met": False, "bad": False}
    if k == "date":
        try:
            d = _dt.date.fromisoformat(f)
        except ValueError:
            return {"ref": r, "kind": k, "status": "날짜를 못 읽음", "met": False, "bad": True}
        met = today >= d
        return {"ref": r, "kind": k, "status": "지남" if met else "%s 전" % f, "met": met, "bad": False}
    if k == "decision":
        if not isinstance(ledger, dict) or ledger.get("broken"):
            return {"ref": r, "kind": k, "status": "장부를 못 읽음", "met": False, "bad": False}
        if f in _ids(ledger.get("resolved")):
            return {"ref": r, "kind": k, "status": "풀림", "met": True, "bad": False}
        if f in _ids(ledger.get("items")) or f in _ids(ledger.get("waiting")):
            return {"ref": r, "kind": k, "status": "장부 대기", "met": False, "bad": False}
        return {"ref": r, "kind": k, "status": "장부에 없음", "met": False, "bad": True}
    if k == "issue":
        if self_id and f == self_id:
            return {"ref": r, "kind": k, "status": "자기 자신", "met": False, "bad": True}
        if f not in statuses:
            return {"ref": r, "kind": k, "status": "파일 없음", "met": False, "bad": True}
        st = _status_word(statuses[f])
        return {"ref": r, "kind": k, "status": st, "met": st in CLOSED, "bad": False}
    return {"ref": r, "kind": "", "status": "읽을 수 없는 조건", "met": False, "bad": True}


def evaluate(conds, statuses, ledger=None, today=None, self_id=None) -> dict:
    """조건 목록 → {state, conditions, left}. statuses = {이슈ID: status} · ledger = decisions.load() 모양."""
    refs = [str(c).strip() for c in (conds or []) if str(c).strip()]
    if not refs:
        return {"state": "none", "conditions": [], "left": []}
    t = _today(today)
    rows = [_one(r, statuses or {}, ledger, t, self_id) for r in refs]
    left = [c["ref"] for c in rows if not c["met"]]
    if any(c["bad"] for c in rows):
        state = "broken"
    elif all(c["met"] for c in rows):
        state = "ready"
    elif all(c["met"] or c["kind"] == "signal" for c in rows):
        state = "signal"
    else:
        state = "waiting"
    return {"state": state, "conditions": rows, "left": left}
