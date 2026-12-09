"""decisions — 「사용자 차례」 결정 대기 원장 (평문 JSON · 단일 출처).

존재 이유 (사용자 원문 2026-08-12): (인용 생략). 그래프를 열면 **내가 답할 것**이 보여야 하는데,
그때까지 "사용자 결정 대기"는 커밋 메시지·대화 로그에만 있어 기계가 집계할 수 없었다
(실측 2026-08-12: `grep -l in_review issues/*.md` 0건인데 커밋 739f2aa 는 "사용자 2라운드 결정 대기").

계약:
  파일 = .pmcc/state/decisions_pending.json  (PMCC_DECISIONS_PATH 로 덮어쓰기 가능)
  {"seq": N,
   "items": [{id, issue, question, asked_at,
              kind?, options?, briefing?, question_truncated?}],
   "resolved": [{..., resolved_at, note?}]}

  - 항목은 PM 이 사용자 에게 여쭐 때 CLI(tools/decision_pending.py)로 **등록**하고,
    사용자가 답하면 **해제**한다. 해제는 삭제가 아니라 resolved 로 이동 — 기록은 지우지 않는다(헌법 §5 정신).
  - **비어 있거나 없으면 "대기 0"** — 화면이 지어내지 않는다.
  - 손상 파일은 조용히 0 이 아니라 broken=True 로 표시한다(조용한 과소 표시 금지).

「그릇」 확장 (ISS-2026-08-17-orchestration-port-B / 구 시스템 B-4 이식)
--------------------------------------------------------------------
고치기 전 계약은 `{id, issue, question, asked_at}` 뿐이었고 질문을 한 줄 300자에서
**말없이 잘랐다.** 그래서 구 시스템이 갖고 있던 3층 결정 카드(요약 한 줄 + 선택지 +
**각 안 전문**)를 PMCC 에 담을 자리가 물리적으로 없었다 — 기억 pm-29 「여러 안은 전부
전문으로」를 지킬 그릇이 없는 상태였다. 사용자가 **세 번**(2026-06-18·06-22·06-26) 지적한 자리다.

  · `options`   — 선택지 라벨 목록(짧게). 첫 항목 「추천:」 접두가 PM 권장안(사용자 확정 2026-06-18)
  · `briefing`  — **각 안의 전문. 길이 제한 없음.** 요약·링크아웃("전문은 결과 참조")이 바로
                  구 시스템 3차 위반의 모양이라 `check_briefing()` 이 쓰기 시점에 막는다
  · `kind`      — `decision`(결정·멈춤형) / `confirm`(확인 요청·비멈춤형). 헌법 §4 의 두 갈래
  · `question_truncated` — 300자에서 잘렸다는 표시. 잘린 전문은 `briefing` 앞머리에 살아 있다

**하위 호환이 이 확장의 제1 계약이다.** 새 필드는 전부 선택이고, 없으면 옛 뜻으로 읽는다
(`item_kind`·`item_options`·`item_briefing`). 그리고 `load()` 는 **읽으면서 채워 넣지 않는다** —
채우면 다음 `add()` 가 그 값을 저장해 **기존 원장이 조용히 개조**된다. 판독은 접근자에서만 한다.

채점 4칸 (ISS-2026-08-25-secondme-proxy-roadmap · 설계 §3-A)
------------------------------------------------------------
대행을 열지 말지 판단하려면 "PM 추천대로 가신 비율"이 영역별로 있어야 하는데, 그 기록이
**손기록 16줄**이었다(2026-08-25 실측: 해결된 결정 23건 중 15건 무기록). 그래서 원장에
칸을 붙이고 **해제하는 순간 자동으로 채점**한다 — 사람의 기입 의지에 맡기지 않는다.

  · `recommendation` — 추천안. 안 주면 선택지의 「추천: 」 라벨에서 가져온다
  · `chosen`         — 사용자가 고르신 것 (해제할 때)
  · `match` / `match_basis` — 일치 여부와 **무엇으로 가렸나**. 못 가리면 `match` 를 쓰지
    않는다(추측 금지 — 창구가 「미판정」으로 센다)
  · `reversibility`  — 가역 / 비가역 / 모름
  · `domain`         — 영역 이름 (개방 게이트가 이 단위로 판정한다)

여기서도 **없으면 없는 대로**다: 옛 항목·옛 호출은 칸이 안 생기고 창구가 **미채점**으로
센다(0 으로 사라지지 않는다). 채점 규칙과 장부 적재는 `lib/recommendation_log.py` 가 갖는다 —
원장은 「무엇을 여쭀고 무엇을 고르셨나」의 정본이고, 장부는 그 채점 줄의 이어쓰기다.

봉인 추천 · 연습 추천 (ISS-2026-09-29-codex-cross-review · 사용자 담당 만들기 인터뷰 Q1-2·Q2)
------------------------------------------------------------------------------
  · `add(..., sealed=True)` — PM 추천을 **봉인**한다(트리플AI 시안·문안 — 사용자가 먼저 고르신다).
    항목에는 추천 글자 대신 봉인 표(`rec_sealed`)만 남고, 글자는 옆 장부(`lib/sealed_recs.py`)에
    간다. 선택지의 「추천:」 표시는 거부한다(결정 카드에 그대로 떠 봉인이 샌다)
  · `add_practice()` — second-me 연습 추천을 **대기 중인 결정에만** 적는다(한 결정에 하나)
  · `resolve()` — 봉인을 공개해 채점하고, 연습 추천도 **같은 잣대**로 채점해 장부 줄에 함께 싣는다.
    봉인된 결정은 해제 때 추천을 바꿀 수 없다(고르신 뒤 고친 추천은 채점이 아니다)
  · `rec_shown` — 추천을 사용자께 먼저 보였나. 봉인이면 거짓, 등록 때 추천이 있었으면 참,
    등록 때 추천이 없었으면 적지 않는다(모름)

「사용자 신호 기다림」 (ISS-2026-11-27-issue-sticky-tracker · 사용자 결정 DEC-20261127-219 「둘 다 바꾼다」)
---------------------------------------------------------------------------------------------
사용자가 「그건 내가 때가 되면 알려줄게」·「A-1·A-2 보고 정할게」처럼 답하신 결정은 **풀린 것이 아니다.**
그런데 그동안 그런 답은 세 갈래로 흩어졌다 — 풀린 질문 칸(resolved)에 섞이거나, PM 이 「사용자가 줄 신호」라며
장부에서 뺐다(DEC-20260818-10 메모 「원장은 '답할 질문'의 정본이므로 여기 두지 않는다」 — 이 관례를 바꾼다),
또는 이슈 본문에만 남았다. 놓친 10건 중 5건이 「깨울 조건이 안 온 것」이었다(scout run-20261127-165852).

  · 파일 맨 위 칸 `waiting` — `items`(지금 사용자 차례) · `resolved`(풀림) 옆의 셋째 목록
  · `wait(did, note, ask_after)` — items → waiting. 사용자 답 원문(`wait_note`)은 **필수**, 깨울 조건(`ask_after` ·
    값 문법은 lib/ask_after — 이슈ID · DEC · 날짜 · signal)은 안 주면 ["signal"]. `waiting_since` 를 찍는다
  · `wake(did)` — waiting → items (조건이 채워졌거나 사용자가 신호를 주셨다 · `woke_at` 를 찍는다)
  · `resolve(did)` — items 와 waiting **둘 다**에서 찾는다(사용자가 신호와 함께 바로 답하시면 곧장 푼다)
  · 숫자 창구는 waiting 을 「사용자 차례」 total 에 **넣지 않는다**(브레이크를 켜지 않는다) — 대신 따로 센다
    (number_desk.user_turn 의 waiting · waiting_due · waiting_items). 사라지지 않게, 그러나 멈춤도 아니게.
  · 하위 호환: waiting 이 비면 키를 **쓰지 않는다**(옛 원장 모양 그대로). 키가 있는데 목록이 아니면 손상으로 본다
    (덮어쓰면 그 값이 사라진다 — 「손상 파일은 덮어쓰지 않고 멈춘다」와 같은 축)

주의: 시스템 python3 = 3.9 — 3.10+ 전용 문법 금지.
"""
from __future__ import annotations

