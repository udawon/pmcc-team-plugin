"""close_watch — 닫기 감시. 닫는 길이 무엇이든(명령줄·손 편집) 「끝난 메인 밑 살아 있는 가지」가 새로 생기면 알린다.

ISS-2026-11-27-issue-sticky-tracker · 본 구현 B. 닫기 관문(lib/close_gate.py)은 Edit/Write 를 **저장 전에** 막지만,
놓친 10건 중 9건은 2026-09-03 PM 이 **명령줄로** 메인을 몰아 닫은 경우였다(scout run-20261127-165852).
명령줄은 무엇을 바꿀지 미리 알 수 없어 저장 전에는 못 막는다. 그래서 이 감시는 「행동」이 아니라 **「상태」**를 본다.

★이 감시는 파일을 **고치지 않는다** — 알리기만 한다. 11/27 시안은 「되돌려 막음」이라 적고 파일을 그대로 둔 채
  「닫지 않았습니다」라고 말했다(반증 결함 1). 훅이 이슈 파일을 몰래 되쓰면 사용자·PM 의 동시 편집을 덮는 새 사고가
  생긴다 — 그래서 되돌리기 대신 **사실대로 말한다**: 「닫혔고 파일은 그대로다 — 셋 중 하나로 바로잡으라」.

무엇을 위반으로 보나 — lib/issue_links.violation_keys (닫기 관문과 같은 함수)
  under:<끝난 조상>><살아 있는 이슈> · dangling:<살아 있는 이슈>  — **지금 이슈 파일만으로 다시 계산된다**
  그리고 orphan:<이슈><<옛 부모>  — 살아 있는 이슈의 parent 가 있다가 사유 없이 비었다(이것만 기억이 필요하다)

기록 파일(close_watch.json — 이 감시만 읽는 셀프 메모)이 하는 일은 셋뿐이다
  legacy   — 처음부터 있던 위반(예전 것). **명시 명령(--accept-legacy)으로만 늘고**, 풀리면 저절로 줄어든다
  parents  — 직전에 본 각 이슈의 부모(「부모 비우기」를 알아보는 데만 쓴다)
  notified — 이미 알린 위반(같은 위반을 명령마다 다시 붙이지 않으려고)
  ★기록이 깨지거나 지워지면 **조용해지지 않고 시끄러워진다**(반증 결함 2 처방): 위반은 이슈 파일에서 다시 계산되고,
    예전 것 목록이 없으니 전부 새 것으로 보이며, 깨졌다·없어졌다는 사실을 안내문에 적는다. 기록 폴더에 못 써도
    위반은 먼저 계산해 알린다(저장 실패는 덧붙여 말한다).
  ★한계 — 「부모 비우기」 기억은 **되찾지 못한다**: 부모를 비운 이슈 파일은 처음부터 부모가 없던 파일과 글자까지
    같아서, 이슈 파일만으로는 원리상 구별할 수 없다. 그래서 기록이 깨지거나 지워지면 붙들고 있던 그 위반은 풀린다 —
    대신 **「그 전에 비운 부모는 이번에는 알 수 없다」를 한 번 말한다**(반증 2026-11-30 어긋남 2. 처음 켤 때도 한 번 나온다
    — 처음 켠 것과 지운 것을 구별할 길이 없다). 말하지 않는 두 경우: 기록 저장에 실패한 회차(저장 실패 안내가 대신 말한다)
    · Stop 회차에 보여 줄 위반이 없을 때(기록은 만들고, 안내는 기록에 note_owed 로 남겨 다음 명령 회차가 말한다).
  ★잠금 — 기록 읽기·쓰기만 잠그고, LOCK_WAIT 초 안에 못 얻으면 그 회차를 건너뛴다(막지 않음 · 반증 2026-11-30 깨짐 2).

어디에 거나 (입구 hooks/close_watch.py)
  PostToolUse(Bash) — **새로 생긴 위반만** 한 번 알린다(짧게). 이미 알린 것은 명령마다 다시 붙이지 않는다
                      (11/27 시안: 위반 1건이면 무관한 명령마다 896자가 붙었다 — 하위 담당 명령에도 붙는다)
  Stop              — 아직 안 풀린 새 위반이 있으면 턴 끝에서 한 번 막는다. 같은 턴 두 번째(stop_hook_active)는 조용히 보낸다
                      (사용자 화면에 기계 글을 띄우지 않는다 — 다음 턴 끝에서 다시 한 번 막는다)

표준 라이브러리만 · python 3.9. 팀 공유본(pmcc-core)에도 같은 파일이 들어간다(기록 자리는 detect_layout 이 정한다).
"""
from __future__ import annotations

