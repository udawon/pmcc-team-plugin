"""sealed_recs — 사용자 결정 전까지 봉인하는 추천 장부 (ISS-2026-09-29-codex-cross-review).

왜 있나 (사용자 담당 만들기 인터뷰 확정 2026-09-29 · 이슈 22:31~22:58 줄)
------------------------------------------------------------------
  · Q1-2 나 — second-me 는 사용자께 결정을 여쭐 때마다 **연습 추천**을 하나 만들어 두되
    사용자께 보이지 않는다(그림자 연습). 같은 결정들에서 PM 추천과 견준다
  · Q2 가  — 트리플AI 시안·문안은 추천 없이 사용자가 먼저 고르신다. PM 추천은 **봉인**했다가
    고르신 뒤에 공개한다
두 가지 모두 「사용자가 고르시기 전에는 내용이 어디에도 안 나오는 추천」이라 한 장부에 둔다.

왜 결정 원장(decisions_pending.json)에 칸을 붙이지 않았나 — 자리의 트레이드오프
  원장에 붙이면 한 파일이라 쓰기가 한 번에 끝나는 장점이 있다. 그러나 원장은
    ① git 이 추적한다(.gitignore 되살리기 줄) — 봉인 중인 추천이 커밋 이력에 남는다
    ② 트리플AI 복사본에 **들어간다**(trial_workspace 규칙 `.pmcc/state/(?!decisions_pending…)`)
       — Codex·Grok 이 저장소 전체를 볼 때 봉인 중인 추천도 같이 본다
    ③ second-me 가 결정을 읽으러 원장을 열면 봉인한 PM 추천이 바로 옆 칸에 있다
       — 연습 추천이 PM 추천을 베끼면 「같은 결정 비교」가 아무것도 재지 못한다
  그래서 **원장 옆자리(같은 폴더)의 별도 장부**로 뒀다. 이 폴더는 `.pmcc/state/*` 로
  git 에서 빠지고 복사본에서도 기계 상태로 빠진다. 대가: 해제할 때 두 파일을 맞춰 읽어야 한다
  — 맞추는 일은 `decisions.resolve()` 한 곳이 원장 잠금 안에서 한다.

★「봉인」의 범위(정직하게): 사용자 눈에 닿는 **화면·창구·목록 명령**에 내용이 안 나온다는 뜻이다.
  파일을 직접 여는 것까지 막는 자물쇠가 아니다(헌법 「안전 가드」 — 방지턱이지 자물쇠가 아니다).
  PM 이 사용자 대화창에서 치는 명령 글자(예: `--recommendation "…" --seal`)는 사용자 화면에 보인다.

장부 한 줄 — 공통 칸 `at`·`by`·`kind` (기억 「새 장부는 공통 모양 먼저」) + `id`·`issue`·`asked_at`
    kind "practice"  by "second-me"  pick · confidence(높음|중간|낮음) · why(근거 한 줄)
    kind "pm"        by "pm"         recommendation · seal(원장 항목의 `rec_sealed` 와 같은 값)
  · 연습 줄은 결정 원장 항목의 `asked_at` 과 **함께** 맞춰 찾는다 — 원장을 옛 사본으로 되돌려
    같은 번호가 다시 나와도 옛 연습 줄이 새 결정에 붙지 않게
  · PM 줄은 원장 항목에 적힌 봉인 표(`seal`)가 같아야 붙는다 — 저장 실패로 남은 고아 줄이
    같은 번호의 새 결정에 붙어 남의 추천으로 채점되는 것을 막는다
  · 같은 결정·같은 갈래 줄이 여럿이면 **맨 앞 줄**이 이긴다 — 봉인은 「먼저 적은 것」이 약속이다.
    뒤에 덧붙인 줄로 추천을 바꿀 수 없게 한다(쓰는 쪽은 두 번째 줄을 아예 거부한다)

이 모듈은 줄 만들기·검사·덧붙이기·읽기·찾기만 한다. 대기 중인 결정인지 확인하는 일과
채점은 `lib/decisions.py`, 세는 일은 `lib/number_desk.py` 가 한다(헌법 §1-2 ②).

주의: 시스템 python3 = 3.9 — 3.10+ 전용 문법 금지. 표준 라이브러리만 쓴다.
"""
from __future__ import annotations

import datetime as _dt
import json
import os
import re

try:
    import fcntl
except ImportError:  # pragma: no cover — POSIX 전용 환경 가정
    fcntl = None

FILE_NAME = "decisions_sealed.jsonl"
ENV_PATH = "PMCC_SEALED_RECS_PATH"          # 시험·검증용 경로 주입

KIND_PRACTICE = "practice"
KIND_PM = "pm"
KINDS = (KIND_PRACTICE, KIND_PM)
BY_SECOND_ME = "second-me"
BY_PM = "pm"

CONFIDENCES = ("높음", "중간", "낮음")
WHY_MAX = 300                                 # 근거 한 줄 상한 — 넘으면 자르지 않고 거부한다
TEXT_MAX = 300                                # 고른 것·추천 한 줄 상한
STAMP = "%Y-%m-%d %H:%M:%S"