import datetime as _dt
import errno
import json
import os
import re
import secrets
import tempfile
import threading

try:                                    # 패키지(lib.*) · 단독(sys.path) 양쪽에서
    from . import ask_after as _aa
    from . import recommendation_log as _rl
    from . import sealed_recs as _sr
except ImportError:                     # pragma: no cover
    import ask_after as _aa
    import recommendation_log as _rl
    import sealed_recs as _sr

try:
    import fcntl
except ImportError:  # pragma: no cover — POSIX 전용 환경 가정
    fcntl = None

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 이슈 ID 는 파일명·경로가 되므로 좁게 제한 (경로 탈출·이상 문자 차단)
_ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{2,119}$")
QUESTION_MAX = 300
TRUNC_MARK = "…"                    # 잘렸다는 표시 — 잘라 놓고 아무 말 안 하지 않는다

# ── 갈래 (헌법 §4) ───────────────────────────────────────────
KIND_DECISION = "decision"          # 결정 — 멈춤형. 답이 있어야 다음 단계로 못 감
KIND_CONFIRM = "confirm"            # 확인 요청 — 비멈춤형. 그 사이 다른 일은 진행됨
KINDS = (KIND_DECISION, KIND_CONFIRM)

# ── 선택지·브리핑 검사 임계 ──────────────────────────────────
OPTION_LABEL_MAX = 80               # 버튼 라벨 길이 상한 — 긴 설명이 갈 자리는 브리핑이다
PER_OPTION_MIN_CHARS = 150          # 안 1개당 기대 전문 길이(구 decision_briefing_check 계승)
POINTER_ONLY_MAX = 80               # 이보다 짧으면서 링크아웃 문구가 있으면 '가리키기만' 으로 본다

# 「전문 대신 다른 곳을 가리킨다」 신호 — 구 시스템 3차 위반(2026-06-26)의 실제 모양.
# ★단독 "전문은" 은 넣지 않는다: 정상 카드도 전문을 싣기 **직전** 머리말로 흔히 쓴다(오탐).
LINKOUT_SIGNALS = ("결과 참조", "outcome 참조", "카드 보세요", "카드를 보세요",
                   "이슈 참조", "본문 참조")

# 「추천:」 접두 — 첫 항목에 PM 권장안을 표시하는 관례(사용자 확정 2026-06-18).
# 전각 콜론·사이 공백까지 봐준다(형식을 조금 어겼다고 관례가 사라지면 안 된다).
_RECOMMEND_RE = re.compile(r"^\s*추천\s*[:：]")

FULL_QUESTION_HEAD = "## 여쭌 내용 (전문)"

WAIT_NOTE_MAX = 2000                # 사용자 답 원문 — 요약하지 않게 넉넉히(한 줄로만 모은다)
WAIT_DEFAULT = ["signal"]           # 깨울 조건을 안 주면 「사용자가 알려 주실 때」

_LOCK = threading.Lock()


def path(root: str = None) -> str:
    """원장 파일 자리. root 를 주면 그 뿌리 기준으로 — 환경변수 덮어쓰기는 그대로 우선한다.

    root 인자가 있는 이유(ISS-2026-08-14-number-desk): 뿌리를 바꿔 읽으려고 호출부가
    `os.environ["PMCC_ROOT"]` 를 잠깐 갈아끼우면, 대시보드처럼 **여러 스레드가 도는 곳**에서
    복원 순서가 엇갈려 환경변수가 남거나 사라진다. 인자로 받으면 그 경합 자체가 없다.
    """
    env = (os.environ.get("PMCC_DECISIONS_PATH") or "").strip()
    if env:
        return os.path.expanduser(env)
    base = str(root or "").strip() or (os.environ.get("PMCC_ROOT") or "").strip() or ROOT
    return os.path.join(base, ".pmcc", "state", "decisions_pending.json")


def sealed_path(root: str = None) -> str:
    """봉인 추천 장부 자리 — 원장 옆자리(환경변수 덮어쓰기는 sealed_recs 가 먼저 본다)."""
    return _sr.path(decisions_path=path(root))


def _empty() -> dict:
    return {"seq": 0, "items": [], "resolved": [], "waiting": [], "broken": False}