import datetime as _dt
import errno
import json
import os
import sys
import tempfile
import time

try:
    from lib import issue_links as il
except ImportError:                      # pragma: no cover
    import issue_links as il  # type: ignore

try:
    import fcntl
except ImportError:  # pragma: no cover
    fcntl = None

STATE_NAME = "close_watch.json"
STATE_ENV = "PMCC_CLOSE_WATCH_STATE"
FORMAT = 2
LIST_MAX = 5
#: 잠금을 기다리는 최대 시간(초). 평소 잠금을 쥐는 시간은 기록 읽기·쓰기뿐이라 수십 ms 다(이슈 읽기는 잠금 밖).
#: 이 안에 못 얻으면 그 회차를 건너뛴다 — 막지 않는다. 건너뛴 위반은 이슈 파일에 그대로 있어 다음 회차가 알린다.
LOCK_WAIT = 0.5
FIX = ("바로잡기(헌법 §4): ① 가지도 닫기 ② 가지 parent 를 비우고 `detached_from: <메인ID> — <사유>` "
       "③ 메인 status 를 되돌리기")


def default_state_path(root) -> str:
    env = (os.environ.get(STATE_ENV) or "").strip()
    if env:
        return os.path.expanduser(env)
    return os.path.join(il.detect_layout(root)["state_dir"], STATE_NAME)


# ─── 기록 ─────────────────────────────────────────────────────
def _load(path):
    """→ (기록|None, 문제). 문제: None · 'missing' · 'broken'."""
    try:
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
    except FileNotFoundError:
        return None, "missing"
    except Exception:  # noqa: BLE001
        return None, "broken"
    if not isinstance(data, dict) or data.get("format") != FORMAT \
            or not isinstance(data.get("legacy"), list) or not isinstance(data.get("parents"), dict) \
            or not isinstance(data.get("notified"), list):
        return None, "broken"
    return data, None


def _save(path, legacy, parents, notified, note_owed=False):
    """→ 오류 문장 또는 ""(성공). 반쯤 쓴 기록을 남기지 않는다(임시 파일 → 이름 바꾸기).
    note_owed — 「기록이 새로 만들어졌다」 안내를 아직 못 보여 줬다(Stop 회차). 다음 회차가 보여 주고 지운다."""
    try:
        d = os.path.dirname(path)
        os.makedirs(d, exist_ok=True)
        rec = {"format": FORMAT, "at": _dt.datetime.now().isoformat(timespec="seconds"),
               "legacy": sorted(legacy), "parents": parents, "notified": sorted(notified)}
        if note_owed:
            rec["note_owed"] = True
        body = json.dumps(rec, ensure_ascii=False, sort_keys=True)
        fd, tmp = tempfile.mkstemp(dir=d, prefix=".close_watch.")
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(body)
            os.replace(tmp, path)
        finally:
            if os.path.exists(tmp):
                os.unlink(tmp)
        return ""
    except Exception as e:  # noqa: BLE001
        return "%s: %s" % (type(e).__name__, e)


class LockBusy(RuntimeError):
    """다른 프로세스가 기록 잠금을 쥐고 있어 정해진 시간 안에 못 얻었다 — 이번 회차는 건너뛴다."""


