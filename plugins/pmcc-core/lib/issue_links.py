"""issue_links — 이슈 머리말의 parent 를 읽어 「끝난 메인 밑에 살아 있는 가지」를 판정한다.

ISS-2026-11-27-issue-sticky-tracker · 본 구현 B. 헌법 §4 (2026-09-23 확정 규칙):
  「메인 이슈를 끝낼 때 살아 있는 서브 이슈가 있으면 ① 같이 끝낸다 ② 부모 관계를 끊는다(parent 를 비우고
   사유 한 줄) ③ 메인을 끝내지 않는다 — 「끝난 메인 밑에 도는 서브」를 남기지 않는다.」
닫기 관문(lib/close_gate.py)과 닫기 감시(lib/close_watch.py)가 **같은 판정**을 여기서 가져다 쓴다 —
두 벌이면 관문이 막는 것과 감시가 알리는 것이 어긋난다.

parent 의 뜻은 하나다 — 「계층」
  parent = 「이 이슈는 그 메인의 일부다. 메인이 끝나려면 이 이슈도 끝나거나 떼어져야 한다.」
  근거 셋: ⓐ 헌법 §4 관계 필드가 이미 `parent(계층) · discovered_in(발견 출처)` 로 갈라 적고 있다
  ⓑ 실물에서 parent 를 채운 64건 중 거꾸로(흡수한 앞 이슈를 parent 로) 쓴 것은 #8 한 건이다
     (scout run-20261129-222339) ⓒ 이슈 창(나무)도 parent 를 계층으로 그린다 — 뜻이 둘이면 나무가 뒤집힌다.
  그래서 「앞 이슈를 이어받음(흡수)」은 parent 가 아니라 discovered_in 에 적는다. 이미 parent 로 적힌 옛 모양은
  관문이 계층으로 읽어 앞 이슈 닫기를 막는다 — 그때는 가지를 떼어 내며(detached_from 사유) discovered_in 으로 옮긴다.

판정 키 (문자열 — 감시 기록에 그대로 남는다)
  under:<끝난 조상>><살아 있는 이슈>   — 살아 있는 이슈의 parent 사슬 위에 끝난 이슈가 있다(끝난 중간 가지도 지나 올라감)
  dangling:<살아 있는 이슈>          — parent 칸에 무엇이 적혔는데 그런 이슈가 없다(메인 id 를 바꾸거나 지운 뒤)
                                      · 단 `detached_from: … — <사유>` 가 있으면 아니다(끊긴 것을 사유와 함께 남긴 것)

읽기 규칙 (11/27 반증이 찾은 뚫림을 여기서 막는다)
  · status 는 첫 낱말만 소문자로 본다 — `done # 닫음` · `done (확정)` · `'DONE'` 도 done (뚫림 5)
  · parent 의 `none`·`없음`·`null`·`~`·`-`·빈칸은 「부모 없음」이다 — 그래서 parent 를 그 말로 바꾸는 것은
    「부모를 비움」이고 사유가 필요하다 (뚫림 2)
  · 파일 이름·폴더 이름의 대소문자를 가리지 않는다 — 맥은 `issues/iss-…md` 로도 같은 파일을 연다 (뚫림 4)
  · 블록 목록(`key:` 다음 줄 `  - x`)도 읽는다 — 관문은 너그럽게 읽어야 덜 샌다. 블록 꼴로 적힌 칸 이름은
    `block_keys` 에 남긴다(PMCC lib/frontmatter.py 는 그 꼴을 None 으로 읽는다)
  · 앞에 공백·탭이 있는 `key: value` 줄도 칸으로 읽는다 — 화면 해석기(lib/frontmatter.py)와 같은 읽기다
    (반증 2026-11-30 깨짐 A: ` status: done` 을 화면은 끝남으로, 관문·감시는 못 봤다).
    ★ 해석기는 둘이다(공유본에는 frontmatter.py 가 없어 이 파일이 혼자 돌아야 한다). 그래서 「같은 읽기」는
      시험(test_close_gate.IndentedStatusIsSeen)이 실제 이슈 전부를 두 해석기에 넣어 맞대 보는 것으로 지킨다.
      이 파일이 일부러 더 읽는 것(블록 목록 · `[a] # 메모` · BOM · CRLF)만 그 비교에서 뺀다

표준 라이브러리만 · python 3.9 에서 돈다(3.10+ 문법 금지) · 쓰기 0줄(읽기 전용).
팀 공유본(pmcc-core)에도 **같은 파일**이 들어간다 — 자료 구조 차이는 detect_layout() 하나가 흡수한다.
"""
from __future__ import annotations

