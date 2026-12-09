"""close_gate — 닫기 관문. 이슈 파일 저장이 「끝난 메인 밑 살아 있는 가지」를 **새로** 만들면 저장 전에 막는다.

ISS-2026-11-27-issue-sticky-tracker · 본 구현 B · 헌법 §4 (2026-09-23 확정 규칙) 의 기계 검사.
어디에 거나 — PreToolUse(Edit|Write|MultiEdit) · 입구는 hooks/close_gate.py. 명령줄(Bash)로 바꾼 것은 이 관문이
못 본다 — 그 자리는 닫기 감시(lib/close_watch.py)가 「바뀐 뒤 같은 턴에 알리는」 것으로 메운다.

판정 = 「이 저장 전과 후의 위반 키를 비교해 **새로 생긴 것**만 막는다」 (lib/issue_links.violation_keys)
  · 메인 닫기          — 닫히는 이슈 밑(끝난 중간 가지도 지나)에 살아 있는 가지가 있다
  · 다시 열기 · 새로 걸기 — 살아 있게 되는 이슈의 parent 사슬에 끝난 이슈가 있다 (뚫림 1)
  · 메인 id 바꾸기      — 가지들이 없는 부모를 가리키게 된다 (뚫림 3)
  그리고 「부모 비우기」: 살아 있는 이슈의 parent 가 있다가 비는데(`none`·`없음` 포함 — 뚫림 2)
  `detached_from: <옛 부모ID> — <사유>` 가 없다 → 막는다 (헌법 §4 ② 「사유 한 줄」)
  ★이미 그런 상태인 파일을 고치는 것은 막지 않는다 — 바뀌는 순간만 본다(옛 위반 10건이 저장을 못 하게 되면 안 된다).

막혀도 빠져나갈 길이 늘 열려 있다 — 세 선택지가 전부 이 관문을 통과하는 편집이다. 그래서 기존 done_gate 의
「차단형은 복구 불능 위험」 기각 사유(막혀서 아무것도 못 함)에 걸리지 않는다. 그리고 **읽다가 무엇이든 실패하면
통과시킨다**(fail-open) — 관문 고장으로 이슈 저장이 막히는 것이 원 기각 사유였다. 방지턱이지 자물쇠가 아니다.

표준 라이브러리만 · python 3.9. 팀 공유본(pmcc-core)에도 같은 파일이 들어간다.
"""
from __future__ import annotations

import os
import sys

try:                                     # 패키지(lib.*) · 단독 실행 양쪽
    from lib import issue_links as il
except ImportError:                      # pragma: no cover
    import issue_links as il  # type: ignore

CHOICES = (
    "① 가지도 같이 끝낸다 — 아래 가지를 먼저 done·cancelled 로",
    "② 가지를 떼어 낸다 — 그 가지의 parent 를 비우고 `detached_from: <메인ID> — <사유>` 한 줄"
    "(흡수라면 discovered_in 에 메인ID)",
    "③ 메인을 끝내지 않는다 — status 를 그대로 둔다",
)
LIST_MAX = 8


def _who(r):
    via = (" · %s 밑" % r["via"][-1]) if r.get("via") else ""
    return "%s(%s%s)" % (r["id"], r["status"], via)


def close_message(main_id, live) -> str:
    rows = [_who(r) for r in live]
    return ("[닫기 관문 · %s] 아래에 살아 있는 가지 %d건이 있어 이 저장을 막았습니다(헌법 §4): %s\n셋 중 하나로 하십시오:\n  %s"
            % (main_id, len(live), il.brief(rows, LIST_MAX), "\n  ".join(CHOICES)))


def under_message(iid, closed_parent, reopening, live_parent=None) -> str:
    if live_parent:
        return ("[닫기 관문 · %s] 이 이슈가 걸릴 부모(%s)는 살아 있지만 그 위 메인(%s)이 이미 끝났습니다 — %s 도 끝난 메인 밑에 "
                "남은 상태라 그 밑에 가지를 늘리지 않게 저장을 막았습니다. 먼저 %s 를 다시 열거나, %s 를 떼어 내십시오"
                "(parent 를 비우고 `detached_from: %s — <사유>`)." % (iid, live_parent, closed_parent, live_parent,
                                                                closed_parent, live_parent, closed_parent))
    if reopening:
        return ("[닫기 관문 · %s] 이 가지를 다시 열면 이미 끝난 메인(%s) 밑에 살아 있는 가지가 됩니다 — 저장을 막았습니다. "
                "메인을 먼저 다시 열거나, 같은 저장에서 parent 를 비우고 `detached_from: %s — <사유>` 를 적으십시오."
                % (iid, closed_parent, closed_parent))
    return ("[닫기 관문 · %s] parent 가 이미 끝난 이슈(%s)를 가리킵니다 — 끝난 메인 밑 새 가지는 아무도 다시 보지 않아 "
            "저장을 막았습니다. 메인을 먼저 다시 열거나, parent 대신 discovered_in 에 %s 를 적으십시오(거기서 나왔지만 따로 가는 일)."
            % (iid, closed_parent, closed_parent))


