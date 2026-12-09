"""cand_watch — 파생 후보의 재등장 판정 · 자동 시효 · 알림 완화 (사용자 결정 D3 2026-09-06).

★지금 상태 — **자동 시효(자동 기각)는 사용자 보류**다: 2026-09-07 · DEC-20260907-65.
  폐기가 아니라 보류다. 켜기 전에 채울 조건은 ISS-2026-09-07-cand-expire-preflight 에 있다
  (되살리기 도구 · 결과를 보는 화면 · 문턱 재조정 → 그다음 50건씩 시험 집행).
  ★**재등장 판정은 그대로 켜져 있다** — 보류된 것은 자동 기각 하나뿐이다. 둘을 뭉쳐
   「D3 는 꺼져 있다」로 읽으면 지금 돌고 있는 것을 안 도는 것으로 본다.

왜 있나 (실측 · ISS-2026-09-05-pmcc-self-audit)
----------------------------------------------
후보가 4,360건(미처분 834 · 기각 3,502 · 승격 24)까지 쌓였고 「24시간 넘게 미처분 N건」
알림이 2시간마다 늘 켜져 있었다. 늘 켜진 신호는 사람에게 무시를 학습시킨다.

사용자가 고르신 처방은 **둘 다**다 — 기계가 쓸어내되, **3번 이상 다시 온 것은 자동 기각에서
빼고 PM 이 판정한다.**

★지난 두 번의 일괄 기각(2026-08-12 987건 · 2026-09-02 2,496건)에 붙은 사유는 이름이
  「낡음(대상 소멸)」인데, 실제로 확인한 것은 **출처 일감이 끝났다**뿐이었다. 표본 하나를
  열어 보니 그 발견의 대상 코드는 오늘도 그대로 있다(_migration/cutover_second_me.py 의
  CURATED). 그래서 이 모듈이 붙이는 사유는 **본 것만** 적는다. 「대상 소멸」이라 쓰지 않는다.

세 가지 장치
------------
① **지문(fingerprint)** — 같은 발견이 다시 온 것을 알아본다.
   변하는 것(날짜·시각·**세는** 숫자·줄번호·강조 기호·공백)만 지우고 **대상은 남긴다.**
   경로를 통째로 지우지 않는 이유: 지우면 서로 다른 파일의 발견이 한 덩어리로 뭉개지고,
   그러면 다른 발견이 조용히 사라진다. 이 저장소의 판단 기준은 「중복은 처분 2택으로
   걸러지지만 유실은 영영 안 보인다」이므로 **애매하면 다른 것으로 본다** —
   정규화하고 남은 알맹이가 MIN_SIGNAL_CHARS 보다 짧으면 지문을 아예 안 만든다(빈 문자열).

   ★판정은 **두 단계**다: 지문(앞 FP_BUCKET 글자의 해시)으로 후보를 좁히고, 마지막 판정은
     **한쪽이 다른 쪽의 앞부분인가**(same_finding)로 한다. 앞 60글자만 같으면 같다고 보면,
     같은 머리말로 시작하는 서로 다른 발견이 한 장으로 뭉개진다 — ⓒ 가 금지한 쪽이다.
     반대로 「완전히 같아야 한다」로 좁히면 뒤에 한 마디 덧붙은 같은 발견을 못 잡는다.
     앞부분 포함 관계는 그 사이를 지킨다: 숫자·날짜만 다른 같은 문장은 정규화 후 **완전히
     같아지고**, 뒤에 덧붙은 문장은 앞부분이 그대로라 잡히며, 중간이 갈라지면 남이 된다.

② **「몇 번째」는 날짜로 센다** (seen_count = 등장한 서로 다른 날 수).
   같은 회차에서 담당 9명이 같은 결함을 적는 일이 흔하다 — 그것을 9번으로 세면 ⓑ 의
   자동 기각 제외선이 곧바로 무의미해진다. 「다시 왔다」는 **다른 날 또 왔다**는 뜻이다.

③ **닫을 때는 상한을 지킨다** — 한 회차 EXPIRE_MAX_PER_RUN 건까지, 그보다 훨씬 많으면
   (EXPIRE_SANITY_MAX 초과) **아무것도 안 닫고 알린다.** 데몬 백스톱의 검증된 두 겹
   (BACKSTOP_MAX_PER_TICK / BACKSTOP_SANITY_MAX)과 같은 모양이다: 많이 밀린 것과
   무언가 고장 난 것은 다르게 다뤄야 한다. 과거 2,496건 일괄 처리가 사유를 뭉갠 부류라
   같은 일이 사람 없이 되풀이되면 안 된다.

④ **합쳐도 글자는 안 사라진다** (2026-09-06 반증이 실물로 깨뜨린 자리의 처방).
   지문 판정은 추정이라 언제든 틀린다. 그 추정 위에 **되돌릴 수 없는 유실**이 얹혀 있었다 —
   「5회차 1번…」이 있는 상태에서 「5회차 4번…」이 들어오자 카드가 0장 생기고 그 글이
   후보 더미 어디에도 안 남았다. 이제 합칠 때 **들어온 글 원문을 그 카드 안에 통째로**
   넣는다(seen_texts · 자르지 않는다 · 읽는 함수는 absorbed_texts).
   ★안전을 **판정 품질에 기대지 않는다** — 판정이 나빠지면 카드가 한 장 더 생기거나
     보관 목록이 길어질 뿐이다. 헌법 §5 「발견은 방치 상태가 없다」가 이 자리의 기준이다.
   ★그런데 이 보호는 **합치기 경로에만** 닿았다(재반증 2026-09-07). 같은 데이터가 지나는
     **더 위쪽 관문** 둘이 남아 있었다: ⓐ 훅의 중복 판정이 앞 60글자만 보고 뒤가 다른 글을
     버렸다(`hooks/outbox_capture.write_candidates` — 거기서 전문 대조로 고쳤다)
     ⓑ 이 파일의 읽고-고치고-쓰기에 잠금이 없어 동시 8건 중 7건이 덮였다(위 ⓪).
     교훈: **보호를 새 코드에 얹기 전에 같은 데이터가 지나는 위쪽 관문을 먼저 센다.**

⑤ **「같은 대상」 신호** — 글자가 아니라 무엇에 대한 말인가로 본다(subject_keys).
   같은 결함이 6일에 걸쳐 7번 올라왔는데 전부 「1번째」로 세던 자리의 처방이다.
   **닫지 않기 위해서만** 쓴다 — 합치지도 기각하지도 않는다(틀려도 손해가 「PM 이 한 장 더
   본다」뿐인 쪽으로만 쓴다). 못 잡는 범위는 그 절의 주석에 적어 두었다.

누가 부르나 (2026-09-06 현재 — **있는 그대로 적는다**)
  ① 재등장 판정 → `hooks/outbox_capture.write_candidates` 가 부른다(훅·데몬 백스톱·
     대본 정산이 전부 그 함수를 지난다). **켜져 있다.**
  ② 자동 시효 → `tools/cand_expire.py` 뿐이다. **데몬에 안 걸었다** — 사람 없이 도는
     일괄 처분이라 첫 회차는 PM 이 눈으로 보고 켜는 것이 맞다고 봤다(사용자께 회부).
  ③ 알림 게이트 → `lib/daemon._tick_aging`. **켜져 있다.**
  ④ 재등장 숫자 → `lib/number_desk.cand_profile`. ★그 값을 **화면·검진에서 읽는 곳은
     아직 없다** — 읽는 곳이 없으면 표시가 아니다(PM 보고에 적었다).
  ⑤ 「같은 대상」 보류 → `plan_expire` 안에서만 쓰고, 사람에게는 `cand_expire.py` 미리보기
     화면의 「그중 N건은 같은 대상이 여러 날」 줄로 나간다. **창구·검진에는 아직 안 걸었다**
     (number_desk 를 다른 담당이 만지는 중이라 손대지 않았다 — PM 보고에 적었다).
  ⑥ 합쳐 들어온 글(absorbed_texts) → `plan_expire` 가 두 자리에 실어 보내고
     `tools/cand_expire.py` 미리보기가 **글의 첫 줄을 찍는다**(`--json` 은 원문 전량).
     ★2026-09-07 이전에는 부르는 곳이 `plan_expire` 하나뿐이라 **어떤 출력에도 안 찍혔다** —
       사람이 그 글에 닿으려면 JSON 을 열고 `seen_texts` 라는 칸 이름을 알아야 했다.
       읽는 곳이 없으면 보관이 아니다. **창구·검진에는 아직 안 걸었다**(같은 이유).

장부 (기억 new-ledger-common-shape · 필수 칸 at·by·kind)
  .pmcc/state/cand_expire.jsonl — 무엇을 왜 닫았는지 · 되살릴 수 있게 prev_status 포함
  .pmcc/state/cand_notice.json  — 알림 기준선(직전 발화 시점의 건수)

주의: 시스템 python3 = 3.9 — 3.10+ 전용 문법 금지. 바깥 라이브러리 금지(표준 라이브러리만).
"""
from __future__ import annotations