def load(root: str = None) -> dict:
    """원장 읽기 — 없으면 빈 원장, 손상이면 빈 원장 + broken=True."""
    p = path(root)
    try:
        with open(p, encoding="utf-8") as fh:
            raw = json.load(fh)
    except FileNotFoundError:
        return _empty()
    except OSError:
        st = _empty()
        st["broken"] = True
        return st
    except Exception:              # JSONDecodeError 등 — 손상
        st = _empty()
        st["broken"] = True
        return st
    if not isinstance(raw, dict) or not isinstance(raw.get("items"), list):
        st = _empty()
        st["broken"] = True
        return st
    waiting = raw.get("waiting", [])
    if not isinstance(waiting, list):
        # 덮어쓰면 그 값이 사라진다 — 손상으로 보고 쓰기를 멈추게 한다
        st = _empty()
        st["broken"] = True
        return st
    items = [i for i in raw["items"] if isinstance(i, dict) and i.get("id") and i.get("issue")]
    resolved = raw.get("resolved")
    return {
        "seq": int(raw.get("seq") or 0),
        "items": items,
        "resolved": resolved if isinstance(resolved, list) else [],
        "waiting": [w for w in waiting if isinstance(w, dict) and w.get("id")],
        "broken": False,
    }


def pending() -> list:
    return load()["items"]


def _save(state: dict) -> None:
    p = path()
    os.makedirs(os.path.dirname(p), exist_ok=True)
    body = {"seq": state["seq"], "items": state["items"], "resolved": state["resolved"]}
    if state.get("waiting"):               # 비면 키를 안 쓴다 — 옛 원장 모양 그대로
        body["waiting"] = state["waiting"]
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(p), suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(body, fh, ensure_ascii=False, indent=1)
            fh.write("\n")
        os.replace(tmp, p)
    finally:
        if os.path.exists(tmp):
            try:
                os.unlink(tmp)
            except OSError:
                pass


class _FileLock:
    """CLI 두 개가 동시에 등록해도 한 건이 사라지지 않게 (read-modify-write 보호)."""

    def __init__(self, target: str):
        self.lock_path = target + ".lock"
        self.fh = None

    def __enter__(self):
        if fcntl is None:
            return self
        os.makedirs(os.path.dirname(self.lock_path), exist_ok=True)
        try:
            self.fh = open(self.lock_path, "a+")
            fcntl.flock(self.fh.fileno(), fcntl.LOCK_EX)
        except OSError as e:      # 락 자체가 불가능한 파일시스템 — 락 없이 진행
            if e.errno not in (errno.ENOLCK, errno.EACCES, errno.EROFS):
                raise
            self.fh = None
        return self

    def __exit__(self, *exc):
        if self.fh is not None:
            try:
                fcntl.flock(self.fh.fileno(), fcntl.LOCK_UN)
            finally:
                self.fh.close()
                self.fh = None
        return False


def _one_line(text: str) -> str:
    """줄바꿈·연속 공백을 하나로 — 질문은 화면에서 1줄로 읽혀야 한다."""
    return re.sub(r"\s+", " ", text or "").strip()


# ─── 판독 접근자 — 옛 항목/새 항목을 같은 뜻으로 읽는다 ─────────
# ★ 이 자리에만 스키마 해석이 있다. 호출부가 `it.get("options")` 를 직접 읽기 시작하면
#   판독이 두 벌이 되고, 그 순간 옛 항목의 기본값이 곳곳에서 달라진다.
def item_kind(item) -> str:
    """항목의 갈래 — 없거나 모르는 값이면 **결정(멈춤형)**.

    모르는 값을 확인 요청으로 눙치지 않는 이유: 헌법 §4 「어느 갈래인지 애매하면 멈춤형으로
    본다 — 놓치는 쪽보다 멈추는 쪽이 싸다」. 확인 요청으로 읽으면 결정 대기 브레이크가
    안 걸린 채 조용히 지나간다.
    """
    v = ""
    if isinstance(item, dict):
        v = str(item.get("kind") or "").strip().lower()
    return KIND_CONFIRM if v == KIND_CONFIRM else KIND_DECISION


def item_options(item) -> list:
    """선택지 라벨 목록 — 없으면 빈 목록(버튼 없음)."""
    if not isinstance(item, dict):
        return []
    v = item.get("options")
    if not isinstance(v, list):
        return []
    return [o for o in v if isinstance(o, str) and o.strip()]


def item_briefing(item) -> str:
    """각 안의 전문 — 없으면 빈 글자."""
    if not isinstance(item, dict):
        return ""
    v = item.get("briefing")
    return v if isinstance(v, str) else ""


def item_recommendation(item) -> str:
    """PM 추천안 — 없으면 빈 글자(추천 없이 여쭌 자리도 정상이다)."""
    if not isinstance(item, dict):
        return ""
    v = item.get("recommendation")
    return v.strip() if isinstance(v, str) else ""


def item_chosen(item) -> str:
    """사용자가 고르신 것 — 아직 안 적혔으면 빈 글자."""
    if not isinstance(item, dict):
        return ""
    v = item.get("chosen")
    return v.strip() if isinstance(v, str) else ""


def item_match(item):
    """일치 여부 — True · False · **None(못 가림/미채점)**.

    모르는 값을 False 로 떨어뜨리지 않는다: 그러면 미채점이 전부 불일치로 세어져
    일치율이 실제보다 낮게 나온다(그 반대도 마찬가지로 나쁘다).
    """
    if not isinstance(item, dict):
        return None
    v = item.get("match")
    return v if isinstance(v, bool) else None


def item_reversibility(item) -> str:
    """가역성 — 없으면 '모름'. 판독 규칙은 recommendation_log 하나뿐이다."""
    if not isinstance(item, dict):
        return _rl.REV_UNKNOWN
    return _rl.norm_reversibility(item.get("reversibility"))


def item_domain(item) -> str:
    """영역 — 없으면 빈 글자(창구가 「영역 없음」으로 모아 센다)."""
    if not isinstance(item, dict):
        return ""
    v = item.get("domain")
    return v.strip() if isinstance(v, str) else ""