class _Lock(object):
    """두 세션이 동시에 돌아도 기록 한쪽이 사라지지 않게. 잠금 파일을 못 만들면(폴더에 못 씀) 잠금 없이 간다.

    ★ 기다림에 끝이 있다(반증 2026-11-30 깨짐 2): 예전엔 시간 제한 없이 기다려, 잠금을 쥔 프로세스가 멈추면
      **모든 세션의 명령 뒤 훅이 끝나지 않았다**. 이제 `wait` 초 안에 못 얻으면 LockBusy 를 던진다 —
      훅 쪽(hook_output)은 그것을 받아 그 회차를 조용히 건너뛴다(막지 않음)."""

    def __init__(self, path, wait=None):
        self.p, self.fh = path + ".lock", None
        self.wait = LOCK_WAIT if wait is None else max(0.0, float(wait))

    def __enter__(self):
        if fcntl is None:
            return self
        try:
            os.makedirs(os.path.dirname(self.p), exist_ok=True)
            self.fh = open(self.p, "a+")
        except OSError:
            self.fh = None
            return self
        deadline = time.monotonic() + self.wait
        while True:
            try:
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                return self
            except OSError as e:
                if e.errno not in (errno.EWOULDBLOCK, errno.EAGAIN, errno.EACCES):
                    self.fh.close()                  # 잠금 자체를 못 쓰는 파일 시스템 → 예전처럼 잠금 없이 간다
                    self.fh = None
                    return self
            if time.monotonic() >= deadline:
                self.fh.close()
                self.fh = None
                raise LockBusy("감시 기록 잠금을 %.1f초 안에 못 얻었습니다(%s · 다른 세션이 쥐고 있음)"
                               % (self.wait, self.p))
            time.sleep(0.02)

    def __exit__(self, *exc):
        if self.fh is not None:
            try:
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
            finally:
                self.fh.close()
        return False


# ─── 판정 ─────────────────────────────────────────────────────
def check(root, state_path=None, lock_wait=None, can_show_notes=True) -> dict:
    """→ {active, fresh, keys, notes, legacy}. active = 예전 것을 뺀 지금 위반 키 · fresh = 그중 아직 안 알린 것.
    잠금을 `lock_wait` 초(기본 LOCK_WAIT) 안에 못 얻으면 LockBusy — 부르는 쪽이 그 회차를 건너뛴다.
    can_show_notes=False — 이 회차는 안내문을 보여 줄 자리가 없다(Stop 은 위반이 있을 때만 말한다). 그때 기록이
    없거나 깨져서 새로 만들면, 「새로 만들었다」 안내를 기록에 **빚(note_owed)으로 남겨** 다음 회차가 보여 준다.
    기록(부모 기억)은 그 회차에 바로 만든다 — 미루면 그다음 명령이 비운 부모를 못 잡는다."""
    lay = il.detect_layout(root)
    path = state_path or default_state_path(root)
    idx = il.build_index(il.load_issues(lay["issues_dir"]))
    keys = il.violation_keys(idx)
    parents_now = {iid: (idx.parent.get(iid) or "") for iid in idx.issues}
    with _Lock(path, lock_wait):
        st, problem = _load(path)
        notes = []
        if st is None:
            legacy, prev_parents, notified = set(), None, set()
            if problem == "broken":
                notes.append("감시 기록 파일이 깨져 있어 새로 떴습니다(%s) — 예전 것 목록이 없어져 지금 위반을 전부 새 것으로 "
                             "보여 드립니다. 「부모 비우기」 검사는 이번 한 번 건너뜁니다." % path)
            elif keys:
                notes.append("감시 기록 파일이 없습니다(%s · 처음 켰거나 지워짐) — 지금 위반을 전부 보여 드립니다. "
                             "예전부터 있던 것이면 `python3 <lib>/close_watch.py --accept-legacy` 로 받아들이십시오." % path)
        else:
            legacy = set(st["legacy"]) & keys
            prev_parents = st["parents"]
            notified = set(st["notified"])
        missing = st is None and problem == "missing"
        owed = st is None or st.get("note_owed") is True      # 「기록을 새로 만들었다」를 말해야 하는 회차
        orphans = []
        if prev_parents is not None:
            for iid, it in idx.issues.items():
                if il.is_closed(it["status"]) or it["parent_raw"] or parents_now.get(iid):
                    continue
                p = prev_parents.get(iid) or ""
                if p and not il.reason_ok(it.get("detached_from"), p):
                    orphans.append("orphan:%s<%s" % (iid, p))
        keep_parents = dict(parents_now)
        for o in orphans:                            # 풀릴 때까지 붙든다 — 옛 부모를 기억에 남겨 둔다
            iid, _, p = o[len("orphan:"):].partition("<")
            keep_parents[iid] = p
        active = (keys - legacy) | set(orphans)
        fresh = active - notified
        shows = can_show_notes or bool(active)         # Stop 은 위반이 있을 때만 안내문까지 보여 준다
        owed_after = owed and not shows
        unchanged = st is not None and set(st["legacy"]) == legacy and st["parents"] == keep_parents \
            and set(st["notified"]) == active and (st.get("note_owed") is True) == owed_after
        err = "" if unchanged else _save(path, legacy, keep_parents, active, owed_after)   # 바뀐 것이 없으면 안 쓴다
    if err:
        notes.append("감시 기록을 저장하지 못했습니다(%s · %s) — 다음 명령에서 같은 안내가 다시 나올 수 있습니다." % (path, err))
    elif owed and shows and not (st is None and problem == "broken"):
        # 반증 2026-11-30 어긋남 2 — 기록을 지우면 붙들고 있던 「사유 없이 부모 비움」이 안내 없이 사라졌다.
        #   그 기억은 이슈 파일만으로는 되찾을 수 없다(부모를 비운 파일은 처음부터 부모가 없던 파일과 글자까지 같다).
        #   그래서 되찾는 대신 **기록이 사라졌다는 사실을 한 번 말한다**. 처음 켤 때도 한 번 나온다(둘을 구별할 길이 없다).
        #   저장에 실패한 회차에는 안 붙인다 — 그때는 기록이 매번 「없음」이라 명령마다 붙게 된다(위 저장 실패 안내가 대신 말한다).
        #   깨진 기록은 위 「깨져 있어 새로 떴습니다」 안내가 같은 말을 한다 — 그 회차엔 겹쳐 붙이지 않는다.
        if not (missing and keys):                  # 없음+위반이면 위 「기록 파일이 없습니다」 안내가 이미 경로를 말했다
            notes.append("감시 기록 파일이 없거나 깨져 새로 만들었습니다(%s · 처음 켰거나 지워짐)." % path)
        notes.append(ORPHAN_LOST)
    return {"active": sorted(active), "fresh": sorted(fresh), "keys": sorted(keys),
            "notes": notes, "legacy": sorted(legacy), "index": idx}