import glob
import os
import re

CLOSED = ("done", "cancelled")
PREFIXES = ("ISS-", "MISC-")
#: parent 칸에서 「부모 없음」으로 읽는 말 (소문자 비교)
NULLISH = ("", "null", "none", "~", "-", "없음", "n/a", "na", "nil")

_WORD = re.compile(r"[A-Za-z_]+")
_LIST_WITH_NOTE = re.compile(r"^\[[^\]]*\]\s+#")
_SEP = " \t-—–:·()[]"


# ─── 값 읽기 ──────────────────────────────────────────────────
def norm_status(raw) -> str:
    """status 값 → 첫 낱말 소문자. `done # 닫음` → done · `'In_Review'` → in_review · 없음 → ''."""
    s = "" if raw is None else str(raw)
    s = s.split("#", 1)[0].strip().strip("\"'` ").strip()
    m = _WORD.match(s)
    return (m.group(0) if m else s).lower()


def is_closed(raw) -> bool:
    return norm_status(raw) in CLOSED


def _strip_quotes(s):
    s = s.strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in ("'", '"'):
        return s[1:-1]
    return s


def _value(raw):
    raw = raw.strip()
    if raw in ("", "null", "~", "None"):
        return None
    if raw.startswith("[") and (raw.endswith("]") or _LIST_WITH_NOTE.match(raw)):
        inner = raw[1:raw.index("]")].strip()
        return [_strip_quotes(x) for x in inner.split(",") if x.strip()] if inner else []
    return _strip_quotes(raw)


def parse_meta(text) -> dict:
    """머리말 → dict. 머리말이 없으면 {}. 블록 목록으로 적힌 칸 이름은 '__block_keys__' 에 적는다."""
    text = (text or "").replace("\r\n", "\n").lstrip("﻿")
    if not text.startswith("---"):
        return {}
    lines = text.split("\n")
    end = None
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            end = i
            break
    if end is None:
        return {}
    meta, last_key, block_keys = {}, None, []
    for ln in lines[1:end]:
        if not ln.strip() or ln.lstrip().startswith("#"):
            continue
        m = re.match(r"^\s+-\s+(.*)$", ln)
        if m and last_key is not None:
            cur = meta.get(last_key)
            if not isinstance(cur, list):
                cur = []
            cur.append(_strip_quotes(m.group(1)))
            meta[last_key] = cur
            if last_key not in block_keys:
                block_keys.append(last_key)
            continue
        # 앞 공백·탭이 있는 줄도 칸으로 읽는다 — 화면(lib/frontmatter.py)이 그렇게 읽는다.
        #   예전에는 건너뛰어 ` status: done` 이 화면에선 끝남 · 관문·감시에선 안 보임이었다(반증 2026-11-30 깨짐 A).
        #   같은 읽기인지는 시험 IndentedStatusIsSeen 이 실제 이슈 전부와 화면 해석기를 맞대 본다.
        if ":" not in ln:
            continue
        key, _, val = ln.partition(":")
        key = key.strip()
        if not key:
            continue
        meta[key] = _value(val)
        last_key = key
    if block_keys:
        meta["__block_keys__"] = block_keys
    return meta


def as_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, list):
        return [str(x).strip() for x in v if str(x).strip()]
    s = str(v).strip()
    return [s] if s else []


def first_token(v) -> str:
    parts = str(v or "").split()
    return parts[0].strip(",;") if parts else ""


def is_nullish(v) -> bool:
    return str(v or "").strip().strip("\"'").lower() in NULLISH


def resolve_ref(value, ids):
    """칸 값 → (대상ID|None, 판정). 판정: exact / trailing(첫 낱말이 실재) / missing / empty.
    실물에 「ISS-… (설명)」처럼 ID 뒤에 글이 붙은 값이 있다 — 첫 낱말로 한 번 더 찾는다."""
    v = str(value or "").strip()
    if is_nullish(v):
        return None, "empty"
    if v in ids:
        return v, "exact"
    f = first_token(v)
    if f and f in ids:
        return f, "trailing"
    return None, "missing"