def item_rec_sealed(item) -> bool:
    """PM 추천을 봉인한 결정인가 — 표는 `rec_sealed`(봉인 표 글자)다. 옛 항목은 거짓."""
    if not isinstance(item, dict):
        return False
    v = item.get("rec_sealed")
    return isinstance(v, str) and bool(v.strip())


def item_rec_shown(item):
    """추천을 사용자께 먼저 보였나 — True · False · **None(모름)**. 해제된 항목에만 적힌다."""
    if not isinstance(item, dict):
        return None
    v = item.get("rec_shown")
    return v if isinstance(v, bool) else None


def item_practice(item) -> dict:
    """해제된 항목의 연습 추천 — {pick, confidence, match(True/False/None), basis}. 없으면 {}."""
    if not isinstance(item, dict):
        return {}
    pick = item.get("practice_pick")
    if not (isinstance(pick, str) and pick.strip()):
        return {}
    m = item.get("practice_match")
    return {"pick": pick.strip(),
            "confidence": str(item.get("practice_confidence") or "").strip(),
            "match": m if isinstance(m, bool) else None,
            "basis": str(item.get("practice_basis") or "").strip()}


def item_scored(item) -> bool:
    """채점을 **시도한** 기록인가 — 못 가린 것도 시도한 것이다(미채점과 다르다).

    표지는 `match_basis` 다: 무엇으로 가렸는지가 적혔으면 채점기가 지나간 자리다.
    옛 항목은 이 칸이 없어 자연히 미채점으로 남는다(호환의 실체가 이것이다).
    """
    if not isinstance(item, dict):
        return False
    if str(item.get("match_basis") or "").strip():
        return True
    return isinstance(item.get("match"), bool) or bool(item_chosen(item))


def _as_options(options) -> list:
    """선택지 입력을 목록으로 — 검사에 쓰려고 **원시 형태 그대로** 담는다."""
    if options is None:
        return []
    if isinstance(options, (list, tuple)):
        return list(options)
    return [options]


def recommended(options):
    """「추천:」 접두가 붙은 첫 선택지 (없으면 None) — 사용자 확정 2026-06-18 관례."""
    for o in _as_options(options):
        if isinstance(o, str) and _RECOMMEND_RE.match(o):
            return o
    return None


def in_options(text, options) -> bool:
    """`text` 가 선택지 가운데 하나인가 — 대조 열쇠는 `recommendation_log.choice_key` 하나뿐이다.

    연습 추천(add_practice)과 봉인 추천(add sealed)이 **같은 규칙**으로 걸러진다. 규칙이 둘이면
    한쪽만 선택지 안에서 받아 「같은 결정」 비교가 그쪽으로 기운다(088ad5c 반증 V2 의 모양).
    """
    key = _rl.choice_key(text)
    return bool(key) and key in {_rl.choice_key(o) for o in _as_options(options)
                                  if isinstance(o, str) and o.strip()}


# 봉인 추천을 브리핑에서 「그대로」 찾을 때 — 이보다 짧으면 흔한 음절·조사와 우연히 겹쳐 신호가 없다
SEALED_VERBATIM_MIN = 4
_SPACES_RE = re.compile(r"\s+")


def sealed_leak(recommendation, options, briefing) -> str:
    """봉인할 추천이 브리핑에 **그대로** 적혔나 — 걸리면 사유 한 줄, 아니면 빈 글자.

    싸게 잡을 수 있는 두 꼴만 본다(088ad5c 반증 V1 · PM 처방 2 — 문장으로 돌려 쓴 추천은 한계):
      ① 「추천: <추천 값>」 꼴 — 선택지 쪽 「추천:」 표시와 같은 모양이라 항상 본다
      ② 추천 값 그 자체 — **선택지가 없고** 값이 SEALED_VERBATIM_MIN 글자 이상일 때만.
         선택지가 있으면 추천 = 선택지 글자이고, 브리핑에는 각 안 전문이 들어가야 하므로
         그 글자가 늘 있다 — 그것을 막으면 선택지 있는 봉인 결정을 하나도 못 만든다.
    공백·줄바꿈 차이는 지우고 견준다(줄을 바꿔 적어 비켜 가지 못하게).
    ★사유에 추천 글자를 싣지 않는다 — 그 말이 PM 화면(= 사용자 대화창)에 뜬다.
    """
    key = _rl.choice_key(recommendation)
    body = _SPACES_RE.sub("", briefing if isinstance(briefing, str) else "").replace("：", ":")
    if not key or not body:
        return ""
    if ("추천:" + key) in body:
        return "브리핑에 「추천: <봉인할 추천>」이 그대로 적혀 있습니다"
    has_opts = any(isinstance(o, str) and o.strip() for o in _as_options(options))
    if not has_opts and len(key) >= SEALED_VERBATIM_MIN and key in body:
        return "브리핑에 봉인할 추천 문장이 그대로 적혀 있습니다"
    return ""


def _err(why: str) -> dict:
    return {"level": "error", "why": why}


def _warn(why: str) -> dict:
    return {"level": "warn", "why": why}