def accept_legacy(root, state_path=None, lock_wait=None) -> int:
    """지금 위반 전부를 「예전 것」으로 받아들인다 — 사용자·PM 이 명시로 부르는 자리(조용히 부르지 않는다)."""
    lay = il.detect_layout(root)
    path = state_path or default_state_path(root)
    idx = il.build_index(il.load_issues(lay["issues_dir"]))
    keys = il.violation_keys(idx)
    parents = {iid: (idx.parent.get(iid) or "") for iid in idx.issues}
    with _Lock(path, lock_wait):                   # 못 얻으면 LockBusy — 명시 명령이라 크게 실패한다
        err = _save(path, keys, parents, set())
    if err:
        raise RuntimeError("감시 기록을 저장하지 못했습니다: " + err)
    return len(keys)


# ─── 안내문 ───────────────────────────────────────────────────
def _lines(keys, idx):
    """판정 키 → 사람 줄. under 는 살아 있는 이슈마다 가장 위 끝난 조상 밑으로 묶는다."""
    top, other = {}, []
    for k in keys:
        if k.startswith("orphan:"):
            iid, _, p = k[len("orphan:"):].partition("<")
            other.append("· %s: parent(%s)가 사유 없이 비었습니다 → `detached_from: %s — <사유>` 를 적거나 parent 를 되돌리기"
                         % (iid, p, p))
            continue
        kind, c, l = il.split_key(k)
        if kind == "dangling":
            raw = (idx.issues.get(l, {}).get("parent_raw") or ["?"])[0]
            other.append("· %s: parent(%s)인 이슈가 없습니다(메인 id 를 바꾸거나 지움) → parent 를 고치거나 "
                         "`detached_from: %s — <사유>`" % (l, raw, raw))
            continue
        cur = top.get(l)
        anc = il.closed_ancestors(idx, l)
        rank = anc.index(c) if c in anc else -1
        if cur is None or rank > cur[1]:
            top[l] = (c, rank)
    groups = {}
    for l, (c, _r) in top.items():
        groups.setdefault(c, []).append(l)
    out = []
    for c in sorted(groups):
        st = idx.issues.get(c, {}).get("status", "?")
        out.append("· %s(%s) 밑: %s" % (c, st, il.brief(sorted(groups[c]), LIST_MAX)))
    return out + other