import contextlib
import glob
import hashlib
import json
import os
import re
import threading
import time

try:
    import fcntl                      # POSIX 전용 — 이 설치본은 macOS 고정
except ImportError:                   # pragma: no cover — 비 POSIX
    fcntl = None

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# ── 문턱값 ────────────────────────────────────────────────────────
MIN_SIGNAL_CHARS = 24     # 정규화 후 남은 알맹이가 이보다 짧으면 판정하지 않는다(= 다른 것)
FP_BUCKET = 60            # 지문(묶음 열쇠)을 만드는 글자 수 — 최종 판정은 same_finding 이 한다
PM_REVIEW_SEEN = 3        # 이만큼 다시 온 것은 기계가 안 닫는다 — PM 이 판정한다(사용자 결정 D3)
EXPIRE_MAX_PER_RUN = 50   # 한 회차에 닫는 상한 — 넘으면 다음 회차로 미룬다
EXPIRE_SANITY_MAX = 300   # 이보다 많으면 「밀린 것」이 아니라 「고장」으로 보고 아무것도 안 닫는다
SEEN_KEEP = 10            # seen_at 상세 보관 개수 (파일이 무한히 자라지 않게)
SEEN_DAYS_KEEP = 40       # seen_days 보관 개수
NOTICE_MIN_SEC = 24 * 3600

EXPIRE_LEDGER = "cand_expire.jsonl"
NOTICE_STATE = "cand_notice.json"
CARDS_LOCK = "cand_cards.lock"

CLOSED_STATES = ("done", "cancelled")
DISPOSED = ("rejected", "promoted")


# ── ⓪ 카드 잠금 — 읽고-고치고-쓰기를 프로세스 경계 너머로 묶는다 ──────────
# 재반증 실측(2026-09-07): 잠금이 없어 **동시 8건 유입 시 7건이 유실**됐다(5/5 시행).
# `_atomic_write` 의 `os.replace` 는 파일을 안 깨뜨릴 뿐 **남의 변경을 통째로 지운다** —
# 원자적 쓰기를 얹으면 오히려 유실이 더 조용해진다.
#
# 카드에 쓰는 쪽이 넷이다: 훅(SubagentStop 마다 **별개 프로세스**) · lib/daemon(60초 틱) ·
# tools/workflow_settle · 회수 도구. 이 저장소는 담당을 6개까지 동시에 돌린다. 그래서
# 스레드 락만으로는 부족하고 **파일 잠금**이라야 한다.
#
# ★새 방식을 만들지 않고 이 저장소에 이미 있는 관례를 그대로 쓴다 —
#   `lib/second_me_drafts._exclusive`(스레드 RLock + 잠금 파일 flock(LOCK_EX) · 0600).
#   같은 모양이 소유자 업무 도구 세 곳에도
#   있고(실측 2026-09-07: fcntl.flock 을 쓰는 파일 18개), 이 모듈만 빠져 있었다.
#   다른 것 하나 — 그쪽은 **비차단**(이미 돌면 거부)이고 여기는 **차단**(기다렸다 쓴다)이다.
#   훅은 거부되면 그 발견을 잃는데, 기다리는 비용은 1ms 남짓이다.
#
# 잠금 파일은 장부와 같은 상태 폴더(`.pmcc/state/`)에 **한 개**만 둔다.
#   · 카드 폴더에 두면 `issues/candidates/`(git 추적)에 잠금 파일이 쌓인다.
#   · 카드마다 두면 파일이 수천 개가 된다. 한 번 쥐는 시간이 ms 단위라 한 개로 충분하다.
_LOCK = threading.RLock()
_HELD = {}                        # 잠금 파일 경로 → 겹쳐 든 횟수 (자기 교착 방지)


def _root_of_card(card_path) -> str:
    """카드 경로에서 저장소 뿌리를 되짚는다 — `<뿌리>/issues/candidates/CAND-*.json`.

    모양이 다르면 모듈 상수 ROOT 로 떨어진다(시험 무대는 같은 모양을 쓴다).
    """
    try:
        d = os.path.dirname(os.path.abspath(str(card_path)))
        if (os.path.basename(d) == "candidates"
                and os.path.basename(os.path.dirname(d)) == "issues"):
            return os.path.dirname(os.path.dirname(d))
    except Exception:  # noqa: BLE001 — 경로가 이상해도 잠금은 걸려야 한다
        pass
    return ROOT


def cards_lock_path(root=None, card_path=None) -> str:
    r = root or (_root_of_card(card_path) if card_path else ROOT)
    return os.path.join(r, ".pmcc", "state", CARDS_LOCK)


@contextlib.contextmanager
def cards_lock(card_path=None, root=None):
    """카드를 고치는 동안 다른 프로세스를 기다리게 한다.

    ★겹쳐 들면 다시 잡지 않는다 — flock 은 같은 프로세스라도 **다른 fd** 면 부딪혀
      자기 자신에게 막힌다(교착). 겹침 횟수를 세서 바깥 한 겹만 실제로 잠근다.
    """
    lock = cards_lock_path(root=root, card_path=card_path)
    with _LOCK:
        if fcntl is None or _HELD.get(lock):      # pragma: no cover — 비 POSIX 는 스레드 락만
            _HELD[lock] = _HELD.get(lock, 0) + 1
            try:
                yield
            finally:
                _HELD[lock] -= 1
            return
        try:
            os.makedirs(os.path.dirname(lock), exist_ok=True)
            fh = open(lock, "a+")
        except OSError:      # 잠금 파일을 못 만들어도 **일 자체는 한다** — 못 잠근 채 진행
            yield            #   (막는 것보다 조금 위험한 것이 낫다: 막으면 그 발견을 잃는다)
            return
        try:
            os.chmod(lock, 0o600)
        except OSError:
            pass
        _HELD[lock] = 1
        locked = False
        try:
            try:
                fcntl.flock(fh.fileno(), fcntl.LOCK_EX)
                locked = True
            except OSError:
                pass     # ★잠금을 못 걸어도 **일은 한다**(fail-open). 여기서 막으면
                         #   그 발견을 잃는데, 유실이 이 모듈이 막으려는 바로 그것이다.
                         #   못 걸린 채 도는 것은 잠금을 넣기 전 상태와 같다 — 더 나쁘지 않다.
            yield
        finally:
            _HELD[lock] = 0
            try:
                if locked:
                    fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
            except OSError:
                pass
            finally:
                fh.close()