def check_briefing(kind, options, briefing, sealed: bool = False,
                   recommendation: str = None) -> list:
    """결정 카드가 「복수 안인데 각 안 전문이 없는」 모양인지 검사한다.

    반환: [{"level": "error"|"warn", "why": "…"}, …] — 비었으면 통과.
      · error — `add()` 가 **등록 자체를 거절**한다. 판정이 객관적인 것만 여기 둔다
      · warn  — 등록은 되고 사람에게 말한다. 추정(길이 임계 등)은 전부 이쪽

    ★배선이 이 함수의 존재 이유다. 구 시스템에도 같은 검사(`lib/decision_briefing_check.py`)가
      있었고 세션 시작 훅에 **경고로** 걸려 있었는데, 규칙은 그 전에 이미 세 번 샜다.
      PMCC 는 원장이 JSON 이라 **쓰는 순간** 판정할 수 있다 — 그래서 `add()` 안에서 부른다.
      (그 배선은 tests/test_decisions.py 의 TestGuardWiring 이 문법 나무로 잠근다.)

    ★구 시스템의 「항목 안 콤마 금지」는 **가져오지 않는다.** 그건 frontmatter 파서가 콤마로
      쪼개던 것의 처방이고, PMCC 원장은 JSON 이라 원인이 없다. 원인이 사라진 처방을 복사하면
      정당한 라벨("추천: 가안, 지금 집행")이 막힌다.

    ★sealed=True (PM 추천 봉인 · 사용자 인터뷰 Q2): 선택지의 「추천:」 표시는 **error** — 결정 카드가
      선택지를 그대로 그려 봉인이 거기서 샌다. 브리핑의 「추천」 낱말은 **warn** — 「추천 없이 먼저
      골라 주십시오」 같은 정상 문장도 있어 막지는 않는다. 「추천안이 안 보입니다」 경고는 끈다
      (봉인이 곧 추천을 안 보이게 하는 것이다).
      088ad5c 반증 수리(verifier 2026-09-29 23:31):
        · 선택지가 있으면 봉인 추천은 **그중 하나**여야 한다(error · `in_options` — 연습 추천과 같은
          규칙). 봉인 결정은 해제 때 추천을 못 고쳐 라벨과 한 글자만 달라도 PM 이 자동 불일치가 된다
        · 추천 값이 브리핑에 그대로 적혔으면 error(`sealed_leak` — 잡는 꼴은 그 함수 설명)
    """
    rows = []
    k = str(kind if kind is not None else KIND_DECISION).strip().lower()
    if k not in KINDS:
        rows.append(_err("갈래(kind)는 %s 중 하나여야 합니다 — 받은 값: %s"
                         % (" 또는 ".join(KINDS), kind)))
        k = KIND_DECISION

    raw = _as_options(options)
    labels, shape_ok = [], True
    for o in raw:
        if not isinstance(o, str):
            rows.append(_err("선택지는 글자여야 합니다 — 받은 것: %s" % type(o).__name__))
            shape_ok = False
            continue
        s = o.strip()
        if not s:
            rows.append(_err("선택지에 빈 항목이 있습니다 — 지우거나 라벨을 적으세요"))
            shape_ok = False
            continue
        if len(s) > OPTION_LABEL_MAX:
            rows.append(_err("선택지 라벨이 깁니다(%d자 > %d자) — 긴 설명은 브리핑에 넣으세요: %s…"
                             % (len(s), OPTION_LABEL_MAX, s[:20])))
            shape_ok = False
            continue
        labels.append(s)

    if sealed and recommended(labels) is not None:
        rows.append(_err("봉인인데 선택지에 「추천:」 표시가 있습니다 — 결정 카드에 그대로 떠 봉인이 "
                         "샙니다. 표시를 빼고 추천은 --recommendation 으로만 적으세요"))
    rec_txt = _one_line(recommendation)
    if sealed and rec_txt and labels and not in_options(rec_txt, labels):
        # 받은 추천 글자는 사유에 싣지 않는다 — 이 말이 사용자 대화창에 뜬다
        rows.append(_err("봉인 추천이 선택지 가운데 하나가 아닙니다 — 선택지: %s · 봉인 결정은 해제 때 "
                         "추천을 못 고쳐, 라벨과 한 글자만 달라도 자동 불일치가 됩니다"
                         % " / ".join(labels)))
    if sealed and rec_txt:
        leak = sealed_leak(rec_txt, labels, briefing)
        if leak:
            rows.append(_err(leak + " — 결정 카드 재료(목록 JSON·창구)로 샙니다. 브리핑에서 빼세요"))
    if sealed and isinstance(briefing, str) and "추천" in briefing:
        rows.append(_warn("봉인인데 브리핑에 「추천」 낱말이 있습니다 — 결정 카드가 브리핑을 펼쳐 "
                          "보여 줍니다. 추천이 새지 않았는지 보세요"))

    dup = sorted({s for s in labels if labels.count(s) > 1})
    if dup:
        rows.append(_err("같은 선택지가 두 번 있습니다(%s) — 무엇을 고르셨는지 기록이 못 가릅니다"
                         % " · ".join(dup)))

    n = len(raw)
    if n == 1:
        rows.append(_err("선택지가 하나뿐입니다 — 선택지가 아닙니다. 빼거나 하나 더 적으세요"))

    body = briefing if isinstance(briefing, str) else ""
    length = len(" ".join(body.split()))     # 빈 줄로 임계를 속이지 못하게 접어서 센다
    if n >= 2:
        if length == 0:
            rows.append(_err(
                "복수 안(%d개)인데 각 안 전문(briefing)이 비었습니다 — 요약·링크아웃 말고 "
                "**각 안의 전문**을 그대로 넣으세요(사용자 3회 지적: 2026-06-18·06-22·06-26)" % n))
        else:
            hit = [s for s in LINKOUT_SIGNALS if s.lower() in body.lower()]
            if hit and length < POINTER_ONLY_MAX:
                rows.append(_err(
                    "브리핑이 다른 곳을 가리키기만 합니다(%s) — 각 안 전문을 여기에 그대로 "
                    "넣으세요. 화면은 이 칸만 펼쳐 보여 줍니다" % ", ".join(hit)))
            elif hit:
                rows.append(_warn("브리핑에 다른 곳을 가리키는 말이 있습니다(%s) — "
                                  "각 안 전문이 여기 다 들어갔는지 보세요" % ", ".join(hit)))
            if length < n * PER_OPTION_MIN_CHARS:
                rows.append(_warn(
                    "브리핑이 짧습니다(%d자 < 어림 %d자 = 안 %d개 × %d자) — "
                    "각 안 전문이 다 들어갔는지 보세요"
                    % (length, n * PER_OPTION_MIN_CHARS, n, PER_OPTION_MIN_CHARS)))
        if (k == KIND_DECISION and not sealed and shape_ok and labels
                and recommended(labels) is None):
            rows.append(_warn("추천안이 안 보입니다 — 헌법 §2「결정을 청할 때 맨손으로 가지 "
                              "않는다」. 첫 항목에 「추천: 」 을 붙이세요"))
    return rows