def render(keys, res, head) -> str:
    idx = res["index"]
    lines = [head] + _lines(keys, idx)
    rest = len(set(res["active"]) - set(keys))
    if rest:
        lines.append("· 그 밖에 이미 알린 위반 %d건이 아직 그대로입니다" % rest)
    if keys:
        lines.append(FIX)
    lines.extend(res["notes"])
    return "\n".join(lines)


ORPHAN_LOST = ("기록이 새로 만들어지기 전에 사유 없이 비운 parent(「부모 비우기」)는 알 수 없습니다 — 이슈 파일에는 "
               "흔적이 남지 않습니다.")
HEAD_NEW = "[닫기 감시] 끝난 메인 밑에 살아 있는 가지가 생겼습니다 — 파일은 그대로입니다(감시는 고치지 않습니다)."
HEAD_STOP = "[닫기 감시] 턴을 끝내기 전에 — 끝난 메인 밑에 살아 있는 가지가 아직 그대로입니다(파일은 닫힌 채)."
HEAD_NOTE = "[닫기 감시] 기록 안내"


def hook_output(payload, root, state_path=None):
    """훅 입력 → 출력 JSON 또는 None. 무엇이든 실패하면 None(감시 고장이 작업을 막지 않게)."""
    payload = payload if isinstance(payload, dict) else {}
    event = str(payload.get("hook_event_name") or "PostToolUse")
    try:
        res = check(root, state_path, can_show_notes=(event != "Stop"))
    except LockBusy as e:                            # 다른 세션이 기록을 쥐고 있다 → 이 회차를 건너뛴다(막지 않음)
        try:
            sys.stderr.write("[닫기 감시] 이번 회차를 건너뜁니다: %s\n" % e)
        except Exception:  # noqa: BLE001
            pass
        return None
    except Exception as e:  # noqa: BLE001
        try:
            sys.stderr.write("[닫기 감시] 판정 실패로 넘어감: %s\n" % e)
        except Exception:  # noqa: BLE001
            pass
        return None
    if event == "Stop":
        if not res["active"] or payload.get("stop_hook_active"):
            return None
        return {"decision": "block", "reason": render(res["active"], dict(res, active=res["active"]), HEAD_STOP)}
    if not res["fresh"] and not res["notes"]:
        return None
    head = HEAD_NEW if res["fresh"] else HEAD_NOTE
    return {"decision": "block", "reason": render(res["fresh"], res, head)}


def main(argv=None):
    """명령줄: `--accept-legacy` (지금 위반을 예전 것으로) · `--show` (지금 판정만 찍기 · 기록은 갱신한다)."""
    argv = list(sys.argv[1:] if argv is None else argv)
    root = os.environ.get("PMCC_ROOT") or os.environ.get("CLAUDE_PROJECT_DIR") or os.getcwd()
    if "--accept-legacy" in argv:
        try:
            n = accept_legacy(root)
        except LockBusy as e:
            sys.stderr.write("받아들이지 못했습니다 — %s. 잠시 뒤 다시 실행하십시오.\n" % e)
            return 1
        print("예전 위반 %d건을 받아들였습니다 — %s" % (n, default_state_path(root)))
        return 0
    try:
        res = check(root)
    except LockBusy as e:
        sys.stderr.write("판정하지 못했습니다 — %s\n" % e)
        return 1
    print(json.dumps({k: res[k] for k in ("active", "fresh", "keys", "legacy", "notes")},
                     ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