# ── ① 지문 ────────────────────────────────────────────────────────
# ★물결(~)은 지우지 않는다 (반증 실측 2026-09-06): 강조 기호 지우개가 `~` 를 지우는 바람에
#   `~/.claude/settings.json:21` 과 `~/.claude/settings.json:21` 이 **글자 그대로
#   같은 발견인데** 앞 60글자가 갈려 두 카드로 남았다. 대신 홈 폴더 절대경로를 `~/` 로 모은다.
_EMPH_RE = re.compile(r"[*`]+")
_ABS_RE = re.compile(re.escape(ROOT.rstrip("/")) + "/?", re.I)
_HOME = os.path.expanduser("~").rstrip("/").lower()
_HOME_RE = re.compile(re.escape(_HOME) + "/") if len(_HOME) > 1 else None
_COMPACT_DATE_RE = re.compile(r"20\d{6}")
_ISO_DATE_RE = re.compile(r"\d{4}-\d{1,2}-\d{1,2}")
_KO_DATE_RE = re.compile(r"(?:\d{2,4}\s*년\s*)?\d{1,2}\s*월\s*\d{1,2}\s*일")
_SLASH_DATE_RE = re.compile(r"(?<![\d/])\d{1,2}/\d{1,2}(?![\d/])")   # 이 저장소의 「8/28」 표기
_TIME_RE = re.compile(r"\d{1,2}:\d{2}(?::\d{2})?")
# 파일 이름 뒤의 줄번호 — `daemon.py:415` · `daemon.py:12-20` · `daemon.py:12:3`
_LINENO_RE = re.compile(r"(\.[a-z]{1,6}):\d+(?:[-:]\d+)?")
# ★**세는 숫자만** 지운다 (반증 실측 2026-09-06). 종전에는 모든 숫자를 지웠고, 그래서
#   「5회차 1번 물음」과 「5회차 4번 물음」이 한 지문이 되어 **둘째 글이 통째로
#   사라졌다.** 번호가 곧 내용인 발견이 이 저장소에는 흔하다(회차·번·조·단계·판번호).
#   가릴 수 없으면 **남기는 쪽**으로 기운다 — 못 잡으면 카드가 한 장 더 생길 뿐이고,
#   잘못 합치면 글이 사라진다. 비용이 다르다.
#   ※ 여기 없는 단위(번·번째·회차·차·단계·조·항·행)는 **내용**으로 보고 남긴다.
_COUNT_UNITS = ("건수", "건", "개월", "개", "장", "줄", "곳", "명", "쌍", "종", "벌", "통",
                "일째", "일", "시간", "분", "초", "주", "년", "글자", "자", "토큰",
                "바이트", "퍼센트", "%", "kb", "mb", "gb")
_COUNT_RE = re.compile(r"\d[\d,]*(?:\.\d+)?\s*(?:%s)" % "|".join(_COUNT_UNITS))
_WS_RE = re.compile(r"[\s　]+")
_PLACEHOLDER_RE = re.compile(r"<[dtnl]>")
_KEEP_RE = re.compile(r"[^0-9A-Za-z가-힣ㄱ-ㆎ一-鿿]+")
_DAY_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")

TITLE_CUT = 120           # 카드의 title 이 잘리는 자리 — 들어오는 글도 같은 자리에서 잘라 견준다


def normalize(text) -> str:
    """지문을 만들기 위한 정규화. **무엇을 지우는지가 곧 「같은 발견」의 정의다.**

    지운다: 강조 기호(별표·역따옴표) · 저장소 절대경로 앞머리 · 홈 폴더 표기 차이 ·
            날짜 · 시각 · 파일 뒤 줄번호 · **세는 숫자**(N건·N개·N일…) · 공백 · 대소문자 구분
    남긴다: 파일 이름·폴더·문장 · **세지 않는 숫자**(1번·5회차·3.11 판 같은 것).
            그래서 daemon.py:415 와 daemon.py:672 는 같고, daemon.py 와 number_desk.py 는 다르며,
            「5회차 1번」과 「5회차 4번」은 **다르다** — 2026-09-06 유실 사고가 난 자리다.
    """
    s = str(text or "")
    s = _EMPH_RE.sub("", s)
    s = _ABS_RE.sub("", s)
    s = s.lower()
    if _HOME_RE is not None:
        s = _HOME_RE.sub("~/", s)
    s = _COMPACT_DATE_RE.sub("<d>", s)
    s = _ISO_DATE_RE.sub("<d>", s)
    s = _KO_DATE_RE.sub("<d>", s)
    s = _SLASH_DATE_RE.sub("<d>", s)
    s = _TIME_RE.sub("<t>", s)
    s = _LINENO_RE.sub(r"\1:<l>", s)
    s = _COUNT_RE.sub("<n>", s)
    return _WS_RE.sub("", s).strip()


def signal(norm: str) -> str:
    """정규화 결과에서 **알맹이만** — 자리표시자(<d><t><n>)와 구두점을 뺀 글자.

    길이를 재는 데만 쓴다(지문 자체는 정규화 문자열 전체로 만든다). 「1,652건 / 4,318건 /
    2026-09-06」처럼 세는 숫자와 날짜뿐인 글이 서로 같은 지문을 갖는 것을 막는 자리다.
    """
    return _KEEP_RE.sub("", _PLACEHOLDER_RE.sub("", str(norm or "")))


def fingerprint(text) -> str:
    """묶음 열쇠 — 같은 발견이면 같은 값. **판정 불가면 빈 문자열**(= 다른 것으로 본다).

    같은 값이라고 곧 같은 발견은 아니다. 최종 판정은 same_finding 이 한다(앞부분 포함 관계).
    """
    return bucket_key(normalize(text))


def bucket_key(norm: str) -> str:
    if len(signal(norm)) < MIN_SIGNAL_CHARS:
        return ""
    return hashlib.sha1(norm[:FP_BUCKET].encode("utf-8", "replace")).hexdigest()[:12]


def same_finding(a_norm: str, b_norm: str) -> bool:
    """정규화된 두 글이 **같은 발견**인가 — 한쪽이 다른 쪽의 앞부분이면 같다.

    같은 문장에 숫자·날짜만 다른 것은 정규화 뒤 완전히 같아지므로 여기서 참이 된다.
    중간이 갈라지면(예: 파일 이름이 다르면) 거짓이다 — **애매하면 다른 것**(ⓒ).
    """
    if not a_norm or not b_norm:
        return False
    return a_norm.startswith(b_norm) or b_norm.startswith(a_norm)