def add(issue: str, question: str, options=None, briefing=None,
        kind: str = KIND_DECISION, now: _dt.datetime = None,
        recommendation: str = None, reversibility: str = None,
        domain: str = None, sealed: bool = False) -> dict:
    """대기 등록 — PM 이 사용자 에게 여쭌 그 순간에 부른다.

    반환 = 저장된 항목 + `warnings`(저장되지 않는 사람용 말). 검사가 error 를 내면
    **아무것도 쓰지 않고** ValueError 를 던진다.

    채점 칸(recommendation·reversibility·domain)은 **전부 선택**이다. 안 주면 키를 만들지
    않는다 — 옛 항목과 같은 모양으로 남는다(하위 호환 제1 계약).
    추천안을 안 줘도 선택지에 「추천: 」 라벨이 있으면 그것을 추천안으로 적는다: 이미 있는
    관례를 손으로 한 번 더 적게 하면 그 칸이 또 비어 간다(손기록 16줄이 그렇게 됐다).

    sealed=True — 추천안(recommendation)이 **반드시** 있어야 하고, 그 글자는 원장이 아니라
    봉인 장부에 간다. 봉인 줄을 **먼저** 쓰고 원장을 저장한다: 원장 저장이 실패하면 봉인 줄만
    고아로 남는데, 그 줄의 봉인 표를 아무 항목도 안 가지므로 어디에도 안 붙는다.
    """
    issue = (issue or "").strip()
    if not _ID_RE.match(issue):
        raise ValueError("이슈 ID 형식이 아닙니다: " + (issue or "(빈 값)"))
    q_full = _one_line(question)
    if not q_full:
        raise ValueError("질문 1줄이 비어 있습니다")

    body = briefing if isinstance(briefing, str) else ""
    sealed = bool(sealed)
    rows = check_briefing(kind, options, body, sealed=sealed, recommendation=recommendation)
    errors = [r["why"] for r in rows if r["level"] == "error"]
    if sealed and not _one_line(recommendation):
        errors.append("봉인할 추천안이 없습니다 — --recommendation 으로 적어야 봉인됩니다")
    if errors:
        raise ValueError(" / ".join(errors))
    warns = [r for r in rows if r["level"] == "warn"]
    kind = str(kind if kind is not None else KIND_DECISION).strip().lower()
    opts = [o.strip() for o in _as_options(options)]

    # 300자 상한은 유지하되 **자른 것을 버리지 않는다** — 전문을 브리핑 앞머리로 옮긴다.
    # 왜 브리핑인가: 화면 아코디언이 펼치는 칸이 여기다. 별도 필드에 넣으면 아무도 안 그린다
    # (구 시스템 3차 위반이 정확히 「브리핑 칸 밖에 두어 화면에서 사라진」 사고였다).
    truncated = len(q_full) > QUESTION_MAX
    if truncated:
        q = q_full[:QUESTION_MAX - len(TRUNC_MARK)].rstrip() + TRUNC_MARK
        body = FULL_QUESTION_HEAD + "\n" + q_full + (("\n\n" + body) if body.strip() else "")
    else:
        q = q_full

    now = now or _dt.datetime.now()
    with _LOCK, _FileLock(path()):
        state = load()
        if state["broken"]:
            raise RuntimeError("원장 파일이 손상돼 있습니다 — 덮어쓰지 않고 멈춥니다: " + path())
        state["seq"] = int(state["seq"]) + 1
        item = {
            "id": "DEC-%s-%02d" % (now.strftime("%Y%m%d"), state["seq"]),
            "issue": issue,
            "kind": kind,
            "question": q,
        }
        if truncated:
            item["question_truncated"] = True
        if opts:                       # 없으면 키 자체를 안 만든다 — 옛 항목과 같은 모양으로
            item["options"] = opts
        if body.strip():
            item["briefing"] = body
        rec = _one_line(recommendation) or _one_line(recommended(opts) or "")
        asked_at = now.strftime("%Y-%m-%d %H:%M")
        if sealed:
            # 글자는 봉인 장부로, 원장에는 봉인 표만 — 원장은 git 이 추적하고 복사본에도 들어간다
            item["rec_sealed"] = secrets.token_hex(8)
            _sr.append(_sr.make_pm(item["id"], issue, asked_at, rec, item["rec_sealed"],
                                   now=now), sealed_path())
        elif rec:
            item["recommendation"] = rec
        if _one_line(reversibility):
            item["reversibility"] = _rl.norm_reversibility(reversibility)
        if _one_line(domain):
            item["domain"] = _one_line(domain)
        item["asked_at"] = asked_at
        state["items"] = list(state["items"]) + [item]
        _save(state)
    out = dict(item)
    out["warnings"] = [dict(w) for w in warns]     # 원장에는 안 들어간다(사람에게 하는 말)
    return out


def add_practice(decision_id: str, pick: str, confidence: str, why: str,
                 now: _dt.datetime = None) -> dict:
    """second-me 연습 추천 한 줄 — **대기 중인 결정에만**, 한 결정에 **하나만**.

    왜 대기 중에만: 사용자가 고르신 뒤에 적은 추천은 연습이 아니라 답 베끼기다. 원장 잠금 안에서
    「아직 대기 중인가」를 보고 쓰므로, 같은 순간 해제와 겹쳐도 둘 중 하나만 먼저 된다.
    왜 하나만: 봉인은 「먼저 적은 것」이 약속이다 — 고쳐 쓸 수 있으면 약속이 아니다.
    선택지가 있는 결정이면 그중 하나를 골라야 한다(담당 만들기 승인 ⓒ 「연습 채점은 반드시 하나 고름」
    — 선택지 밖 문장은 채점기가 못 가려 표본에서 빠진다).
    반환 = 적은 줄(부르는 쪽이 화면에 찍을지 정한다 — 도구는 내용을 되찍지 않는다).
    """
    did = (decision_id or "").strip()
    now = now or _dt.datetime.now()
    with _LOCK, _FileLock(path()):
        state = load()
        if state["broken"]:
            raise RuntimeError("원장 파일이 손상돼 있습니다 — 대기 중인지 확인할 수 없어 멈춥니다: "
                               + path())
        hit = None
        for it in state["items"]:
            if it.get("id") == did:
                hit = it
                break
        if hit is None:
            raise KeyError("대기 중인 결정이 아닙니다: %s — 사용자가 고르시기 전의 결정에만 "
                           "연습 추천을 적습니다" % (did or "(빈 값)"))
        opts = item_options(hit)
        p = _one_line(pick)
        if opts and p and not in_options(p, opts):
            raise ValueError("선택지 가운데 하나를 고릅니다 — 받은 것: %s · 선택지: %s"
                             % (p, " / ".join(opts)))
        sp = sealed_path()
        got = _sr.read(sp)
        if got["unreadable_file"]:
            raise RuntimeError("봉인 장부를 열 수 없습니다 — 이미 적은 것이 있는지 몰라 멈춥니다: " + sp)
        asked = _one_line(hit.get("asked_at"))
        if _sr.find(got["records"], did, _sr.KIND_PRACTICE, asked_at=asked) is not None:
            raise ValueError("이 결정에는 이미 연습 추천이 있습니다(%s) — 한 결정에 하나만, "
                             "먼저 적은 것이 약속입니다" % did)
        line = _sr.make_practice(did, hit.get("issue"), asked, pick, confidence, why, now=now)
        _sr.append(line, sp)
    return dict(line)