def reason_ok(detached_from, old_parent) -> bool:
    """`detached_from: <옛 부모ID> — <사유>` 꼴인가. old_parent 가 None 이면 사유 글자만 본다."""
    df = str(detached_from or "").strip()
    if not df:
        return False
    if old_parent:
        if not df.lower().startswith(str(old_parent).lower()):
            return False
        rest = df[len(str(old_parent)):]
    else:
        rest = df[len(first_token(df)):] if first_token(df).upper().startswith(PREFIXES) else df
    return bool(rest.strip(_SEP))


# ─── 이슈 한 건 ───────────────────────────────────────────────
def is_issue_name(name) -> bool:
    n = str(name or "").upper()
    return n.endswith(".MD") and n.startswith(PREFIXES)


def issue_from_text(text, path="", location="active") -> dict:
    meta = parse_meta(text)
    stem = os.path.splitext(os.path.basename(path or ""))[0]
    iid = str(meta.get("id") or stem).strip()
    raw_parent = meta.get("parent")
    parents = [p for p in as_list(raw_parent) if not is_nullish(p)]
    return {
        "id": iid,
        "title": str(meta.get("title") or "").strip(),
        "status": norm_status(meta.get("status")) or "?",
        "parent_raw": parents,
        "discovered_in": as_list(meta.get("discovered_in")),
        "blocked_by": as_list(meta.get("blocked_by")),
        "ask_after": as_list(meta.get("ask_after")),
        "ask_what": str(meta.get("ask_what") or "").strip(),
        "detached_from": str(meta.get("detached_from") or "").strip(),
        "location": location,
        "path": path,
        "block_keys": list(meta.get("__block_keys__") or []),
    }


# ─── 자리 ─────────────────────────────────────────────────────
def detect_layout(root) -> dict:
    """뿌리 폴더 → {kind, root, issues_dir, state_dir, ledger}.
    팀 공유본은 .pmcc/config.json 이 표지(pm_config.is_pm_folder 와 같은 판정). PMCC 는 command-center/ 가 있다."""
    root = os.path.abspath(str(root or "."))
    issues = os.path.join(root, "issues")
    if os.path.exists(os.path.join(root, ".pmcc", "config.json")):
        sd = os.path.join(root, ".pmcc", "state")
        return {"kind": "team", "root": root, "issues_dir": issues, "state_dir": sd,
                "ledger": os.path.join(sd, "decisions_pending.json")}
    if os.path.isdir(os.path.join(root, "command-center")):
        sd = os.path.join(root, "command-center", "state")
        return {"kind": "pmcc", "root": root, "issues_dir": issues, "state_dir": sd,
                "ledger": os.path.join(sd, "decisions_pending.json")}
    return {"kind": "plain", "root": root, "issues_dir": issues,
            "state_dir": os.path.join(root, ".close_watch"), "ledger": None}


def _same(a, b) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


def issue_location(path, issues_dir):
    """이 경로가 이슈 파일이면 'active'|'archive'|'other', 아니면 None.
    폴더는 **같은 파일인가(samefile)**로 맞춘다 — 대소문자를 가리지 않는 맥에서 `Issues/` · `iss-…` 도 잡는다.
    candidates/ 와 `_` 로 시작하는 서식 견본은 이슈가 아니다."""
    p = os.path.abspath(str(path or ""))
    if not is_issue_name(os.path.basename(p)) or not os.path.isdir(issues_dir):
        return None
    d, parts = os.path.dirname(p), []
    for _ in range(8):
        if _same(d, issues_dir):
            if not parts:
                return "active"
            top = parts[-1].lower()
            if top == "candidates":
                return None
            return "archive" if top == "archive" else "other"
        parent = os.path.dirname(d)
        if parent == d:
            return None
        parts.append(os.path.basename(d))
        d = parent
    return None


# ─── 읽기 · 잇기 ──────────────────────────────────────────────
def load_issues(issues_dir) -> list:
    """issues 폴더(활성 + archive/** · ISS+MISC) → [(경로, 파일 식별자, issue)]. candidates/ 와 `_` 견본은 뺀다."""
    out = []
    for p in sorted(glob.glob(os.path.join(issues_dir, "**", "*.md"), recursive=True)):
        rel = os.path.relpath(p, issues_dir).split(os.sep)
        if rel[0].lower() == "candidates" or not is_issue_name(os.path.basename(p)):
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as fh:
                text = fh.read()
            st = os.stat(p)
        except OSError:
            continue
        loc = "active" if len(rel) == 1 else ("archive" if rel[0].lower() == "archive" else "other")
        out.append((p, (st.st_dev, st.st_ino), issue_from_text(text, p, loc)))
    return out