def card_text(card) -> str:
    """카드에서 지문의 재료가 되는 글. 훅이 저장하는 title(원문 120자)과 같은 자리에서 자른다."""
    if not isinstance(card, dict):
        return ""
    for k in ("title", "quote", "summary", "body"):
        v = card.get(k)
        if isinstance(v, str) and v.strip():
            return v[:TITLE_CUT]
    return ""


def card_norm(card) -> str:
    return normalize(card_text(card))


def card_fingerprint(card) -> str:
    return fingerprint(card_text(card))


# ── 카드 읽기 ─────────────────────────────────────────────────────
def cand_dir_of(root=None) -> str:
    return os.path.join(root or ROOT, "issues", "candidates")


def load_cards(cand_dir=None, root=None):
    """[(경로, 카드dict)] — 못 읽는 파일은 건너뛴다(그 판정은 doctor 의 몫)."""
    out = []
    for p in sorted(glob.glob(os.path.join(cand_dir or cand_dir_of(root), "CAND-*.json"))):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                c = json.load(f)
            if isinstance(c, dict):
                out.append((p, c))
        except Exception:  # noqa: BLE001 — 손상 파일 하나가 판정 전체를 죽이지 않는다
            continue
    return out


def group_by_fingerprint(cards):
    """묶음 열쇠 → [(경로, 카드)]. **지문이 빈 것은 묶지 않는다**(판정 불가 = 각자 다른 것).

    같은 묶음 안에서도 **앞부분 포함 관계**(same_finding)가 성립할 때만 한 무리로 본다.
    짧은 것을 대표로 두고, 그 앞부분을 그대로 갖는 것들만 붙인다 — 앞머리만 같고 뒤가
    갈라지는 발견은 각자 남는다.
    """
    buckets = {}
    for p, c in cards:
        n = card_norm(c)
        fp = bucket_key(n)
        if not fp:
            continue
        buckets.setdefault(fp, []).append((p, c, n))
    groups = {}
    for fp, rows in buckets.items():
        rows.sort(key=lambda r: len(r[2]))       # 짧은 것이 대표 (stable — 경로 순서 유지)
        subs = []
        for p, c, n in rows:
            for rep, members in subs:
                if same_finding(n, rep):
                    members.append((p, c))
                    break
            else:
                subs.append((n, [(p, c)]))
        for i, (_rep, members) in enumerate(subs):
            groups["%s-%d" % (fp, i)] = members
    return groups


def group_index(groups):
    """경로 → 그 카드가 속한 무리. 카드마다 무리를 다시 찾지 않게."""
    idx = {}
    for members in groups.values():
        for p, _c in members:
            idx[p] = members
    return idx


def seen_days(card) -> list:
    """이 카드가 「등장한 날」 목록 — 처음 온 날(found_at) + 재등장 기록."""
    days = set()
    first = str((card or {}).get("found_at") or (card or {}).get("created") or "")[:10]
    if _DAY_RE.match(first):
        days.add(first)
    for d in (card or {}).get("seen_days") or []:
        d = str(d)[:10]
        if _DAY_RE.match(d):
            days.add(d)
    for e in (card or {}).get("seen_at") or []:
        d = str((e or {}).get("at") if isinstance(e, dict) else e)[:10]
        if _DAY_RE.match(d):
            days.add(d)
    return sorted(days)


def seen_count(card) -> int:
    """이 발견이 **몇 번** 왔나 = 등장한 서로 다른 날 수. 날짜를 하나도 못 읽으면 1."""
    return max(1, len(seen_days(card)))


def group_seen_count(group) -> int:
    """같은 지문의 카드들을 하나의 발견으로 보고 센 등장 횟수(= 날 수의 합집합)."""
    days = set()
    for _p, c in group:
        days.update(seen_days(c))
    return max(1, len(days))


def occurrence_count(path, card, index=None) -> int:
    """이 카드가 가리키는 발견의 등장 횟수 — 형제 카드(같은 발견)까지 합쳐 본다.

    옛 카드 4,360건에는 seen_count 가 없다. 그때는 **같은 발견의 카드가 여러 장 있다는 것**
    자체가 재등장의 증거다 — 그 시절에는 다시 올 때마다 새 카드를 만들었기 때문이다.
    """
    members = (index or {}).get(path)
    if members:
        return group_seen_count(members)
    return seen_count(card)


def related_issues(card) -> list:
    """이 발견이 붙어 있는 일감 전부 — 처음 출처 + 다시 온 출처."""
    out = []
    for v in [(card or {}).get("src_issue"), (card or {}).get("issue")]:
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
    for v in (card or {}).get("seen_issues") or []:
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
    for e in (card or {}).get("seen_at") or []:
        v = (e or {}).get("src_issue") if isinstance(e, dict) else None
        if isinstance(v, str) and v.strip():
            out.append(v.strip())
    seen, uniq = set(), []
    for v in out:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


# ── ①-2 「같은 대상」 신호 — 글자가 아니라 **무엇에 대한 말인가**를 본다 ─────────
#
# 왜 이것이 따로 있나 (반증 실측 2026-09-06)
#   지문은 **글자**를 본다. 그런데 담당들은 같은 결함을 매번 다른 문장으로 적는다 —
#   소유자 업무 시험 하나의 날짜 하드코딩이 6일에 걸쳐 7번 올라왔는데
#   장치는 전부 「1번째」로 셌고, 그중 하나가 자동 기각 목록에 올라 있었다.
#   사용자 결정 D3 의 「3번 이상 다시 온 것은 빼고 PM 이 판정한다」가 바로 그 부류를 위한
#   것인데 그 부류가 통째로 빠져나갔다.
#
# ★이 신호는 **닫지 않기 위해서만** 쓴다 — 합치지도, 기각하지도, 카드를 고치지도 않는다.
#   틀렸을 때 손해가 「PM 이 카드를 한 장 더 본다」뿐이기 때문이다. 같은 신호를 합치기에
#   쓰면 서로 다른 발견이 한 장이 되고 글이 사라진다(그쪽이 오늘 난 사고다).
#   실측으로도 그렇다: `test_number_desk_agents` 를 말하는 카드 23장은 **한 발견이 아니다**
#   (「구현이 없어 빨갛다」와 「그 시험이 실 장부를 읽는다」가 섞여 있다). 그래서 이 신호의
#   결론은 언제나 「PM 이 보십시오」이지 「같은 것이다」가 아니다.
#
# 못 잡는 범위 (알고 적는다 · 이 목록이 곧 이 장치의 한계다)
#   ⓐ 공통 이름이 없는 순수 산문 발견 — 같은 말을 다르게 쓰면 못 잡는다
#   ⓑ 너무 흔한 이름(safety_guard 57장 · second_me_drafts 46장 · 소유자 업무 장부 41장)은
#      **일부러 뺀다** — 서로 무관한 발견이 한꺼번에 붙잡히기 때문이다.
#      ★크기는 작다(PM 재현 2026-09-07 · 실 후보 4,409장): 배제를 통째로 끄면
#        닫기 대상 331 → 328 · PM 판정 40 → 43 으로 **3장** 움직인다. 처음 이 주석은
#        「수십 장이 붙잡혀 자동 시효가 죽는다」라 적었는데 실측과 다르다. 또 그때 든 예
#        `doctor.py` 는 9글자라 **SUBJECT_MIN_LEN(10)에 걸려 애초에 대상 추출조차 안 된다**
#        — 흔함(df) 배제의 예가 될 수 없다. 틀린 근거는 없는 근거보다 나쁘다
#   ⓒ 이름이 바뀐 대상(파일 이름을 고친 뒤의 같은 결함)은 다른 대상으로 본다
#   ⓓ 흔함의 기준(df)은 **후보 더미가 바뀌면 함께 바뀐다** — 오늘 붙잡힌 카드가 내일은
#      안 붙잡힐 수 있다. 닫는 쪽이 아니라 미루는 쪽 판단이라 그대로 둔다
SUBJECT_DF_MAX = 30       # 이보다 많은 카드에 나오는 이름은 「대상」이 아니라 그냥 흔한 말이다
SUBJECT_MIN_LEN = 10      # 짧은 이름(예: a.py)은 우연히 겹친다 — 대상으로 안 본다
_SUBJ_FILE_RE = re.compile(
    r"[A-Za-z0-9_.-]+\.(?:py|js|jsonl|json|md|html|css|sh|yml|yaml)\b")