def check_wake_conditions(ask_after) -> list:
    """깨울 조건 목록을 다듬어 돌려준다 — 못 읽는 값이 하나라도 있으면 ValueError(아무것도 안 쓴다)."""
    conds = [_one_line(c) for c in (ask_after or []) if _one_line(c)]
    bad = [c for c in conds if not _aa.valid(c)]
    if bad:
        raise ValueError("깨울 조건(ask_after)을 읽을 수 없습니다: %s — 이슈ID(ISS-…/MISC-…) · DEC-… · "
                         "YYYY-MM-DD · signal 중 하나로 적습니다" % " / ".join(bad))
    return conds or list(WAIT_DEFAULT)


def wait(did: str, note: str, ask_after=None, now: _dt.datetime = None) -> dict:
    """「사용자 신호 기다림」으로 옮긴다 — items → waiting. 풀린 것이 아니므로 resolved 로 보내지 않는다.

    note = 사용자 답 **원문**(필수 — 「때가 되면 알려줄게」가 어디 있었는지 다시 찾을 수 있어야 한다).
    ask_after = 깨울 조건(값 문법은 lib/ask_after). 안 주면 ["signal"] = 사용자가 알려 주실 때.
    """
    did = (did or "").strip()
    n = _one_line(note or "")
    if not n:
        raise ValueError("사용자 답 원문(note)이 비었습니다 — 「때가 되면 알려줄게」 같은 그 말을 그대로 적습니다")
    conds = check_wake_conditions(ask_after)
    now = now or _dt.datetime.now()
    with _LOCK, _FileLock(path()):
        state = load()
        if state["broken"]:
            raise RuntimeError("원장 파일이 손상돼 있습니다 — 덮어쓰지 않고 멈춥니다: " + path())
        hit, rest = None, []
        for it in state["items"]:
            if hit is None and it.get("id") == did:
                hit = it
            else:
                rest.append(it)
        if hit is None:
            raise KeyError("지금 사용자 차례인 항목이 아닙니다: " + (did or "(빈 값)"))
        moved = dict(hit)
        moved["waiting_since"] = now.strftime("%Y-%m-%d %H:%M")
        moved["wait_note"] = n[:WAIT_NOTE_MAX]
        moved["ask_after"] = conds
        state["items"] = rest
        state["waiting"] = list(state.get("waiting") or []) + [moved]
        _save(state)
    return dict(moved)


def wake(did: str, now: _dt.datetime = None, note: str = None) -> dict:
    """「사용자 신호 기다림」에서 다시 사용자 차례로 — waiting → items. 기다렸던 기록(wait_note·ask_after)은 그대로 둔다."""
    did = (did or "").strip()
    now = now or _dt.datetime.now()
    with _LOCK, _FileLock(path()):
        state = load()
        if state["broken"]:
            raise RuntimeError("원장 파일이 손상돼 있습니다 — 덮어쓰지 않고 멈춥니다: " + path())
        waiting = list(state.get("waiting") or [])
        hit = None
        for k, it in enumerate(waiting):
            if it.get("id") == did:
                hit = waiting.pop(k)
                break
        if hit is None:
            raise KeyError("사용자 신호 기다림 항목이 아닙니다: " + (did or "(빈 값)"))
        back = dict(hit)
        back["woke_at"] = now.strftime("%Y-%m-%d %H:%M")
        w = _one_line(note or "")
        if w:
            back["wake_note"] = w[:WAIT_NOTE_MAX]
        state["waiting"] = waiting
        state["items"] = list(state["items"]) + [back]
        _save(state)
    return dict(back)


def practice_map(state: dict = None, sealed: dict = None, root: str = None) -> dict:
    """대기 중인 결정마다 연습 추천이 있나 — {결정 번호: 참/거짓}. **내용은 싣지 않는다.**

    창구(건수)와 도구(아직 안 적은 목록)가 같은 함수를 부른다 — 따로 세면 둘이 갈린다.
    """
    st = state if state is not None else load(root)
    got = sealed if sealed is not None else _sr.read(sealed_path(root))
    recs = got.get("records") or []
    return {it.get("id"): _sr.find(recs, it.get("id"), _sr.KIND_PRACTICE,
                                   asked_at=_one_line(it.get("asked_at"))) is not None
            for it in (st.get("items") or [])}