_SPACE_RE = re.compile(r"\s+")
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}")


class SealError(ValueError):
    """장부에 쓸 수 없는 줄 — 사람 말로 사유를 담는다."""


def _one_line(text) -> str:
    return _SPACE_RE.sub(" ", str(text or "")).strip()


# ─── 경로 ────────────────────────────────────────────────────────────
def path(root=None, decisions_path=None) -> str:
    """장부 자리. 순서는 **환경변수 > 결정 원장 옆자리**.

    옆자리로 정한 이유: 시험은 `PMCC_DECISIONS_PATH` 로 원장을 임시 폴더에 둔다. 봉인 장부가
    그 옆을 따라가면 시험이 실장부를 만질 길이 따로 생기지 않는다(새 환경변수를 잊어도 안전하다).
    """
    env = (os.environ.get(ENV_PATH) or "").strip()
    if env:
        return os.path.expanduser(env)
    if not decisions_path:
        try:                                   # 순환 import 를 피해 쓸 때만 부른다
            from . import decisions as _dec
        except ImportError:                    # pragma: no cover — 단독 실행
            import decisions as _dec
        decisions_path = _dec.path(root)
    return os.path.join(os.path.dirname(str(decisions_path)), FILE_NAME)


# ─── 줄 만들기 ───────────────────────────────────────────────────────
def _need(text, what, limit=TEXT_MAX) -> str:
    s = _one_line(text)
    if not s:
        raise SealError("%s 이(가) 비었습니다" % what)
    if limit is not None and len(s) > limit:
        raise SealError("%s 이(가) 깁니다(%d자 > %d자) — 자르지 않습니다. 줄여서 다시 적어 주세요"
                        % (what, len(s), limit))
    return s


def _base(kind, by, decision_id, issue, asked_at, now) -> dict:
    return {"at": (now or _dt.datetime.now()).strftime(STAMP), "by": by, "kind": kind,
            "id": _need(decision_id, "결정 번호"), "issue": _need(issue, "이슈 ID"),
            "asked_at": _one_line(asked_at)}


def make_practice(decision_id, issue, asked_at, pick, confidence, why, now=None) -> dict:
    """second-me 연습 추천 한 줄 — 확신도는 높음·중간·낮음 셋 중 하나."""
    conf = _one_line(confidence)
    if conf not in CONFIDENCES:
        raise SealError("확신도는 %s 중 하나입니다 — 받은 값: %r" % ("·".join(CONFIDENCES), confidence))
    rec = _base(KIND_PRACTICE, BY_SECOND_ME, decision_id, issue, asked_at, now)
    rec.update({"pick": _need(pick, "고른 것"), "confidence": conf,
                "why": _need(why, "근거 한 줄", WHY_MAX)})
    return _checked(rec)


def make_pm(decision_id, issue, asked_at, recommendation, seal, now=None) -> dict:
    """봉인한 PM 추천 한 줄 — `seal` 은 원장 항목의 `rec_sealed` 값과 같아야 나중에 붙는다."""
    rec = _base(KIND_PM, BY_PM, decision_id, issue, asked_at, now)
    # 추천안에는 길이 상한을 두지 않는다 — 원장의 `recommendation` 칸에도 없다(실물에 수백 자
    # 추천이 있다). 봉인했다는 이유로 적을 수 있는 추천의 모양이 달라지면 안 된다.
    rec.update({"recommendation": _need(recommendation, "추천안", None),
                "seal": _need(seal, "봉인 표")})
    return _checked(rec)


def validate(rec):
    """한 줄의 **모양** 검사 — 문제 문장, 없으면 None."""
    if not isinstance(rec, dict):
        return "사전이 아님"
    for k in ("at", "by", "kind", "id", "issue"):
        v = rec.get(k)
        if not (isinstance(v, str) and v.strip()):
            return "필수 칸 %s 없음" % k
    if not _DAY_RE.match(rec["at"]):
        return "at 날짜를 못 읽음"
    kind = rec["kind"]
    if kind == KIND_PRACTICE:
        if rec.get("by") != BY_SECOND_ME:
            return "연습 추천의 by 는 second-me 여야 함"
        if rec.get("confidence") not in CONFIDENCES:
            return "확신도가 %s 중 하나가 아님" % "·".join(CONFIDENCES)
        for k in ("pick", "why"):
            if not _one_line(rec.get(k)):
                return "%s 없음" % k
        return None
    if kind == KIND_PM:
        for k in ("recommendation", "seal"):
            if not _one_line(rec.get(k)):
                return "%s 없음" % k
        return None
    return "모르는 kind %r" % kind


def _checked(rec) -> dict:
    prob = validate(rec)
    if prob:
        raise SealError("장부에 쓸 수 없는 줄 — %s" % prob)
    return rec