_SUBJ_NAME_RE = re.compile(r"\b[a-z][a-z0-9]*(?:_[a-z0-9]+)+\b")


def subject_keys(text) -> set:
    """이 글이 **무엇에 대한 말인가** — 파일 이름·긴 함수/시험 이름만 뽑는다.

    사람 말(한글 산문)은 뽑지 않는다. 같은 뜻을 다르게 쓰는 것이 이 저장소의 실물이라
    산문으로는 대상을 특정할 수 없고, 억지로 하면 서로 무관한 발견이 붙는다.
    """
    t = str(text or "")
    out = set()
    for m in _SUBJ_FILE_RE.finditer(t):
        name = m.group(0).split("/")[-1].lower()
        if len(name) >= SUBJECT_MIN_LEN:
            out.add(name)
    for m in _SUBJ_NAME_RE.finditer(t.lower()):
        name = m.group(0)
        if len(name) >= SUBJECT_MIN_LEN:
            out.add(name)
    return out


def subject_index(cards, df_max=None) -> dict:
    """대상 이름 → {"paths": [...], "days": [...]} — **흔한 이름은 뺀다.**"""
    df_max = SUBJECT_DF_MAX if df_max is None else int(df_max)
    if df_max < 1:
        raise ValueError("대상 흔함 기준(subject_df_max)은 1 이상이어야 합니다 — 받은 값: %r"
                         % df_max)
    per = {}
    for path, card in cards:
        per[path] = subject_keys(card_text(card))
    idx = {}
    for path, keys in per.items():
        for k in keys:
            idx.setdefault(k, {"paths": [], "days": set()})
            idx[k]["paths"].append(path)
    for path, card in cards:
        days = seen_days(card)
        for k in per.get(path) or ():
            if k in idx:
                idx[k]["days"].update(days)
    out = {}
    for k, v in idx.items():
        if len(v["paths"]) > df_max:      # 너무 흔한 이름은 대상이 아니다
            continue
        out[k] = {"paths": v["paths"], "days": sorted(v["days"])}
    return out


def subject_hit(path, index, min_days=None):
    """이 카드의 대상이 **며칠에 걸쳐** 올라왔나 — 가장 오래 끈 대상 하나를 돌려준다.

    돌려주는 값: (대상 이름, 날 수, 카드 수) 또는 None
    """
    min_days = PM_REVIEW_SEEN if min_days is None else int(min_days)
    best = None
    for key, v in (index or {}).items():
        if path not in v["paths"]:
            continue
        days = len(v["days"])
        if days < min_days:
            continue
        if best is None or days > best[1]:
            best = (key, days, len(v["paths"]))
    return best


def pick_target(group):
    """같은 지문의 카드가 여럿이면 **어디에 적나** — 살아 있는(미처분) 것 중 가장 오래된 것.

    처분된 카드보다 미처분을 먼저 고르는 이유: 「다시 왔다」는 앞으로 처분할 사람이 볼 정보다.
    """
    def key(item):
        p, c = item
        alive = 0 if str(c.get("status") or "candidate") == "candidate" else 1
        return (alive, str(c.get("found_at") or ""), os.path.basename(p))
    return sorted(group, key=key)[0][0] if group else None


# ── ② 재등장 적기 ─────────────────────────────────────────────────
def _atomic_write(path, obj):
    tmp = "%s.%d.tmp" % (path, os.getpid())
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
    os.replace(tmp, path)


def absorbed_texts(card) -> list:
    """이 카드에 **합쳐져 들어온 글** 전문 목록 — 읽는 길이 있어야 보관이다.

    카드 자신의 글(quote·title)은 여기 없다. 「합쳐지면서 사라진 말이 있나」를 물으면
    이 목록이 답이다.
    """
    out = []
    for e in (card or {}).get("seen_texts") or []:
        t = e.get("text") if isinstance(e, dict) else e
        if isinstance(t, str) and t.strip():
            out.append(t)
    return out


def _keep_text(card, text, stamp, run, src_issue) -> None:
    """합쳐 넣는 글을 **자르지 않고** 카드에 넣는다 — 같은 글은 두 번 넣지 않는다.

    ★왜 이 함수가 이 모듈의 안전선인가 (반증 실측 2026-09-06)
      지문 판정은 추정이다. 그 추정 위에 **되돌릴 수 없는 유실**을 얹은 것이 잘못이었다 —
      「5회차 1번…」이 있는 상태에서 「5회차 4번…」이 들어오자 카드가 0장 생기고 「4번」이라는
      글자가 후보 더미 어디에도 남지 않았다(헌법 §5 「발견은 방치 상태가 없다」의 정면 위반).
      그래서 **안전을 판정 품질에 기대지 않는다**: 합치더라도 들어온 글은 통째로 남는다.
      판정이 나빠지면 카드가 한 장 더 생기거나 이 목록이 길어질 뿐, **글자는 안 사라진다.**

    ★seen_at 은 SEEN_KEEP 개로 자르는데 이 목록은 **안 자른다.** 자르면 그 순간 유실이다.
      대신 같은 글을 두 번 넣지 않아(정확히 같은 문자열) 무한히 불어나지 않는다 —
      합치기는 「정규화 후 앞부분이 같은 글」끼리만 일어나므로 변종 수 자체가 얼마 안 된다.
    """
    text = str(text or "").strip()
    if not text:
        return
    own = {str(card.get("quote") or "").strip(), str(card.get("title") or "").strip()}
    if text in own:
        return                                   # 카드가 이미 그 글이다
    kept = card.get("seen_texts")
    if kept is None:
        kept = []
    elif not isinstance(kept, list):
        # 칸이 망가져 있어도 **버리지 않는다** — 여기서 빈 목록으로 갈아 끼우면
        # 그 순간이 곧 유실이다(이 함수가 막으려는 바로 그것). 통째로 첫 자리에 둔다.
        kept = [kept]
    if any(isinstance(e, dict) and str(e.get("text") or "").strip() == text for e in kept):
        return                                   # 같은 글은 한 번만
    kept.append({"at": stamp, "run": run or "", "src_issue": src_issue, "text": text})
    card["seen_texts"] = kept