def strand_message(rows) -> str:
    items = ["%s(옛 부모 %s)" % (iid, p) for iid, p in rows]
    return ("[닫기 관문] 이 저장으로 가지 %d건의 parent 가 사유 없이 끊깁니다 — 저장을 막았습니다: %s\n"
            "끊으려면 그 가지 머리말에 `detached_from: <옛 부모ID> — <사유>` 를 남기고 parent 를 비우십시오(헌법 §4 ②). "
            "메인 id 를 바꾸는 중이었다면 가지의 parent 도 새 id 로 함께 고치십시오."
            % (len(rows), il.brief(items, LIST_MAX)))


def generic_message(keys) -> str:
    rows = []
    for k in sorted(keys):
        kind, c, l = il.split_key(k)
        rows.append("%s 밑 %s" % (c, l) if kind == "under" else "%s(없는 부모를 가리킴)" % l)
    return ("[닫기 관문] 이 저장으로 끝난 메인 밑에 살아 있는 가지가 생겨 막았습니다(헌법 §4): %s\n  %s"
            % (il.brief(rows, LIST_MAX), "\n  ".join(CHOICES)))


# ─── 편집 흉내 ─────────────────────────────────────────────────
def simulate(payload, path):
    """훅 입력 → (옛 글|None, 새 글). 흉내를 못 내면 None(그 편집은 어차피 도구에서 실패한다)."""
    ti = payload.get("tool_input") or {}
    tool = str(payload.get("tool_name") or "")
    old = None
    if os.path.exists(path):
        with open(path, encoding="utf-8", errors="replace") as fh:
            old = fh.read()
    if tool == "Write":
        return old, str(ti.get("content") or "")
    if old is None:
        return None
    edits = ti.get("edits") if tool == "MultiEdit" else [ti]
    new = old
    for e in edits or []:
        if not isinstance(e, dict):
            return None
        o, n = str(e.get("old_string") or ""), str(e.get("new_string") or "")
        if not o or o not in new:
            return None
        new = new.replace(o, n) if e.get("replace_all") else new.replace(o, n, 1)
    return old, new


def _deny(msg):
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": msg}}


def judge(issues_dir, path, old_text, new_text, location="active"):
    """저장 전 글·후 글 → 막는 문장 또는 ""(통과). 디스크는 읽기만 한다."""
    rows = il.load_issues(issues_dir)
    before = il.build_index(rows)
    old = il.issue_from_text(old_text, path, location) if old_text is not None else None
    new = il.issue_from_text(new_text, path, location)
    after = il.build_index(rows, override=(path, new))

    # ① 부모 비우기 · 메인 id 바꾸기로 끊기는 가지 (사유 없는 것만)
    stranded = []
    if old is not None and before.parent.get(old["id"]) and not after.parent.get(new["id"]) \
            and not new["parent_raw"] and not il.is_closed(new["status"]) \
            and not il.reason_ok(new["detached_from"], before.parent[old["id"]]):
        stranded.append((new["id"], before.parent[old["id"]]))
    new_keys = il.violation_keys(after) - il.violation_keys(before)
    for k in sorted(new_keys):
        kind, _c, l = il.split_key(k)
        if kind == "dangling":
            p = before.parent.get(l) or (after.issues[l]["parent_raw"] or ["?"])[0]
            if not (old is not None and l == new["id"] and il.reason_ok(new["detached_from"], p)):
                stranded.append((l, p))
    if stranded:
        return strand_message(stranded)

    under = sorted(k for k in new_keys if k.startswith("under:"))
    if not under:
        return ""
    closing = il.is_closed(new["status"]) and (old is None or not il.is_closed(old["status"]))
    if closing and any(il.split_key(k)[1] == new["id"] for k in under):
        return close_message(new["id"], il.live_descendants(after, new["id"]))
    mine = [il.split_key(k)[1] for k in under if il.split_key(k)[2] == new["id"]]
    if mine:
        reopening = old is not None and il.is_closed(old["status"])
        nearest = (il.closed_ancestors(after, new["id"]) or mine)[0]      # 가까운 끝난 조상부터
        parent = after.parent.get(new["id"])
        live_parent = parent if parent and parent != nearest and after.live(parent) else None
        return under_message(new["id"], nearest, reopening, live_parent)
    return generic_message(under)


def decide(payload, root):
    """훅 판정 → 거절 JSON 또는 None(통과). 무엇이든 실패하면 None — 관문 고장이 저장을 막지 않게."""
    try:
        if not isinstance(payload, dict):
            return None
        ti = payload.get("tool_input") or {}
        path = str(ti.get("file_path") or "")
        if not path:
            return None
        if not os.path.isabs(path) and payload.get("cwd"):
            path = os.path.join(str(payload["cwd"]), path)
        lay = il.detect_layout(root)
        loc = il.issue_location(path, lay["issues_dir"])
        if loc is None:
            return None
        sim = simulate(payload, path)
        if sim is None:
            return None
        msg = judge(lay["issues_dir"], path, sim[0], sim[1], loc)
        return _deny(msg) if msg else None
    except Exception as e:  # noqa: BLE001 — fail-open: 관문이 고장 나도 저장은 막지 않는다
        try:
            sys.stderr.write("[닫기 관문] 판정 실패로 통과시킴: %s\n" % e)
        except Exception:  # noqa: BLE001
            pass
        return None
