"""recommendation_log — 추천안↔사용자 선택 채점 장부 (판독·채점 규칙·적재).

ISS-2026-08-25-secondme-proxy-roadmap · 설계 정본 docs/ai-discussions/20260825-secondme-proxy-roadmap.md §3-A

왜 있나 (실측 2026-08-25)
------------------------
설계(제안서 §8-5)는 "추천↔실제 선택 일치율 **자동** 축적 + 가역성·영역 분류"를 요구했는데
실물은 **손기록 16줄**이었다 — 6일째 기입 공백 · 가역성·영역 0건 · 해결된 결정 23건 중
15건 무기록. 그래서 "어느 영역에서 얼마나 맞았나"를 셀 수 없었고, 대행을 열지 말지
판단할 자(척도)가 없었다. 이 모듈이 그 손기록을 대신한다.

이 모듈이 하는 일은 셋뿐이다: **채점 규칙** · **한 줄 적재** · **판독(옛 줄 흡수)**.
집계는 하지 않는다 — 집계는 숫자 창구(lib/number_desk.recommendation_board)의 몫이다
(헌법 §1-2 ② 일회용 집계 금지: 세는 자리는 하나여야 한다).

새 줄의 스키마 — **이것이 정본이다** (jsonl 은 주석을 달 수 없어 여기 적는다)
--------------------------------------------------------------------------
    {"at":            "2026-08-26 14:03",     # 채점 시각 (분까지)
     "id":            "DEC-20260825-26",      # 결정 원장 항목 ID (옛 손기록 줄에는 없다)
     "issue":         "ISS-2026-08-25-…",     # 일감 (모르면 "")
     "decision":      "무엇을 정하는 자리였나 — 질문 1줄",
     "recommended":   "PM 추천안",            # 없었으면 ""
     "chosen":        "사용자 선택",            # 안 적혔으면 ""
     "match":         true | false | null,    # null = 아직 못 가림 (지어내지 않는다)
     "match_basis":   "무엇으로 가렸나",
     "reversibility": "가역" | "비가역" | "모름",
     "domain":        "영역 이름",            # 모르면 ""
     "rec_shown":     true | false | null,    # 추천을 사용자께 먼저 보였나 — 봉인이면 false,
                                              # 등록 때 추천이 없었으면 null(모름)
     "practice_pick":       "second-me 연습 추천",   # 없었으면 ""
     "practice_confidence": "높음|중간|낮음",        # 없었으면 ""
     "practice_match":      true | false | null,     # PM 과 **같은 잣대**로 채점(score_practice)
     "practice_basis":      "무엇으로 가렸나"}
  ★연습 추천 칸 넷과 `rec_shown` 은 2026-09-29 에 더했다(ISS-2026-09-29-codex-cross-review ·
    사용자 담당 만들기 인터뷰 Q1-2·Q2). 그 전 줄에는 없고 `normalize()` 가 빈 값으로 흡수한다.

키 이름은 **장부의 최신 실물 줄(2026-08-26 11:10)** 을 그대로 잇는다 — `recommended`·
`chosen`·`match` 는 그 줄의 이름이고, 거기에 `id`·`issue`·`match_basis` 를 더했다.
결정 원장 쪽 칸 이름은 `recommendation`(추천안)이라 한 글자 다르다: 원장은 「여쭐 때 적는
칸」이고 장부는 「채점 결과 줄」이라 각자의 정본이 다르다. **두 이름을 잇는 자리는
`normalize()` 하나뿐이다.**

옛 줄 2종은 **읽을 때 흡수**한다 (파일을 고쳐 쓰지 않는다 — 기록은 지우지도 바꾸지도 않는다)
  · 1형 (2026-08-11~12): 소유자 장부에만 있는 옛 형식 — pmcc-core 는 읽지 않는다
  · 2형 (2026-08-17~26): `recommended` · `chosen` (+ 마지막 줄에 `reversibility`·`domain`)

채점이 **지어내지 않는다**는 것이 이 모듈의 제1 계약
----------------------------------------------------
추천안과 선택 문장이 다르고 선택지 목록으로도 못 가리면 `match` 는 **null** 이다.
여기서 True/False 를 추측하면 일치율 전체가 거짓이 되고, 그 거짓 위에서 대행 개방을
결정하게 된다. 못 가린 줄은 창구가 「미판정」으로 따로 세어 화면에 남긴다.

주의: 시스템 python3 = 3.9 — 3.10+ 전용 문법 금지.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 새 줄의 키 — 이 집합이 흔들리면 집계가 또 갈라진다(시험이 잠근다).
LINE_KEYS = ("at", "id", "issue", "decision", "recommended", "chosen",
             "match", "match_basis", "reversibility", "domain",
             "rec_shown", "practice_pick", "practice_confidence", "practice_match",
             "practice_basis")

# ── 가역성 (헌법 §2 · canon 제3조 — 비가역 대행은 영구 금지) ──
REV_YES = "가역"
REV_NO = "비가역"
REV_UNKNOWN = "모름"
REVERSIBILITIES = (REV_YES, REV_NO, REV_UNKNOWN)

# ── 개방 게이트 기본값 (설계 §3-C · 사용자 조정 가능) ──
# 90%/15건은 "불일치 1~2건까지만 허용"하는 보수적 출발값이다. 낮추면 빨리 열리지만
# 오판 대행이 섞이고, 높이면 병목 완화가 늦다 — 그 교환을 사용자가 조정한다.
GATE_MIN_SAMPLES = 15
GATE_MIN_RATE = 0.90

DOMAIN_NONE = "(영역 없음)"          # 영역이 안 적힌 표본을 조용히 버리지 않는다

_RECOMMEND_RE = re.compile(r"^\s*추천\s*[:：]")
_SPACE_RE = re.compile(r"\s+")


def path(root: str = None) -> str:
    """장부 파일 자리. 환경변수 덮어쓰기가 우선한다(시험이 실 장부를 못 만지게)."""
    env = (os.environ.get("PMCC_RECOMMENDATION_LOG") or "").strip()
    if env:
        return os.path.expanduser(env)
    base = str(root or "").strip() or (os.environ.get("PMCC_ROOT") or "").strip() or ROOT
    return os.path.join(base, ".pmcc", "state", "recommendation_log.jsonl")  # pmcc-core: second-me 밖


# ─── 값 다듬기 ───────────────────────────────────────────────────
def norm_reversibility(value) -> str:
    """가역성 한 낱말로 — 옛 자유 문장("가역(설계·구현 — 되돌릴 수 있음)")도 흡수한다.

    ★'비가역' 안에 '가역'이 들어 있다. 순서를 뒤집으면 정반대로 센다(시험이 잠근다).
    """
    s = _SPACE_RE.sub("", str(value or ""))
    if not s:
        return REV_UNKNOWN
    if s.startswith(REV_NO) or REV_NO in s:
        return REV_NO
    if s.startswith(REV_YES) or REV_YES in s:
        return REV_YES
    return REV_UNKNOWN


def _one_line(text) -> str:
    return _SPACE_RE.sub(" ", str(text or "")).strip()


def _key(text) -> str:
    """대조용 열쇠 — 「추천:」 접두와 공백을 걷어낸 알맹이."""
    s = _RECOMMEND_RE.sub("", str(text or ""))
    return _SPACE_RE.sub("", s).strip().strip("\"'“”‘’.,·")


def choice_key(text) -> str:
    """대조용 열쇠(공개 이름) — 다른 모듈이 「같은 선택지인가」를 **이 규칙 하나로** 가리게."""
    return _key(text)


# ─── 채점 규칙 ───────────────────────────────────────────────────
WHY_NO_REC = "추천안이 없어 채점 대상이 아닙니다"
WHY_NO_CHOICE = "사용자 선택이 적히지 않아 아직 채점하지 못했습니다"
WHY_SAME = "추천안과 고르신 문장이 같습니다"
WHY_OPTION_HIT = "선택지 대조 — 추천안을 고르셨습니다"
WHY_OPTION_MISS = "선택지 대조 — 추천안이 아닌 안을 고르셨습니다"
WHY_UNDECIDED = ("문장이 달라 기계가 가릴 수 없습니다 — 일치 여부를 함께 적어 주세요"
                 " (--match yes|no)")
WHY_OVERRIDE = "PM 이 일치 여부를 직접 밝힘"


def score(recommendation, chosen, options=None, override=None):
    """(일치 여부, 무엇으로 가렸나) — 일치 여부는 True · False · **None(못 가림)**.

    판정 순서와 그 이유:
      ① PM 이 직접 밝혔으면 그대로 (사람의 판단이 기계 대조보다 앞선다)
      ② 추천안이 없으면 채점 대상이 아니다 (추천 없이 여쭌 개방형 질문)
      ③ 선택이 안 적혔으면 아직 못 잰 것이다 (0점이 아니라 미측정)
      ④ 문장이 같으면 일치
      ⑤ 선택지 목록이 있으면 라벨 대조 — 여기까지가 **확정적**인 판정이다
      ⑥ 그 밖에는 **못 가림**. 여기서 추측하면 일치율이 거짓이 된다

    ★⑤ 를 '포함 관계'로 넓히지 않는 이유: "가안 말고 나안" 이 "가안" 을 품는다.
      부정문을 일치로 세는 순간 채점기는 조용히 틀린 값을 쌓는다.
    """
    if override is not None:
        return (True if override else False), WHY_OVERRIDE
    rec, cho = _key(recommendation), _key(chosen)
    if not rec:
        return None, WHY_NO_REC
    if not cho:
        return None, WHY_NO_CHOICE
    if rec == cho:
        return True, WHY_SAME
    labels = [o for o in (options or []) if isinstance(o, str) and o.strip()]
    for o in labels:
        if _key(o) == cho:
            return (True, WHY_OPTION_HIT) if _RECOMMEND_RE.match(o) or _key(o) == rec \
                else (False, WHY_OPTION_MISS)
    return None, WHY_UNDECIDED


def score_practice(pick, chosen, options=None, override=None):
    """second-me 연습 추천 채점 — **PM 과 같은 함수(`score`)** 를 부른다. 잣대를 두 벌 두지 않는다.

    단 하나를 걷어낸다: 선택지의 「추천:」 표시. 그 표시는 **PM 의** 추천안을 가리킨다.
    `score()` 의 ⑤ 는 「추천: 가안」을 고르셨으면 일치로 세는데, 그대로 부르면 second-me 가
    나안을 골랐어도 사용자가 가안을 고르신 순간 second-me 까지 맞힌 것으로 센다
    (시험 test_the_pm_recommend_label_does_not_count_for_second_me 가 그 자리를 잠근다).
    표시만 걷으면 나머지 판정 — 같은 문장이면 일치 · 다른 선택지를 고르셨으면 불일치 ·
    그 밖에는 못 가림 · 직접 밝힌 값이 앞선다 — 은 PM 과 글자 하나 다르지 않다.
    """
    plain = [_RECOMMEND_RE.sub("", o).strip() if isinstance(o, str) else o
             for o in (options or [])]
    return score(pick, chosen, options=plain, override=override)


# ─── 한 줄 만들기·적재 ───────────────────────────────────────────
def make_line(decision_id="", issue="", decision="", recommended="", chosen="",
              match=None, basis="", reversibility="", domain="", now=None,
              rec_shown=None, practice_pick="", practice_confidence="", practice_match=None,
              practice_basis="") -> dict:
    """새 줄 하나 — 키 집합은 LINE_KEYS 로 고정된다(스키마 혼재를 여기서 끝낸다)."""
    now = now or _dt.datetime.now()
    return {
        "at": now.strftime("%Y-%m-%d %H:%M"),
        "id": _one_line(decision_id),
        "issue": _one_line(issue),
        "decision": _one_line(decision),
        "recommended": _one_line(recommended),
        "chosen": _one_line(chosen),
        "match": match if isinstance(match, bool) else None,
        "match_basis": _one_line(basis),
        "reversibility": norm_reversibility(reversibility),
        "domain": _one_line(domain),
        "rec_shown": rec_shown if isinstance(rec_shown, bool) else None,
        "practice_pick": _one_line(practice_pick),
        "practice_confidence": _one_line(practice_confidence),
        "practice_match": practice_match if isinstance(practice_match, bool) else None,
        "practice_basis": _one_line(practice_basis),
    }


def append(line: dict, log_path: str = None, root: str = None) -> str:
    """줄 하나를 이어 쓴다 — 실패는 삼키지 않고 OSError 로 올린다.

    이어 쓰기(append)라서 옛 줄을 다시 쓰지 않는다. 손기록 16줄은 그대로 남는다.
    """
    p = log_path or path(root)
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    body = json.dumps({k: line.get(k) for k in LINE_KEYS}, ensure_ascii=False)
    with open(p, "a", encoding="utf-8") as fh:
        fh.write(body + "\n")
    try:
        os.chmod(p, 0o600)          # 개인 판단 기록 옆자리 — 권한을 넓히지 않는다
    except OSError:
        pass
    return p


# ─── 판독 — 옛 2종 스키마를 여기서만 흡수한다 ────────────────────
_REC_KEYS = ("recommended", "recommendation", "pm_recommendation")
_CHO_KEYS = ("chosen", "choice")  # pmcc-core: 소유자 옛 1형 줄의 열쇠는 뺐다 — 공유본엔 그 줄이 없다


def _first(obj, keys) -> str:
    for k in keys:
        if obj.get(k) not in (None, ""):
            return _one_line(obj.get(k))
    return ""


def normalize(obj):
    """장부 줄 하나 → 표본 dict. 흡수할 것이 하나도 없으면 None(못 읽은 줄로 센다)."""
    if not isinstance(obj, dict):
        return None
    decision = _one_line(obj.get("decision") or obj.get("question") or "")
    rec = _first(obj, _REC_KEYS)
    cho = _first(obj, _CHO_KEYS)
    did = _one_line(obj.get("id"))
    if not (decision or rec or cho or did):
        return None
    m = obj.get("match")
    shown = obj.get("rec_shown")
    pm_ = obj.get("practice_match")
    return {
        "at": _one_line(obj.get("at")),
        "id": did,
        "issue": _one_line(obj.get("issue")),
        "decision": decision,
        "recommended": rec,
        "chosen": cho,
        "match": m if isinstance(m, bool) else None,
        "match_basis": _one_line(obj.get("match_basis")),
        "reversibility": norm_reversibility(obj.get("reversibility")),
        "domain": _one_line(obj.get("domain")),
        # 2026-09-29 이전 줄에는 없다 — 빈 값으로 흡수한다(옛 줄을 고쳐 쓰지 않는다)
        "rec_shown": shown if isinstance(shown, bool) else None,
        "practice_pick": _one_line(obj.get("practice_pick")),
        "practice_confidence": _one_line(obj.get("practice_confidence")),
        "practice_match": pm_ if isinstance(pm_, bool) else None,
        "practice_basis": _one_line(obj.get("practice_basis")),
    }


def read(log_path: str = None, root: str = None) -> dict:
    """장부 전량 판독 → {path, missing, samples, unreadable_lines}.

    못 읽은 줄은 **세어서 말한다** — 조용히 빼면 표본이 줄어든 줄도 모르고 일치율만 남는다.
    """
    p = log_path or path(root)
    out = {"path": p, "missing": False, "samples": [], "unreadable_lines": 0}
    if not os.path.exists(p):
        out["missing"] = True
        return out
    try:
        with open(p, encoding="utf-8", errors="replace") as fh:
            lines = fh.readlines()
    except OSError:
        out["missing"] = False
        out["unreadable_lines"] = -1        # -1 = 파일 자체를 못 열었다(0 과 구분)
        return out
    for raw in lines:
        if not raw.strip():
            continue
        try:
            obj = json.loads(raw)
        except ValueError:
            out["unreadable_lines"] += 1
            continue
        s = normalize(obj)
        if s is None:
            out["unreadable_lines"] += 1
            continue
        out["samples"].append(s)
    return out