def mark_seen(path, run="", src_issue=None, now=None, text=""):
    """기존 카드에 「또 왔다」를 적는다. 갱신된 카드를 돌려준다(안 적었으면 None).

    text: 이번에 들어온 글 **원문**. 합치는 자리에서 이 글이 사라지면 안 된다 —
          `_keep_text` 가 카드 안에 통째로 넣는다(잘리지 않는다).

    ★**처분을 뒤집지 않는다.** 기각된 카드가 다시 와도 status 는 그대로 두고
      resurfaced 표시만 남긴다 — 처분은 사람의 것이다(헌법 §5). 대신 그 표시를 창구가
      세어 보고에 올린다. 읽는 곳이 없으면 격리가 아니라 매장이기 때문이다.

    ★**읽기부터 쓰기까지가 한 덩어리다**(잠금 · 재반증 실측 2026-09-07). 잠그지 않으면
      동시에 들어온 8건 중 7건이 덮여 사라진다 — 자르지 않고 보관한 글도 함께 지워진다.
      잃는 것은 seen_texts 만이 아니라 seen_at·seen_days·seen_count 전부다.
    """
    now = time.time() if now is None else float(now)
    stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(now))
    with cards_lock(path):
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                card = json.load(f)
            if not isinstance(card, dict):
                return None
        except Exception:  # noqa: BLE001
            return None

        entries = [e for e in (card.get("seen_at") or []) if isinstance(e, dict)]
        if run and any(e.get("run") == run for e in entries):
            return None                # 같은 보고를 두 번 처리한 것 — 「또 왔다」가 아니다
        entries.append({"at": stamp, "run": run or "", "src_issue": src_issue})
        card["seen_at"] = entries[-SEEN_KEEP:]
        _keep_text(card, text, stamp, run, src_issue)   # ★글자는 자르지 않는다

        days = set(seen_days(card))
        days.add(stamp[:10])
        card["seen_days"] = sorted(days)[-SEEN_DAYS_KEEP:]
        card["seen_count"] = len(card["seen_days"])
        card["seen_issues"] = related_issues(card)
        if str(card.get("status") or "candidate") in DISPOSED:
            card["resurfaced"] = True
            card["resurfaced_at"] = stamp
        try:
            _atomic_write(path, card)
        except OSError:
            return None
        return card


def first_seen_fields(now=None, run="", src_issue=None) -> dict:
    """새 카드에 함께 적는 첫 등장 기록 — 다음 회차의 「몇 번째」가 여기서 시작한다.

    첫 등장도 seen_at 에 적는다. 그래야 ⓐ 「어느 보고에서 왔나」가 한 칸에 모이고
    ⓑ 같은 보고가 다시 처리돼도 mark_seen 이 run 으로 알아보고 두 번 세지 않는다.
    """
    now = time.time() if now is None else float(now)
    stamp = time.strftime("%Y-%m-%d %H:%M", time.localtime(now))
    return {"seen_count": 1, "seen_days": [stamp[:10]],
            "seen_at": [{"at": stamp, "run": run or "", "src_issue": src_issue}]}


# ── ③ 자동 시효 ───────────────────────────────────────────────────
_STATUS_RE = re.compile(r"^status:\s*([A-Za-z_]+)\s*$", re.M)


def issue_state(issue_id, root=None) -> dict:
    """출처 일감의 상태 — {"state", "where", "archived"}.

    **본 것만 말한다.** 파일을 못 찾으면 "missing" 이고, 그것은 「일감이 끝났다」와 다르다
    (이름이 바뀌었을 수도, 애초에 이슈 파일이 없는 잡무일 수도 있다).
    """
    root = root or ROOT
    if not issue_id or not str(issue_id).strip():
        return {"state": "missing", "where": "", "archived": False}
    iid = str(issue_id).strip()
    p = os.path.join(root, "issues", iid + ".md")
    if os.path.exists(p):
        return {"state": _read_status(p) or "unknown", "where": p, "archived": False}
    hits = sorted(glob.glob(os.path.join(root, "issues", "archive", "*", iid + ".md")))
    if hits:
        return {"state": _read_status(hits[0]) or "archived", "where": hits[0], "archived": True}
    return {"state": "missing", "where": "", "archived": False}


def _read_status(path) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            head = f.read(1500)
    except OSError:
        return ""
    m = _STATUS_RE.search(head)
    return m.group(1) if m else ""


def _is_finished(st: dict) -> bool:
    return bool(st.get("archived")) or st.get("state") in CLOSED_STATES


def _reason_for(states) -> str:
    """닫는 사유 — **확인한 것만 적는다.**

    「대상 소멸」이라 쓰지 않는다. 실제로 본 것은 출처 일감의 상태 하나뿐이고, 그 발견이
    가리키는 코드가 아직 살아 있는지는 **아무도 안 봤다**(2026-09-02 일괄 기각 1,072건이
    바로 그 문구로 뭉개졌다).
    """
    parts = []
    for iid, st in states:
        where = "보관함" if st.get("archived") else "활성"
        parts.append("%s · %s · %s" % (iid or "(출처 없음)", st.get("state") or "?", where))
    return ("출처 일감이 끝났다(%s) — 발견 내용이 아직 유효한지는 확인하지 않았다"
            % " / ".join(parts))


def _missing_reason(states) -> str:
    names = " / ".join((iid or "(출처 없음)") for iid, _st in states)
    return ("출처 일감 파일을 못 찾았다(%s) — 끝났는지도, 발견이 유효한지도 확인하지 않았다"
            % names)