# ─── 쓰기 ────────────────────────────────────────────────────────────
def append(rec, p=None) -> str:
    """검사를 통과한 줄만 **한 줄** 덧붙인다. 틀린 줄이면 파일을 열지도 않는다.

    끝 줄바꿈이 없는 파일(손으로 고친 장부)이면 줄바꿈을 먼저 넣는다 — 안 넣으면 두 줄이
    한 줄로 붙어 **둘 다** 못 읽는 줄이 된다(triple_ai_scores.append 와 같은 처방).
    """
    _checked(rec)
    p = p or path()
    d = os.path.dirname(p)
    if d:
        os.makedirs(d, exist_ok=True)
    line = (json.dumps(rec, ensure_ascii=False) + "\n").encode("utf-8")
    with open(p, "a+b") as fh:
        if fcntl is not None:
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
        try:
            fh.seek(0, os.SEEK_END)
            if fh.tell() > 0:
                fh.seek(-1, os.SEEK_END)
                if fh.read(1) != b"\n":
                    fh.seek(0, os.SEEK_END)
                    fh.write(b"\n")
            fh.seek(0, os.SEEK_END)
            fh.write(line)
            fh.flush()
            os.fsync(fh.fileno())
        finally:
            if fcntl is not None:
                fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    try:
        os.chmod(p, 0o600)          # 사용자 판단을 짐작한 기록 — 권한을 넓히지 않는다
    except OSError:
        pass
    return p


# ─── 읽기 ────────────────────────────────────────────────────────────
SAMPLE_TEXT = 40


def read(p=None) -> dict:
    """{path, exists, unreadable_file, lines, counted, records, bad[{line, why, text}]}.

    ★「없다」와 「못 읽는다」를 가른다. 못 읽은 줄은 버리지 않고 센다 — lines == counted + bad.
    """
    p = p or path()
    out = {"path": p, "exists": os.path.exists(p), "unreadable_file": False,
           "lines": 0, "counted": 0, "records": [], "bad": []}
    if not out["exists"]:
        return out
    try:
        fh = open(p, encoding="utf-8", errors="replace")
    except OSError:
        out["unreadable_file"] = True
        return out
    with fh:
        for no, raw in enumerate(fh, 1):
            text = raw.strip()
            if not text:
                continue
            out["lines"] += 1
            try:
                rec = json.loads(text)
            except ValueError:
                out["bad"].append({"line": no, "why": "깨진 JSON", "text": text[:SAMPLE_TEXT]})
                continue
            prob = validate(rec)
            if prob:
                out["bad"].append({"line": no, "why": prob, "text": text[:SAMPLE_TEXT]})
                continue
            out["records"].append(rec)
    out["counted"] = len(out["records"])
    return out


def find(records, decision_id, kind, asked_at=None, seal=None):
    """같은 결정·같은 갈래의 **맨 앞** 줄 (없으면 None).

    asked_at·seal 을 주면 그것까지 같아야 붙는다(모듈 머리말의 고아 줄·옛 번호 처방).
    """
    did = _one_line(decision_id)
    for rec in records or []:
        if rec.get("kind") != kind or _one_line(rec.get("id")) != did:
            continue
        if asked_at is not None and _one_line(rec.get("asked_at")) != _one_line(asked_at):
            continue
        if seal is not None and _one_line(rec.get("seal")) != _one_line(seal):
            continue
        return rec
    return None


# ─── 검진 ────────────────────────────────────────────────────────────
OK, WARN, FAIL = "정상", "주의", "결함"
NAME = "봉인 추천 장부"


def findings(root=None, p=None) -> list:
    """[(등급, 이름, 설명)] — 검진(doctor)은 이 값을 **그대로** 쓴다(산식 두 벌 금지).

    · 파일을 못 열거나 못 읽은 줄이 있으면 [결함] — 그 줄의 추천은 해제 때 못 찾아 채점에서 빠진다
    · 없으면 [정상] — 아직 봉인한 추천이 없는 것은 고장이 아니다
    · 건수만 말한다 — 봉인 중인 **내용**은 검진 출력에도 싣지 않는다
    """
    got = read(p or path(root))
    rel = got["path"]
    if got["unreadable_file"]:
        return [(FAIL, NAME, "장부를 열 수 없습니다 — 없는 것이 아니라 못 읽는 것입니다 (%s)" % rel)]
    if not got["exists"]:
        return [(OK, NAME, "장부 없음 — 아직 봉인한 추천이 없습니다")]
    n_pr = sum(1 for r in got["records"] if r.get("kind") == KIND_PRACTICE)
    n_pm = sum(1 for r in got["records"] if r.get("kind") == KIND_PM)
    head = "연습 %d줄 · PM 봉인 %d줄" % (n_pr, n_pm)
    if got["bad"]:
        try:                                   # 「외 N건」 서식 정본 — 두 벌 금지
            from . import number_desk as _desk
        except ImportError:                    # pragma: no cover — 단독 실행
            import number_desk as _desk
        smp = _desk.brief(["%d행 %s" % (b["line"], b["why"]) for b in got["bad"]], 3)
        return [(FAIL, NAME, "못 읽은 줄 %d개 — 그 줄의 추천은 해제 때 못 찾아 채점에서 빠집니다 "
                             "(%s · %s)" % (len(got["bad"]), smp, head))]
    return [(OK, NAME, head)]