class Index(object):
    """issues{id: issue} · parent{id: 부모ID|None} · children{부모ID: [자식ID]} · duplicates."""

    def __init__(self):
        self.issues = {}
        self.parent = {}
        self.children = {}
        self.duplicates = []

    def live(self, iid) -> bool:
        it = self.issues.get(iid)
        return it is not None and not is_closed(it["status"])


def build_index(rows, override=None) -> Index:
    """load_issues() 결과 → Index. override=(경로, issue) 이면 **같은 파일**의 디스크 판을 그 issue 로 갈아 낀다
    (아직 저장 전인 편집 결과를 얹어 보는 자리 — 닫기 관문이 쓴다). 같은 ID 가 둘이면 활성 쪽이 정본."""
    idx = Index()
    o_key, o_issue = None, None
    if override is not None:
        o_path, o_issue = override
        try:
            st = os.stat(o_path)
            o_key = (st.st_dev, st.st_ino)
        except OSError:
            o_key = None
    for _p, key, it in rows:
        if o_key is not None and key == o_key:
            continue
        iid = it["id"]
        if iid in idx.issues:
            idx.duplicates.append(iid)
            if idx.issues[iid]["location"] == "active":
                continue
        idx.issues[iid] = it
    if o_issue is not None:
        idx.issues[o_issue["id"]] = o_issue
    ids = set(idx.issues)
    for iid, it in idx.issues.items():
        idx.parent[iid] = None
        for v in it["parent_raw"]:
            tgt, _how = resolve_ref(v, ids)
            if tgt and tgt != iid:
                idx.parent[iid] = tgt
                idx.children.setdefault(tgt, []).append(iid)
                break
    for k in idx.children:
        idx.children[k].sort()
    idx.duplicates = sorted(set(idx.duplicates))
    return idx


def live_descendants(idx, root_id) -> list:
    """root 아래(parent 를 따라 끝까지) 살아 있는 가지 → [{id, status, title, depth, via}].
    끝난 중간 가지도 **지나 내려간다** — A-1 이 끝나도 그 밑 A-1-2 는 남는다. 고리에도 멈춘다."""
    out, seen = [], {root_id}
    frontier = [(root_id, [])]
    while frontier:
        nxt = []
        for cur, via in frontier:
            for cid in idx.children.get(cur, []):
                if cid in seen:
                    continue
                seen.add(cid)
                it = idx.issues[cid]
                if not is_closed(it["status"]):
                    out.append({"id": cid, "status": it["status"], "title": it["title"],
                                "depth": len(via) + 1, "via": list(via)})
                nxt.append((cid, via + [cid]))
        frontier = nxt
    return out


def closed_ancestors(idx, iid) -> list:
    """iid 의 parent 사슬 위 끝난 이슈들(가까운 것부터). 고리에 멈춘다."""
    out, seen = [], {iid}
    cur = idx.parent.get(iid)
    while cur and cur not in seen and cur in idx.issues:
        seen.add(cur)
        if is_closed(idx.issues[cur]["status"]):
            out.append(cur)
        cur = idx.parent.get(cur)
    return out


def dangling(idx, iid) -> bool:
    """살아 있는 이슈의 parent 칸에 무엇이 적혔는데 그런 이슈가 없고, 끊은 사유도 없다."""
    it = idx.issues.get(iid)
    if it is None or is_closed(it["status"]) or not it["parent_raw"] or idx.parent.get(iid):
        return False
    return not reason_ok(it.get("detached_from"), None)


def violation_keys(idx) -> set:
    """지금 이슈 파일만으로 정해지는 위반 전부 — 기록 파일이 없어도 다시 계산된다(감시 결함 2 처방의 바탕)."""
    keys = set()
    for iid, it in idx.issues.items():
        if is_closed(it["status"]):
            continue
        for c in closed_ancestors(idx, iid):
            keys.add("under:%s>%s" % (c, iid))
        if dangling(idx, iid):
            keys.add("dangling:%s" % iid)
    return keys


def split_key(key):
    """판정 키 → (갈래, 끝난 조상|None, 살아 있는 이슈)."""
    kind, _, rest = str(key).partition(":")
    if kind == "under":
        c, _, l = rest.partition(">")
        return kind, c, l
    return kind, None, rest


def brief(ids, limit=5) -> str:
    seq = [str(x) for x in ids]
    text = ", ".join(seq[:limit])
    if len(seq) > limit:
        text += " … 외 %d건" % (len(seq) - limit)
    return text