def plan_expire(root=None, cand_dir=None, now=None, include_missing=False,
                max_per_run=None, sanity_max=None, subject_df_max=None) -> dict:
    """무엇을 닫을지 **정하기만** 한다 — 파일은 건드리지 않는다(집행은 apply_expire).

    닫지 않는 것: ⓐ 출처 일감이 아직 안 끝난 것(재등장 출처 중 하나라도 살아 있으면 안 닫는다)
    ⓑ PM_REVIEW_SEEN 번 이상 다시 온 것 — **글자로 본 것(같은 발견)과 대상으로 본 것
      (같은 이름이 여러 날)** 둘 다 ⓒ 출처 파일을 못 찾은 것(include_missing 이 참일 때만)
    ⓓ 한 회차 상한을 넘은 몫 ⓔ 대상이 sanity_max 를 넘으면 **전부**

    ★**닫지 않는 것 말고 하나 더 낸다 — `buried`**: 이미 처분된 카드가 품고 있는
      「합쳐 들어온 남의 글」. 그 글은 승격도 기각도 받은 적이 없는데 위 ⓑ 의 보류는
      미처분 카드에만 걸려 **원리상 안 닿았다**(재반증 2026-09-07). 여기서 아무것도
      닫지 않고 **보이게만** 한다 — 처분은 사람의 것이다(헌법 §5).

    ★상한 인자는 뜻을 정하지 않고 **거부**한다(반증 실측 2026-09-06): `--max -1` 이
      `eligible[:-1]` 로 새어 「371건 중 370건 닫기 대기」가 됐고 화면은 「-1건까지만」이라
      찍었다. 많은 도구에서 `-1` 이 「무제한」을 뜻해 사람이 그 뜻으로 칠 수 있는 자리다.
    """
    root = root or ROOT
    now = time.time() if now is None else float(now)
    max_per_run = EXPIRE_MAX_PER_RUN if max_per_run is None else int(max_per_run)
    sanity_max = EXPIRE_SANITY_MAX if sanity_max is None else int(sanity_max)
    if max_per_run < 1:
        raise ValueError("한 회차 상한(max_per_run)은 1 이상이어야 합니다 — 받은 값: %d"
                         % max_per_run)
    if sanity_max < 0:
        raise ValueError("이상 판정선(sanity_max)은 0 이상이어야 합니다 — 받은 값: %d"
                         % sanity_max)

    cards = load_cards(cand_dir or cand_dir_of(root))
    index = group_index(group_by_fingerprint(cards))
    subjects = subject_index(cards, df_max=subject_df_max)
    eligible, held_pm, buried = [], [], []
    held_open = held_missing = held_subject = held_absorbed = 0

    for path, card in cards:
        if str(card.get("status") or "candidate") != "candidate":
            # ★처분된 카드에 **합쳐 들어온 남의 글**은 어느 계획에도 안 나왔다
            #   (재반증 실측 2026-09-07 · 길③). pick_target 은 무리가 전원 처분됐으면
            #   기각 카드를 표적으로 고르는데, 위의 absorbed_text 보류는 이 아래
            #   미처분 카드 자리에만 있어 **원리상 안 닿는다.** 지문 무리 4,343개 중
            #   3,479개(80%)가 전원 처분 상태라 흔한 자리다.
            #   여기서 닫는 것은 없다 — **보이게만 한다.** 처분은 사람의 것이다(헌법 §5).
            hidden = absorbed_texts(card)
            if hidden:
                buried.append({
                    "cand": os.path.splitext(os.path.basename(path))[0],
                    "path": path,
                    "status": str(card.get("status") or ""),
                    "title": str(card.get("title") or "")[:120],
                    "src_issues": related_issues(card),
                    "absorbed": hidden,
                })
            continue
        issues = related_issues(card)
        states = [(i, issue_state(i, root)) for i in issues] or [("", {"state": "missing"})]
        row = {
            "cand": os.path.splitext(os.path.basename(path))[0],
            "path": path,
            "title": str(card.get("title") or "")[:120],
            "src_issues": issues,
            "issue_states": [(i, s.get("state")) for i, s in states],
            "times": occurrence_count(path, card, index),
        }
        if any(s.get("state") == "missing" for _i, s in states):
            if not include_missing:
                held_missing += 1
                continue
            row["reason"] = _missing_reason(states)
        elif not all(_is_finished(s) for _i, s in states):
            held_open += 1
            continue
        else:
            row["reason"] = _reason_for(states)
        if row["times"] >= PM_REVIEW_SEEN:
            row["hold_kind"] = "same_finding"
            row["hold_reason"] = (
                "%d번 이상 다시 온 발견이라 기계 기각에서 뺐다(지금까지 %d번) — PM 이 판정해 주십시오"
                % (PM_REVIEW_SEEN, row["times"]))
            held_pm.append(row)
            continue
        # ★합쳐 들어온 **다른 글**을 품은 카드는 기계가 안 닫는다.
        #   글자는 남지만(seen_texts) 그 글은 **제 카드로 승격·기각을 받은 적이 없다** —
        #   여기서 닫으면 처분받은 적 없는 말이 「기각」 밑에 함께 묻힌다(헌법 §5).
        #   지금 실 후보에는 0장이라 시효가 줄어들지 않는다(2026-09-06 실측).
        absorbed = absorbed_texts(card)
        if absorbed:
            row["hold_kind"] = "absorbed_text"
            # ★원문을 계획에 함께 싣는다 — 건수와 **숙주 카드의 제목**만으로는 사람이
            #   그 글에 닿을 수 없다(제목은 사라진 발견과 다른 내용이다). 재반증 2026-09-07:
            #   absorbed_texts() 를 부르는 곳이 저장소 전체에서 여기 하나뿐이었다.
            row["absorbed"] = absorbed
            row["hold_reason"] = (
                "합쳐 들어온 다른 글 %d개를 품고 있다 — 그 글은 제 카드로 처분받은 적이 "
                "없다. PM 이 판정해 주십시오" % len(absorbed))
            held_pm.append(row)
            held_absorbed += 1
            continue
        hit = subject_hit(path, subjects, min_days=PM_REVIEW_SEEN)
        if hit:
            key, days, n = hit
            row["hold_kind"] = "same_subject"
            row["hold_subject"] = key
            row["hold_reason"] = (
                "같은 대상(%s)을 말하는 후보가 %d일에 걸쳐 %d장 있다 — **다른 발견일 수도 "
                "있어** 기계가 안 닫는다. PM 이 판정해 주십시오" % (key, days, n))
            held_pm.append(row)
            held_subject += 1
            continue
        eligible.append(row)

    total = len(eligible)
    refused = total > sanity_max
    note = ""
    if refused:
        note = ("닫을 대상이 %d건으로 한 회차 이상 판정선(%d)을 넘었습니다 — 아무것도 닫지 "
                "않았습니다. 밀린 것이 아니라 무언가 잘못됐을 수 있으니 사람이 한 번 보십시오."
                % (total, sanity_max))
        eligible = []
    capped = (not refused) and total > max_per_run
    if capped:
        eligible = eligible[:max_per_run]
        note = ("이번 회차는 %d건까지만 닫습니다(대상 %d건) — 나머지는 다음 회차로 넘깁니다."
                % (max_per_run, total))
    return {
        "eligible": eligible,
        "eligible_total": total,
        "held_pm": held_pm,
        "buried": buried,                 # 처분된 카드 밑에 깔린 글 — 닫지 않는다, 보이게만 한다
        "buried_total": len(buried),
        "held_subject": held_subject,
        "held_absorbed": held_absorbed,
        "held_open": held_open,
        "held_missing": held_missing,
        "capped": capped,
        "refused": refused,
        "note": note,
        "max_per_run": max_per_run,
        "sanity_max": sanity_max,
        "at": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
        "scanned": len(cards),
    }


def ledger_path(root=None, path=None) -> str:
    if path:
        return str(path)
    return os.path.join(root or ROOT, ".pmcc", "state", EXPIRE_LEDGER)


def _append_ledger(path, rec) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError:
        pass