def resolve(did: str, note: str = None, now: _dt.datetime = None,
            chosen: str = None, match: bool = None, domain: str = None,
            reversibility: str = None, recommendation: str = None,
            log_path: str = None, practice_match: bool = None) -> dict:
    """대기 해제 — 삭제가 아니라 resolved 로 옮긴다(기록 보존) + **자동 채점**.

    채점은 **채점거리가 있을 때만** 돈다: 해제하면서 선택·일치 여부·영역·가역성을 주었거나,
    등록 때 그 칸들이 이미 적혀 있을 때. 옛 방식 호출(`resolve(did, note=…)`)에 등록도
    옛 모양이면 **아무 칸도 안 생기고 장부에도 아무것도 안 쓴다** — 그 형태가 계속 돌아야
    하고(오늘 아침에도 쓴 형태다), 시험이 실 장부를 만지는 사고도 이 성질이 막는다.

    장부 쓰기가 실패해도 **표본은 잃지 않는다**: 채점 결과는 원장(resolved)에 먼저 들어가고,
    장부는 그 줄의 이어쓰기다. 실패 사실은 반환값 `log_error` 로 **말한다**(조용한 실패 금지).

    봉인·연습 추천(2026-09-29):
      · 봉인된 결정이면 봉인 장부에서 PM 추천을 꺼내 공개·채점한다. 해제 때 `recommendation` 을
        주면 **거부**한다(ValueError · 아무것도 안 씀). 봉인 줄을 못 찾으면 해제는 하되 추천 없이
        채점하고 `seal_error` 로 말한다 — 사용자 답을 봉인 분실 때문에 못 적으면 그게 더 큰 손실이다
      · 연습 추천이 있으면 `recommendation_log.score_practice`(PM 과 같은 `score`)로 채점한다.
        `practice_match` 는 기계가 못 가릴 때만 사람이 밝히는 값이다(`match` 와 같은 자리)
    """
    did = (did or "").strip()
    now = now or _dt.datetime.now()
    line = None
    with _LOCK, _FileLock(path()):
        state = load()
        if state["broken"]:
            raise RuntimeError("원장 파일이 손상돼 있습니다 — 덮어쓰지 않고 멈춥니다: " + path())
        hit = None
        rest = []
        for it in state["items"]:
            if hit is None and it.get("id") == did:
                hit = it
            else:
                rest.append(it)
        rest_waiting = list(state.get("waiting") or [])
        if hit is None:
            # 「사용자 신호 기다림」에서도 푼다 — 사용자가 신호와 함께 바로 답하시는 경우
            for n, it in enumerate(rest_waiting):
                if it.get("id") == did:
                    hit = rest_waiting.pop(n)
                    break
        if hit is None:
            raise KeyError("그런 대기 항목이 없습니다: " + (did or "(빈 값)"))
        seal = _one_line(hit.get("rec_sealed")) if item_rec_sealed(hit) else ""
        if seal and _one_line(recommendation):
            raise ValueError("봉인된 추천은 해제 때 바꿀 수 없습니다(%s) — 사용자가 고르신 뒤 고친 "
                             "추천은 채점이 아닙니다" % did)
        rec_at_ask = item_recommendation(hit)
        sp = sealed_path()
        sealed_got = _sr.read(sp)
        records = sealed_got["records"]
        practice = _sr.find(records, did, _sr.KIND_PRACTICE,
                            asked_at=_one_line(hit.get("asked_at")))
        if practice_match is not None and practice is None:
            raise ValueError("이 결정에는 연습 추천이 없습니다 — --practice-match 를 뺍니다(%s)" % did)
        seal_error = ""
        if sealed_got["unreadable_file"]:
            seal_error = "봉인 장부를 열 수 없습니다(%s)" % sp
        elif sealed_got["bad"]:
            seal_error = "봉인 장부에 못 읽은 줄 %d개 — 그 줄의 추천은 못 찾습니다(%s)" % (
                len(sealed_got["bad"]), sp)
        done = dict(hit)
        done["resolved_at"] = now.strftime("%Y-%m-%d %H:%M")
        n = _one_line(note or "")
        if n:
            done["note"] = n[:QUESTION_MAX]

        # ── 봉인 공개 · 먼저 보였나 ──
        if seal:
            pm_line = _sr.find(records, did, _sr.KIND_PM, seal=seal)
            if pm_line is not None:
                done["recommendation"] = _one_line(pm_line.get("recommendation"))
            else:
                done["seal_missing"] = True
                seal_error = ("봉인한 추천을 못 찾았습니다 — 추천 없이 채점합니다"
                              + (" · " + seal_error if seal_error else ""))
            done["rec_shown"] = False
        elif rec_at_ask:
            done["rec_shown"] = True
        if practice is not None:
            done["practice_pick"] = _one_line(practice.get("pick"))
            done["practice_confidence"] = _one_line(practice.get("confidence"))
            done["practice_why"] = _one_line(practice.get("why"))
            done["practice_at"] = _one_line(practice.get("at"))

        # ── 채점 (해제 때 준 값이 등록 때 값을 덮는다 — 나중에 안 것이 더 정확하다) ──
        if _one_line(recommendation):
            done["recommendation"] = _one_line(recommendation)
        if _one_line(domain):
            done["domain"] = _one_line(domain)
        if _one_line(reversibility):
            done["reversibility"] = _rl.norm_reversibility(reversibility)
        cho = _one_line(chosen or "")
        if cho:
            done["chosen"] = cho[:QUESTION_MAX]
        given = bool(cho) or match is not None or practice_match is not None
        carried = bool(item_recommendation(done) or item_domain(done)
                       or "reversibility" in done or practice is not None or seal)
        if given or carried:
            verdict, basis = _rl.score(item_recommendation(done), item_chosen(done),
                                       options=item_options(done), override=match)
            if verdict is not None:
                done["match"] = verdict
            else:
                done.pop("match", None)
            done["match_basis"] = basis
            p_verdict, p_basis = None, ""
            if practice is not None:
                p_verdict, p_basis = _rl.score_practice(
                    done["practice_pick"], item_chosen(done), options=item_options(done),
                    override=practice_match)
                if p_verdict is not None:
                    done["practice_match"] = p_verdict
                else:
                    done.pop("practice_match", None)
                done["practice_basis"] = p_basis
            line = _rl.make_line(decision_id=done.get("id"), issue=done.get("issue"),
                                 decision=done.get("question"),
                                 recommended=item_recommendation(done),
                                 chosen=item_chosen(done), match=verdict, basis=basis,
                                 reversibility=item_reversibility(done),
                                 domain=item_domain(done), now=now,
                                 rec_shown=item_rec_shown(done),
                                 practice_pick=done.get("practice_pick") or "",
                                 practice_confidence=done.get("practice_confidence") or "",
                                 practice_match=p_verdict, practice_basis=p_basis)

        state["items"] = rest
        state["waiting"] = rest_waiting
        state["resolved"] = list(state["resolved"]) + [done]
        _save(state)

    out = dict(done)
    if seal_error:
        out["seal_error"] = seal_error
    if line is not None:
        try:
            out["log_path"] = _rl.append(line, log_path=log_path)
        except OSError as e:      # 장부를 못 써도 원장의 채점은 남는다 — 다만 말한다
            out["log_error"] = "%s: %s" % (type(e).__name__, e)
    return out