def apply_expire(plan, root=None, path=None, now=None, by="cand_expire") -> dict:
    """계획대로 집행 — 카드에 처분을 적고 **장부에 되살릴 정보를 남긴다.**

    장부(at·by·kind)에 prev_status 를 함께 적는 이유: 기계가 닫은 것은 사람이 되돌릴 수
    있어야 한다. 사유만 있고 「무엇이었는지」가 없으면 되돌리기가 추측이 된다.
    """
    root = root or ROOT
    now = time.time() if now is None else float(now)
    stamp = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now))
    day = stamp[:10]
    lp = ledger_path(root, path)
    closed = held = 0

    if plan.get("refused"):
        _append_ledger(lp, {"at": stamp, "by": by, "kind": "refused",
                            "eligible_total": plan.get("eligible_total"),
                            "sanity_max": plan.get("sanity_max"),
                            "note": plan.get("note", "")})
        return {"closed": 0, "held_pm": 0, "refused": True, "ledger": lp}

    for row in plan.get("eligible") or []:
        # ★한 장씩 잠근다 — 그 사이 훅이 같은 카드에 「또 왔다」를 적을 수 있다.
        #   잠그지 않으면 훅의 적기가 통째로 덮이거나, 이쪽 처분이 덮인다(재반증 2026-09-07).
        try:
            with cards_lock(row["path"], root=root):
                with open(row["path"], encoding="utf-8", errors="replace") as f:
                    card = json.load(f)
                prev = str(card.get("status") or "candidate")
                if prev != "candidate":
                    continue                  # 그 사이 사람이 처분했다 — 덮어쓰지 않는다
                card["status"] = "rejected"
                card["reject_kind"] = "expire"
                card["reject_reason"] = row["reason"]
                card["rejected_at"] = day
                card["rejected_by"] = (
                    "%s 자동 시효(기계) — 사용자 결정 D3 2026-09-06 · 되살리려면 "
                    ".pmcc/state/%s 참조" % (by, EXPIRE_LEDGER))
                _atomic_write(row["path"], card)
        except (OSError, ValueError):
            continue
        closed += 1
        _append_ledger(lp, {"at": stamp, "by": by, "kind": "expire",
                            "cand": row["cand"], "prev_status": prev,
                            "src_issue": (row["src_issues"] or [""])[0],
                            "src_issues": row["src_issues"],
                            "issue_states": row["issue_states"],
                            "times": row["times"], "title": row["title"],
                            "reason": row["reason"]})

    for row in plan.get("held_pm") or []:
        try:
            with cards_lock(row["path"], root=root):
                with open(row["path"], encoding="utf-8", errors="replace") as f:
                    card = json.load(f)
                if card.get("pm_review") and card.get("pm_review_seen") == row["times"]:
                    continue                  # 이미 같은 내용 — 장부를 부풀리지 않는다
                card["pm_review"] = True
                card["pm_review_seen"] = row["times"]
                # 왜 뺐는지를 카드에도 남긴다 — **글자로 본 것**(같은 발견)과 **대상으로 본 것**
                # (같은 이름이 여러 날)은 근거의 세기가 다르다. 뒤엣것은 다른 발견일 수 있다.
                card["pm_review_kind"] = row.get("hold_kind", "same_finding")
                card["pm_review_reason"] = row["hold_reason"]
                card["pm_review_at"] = day
                _atomic_write(row["path"], card)
        except (OSError, ValueError):
            continue
        held += 1
        _append_ledger(lp, {"at": stamp, "by": by, "kind": "hold",
                            "hold_kind": row.get("hold_kind", "same_finding"),
                            "subject": row.get("hold_subject", ""),
                            "cand": row["cand"], "times": row["times"],
                            "title": row["title"], "reason": row["hold_reason"]})

    _append_ledger(lp, {"at": stamp, "by": by, "kind": "run",
                        "closed": closed, "held_pm": held,
                        "eligible_total": plan.get("eligible_total"),
                        "held_open": plan.get("held_open"),
                        "held_missing": plan.get("held_missing"),
                        "capped": bool(plan.get("capped")),
                        "scanned": plan.get("scanned")})
    return {"closed": closed, "held_pm": held, "refused": False, "ledger": lp}


# ── ④ 알림 완화 ───────────────────────────────────────────────────
def notice_path(root=None, path=None) -> str:
    if path:
        return str(path)
    return os.path.join(root or ROOT, ".pmcc", "state", NOTICE_STATE)


def _read_notice(path) -> dict:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            st = json.load(f)
        return st if isinstance(st, dict) else {}
    except Exception:  # noqa: BLE001 — 손상은 침묵의 사유가 아니다(lib/notify 계약 ①)
        return {}


def _write_notice(path, count, now, by, kind) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        _atomic_write(path, {
            "version": 1, "at": float(now),
            "at_local": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(now)),
            "by": by, "kind": kind, "count": int(count)})
    except OSError:
        pass


def notice_due(count, path=None, root=None, now=None, min_sec=NOTICE_MIN_SEC,
               by="daemon") -> dict:
    """「미처분 후보 N건」을 지금 알릴 때인가 — **늘었을 때만, 하루 한 번.**

    원래는 2시간마다 같은 문장이 나갔다. 늘 켜진 알림은 사람에게 무시를 학습시키고,
    그러면 진짜 사건이 그 안에 묻힌다.

    ★건수가 **줄면** 여기서 조용히 기준선을 내린다(알림은 안 한다). 안 내리면 800건을
      처분한 뒤 새로 40건이 쌓여도 「직전 800보다 적으니 조용」이 되어 영영 안 울린다.
    """
    now = time.time() if now is None else float(now)
    p = notice_path(root, path)
    st = _read_notice(p)
    last_count = int(st.get("count") or 0)
    last_at = float(st.get("at") or 0)
    base = {"count": int(count), "last_count": last_count, "last_at": last_at}
    if int(count) <= 0:
        return dict(base, due=False, why="알릴 것이 없다")
    if int(count) < last_count:
        _write_notice(p, count, now, by, "baseline-drop")
        return dict(base, due=False, why="줄었다 — 기준선만 내렸다")
    if int(count) == last_count:
        return dict(base, due=False, why="그대로다 — 다시 알리지 않는다")
    if now - last_at < min_sec:
        return dict(base, due=False, why="하루가 안 지났다")
    return dict(base, due=True, why="늘었고 하루가 지났다")


def notice_mark(count, path=None, root=None, now=None, by="daemon") -> None:
    """알렸다고 적는다 — 다음 판정의 기준선."""
    now = time.time() if now is None else float(now)
    _write_notice(notice_path(root, path), count, now, by, "notified")


# ── ⑤ 창구용 집계 (세는 것은 number_desk 창구만 — 헌법 §1-2 ②) ──────
def recur_stats(cards, top=5) -> dict:
    """[(경로, 카드)] → 재등장 숫자. **여기서 세고 number_desk 가 내놓는다.**"""
    groups = group_by_fingerprint(cards)
    pending = pm_review = rejected_again = 0
    rows = []
    for _fp, group in groups.items():
        times = group_seen_count(group)
        if times < 2:
            continue
        alive = [(p, c) for p, c in group
                 if str(c.get("status") or "candidate") == "candidate"]
        pending += len(alive)
        if times >= PM_REVIEW_SEEN:
            pm_review += len(alive)
        rejected_again += len([1 for _p, c in group
                               if str(c.get("status") or "") in DISPOSED])
        target = pick_target(group)
        card = dict(group[0][1])
        for p, c in group:
            if p == target:
                card = c
                break
        rows.append((times, os.path.splitext(os.path.basename(target))[0],
                     str(card.get("title") or "")[:60]))
    # 카드가 한 장뿐이어도 seen_count 가 2 이상이면 재등장이다 (지문이 없어 묶이지 않은 것 포함)
    grouped_paths = {p for g in groups.values() for p, _c in g}
    for p, c in cards:
        if p in grouped_paths:
            continue
        times = seen_count(c)
        if times < 2:
            continue
        status = str(c.get("status") or "candidate")
        if status == "candidate":
            pending += 1
            if times >= PM_REVIEW_SEEN:
                pm_review += 1
        elif status in DISPOSED:
            rejected_again += 1
        rows.append((times, os.path.splitext(os.path.basename(p))[0],
                     str(c.get("title") or "")[:60]))
    rows.sort(key=lambda r: (-r[0], r[1]))
    return {
        "recur_pending": pending,
        "recur_pm_review": pm_review,
        "recur_rejected_again": rejected_again,
        "recur_groups": len(rows),
        "recur_top": rows[:top],
    }
