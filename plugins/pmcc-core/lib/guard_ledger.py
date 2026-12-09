"""guard_ledger — 장치가 한 일을 스스로 적는 장부 (ISS-2026-09-07-guard-activity-ledger).

왜 있나 (실측 2026-09-07)
------------------------
훅 **11종**(안전 가드는 그중 하나다 — 둘을 더해 적으면 12로 읽힌다.
2026-09-07 에 지시문·스킬 받아적기 2종이 늘어 9 → 11 이 됐다)은
**통과시킨 것만** 적었다(`.pmcc/state/guard_acks.jsonl` — 사유를 붙여 통과한 건).
막은 것·억제한 것·아무 일 없이 지나간 것은 어디에도 안 남아서
「몇 번 막았나 · 몇 번 잘못 막았나」에 이 저장소의 어떤 명령으로도 답할 수 없었다.

게다가 오차단이 나면 담당이 **창고 승인 사유를 지어 붙여** 지나갔다. 그 장부 98줄 중
8줄(45~52행)이 「창고를 만졌다」는 기록인데 실제로는 창고와 무관한 오차단이었다
(대부분 `{` 토큰을 창고 경로로 오인). 안전장치가 만든 기록이 안전장치의 근거를
오염시키고 있었다 — 그래서 **오차단 신고 통로**를 따로 냈다(아래 ③).

설계 원칙 넷
------------
① **공통 모양** — `at`·`by`·`kind` 를 필수 칸으로 둔다(이 저장소의 다른 장부와 같은 축:
   `outbox/_delegations.jsonl` 의 `ts`·`issue_id`, `state/ops_events.jsonl` 의 `kind`).
② **기록이 본연의 일을 막지 않는다** — 이 모듈의 공개 함수는 **절대 예외를 밖으로 내지
   않는다.** 장부를 못 써도 훅은 원래 판정을 그대로 한다. 대신 실패한 사실은 `_errors.log`
   에 남고 검진이 [결함]으로 올린다(조용한 죽음 금지).
   ★ **예외를 안 내는 것만으로는 부족했다** (반증 2026-09-07 · 축 2): 쓰기가 **블로킹**되면
     (이름있는 파이프·응답 없는 마운트) 예외가 아예 안 나서 훅이 안 돌아왔고, PreToolUse
     훅이 시간 초과로 죽으면 **그 도구 호출은 안 막힌다** — 기록층이 만든 fail-open 이었다.
     그래서 모든 쓰기에 **시간 제한**(`LEDGER_TIMEOUT_SEC`)을 두고, 넘으면 **기록을 버리고**
     판정을 내보낸다. 고른 값의 대가는 아래 「무엇을 안 하나」의 마지막 줄에 적었다.
   ★★ **제한이 한 줄 적기만 덮고 있었다** (재검증 2026-09-07 · 재-2): 회전(`prune`)이
     제한 밖이라 **달이 바뀌는 첫 호출**에서 같은 멈춤이 그대로 났다(`rc=124`). 지금은
     회전에도 제한이 걸린다(`PRUNE_TIMEOUT_SEC`). **읽는 쪽은 방식이 다르다** — 알람은
     주 스레드에서만 걸리는데 창구·화면은 딴 스레드에서 부르므로, 읽기는 **열기 전에**
     보통 파일인지 가려서 막는다(`_is_plain_file`). 못 읽은 파일은 0건으로 세지 않고
     「못 읽었다」로 집계에 올린다.
   ★★★ **「예외를 안 낸다」가 도우미까지는 안 미쳤다** (수리 2026-09-08): 「못 적었다」를
     적는 `_note_write_error` 의 첫 두 줄이 `try` **밖**이라, 그 이름이 사라지거나 목록이
     아닌 값을 돌려주면 `record()` 가 자기 계약을 깨고 예외를 **호출자에게** 냈다
     (옆 장부 `instruction_ledger` 에서 먼저 드러난 같은 구멍). 지금은 몸통을 통째로 감싸고
     자리를 못 계산하면 스스로 계산한다(`_fallback_error_paths`). `except` 안에서 부르는
     자리는 인자 계산까지 `_safe_note` 안에 넣는다 — 거기서 난 예외도 그대로 나간다.
③ **오차단 신고는 승인 기록과 다른 파일** — `state/guard_misfires.jsonl`. 승인(누가 책임을
   졌나)과 신고(장치가 틀렸다)는 성격이 달라서 한 파일에 섞으면 둘 다 못 읽는다.
④ **회전에 눈먼 구간을 만들지 않는다** — 달마다 파일을 가르고(`YYYY-MM.jsonl`), 오래된
   달을 지울 때 **몇 건을 지웠는지**를 `_pruned.jsonl` 에 남긴다. 그래서 지운 구간을
   걸치는 집계는 조용히 적게 세는 대신 「이만큼은 장부에 없다」고 말한다.

무엇을 **안 하나**
-----------------
· 판정을 바꾸지 않는다. 이 모듈은 **일어난 일을 적을 뿐**이다.
· **명령 전문·인자 원문을 적지 않는다.** 이 선언은 1차 판본에서 **지켜지지 않았다**
  (반증 2026-09-07 · 축 3 — 차단 239줄 중 168줄에 명령 조각이 그대로 남았고, 비밀번호·
  주민번호·휴대폰·이메일은 마스킹 목록에 아예 없었다). 이제는 **부르는 쪽을 믿지 않고
  이 모듈이 직접 훑는다** — `safe_detail()`·`safe_target()` 참조. 방식은 「위험한 모양을
  찾아 지우기」가 아니라 **「안전한 모양만 남기기」**다. 앞의 방식이 방금 실패한 방식이라서다.
· 바깥 라이브러리를 안 쓴다(헌법 안전 가드 — 훅·데몬은 표준 라이브러리만).
· **기록을 위해 기다리지 않는다.** 쓰기가 `LEDGER_TIMEOUT_SEC` 를 넘기면 그 줄은 **버린다.**
  고른 대가: 느린 저장 장치에서는 **기록이 더 자주 빠진다.** 대신 빠진 사실이 `_errors.log`
  에 남아 검진이 [결함]으로 올리므로 **조용히 빠지지는 않는다**(그 한계는 known-limits 에).

주의: 3.9 에서도 읽혀야 한다(창구·검진이 이 모듈을 부른다) — 3.10+ 전용 문법 금지.
"""
from __future__ import annotations

import json
import os
import re
import signal
import stat
import sys
import time

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 스크립트로 직접 실행해도 lib 를 찾게 (number_desk 와 같은 관례).
_CC = os.path.dirname(_HERE)
if _CC not in sys.path:
    sys.path.insert(0, _CC)

# ─── 판정 갈래 넷 ──────────────────────────────────────────────────────────
KIND_PASS = "pass"          # 통과 — 판정해서 지나가게 했다(사유 통과 포함)
KIND_BLOCK = "block"        # 차단 — 멈춰 세웠다
KIND_SUPPRESS = "suppress"  # 억제 — 상한·중복방지로 눌렀다
KIND_SILENT = "silent"      # 침묵 — 조건에 안 걸려 아무 일도 안 했다
KIND_MISFIRE = "misfire"    # (신고 장부 전용) 이 판정이 틀렸다는 신고
KINDS = (KIND_PASS, KIND_BLOCK, KIND_SUPPRESS, KIND_SILENT)

KIND_LABEL = {
    KIND_PASS: "통과",
    KIND_BLOCK: "차단",
    KIND_SUPPRESS: "억제",
    KIND_SILENT: "침묵",
    KIND_MISFIRE: "잘못 막음 신고",
}

# 사용자가 읽는 자리에 파일 이름을 그대로 쓰지 않는다 (헌법 §1-1 — 내부 코드네임 금지).
DEVICE_LABEL = {
    "safety_guard": "안전 가드",
    "delegation_gate": "위임 문지기",
    "done_gate": "일감 종결 점검",
    "inbox_capture": "사용자 말씀 받아적기",
    "outbox_capture": "담당 결과 받아적기",
    "refine_nudge": "밀린 신호 알리기",
    "resume_guard": "이어쓰기 안내",
    "session_backstop": "세션 시작 점검",
    "approval_wait_notify": "승인 대기 알림",
    # ↓ ISS-2026-09-07-instruction-load-watch — 무엇이 **실제로 읽혔나**를 재는 두 장치.
    #   판정을 안 하는 기록기라 여기 적힌 값은 대개 「통과」와 「할 일 없음」뿐이다.
    #   그래도 이 목록에 넣는 이유: 안 넣으면 **이 장치의 침묵이 어디에도 안 뜬다**
    #   (10번째 훅을 배선했을 때 그 자리가 비었던 것이 이 목록을 만든 이유였다).
    "instruction_capture": "지시문 로드 받아적기",
    "skill_capture": "스킬 호출 받아적기",
    # ↓ ISS-2026-09-08-compact-guard — 대화가 요약(압축)될 때를 대비하는 두 장치.
    #   압축은 며칠에 한 번 일어나므로 조용한 것이 정상이다(그래서 ALWAYS_ON 이 아니다).
    #   그래도 목록에 넣는 이유는 위 두 줄과 같다: 안 넣으면 이 장치의 침묵이 어디에도 안 뜬다.
    "compact_prepare": "압축 직전 상태 저장",
    "compact_record": "압축 요약문 보관",
    # ↓ ISS-2026-09-17-doc-tone-gate — 문서가 저장될 때 말투 정본으로 재는 관문.
    #   첫 한 주는 경고만 한다(막기 전환은 오탐 실측 뒤) — 그래서 「통과」와 「침묵」이 대부분이다.
    "tone_gate_hook": "문서 말투 관문",
    # ↓ 같은 이슈 ② — 문서를 **쓰기 시작할 때** 말투 카드를 눈앞에 두는 자리.
    #   세션당 한 번만 뜨므로 조용한 것이 정상이다(그래서 ALWAYS_ON 이 아니다).
    "tone_doc_card": "문서 말투 카드",
    # ↓ ISS-2026-11-27-issue-sticky-tracker — 「끝난 메인 밑에 도는 서브」(헌법 §4)를 막는 관문과
    #   명령줄로 닫은 것을 알리는 감시. 이슈를 닫을 때만 일하므로 조용한 것이 정상이다(ALWAYS_ON 아님).
    "close_gate": "닫기 관문",
    "close_watch": "닫기 감시",
    # ↓ ISS-2026-12-03-pmcc-auto-issue-structure — 사용자가 결과물을 맡기시면 이슈 자리를 정하게 하는 알림.
    #   사용자 말씀마다 돈다(ALWAYS_ON). 턴 끝 관문은 close_watch 입구가 함께 낸다(장부 갈래 issue_slot_stop).
    "issue_slot": "이슈 자리 알림",
}
#: 배선된 장치 목록 — 「한 번도 안 뜬 장치」를 말하려면 전체 목록이 필요하다.
#: 정본은 `.claude/settings.json` 의 훅 배선이고 여기는 사본이다.
#: ★ 이 주석은 1차 판본에서 **거짓말이었다**(반증 2026-09-07 · 축 5 — 「계약 시험이 대조한다」고
#:   적혀 있는데 그런 시험이 0건이었다). 지금은 실재한다:
#:   `test_guard_ledger.WiringIsTheSourceOfTruth.test_the_device_list_matches_the_wiring`
DEVICES = tuple(sorted(DEVICE_LABEL))

#: **상시 장치** — 사용자가 말씀하실 때마다(UserPromptSubmit 4종) 또는 Bash·Write·Edit 를
#: 부를 때마다(안전 가드) 도는 것들. 이것들이 조용하면 사건이 없었던 게 아니라 **배선이
#: 끊긴 것**이다(검진이 돌고 있다는 것 자체가 세션과 도구 호출이 있었다는 뜻이라서).
#: 나머지 5종은 사건이 있어야 도는 것이라(담당 위임·담당 종료·승인 팝업·세션 시작·파일 편집)
#: 며칠 조용한 것이 정상이다 — 이름은 알리되 등급은 안 올린다. 늘 켜진 불은 안 읽힌다.
ALWAYS_ON = ("inbox_capture", "issue_slot", "refine_nudge", "resume_guard", "safety_guard")

# 신고가 열 수 있는 문 — 안전 가드의 `_ACK_SCOPE` 와 같은 이름을 쓴다.
MISFIRE_SCOPES = ("vault", "push", "canon", "safety", "discard")

DETAIL_MAX = 300            # 판정 사유는 여기서 자른다(자르기는 **마지막** 그물이다)
TARGET_MAX = 160            # 좁힌 대상 표기의 상한
KEEP_MONTHS = 6             # 장부를 몇 달치 남기나 (아래 「회전」 절)
DEFAULT_WINDOW_DAYS = 7
LEDGER_TIMEOUT_SEC = 1.0    # 한 줄 적기에 허용하는 시간 (넘으면 버린다 — 머리말 ②)
ERROR_TIMEOUT_SEC = 0.5     # 「못 적었다」를 적는 데 허용하는 시간
PRUNE_TIMEOUT_SEC = 1.0     # 회전 한 바퀴 (달 바뀜에만 돈다 — 재검증 재-2)
READ_TIMEOUT_SEC = 3.0      # 검진이 장부를 읽는 데 허용하는 시간 (보조 그물)
FILE_MODE = 0o600           # 장부 파일 권한 — 선례 `hooks/inbox_capture.py:57,63`

_MONTH_FILE_RE = re.compile(r"^(\d{4})-(\d{2})\.jsonl$")
_PRUNED_NAME = "_pruned.jsonl"
_ERRORS_NAME = "_errors.log"
_ERROR_LINE_RE = re.compile(r"^(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}) ")


# ─── 자리 ──────────────────────────────────────────────────────────────────
def ledger_dir(root=None) -> str:
    """장부 폴더. env `PMCC_GUARD_LEDGER_DIR` 는 **시험 주입용**
    (선례 = `PMCC_GUARD_ACK_LOG` · tests/README.md 「실원장에 쓰지 않는다」)."""
    env = str(os.environ.get("PMCC_GUARD_LEDGER_DIR") or "").strip()
    if env:
        return os.path.expanduser(env)
    return os.path.join(str(root or ROOT), ".pmcc", "state", "guard_activity")


def misfire_log(root=None) -> str:
    """오차단 신고 장부. 승인 기록(`guard_acks.jsonl`) 옆에 **다른 이름**으로 둔다."""
    env = str(os.environ.get("PMCC_GUARD_MISFIRE_LOG") or "").strip()
    if env:
        return os.path.expanduser(env)
    return os.path.join(str(root or ROOT), ".pmcc", "state", "guard_misfires.jsonl")


def month_file(dirpath: str, when=None) -> str:
    return os.path.join(dirpath, time.strftime("%Y-%m", time.localtime(when)) + ".jsonl")


def _is_plain_file(path: str) -> bool:
    """이 파일을 열어도 되나 — **보통 파일일 때만** 참.

    왜 필요한가 (재검증 2026-09-07 · 재-2 읽기 쪽): 이름있는 파이프·장치 파일은 여는
    순간 영영 안 돌아온다. 그래서 `doctor.py` 가 끝나지 않았다. 쓰는 쪽은 알람으로 끊지만
    **읽는 쪽은 그 방법이 안 통하는 자리가 있다** — 알람은 주 스레드에서만 걸리는데
    창구·화면 서버는 딴 스레드에서 부른다. 읽기는 **열기 전에** 가리는 것이 확실하다.
    """
    try:
        return stat.S_ISREG(os.stat(path).st_mode)
    except OSError:
        return False


def unreadable_files(dirpath) -> list:
    """열면 안 되는 장부 파일 이름 — **「못 읽었다」를 0건으로 세지 않으려고** 따로 센다.

    조용히 건너뛰면 「이번 주 0번 일했습니다」가 되는데, 그건 장부가 비었을 때와 **같은
    문장**이라 구별이 안 된다. 그래서 이름을 모아 집계에 싣고 검진이 [결함]으로 올린다.
    """
    out = []
    try:
        d = str(dirpath)
        names = [n for n in os.listdir(d) if _MONTH_FILE_RE.match(n)]
        names.append(_PRUNED_NAME)
        cands = [os.path.join(d, n) for n in names] + list(_error_paths(d))
        for p in cands:
            if not os.path.lexists(p):
                continue
            # 「열면 안 되는 것」(파이프·장치)과 「열 수 없는 것」(권한)을 함께 센다 —
            # 둘 다 그 파일 몫이 숫자에서 빠지는 자리라 사람에게는 같은 말이다.
            if not _is_plain_file(p) or not os.access(p, os.R_OK):
                out.append(os.path.basename(p))
    except Exception:  # noqa: BLE001
        pass
    return sorted(set(out))


def _error_paths(dirpath: str) -> list:
    """기록 실패를 적을 자리 — 장부 폴더 자체를 못 쓰는 경우가 있어 **옆자리**도 둔다.

    ★ 1차 판본은 둘째 자리를 「한 겹 위의 `guard_activity_errors.log`」로 잡았다. 그래서
      **장부가 소유하지 않은 이름**을 읽게 됐고, 임시폴더에 같은 이름 파일이 하나만 있어도
      이 저장소 시험이 빨개졌다(반증 2026-09-07 · 축 2 재현됨). 지금은 **장부 폴더 이름을
      그대로 붙인 형제 파일**이라 다른 장부와 절대 겹치지 않는다:
        `…/state/guard_activity`  → `…/state/guard_activity.errors.log`
    """
    base = dirpath.rstrip(os.sep) or "."
    return [os.path.join(dirpath, _ERRORS_NAME), base + ".errors.log"]


# ─── 값 다듬기 ─────────────────────────────────────────────────────────────
# 여기가 이 모듈에서 **가장 중요한 절**이다. 1차 판본은 「위험한 모양을 찾아 지우기」
# (`secret_scan` 의 접두어 목록)만 했고 그래서 뚫렸다 — 목록에 없는 것은 전부 통과했다
# (비밀번호·주민번호·휴대폰·이메일·접두어 없는 열쇠). 목록은 언제나 불완전하다.
#
# 지금 방식: **안전한 모양만 남긴다.** 세 겹으로 훑는다.
#   ⓐ 구조 — 사람이 넣은 값은 안전 가드 문구에서 **따옴표·역따옴표 안**에 들어간다
#      (`[안전 가드] \`<명령>\` — <설명>` · `대상 '<경로>' 쓰기를 차단합니다 — <설명>`).
#      그 구간을 **통째로 지운다.** 남는 것은 장치가 스스로 쓴 고정 문장이다
#   ⓑ 낱말 — 남은 낱말은 **위험한 글자를 하나도 안 가진 것만** 남긴다(허용 목록).
#      `/ @ = : $ ~ …` 가 하나라도 있으면 지운다. 붙어 있는 영숫자 16자 이상도 지운다
#   ⓒ `secret_scan.mask()` — 접두어 열쇠에 대한 **마지막** 그물(1차 판본의 유일한 그물)
_SPAN_RE = re.compile(r"`[^`]*`|'[^']*'|\"[^\"]*\"")
#: 낱말에 이 글자가 하나라도 있으면 값일 수 있다고 보고 지운다.
_RISKY_CHARS = set("/\\@=:$~%&?#|<>*+;\"'`^")
#: 붙어 있는 영숫자가 이만큼 길면 사람 말이 아니라 **값**이다(열쇠·해시·토큰).
_OPAQUE_RUN = re.compile(r"[A-Za-z0-9]{16,}")
#: 접두어가 없어 `secret_scan` 이 못 잡는 개인정보 모양 — 낱말 검사 뒤의 보조 그물.
_PII_SHAPES = (
    re.compile(r"\d{2,4}-\d{3,4}-\d{4}"),      # 전화번호
    re.compile(r"\d{6}-\d{7}"),                # 주민등록번호
    re.compile(r"\d{9,}"),                     # 긴 숫자 식별자
)
#: `이름=값` 모양 — 사유 칸은 **사람이 손으로 쓰는 자유 문장**이라 이 모양으로 값이 들어온다
#: (재검증 2026-09-07 발견 10: `PGPASSWORD=hunter2` 가 그대로 남았다). 이름은 남기고
#: **등호 뒤만** 지운다 — 무엇이 문제였는지까지 지우면 신고가 쓸모없어진다.
_ASSIGN_RE = re.compile(r"^([^=\s]{1,40})=(.+)$")
_ELLIPSIS = "…"


def _is_safe_word(word: str) -> bool:
    """이 낱말을 그대로 남겨도 되나 — **허용 목록**(모르면 안 남긴다)."""
    if not word or len(word) > 40:
        return False
    if any(ch in _RISKY_CHARS for ch in word):
        return False
    if _OPAQUE_RUN.search(word):
        return False
    return not any(rx.search(word) for rx in _PII_SHAPES)


def safe_detail(text) -> str:
    """**판정 사유** 전용 — 사람이 넣은 값을 걷어낸다. 위 세 겹을 ⓐ→ⓒ→ⓑ 순으로 건다.

    ⓒ(`secret_scan`)를 ⓑ 앞에 두는 이유: 아는 열쇠는 `…` 대신 **이름표**를 남기는 편이
    읽는 사람에게 낫다(`[ghp_ (GitHub PAT) 마스킹됨]`). 모르는 값만 `…` 가 된다.

    돌려주는 것은 「무엇을 왜 막았는지」를 사람이 알아볼 수 있는 고정 문장이다.
    **원래 명령을 되살릴 수는 없다** — 그것이 이 함수의 합격선이다.
    ★ 이 함수는 **경로를 지운다**(`/` 가 위험 글자다). 그래서 대상 경로에는 못 쓴다 —
      그쪽은 아래 `safe_field()` 다. 둘을 한 함수로 합치려다 이 수리 중에 한 번 헛디뎠다.
    """
    if not text:
        return ""
    try:
        body = " ".join(str(text).split())          # 줄바꿈·연속 공백을 하나로
        body = _SPAN_RE.sub(_ELLIPSIS, body)        # ⓐ 따옴표 구간 통째 삭제
        body = _mask(body)                          # ⓒ 아는 열쇠는 이름표로
        out = []
        for w in body.split(" "):                   # ⓑ 허용 목록 + 연달은 자리 합치기
            w = w if _is_safe_word(w) else _ELLIPSIS
            if w == _ELLIPSIS and out and out[-1] == _ELLIPSIS:
                continue
            out.append(w)
        return " ".join(out).strip()[:DETAIL_MAX]
    except Exception:  # noqa: BLE001 — 기록 보조가 판정을 죽이면 안 된다
        return _ELLIPSIS


def _home_narrow(word: str) -> str:
    """집 아래 절대경로면 이름표로 바꾼다 — 부르는 쪽이 안 좁혔을 때의 **마지막** 그물."""
    try:
        if not word.startswith(("/", "~")):
            return word
        p = os.path.abspath(os.path.expanduser(word))
        root = os.path.abspath(str(ROOT))
        if p == root or p.startswith(root + os.sep):
            return word                              # 저장소 안은 그대로 (허용된 모양)
        home = os.path.abspath(os.path.expanduser("~"))
        if p == home or p.startswith(home + os.sep):
            return "<집 아래>"
        return word
    except Exception:  # noqa: BLE001
        return _ELLIPSIS


def safe_field(text, limit=TARGET_MAX) -> str:
    """**대상·신고 사유** 전용 — 경로와 사람 문장은 살리고 값만 걷어낸다.

    왜 `safe_detail` 과 다른 함수인가 (이 수리에서 실제로 헷갈렸던 자리):
      · `detail` 은 **장치가 스스로 쓴 고정 문장**이라 경로가 있으면 그게 곧 유출이다
      · `target`·`reason` 은 **경로를 담는 것이 목적**이다(`.pmcc/state/x.json`).
        여기에 `/` 를 위험 글자로 걸면 담아야 할 것을 통째로 지운다
    그래서 여기서는 좁히는 일을 **부르는 쪽**(`safe_target`·`safe_command`)이 하고,
    이 함수는 그 뒤에 남을 수 있는 것만 훑는다 — 열쇠·개인정보·안 좁힌 집 아래 절대경로.
    """
    if not text:
        return ""
    try:
        out = []
        for w in " ".join(str(text).split()).split(" "):
            m = _ASSIGN_RE.match(w)
            if m:
                out.append(m.group(1) + "=" + _ELLIPSIS)   # 이름은 남기고 값만 지운다
                continue
            if _OPAQUE_RUN.search(w) or any(rx.search(w) for rx in _PII_SHAPES):
                out.append(_ELLIPSIS)
                continue
            out.append(_home_narrow(w))
        return _mask(" ".join(out).strip())[:limit]
    except Exception:  # noqa: BLE001
        return _ELLIPSIS


#: 경로가 아닌 글자 — 하나라도 있으면 대상으로 안 적는다. `!` 는 셸 이력 확장 글자다.
_NOT_A_PATH = "@=:$%&?#|<>*;`!"


def safe_target(value, zones=None) -> str:
    """대상 경로를 **좁은 모양**으로 바꾼다. 못 알아보면 빈 값(짐작해서 적지 않는다).

    · 이 저장소 아래  → 저장소 기준 상대경로 (`.pmcc/state/x.json`)
    · `zones` 에 준 구역 아래 → 그 구역 이름표만 (`<지식 창고>` · `<구 시스템>`)
    · 집 아래        → `<집 아래>`   ← 집 아래 절대경로를 그대로 적지 않는다
    · 그 밖          → `<맨 앞칸 아래>` (`</var 아래>`)

    `zones` 는 [(뿌리경로, 이름표)] 이고 **부르는 쪽이 준다** — 창고·구 시스템이 어디인지는
    안전 가드가 알지 이 모듈이 알 일이 아니다(그 지식을 두 곳에 두면 갈라진다).

    ★ **「`/` 가 있으면 경로」는 너무 헐렁했다** (재검증 2026-09-07 · 재-1). 이 칸은 이번
      판본에서 새로 만든 자리인데, 값 유출 통로가 `detail` 에서 **여기로 옮겨왔다**:
      `Sup3r/S3cret!2026` 같은 값이 **프로세스가 선 자리**(=저장소) 기준으로 풀려
      「저장소 안 상대경로」로 판정돼 **원문 그대로** 남았다(비밀값 20종 중 `/` 가 든 9종 전부).
      지금은 **경로라고 확신할 때만** 적는다:
        · 맨 앞이 `/`·`~`      → 경로 표기가 분명하다 (실재 여부를 묻지 않는다)
        · 맨 앞이 `./`·`../`   → 셸에서도 경로 표기다 (아직 없는 파일도 여기 온다)
        · 그 밖의 상대 표기    → **저장소 안에 실재할 때만**. 아니면 **안 적는다**
      마지막 줄이 이 수리의 값이다 — 못 가리면 **안 적는 쪽으로 기운다.** 그 대가로
      아직 안 만든 파일을 상대 표기로 가리킨 명령은 대상 칸이 빈다(판정·사유는 그대로다).
    """
    try:
        raw = str(value or "").strip().strip("'\"")
        if not raw or any(ch.isspace() for ch in raw):
            return ""                     # 공백이 있으면 경로 하나가 아니다 — 짐작 금지
        if any(ch in _NOT_A_PATH for ch in raw):
            return ""                     # URL·대입·셸 문법 — 경로가 아니다
        if "/" not in raw and not raw.startswith("~"):
            return ""                     # 경로 모양이 아니다
        p = os.path.abspath(os.path.expanduser(raw))
        root = os.path.abspath(str(ROOT))
        if not raw.startswith(("/", "~", "./", "../")):
            # 상대 표기 — 값과 구별이 안 된다. 저장소 안에 **실재할 때만** 경로로 본다.
            inside = (p == root or p.startswith(root + os.sep))
            if not (inside and os.path.lexists(p)):
                return ""
        if p == root or p.startswith(root + os.sep):
            return os.path.relpath(p, root)[:TARGET_MAX]
        for base, label in (zones or []):
            base = os.path.abspath(os.path.expanduser(str(base or "")))
            if base and (p == base or p.startswith(base + os.sep)):
                return str(label)[:TARGET_MAX]
        home = os.path.abspath(os.path.expanduser("~"))
        if p == home or p.startswith(home + os.sep):
            return "<집 아래>"
        head = p.split(os.sep)[1] if p.startswith(os.sep) and len(p.split(os.sep)) > 1 else ""
        return ("<%s 아래>" % head) if head else ""
    except Exception:  # noqa: BLE001
        return ""


def safe_command(command, zones=None, words=3, paths=2) -> str:
    """명령에서 **장부에 남겨도 되는 것만** 뽑는다 — 앞쪽 안전한 낱말 + 좁힌 경로.

    예) `git stash push -m "<비밀번호>"`            → `git stash push`
        `rm -rf <옛 시스템 절대경로>`       → `rm <구 시스템>`
    앞말은 **처음 안전하지 않은 낱말에서 멈춘다** — 그래서 인자 원문이 따라오지 않는다.
    """
    try:
        toks = str(command or "").split()
        head = []
        for t in toks[:words]:
            if not _is_safe_word(t):
                break
            head.append(t)
        seen, hits = set(), []
        for t in toks:
            got = safe_target(t, zones=zones)
            if got and got not in seen:
                seen.add(got)
                hits.append(got)
            if len(hits) >= paths:
                break
        return " ".join(head + hits)[:TARGET_MAX]
    except Exception:  # noqa: BLE001
        return ""


def _mask(text) -> str:
    """열쇠·개인정보가 장부로 흘러들지 않게 한 겹 덮는다. 모듈이 없으면 원문 그대로.

    ★ **빈 값이면 곧장 돌아온다.** 안 그러면 아무것도 안 적는 「침묵」 줄에서도
      `secret_scan` 을 불러오느라 훅이 매번 3ms 씩 느려진다(2026-09-07 실측:
      통과 한 번 23.2 → 26.6ms). 훅은 매 도구 호출마다 도는 자리다.
    ★ 이것은 **마지막 그물**이지 첫 그물이 아니다 — 접두어 목록이라 목록에 없는 것은
      다 통과한다(반증 2026-09-07 · 축 3). 첫 그물은 위 `safe_detail()` 이다.
    """
    if not text:
        return ""
    try:
        from lib import secret_scan  # noqa: PLC0415 — 적을 것이 있을 때만 부르는 지연 임포트
        return secret_scan.mask(str(text or ""))
    except Exception:  # noqa: BLE001 — 기록 보조가 판정을 죽이면 안 된다
        return str(text or "")


def _now_str(when=None) -> str:
    return time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(when))


# ─── 시간 제한 (기록이 판정 전달을 막지 않게) ──────────────────────────────
class _LedgerTimeout(Exception):
    """장부 쓰기가 제한 시간을 넘겼다 — 그 줄은 버리고 판정을 내보낸다."""


def _timeout_sec(env_name: str, default: float) -> float:
    try:
        v = float(os.environ.get(env_name) or default)
    except Exception:  # noqa: BLE001
        v = default
    return max(0.02, min(30.0, v))


class _Deadline:
    """정해진 시간 안에 못 끝나면 **예외로 끊는다.**

    왜 이 방식인가 (고른 이유와 대가 — 다른 두 안을 실제로 견줬다)
      ⓐ **알람으로 끊기(고른 것)** — 판정은 언제나 제때 나가고, 기록만 잃는다.
        잃은 사실은 `_errors.log` 에 남아 검진이 [결함]으로 올린다. 비용 0.
      ⓑ 판정을 먼저 내보내고 `os._exit()` — 확실하지만 **차단 줄이 영영 안 남는다.**
        「막은 것을 적는다」가 이 일감의 존재 이유라 자기 목적을 지운다.
      ⓒ 기록을 딴 프로세스로 떼기 — 안 잃지만 도구 호출마다 프로세스가 하나 더 뜬다.
        지금 훅 왕복이 25~27ms 인데 파이썬 기동만 20ms 다. **두 배로 느려진다.**
    ★ 알람은 주 스레드에서만 걸린다(`signal.signal` 이 그 밖에서는 예외). 못 걸면
      조용히 예전 동작(무제한 대기)으로 돌아간다 — 그 한계는 known-limits 에 적었다.
    """

    def __init__(self, sec: float):
        self.sec = sec
        self.armed = False
        self.old = None

    def _fire(self, *_args):
        raise _LedgerTimeout("%.2f초 안에 못 적었습니다" % self.sec)

    def __enter__(self):
        try:
            self.old = signal.signal(signal.SIGALRM, self._fire)
            signal.setitimer(signal.ITIMER_REAL, self.sec)
            self.armed = True
        except Exception:  # noqa: BLE001 — 주 스레드가 아니거나 못 거는 환경
            self.armed = False
        return self

    def __exit__(self, *_exc):
        if self.armed:
            try:
                signal.setitimer(signal.ITIMER_REAL, 0)
                signal.signal(signal.SIGALRM, self.old)
            except Exception:  # noqa: BLE001
                pass
        return False


# ─── 한 줄 적기 ────────────────────────────────────────────────────────────
def _append(path: str, text: str) -> None:
    """줄 하나를 이어붙인다 — **권한 0600 으로 만들고, 있던 파일도 조인다.**

    선례 = `hooks/inbox_capture.py:57,63`(사용자 육성 수신함). 이 장부도 담기는 것이
    「막힌 명령」이라 같은 등급이다. `fchmod` 를 **매번** 부르는 이유: 만들 때만 조이면
    이미 0644 로 만들어진 파일(1차 판본이 만든 실장부가 그랬다)이 영영 안 조여진다.
    비용은 syscall 하나(µs 단위)이고 훅 왕복은 25ms 다.
    """
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND, FILE_MODE)
    try:
        try:
            os.fchmod(fd, FILE_MODE)
        except OSError:
            pass          # 남의 소유 파일 등 — 못 조여도 적기는 계속한다
        os.write(fd, text.encode("utf-8"))
    finally:
        os.close(fd)


def record(by, kind, rule="", detail="", target="", session="", tool="", ms=None,
           at=None, dirpath=None, root=None) -> bool:
    """장부에 한 줄. **어떤 경우에도 예외를 밖으로 내지 않는다**(돌려주는 값이 성공 여부다).

    · `kind` 가 넷 중 하나가 아니면 **침묵**으로 적는다 — 지어낸 갈래가 집계에 섞이면
      「통과/차단」 합이 안 맞는데 그 사실이 안 보인다.
    · `detail` 은 **부르는 쪽을 믿지 않고 여기서 훑는다**(`safe_detail`). 명령 전문을
      적는 자리가 아니고, 부르는 쪽이 실수로 넘겨도 이 줄에서 걸러진다.
    · `target` 은 이미 좁혀진 값이어야 한다(`safe_target`·`safe_command`). 여기서 한 번 더
      훑지만, 좁히는 일 자체는 구역을 아는 쪽(안전 가드)이 한다.
    · 쓰기는 `LEDGER_TIMEOUT_SEC` 안에 못 끝나면 **버린다** — 머리말 ②.
    """
    d = ""
    try:
        d = str(dirpath or ledger_dir(root))
        rec = {
            "at": at or _now_str(),
            "by": str(by or "?")[:40],
            "kind": kind if kind in KINDS else KIND_SILENT,
            "ms": (int(ms) if ms is not None else None),
            "session": str(session or "")[:64],
            "tool": str(tool or "")[:40],
            "rule": str(rule or "")[:80],
            "detail": safe_detail(detail),     # 빈 값이면 곧장 돌아온다(위 `_mask` 주석)
            "target": safe_field(target),      # 경로를 담는 칸이라 그물이 다르다
        }
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        with _Deadline(_timeout_sec("PMCC_GUARD_LEDGER_TIMEOUT", LEDGER_TIMEOUT_SEC)):
            path = month_file(d)
            fresh = not os.path.exists(path)
            os.makedirs(d, exist_ok=True)
            _append(path, line)
        if fresh:
            # 달이 바뀌는 순간에만 돈다(한 달에 한 번) — 훅 지연에 영향이 없다.
            # ★ 이 호출은 **제한 시간 블록 밖**이다(줄 하나 적는 예산을 회전이 먹지 않게).
            #   대신 `prune()` 이 **스스로** 제한을 건다 — 재검증 재-2 가 뚫은 자리가
            #   바로 여기였다(회전이 막히면 훅이 `rc=124` 로 안 돌아왔다).
            prune(dirpath=d)
        return True
    except BaseException as e:  # noqa: BLE001 — 기록 실패가 본연의 일을 막지 않는다
        # ★ `BaseException` 인 이유: 시간 제한이 걸리는 자리가 `KeyboardInterrupt` 처럼
        #   `Exception` 밖의 것과 겹칠 수 있다. 여기서 새면 훅 판정이 안 나간다.
        # ★★ **`except` 블록 안에서 난 예외는 호출자에게 그대로 나간다.** 그래서 자리
        #   계산(`dirpath or ""`)까지 통째로 `_safe_note` 안에 넣는다 — 옆 장부에서
        #   먼저 드러난 계약 구멍이 여기도 그대로 있었다(수리 전 실측: 탐침 22종 중 8종 유출).
        _safe_note(d, e, dirpath)
        return False


def _safe_note(known, err, raw=None) -> None:
    """`except` 안에서 「못 적었다」를 남긴다 — **자리 계산까지 감싼다.**

    왜 도우미인가: `record`·`misfire`·`prune` 셋 다 `except` 안에서 같은 일을 하는데,
    그 자리에서 난 예외는 **호출자에게 그대로 나간다**(계약 위반). 인자를 만드는 식
    자체가 터질 수 있어서(`dirpath.__bool__` 가 고장난 값) 호출문만 감싸는 것으로는
    모자랐다 — 수리 전 실측에서 `record`·`prune` 이 그 자리에서 샜다.
    """
    try:
        where = known
        if not where:
            try:
                where = str(raw or "")
            except BaseException:  # noqa: BLE001 — 참거짓·글자로 못 바꾸는 값
                where = ""
        _note_write_error(where, err)
    except BaseException:  # noqa: BLE001 — 여기서 새면 판정이 안 나간다
        return


def _fallback_error_paths(dirpath) -> list:
    """`_error_paths` 를 **못 쓸 때만** 쓰는 자리 계산.

    규칙은 그쪽과 같다 — 장부 폴더 안의 `_errors.log` 와, 폴더 이름을 그대로 붙인
    **형제 파일**(`…/guard_activity.errors.log`). 폴더 자체를 못 쓰는 경우가 있어 둘이다.

    ★ 같은 파일 안에서 규칙이 두 벌이 되는 것을 알고 둔다. 견준 것:
      · 안 두면 — `_error_paths` 가 사라지거나 뒤집혔을 때 「못 적었다」가 **아무 데도**
        안 남는다. 이 장부가 가장 피하려는 **조용한 죽음**이고, 그때는 검진도 못 알린다
      · 두면 — 규칙이 갈라질 수 있다. 다만 이 함수는 **평소에는 안 불린다**(그쪽이
        멀쩡하면 그쪽만 쓴다). 갈라져도 마지막 수단의 자리만 갈린다
      옆 장부(`instruction_ledger._fallback_error_paths`)와 **같은 모양**으로 둔 것도
      이유다 — 한쪽을 읽은 사람이 다른 쪽을 그대로 읽는다.
    """
    try:
        base = str(dirpath or "")
    except BaseException:  # noqa: BLE001
        base = ""
    if not base:
        base = _default_dir()
    name = globals().get("_ERRORS_NAME", "_errors.log")
    return [os.path.join(base, name), (base.rstrip(os.sep) or ".") + ".errors.log"]


def _default_dir() -> str:
    """자리를 통째로 모를 때 「못 적었다」를 둘 곳 — **장부 폴더**다.

    ★ 예전에는 `"."`(그 프로세스가 선 자리)였다. 그 자리에 남기면 ⓐ 검진이 안 읽어
      조용한 죽음이 되고 ⓑ 훅이 선 자리(대개 저장소 뿌리)에 파일이 생긴다.
    """
    try:
        return ledger_dir()
    except BaseException:  # noqa: BLE001
        return "."


def _error_line(err) -> str:
    """「못 적었다」 한 줄.

    ★ **여기서 예외가 나면 안 된다.** 글자로 못 바꾸는 예외가 실재한다(`__str__` 이
      스스로 터지는 것 — 수리 전 실측에서 이 자리가 샜다). 그럴 때도 **이름만이라도** 남긴다.
    ★ 시각을 못 만들면 `_ERROR_LINE_RE` 에 **일부러 안 걸리는** 글자를 쓴다 — 안 걸리는
      줄은 집계가 **센다**(안전한 쪽). 0 으로 채운 가짜 시각을 쓰면 기간 밖으로 밀려
      조용히 안 세어진다.
    """
    try:
        stamp = _now_str()
    except BaseException:  # noqa: BLE001
        try:
            stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        except BaseException:  # noqa: BLE001
            stamp = "시각 미상"
    try:
        name = type(err).__name__
    except BaseException:  # noqa: BLE001
        name = "?"
    try:
        body = str(err)
    except BaseException:  # noqa: BLE001
        body = "<글자로 못 바꾸는 예외>"
    return "%s guard_ledger %s: %s\n" % (stamp, name, body)


def _note_write_error(dirpath, err) -> None:
    """「못 적었다」를 남긴다 — 자리는 `_error_paths` 규칙.

    ★ **이 도우미는 어떤 경우에도 예외를 밖으로 내지 않는다.** `record()`·`misfire()`·
      `prune()` 의 `except` 안에서 불리므로 여기서 난 예외는 호출자에게 그대로 나간다.
      1차 판본은 몸통 첫 두 줄(`_now_str()` · `_error_paths()`)이 `try` **밖**이라,
      그 이름이 사라지거나 목록이 아닌 값을 돌려주면 `record()` 가 자기 계약을 깼다.
      훅은 자기 `try` 가 있어 세션엔 영향이 없었지만 **창구·검진처럼 그 계약을 믿고
      부르는 쪽**에는 계약대로 안 돌았다.
    """
    try:
        line = _error_line(err)
        try:
            # ★ 자리를 **모를 때 `"."`(선 자리)로 가지 않는다.** 1차 판본은 그랬고, 그래서
            #   훅이 선 자리(대개 저장소 뿌리)에 `_errors.log` 가 생기는데 **검진은 그
            #   파일을 안 읽는다** — 조용한 죽음이다(이 수리 중 실제로 저장소 뿌리에
            #   파일이 생겨서 발견했다). 모르면 장부 폴더로 보낸다(`_default_dir`).
            paths = list(_error_paths(dirpath or _default_dir()))
        except BaseException:  # noqa: BLE001 — 이름이 사라졌거나 동작이 뒤집힌 경우
            paths = _fallback_error_paths(dirpath)
        for p in paths:
            try:
                with _Deadline(_timeout_sec("PMCC_GUARD_ERROR_TIMEOUT",
                                            ERROR_TIMEOUT_SEC)):
                    _append(p, line)
                return
            except BaseException:  # noqa: BLE001 — 마지막 수단까지 실패하면 조용히 끝난다
                continue
    except BaseException:  # noqa: BLE001 — 「못 적었다」를 적다가 호출자를 깨지 않는다
        return


# ─── 훅용 얇은 계기 (start → note → flush) ─────────────────────────────────
# 훅은 `main()` 안 여러 자리에서 돌아 나온다. 그래서 판정은 그 자리에서 `note()` 로
# 적어 두고, 줄은 `__main__` 의 finally 에서 **한 번만** 쓴다 — 이렇게 하면
# ⓐ main() 의 서명이 안 바뀌고(시험이 그대로 부른다) ⓑ 어느 길로 나가도 줄이 남는다.
_pending = None


def start(by, session="", tool="", dirpath=None, root=None) -> None:
    global _pending
    try:
        _pending = {"by": by, "t0": time.perf_counter(), "kind": None, "rule": "",
                    "detail": "", "target": "", "session": session, "tool": tool,
                    "dirpath": dirpath, "root": root}
    except Exception:  # noqa: BLE001
        _pending = None


def note(kind=None, rule=None, detail=None, session=None, tool=None, target=None) -> None:
    """지금까지의 판정을 적어 둔다. `start()` 없이 불러도 조용히 아무 일도 안 한다."""
    try:
        if _pending is None:
            return
        if kind is not None:
            _pending["kind"] = kind
        for key, val in (("rule", rule), ("detail", detail), ("target", target),
                         ("session", session), ("tool", tool)):
            if val is not None:
                _pending[key] = val
    except Exception:  # noqa: BLE001
        pass


def flush(default_kind=KIND_SILENT) -> bool:
    """모아 둔 판정을 한 줄로 쓴다. 아무 판정도 안 적혔으면 **침묵**으로 적는다 —
    「장치가 돌긴 했다」가 이 장부의 존재 이유라서 조용한 실행도 한 줄을 남긴다."""
    global _pending
    try:
        p, _pending = _pending, None
        if not p:
            return False
        ms = int(round((time.perf_counter() - p["t0"]) * 1000))
        return record(p["by"], p["kind"] or default_kind, rule=p["rule"],
                      detail=p["detail"], target=p.get("target", ""),
                      session=p["session"], tool=p["tool"],
                      ms=ms, dirpath=p["dirpath"], root=p["root"])
    except BaseException:  # noqa: BLE001 — 여기서 새면 훅 판정이 안 나간다
        _pending = None
        return False


# ─── ③ 오차단 신고 ─────────────────────────────────────────────────────────
def misfire_scope(value):
    """`"<갈래>: 사유"` 를 (갈래, 사유) 로 가른다. 못 가르면 ("", "").

    **갈래를 반드시 적게 한 이유**: 열쇠 하나가 문 다섯 개를 여는 것을 막으려는 것이다.
    한 명령 안에 창고 쓰기와 push 가 함께 있을 때, 갈래 없는 신고 하나로 둘 다 열리면
    지금의 ACK(문마다 다른 이름) 보다 **느슨해진다** — 그건 「판정을 바꾸지 마라」 위반이다.
    """
    try:
        text = str(value or "").strip()
        if ":" not in text:
            return ("", "")
        scope, why = text.split(":", 1)
        scope, why = scope.strip().lower(), why.strip()
        if scope not in MISFIRE_SCOPES or not why:
            return ("", "")
        return (scope, why)
    except Exception:  # noqa: BLE001
        return ("", "")


def misfire(by, scope, reason, tool="", target="", session="",
            path=None, root=None) -> bool:
    """「이 판정이 틀렸다」를 **승인 기록이 아닌 곳**에 남긴다.

    승인(`guard_acks.jsonl`)과 섞지 않는 이유가 이 일감의 출발점이다 — 섞으면
    「창고를 승인받고 만졌다」와 「창고와 무관한데 오차단이었다」가 같은 줄로 보인다.
    """
    p = ""
    try:
        p = str(path or misfire_log(root))
        rec = {
            "at": _now_str(),
            "by": str(by or "?")[:40],
            "kind": KIND_MISFIRE,
            "scope": str(scope or "")[:20],
            # 사유는 **사람이 손으로 쓴 문장**이고 「실제 대상은 저기다」를 적는 자리라
            # 경로가 살아 있어야 쓸모가 있다 — 그래서 `safe_field` 다(위 그 함수의 주석).
            "reason": safe_field(reason, DETAIL_MAX),
            "tool": str(tool or "")[:40],
            # ★ 1차 판본은 여기에 `" ".join(cmd)[:200]`(명령 원문)이 그대로 들어왔고,
            #   좁히는 일은 부르는 쪽(`safety_guard._log_misfire`)이 한다.
            "target": safe_field(target),
            "session": str(session or "")[:64],
        }
        line = json.dumps(rec, ensure_ascii=False) + "\n"
        with _Deadline(_timeout_sec("PMCC_GUARD_LEDGER_TIMEOUT", LEDGER_TIMEOUT_SEC)):
            parent = os.path.dirname(p)
            if parent:
                os.makedirs(parent, exist_ok=True)
            _append(p, line)
        return True
    except BaseException as e:  # noqa: BLE001 — 신고 적기가 판정을 죽이지 않는다
        _safe_note(os.path.dirname(p) if p else "", e)
        return False


# ─── 회전 ──────────────────────────────────────────────────────────────────
def _month_index(text: str) -> int:
    y, m = int(text[:4]), int(text[5:7])
    return y * 12 + (m - 1)


def months_present(dirpath: str) -> list:
    try:
        return sorted(m.group(0)[:7] for m in
                      (_MONTH_FILE_RE.match(n) for n in os.listdir(dirpath)) if m)
    except Exception:  # noqa: BLE001
        return []


def prune(keep_months: int = KEEP_MONTHS, dirpath=None, root=None, now_month=None) -> dict:
    """오래된 달 파일을 통째로 지우고 **몇 건을 지웠는지 적는다.**

    ★ 「세다가 잘린 구간」을 안 만드는 방법: 지운 사실과 건수를 `_pruned.jsonl` 에 남기고
      집계(`summary`)가 그것을 읽는다. 그래서 지운 구간을 걸치는 질문에는 숫자를 줄이는
      대신 **`truncated: True` 와 지운 건수**로 답한다. 잘라 놓고 모른 척하지 않는다.
    ★ 자동으로 도는 자리는 `record()` 의 **달 바뀜** 한 곳뿐이다(한 달에 한 번).
    """
    out = {"dropped_months": [], "dropped_events": 0, "dropped_unknown": 0,
           "kept_months": []}
    d = ""
    try:
        d = str(dirpath or ledger_dir(root))
        cur = str(now_month or time.strftime("%Y-%m"))
        floor = _month_index(cur) - (max(1, int(keep_months)) - 1)
        # ★ 회전 전체에 제한을 건다 (재검증 2026-09-07 · 재-2). 이 안에는 **읽기·지우기·
        #   적기가 다 들어 있고**, 그중 하나라도 막히면 부르는 쪽(훅)이 안 돌아왔다.
        with _Deadline(_timeout_sec("PMCC_GUARD_PRUNE_TIMEOUT", PRUNE_TIMEOUT_SEC)):
            for month in months_present(d):
                if _month_index(month) >= floor:
                    out["kept_months"].append(month)
                    continue
                path = os.path.join(d, month + ".jsonl")
                # ★ 못 읽으면 **모른다고 적는다.** 1차 판본은 `-1` 을 적었고 집계가 그대로
                #   더해서 「지운 건수」가 **음수**가 될 수 있었다(반증 2026-09-07 · 자기신고 8).
                #   「모른다」와 「0건」은 다른 말이라 숫자 칸에 섞지 않는다.
                n = None
                if _is_plain_file(path):      # 보통 파일이 아니면 열지 않는다(위 그 함수)
                    try:
                        with open(path, encoding="utf-8", errors="replace") as f:
                            n = sum(1 for ln in f if ln.strip())
                    except OSError:
                        n = None
                os.remove(path)
                out["dropped_months"].append(month)
                if n is None:
                    out["dropped_unknown"] += 1
                else:
                    out["dropped_events"] += max(0, n)
                _append(os.path.join(d, _PRUNED_NAME),
                        json.dumps({"at": _now_str(), "by": "guard_ledger",
                                    "kind": "prune", "month": month, "events": n,
                                    "events_unknown": n is None},
                                   ensure_ascii=False) + "\n")
            _prune_error_log(d, keep_months, cur)
    except BaseException as e:  # noqa: BLE001
        _safe_note(d, e, dirpath)
    return out


def _prune_error_log(dirpath: str, keep_months: int, now_month: str) -> None:
    """오래된 「못 적었다」 줄을 지운다 — **[결함]이 한 번 켜지면 안 꺼지던 것**의 처방.

    1차 판본은 `_errors.log` 의 **전체 줄 수**를 세서, 6개월 전 실패 1건이 검진의 [결함]을
    영원히 켜 두었다(반증 2026-09-07 · 축 2 「새로 뚫린 것 ②」). 집계 쪽에는 기간 창을
    두고(`write_errors(since=…)`), 파일 자체는 여기서 회전과 **같은 눈금**으로 청소한다.
    """
    floor = _month_index(now_month) - (max(1, int(keep_months)) - 1)
    for p in _error_paths(dirpath):
        try:
            if not os.path.exists(p) or not _is_plain_file(p):
                continue      # 보통 파일이 아니면 여는 순간 안 돌아온다(위 그 함수)
            keep = []
            with open(p, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    m = _ERROR_LINE_RE.match(ln)
                    if m and _month_index(m.group(1)[:7]) < floor:
                        continue          # 보관 기간 밖 — 버린다
                    keep.append(ln)
            with open(p, "w", encoding="utf-8") as f:
                f.writelines(keep)
            try:
                os.chmod(p, FILE_MODE)
            except OSError:
                pass
        except OSError:
            continue


def dropped(dirpath: str) -> list:
    rows = []
    try:
        p = os.path.join(dirpath, _PRUNED_NAME)
        if not os.path.exists(p) or not _is_plain_file(p):
            return rows
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f:
                ln = ln.strip()
                if ln:
                    rows.append(json.loads(ln))
    except Exception:  # noqa: BLE001
        pass
    return rows


# ─── 읽기·집계 (산식 정본 — 창구·검진이 여기만 부른다) ──────────────────────
def read_events(since=None, until=None, dirpath=None, root=None) -> list:
    """기간 안의 줄만 모아 돌려준다. `at` 은 `YYYY-MM-DD HH:MM:SS` 라 문자열 비교로 정렬된다."""
    out = []
    try:
        d = str(dirpath or ledger_dir(root))
        for month in months_present(d):
            if since and month < since[:7]:
                continue
            if until and month > until[:7]:
                continue
            path = os.path.join(d, month + ".jsonl")
            if not _is_plain_file(path):
                continue      # 여는 순간 안 돌아오는 자리 — `unreadable_files` 가 이름을 낸다
            # ★ try 를 **파일마다** 건다. 통째로 걸면 파일 하나가 터질 때 나머지 달까지
            #   조용히 0건이 된다(1차 판본이 그랬다).
            try:
                with open(path, encoding="utf-8", errors="replace") as f:
                    for ln in f:
                        ln = ln.strip()
                        if not ln:
                            continue
                        try:
                            row = json.loads(ln)
                        except Exception:  # noqa: BLE001 — 깨진 줄 하나가 집계를 죽이지 않는다
                            continue
                        at = str(row.get("at") or "")
                        if since and at < since:
                            continue
                        if until and at > until:
                            continue
                        out.append(row)
            except OSError:
                continue
    except Exception:  # noqa: BLE001
        pass
    return out


def write_errors(dirpath: str, since=None) -> int:
    """기간 안의 「못 적었다」 줄 수.

    ★ `since` 가 생긴 이유 (반증 2026-09-07 · 축 2): 1차 판본은 **전체 줄 수**를 세서
      한 번 켜진 [결함]이 안 꺼졌다. 집계는 다른 숫자들과 **같은 창**을 본다 — 그래야
      「최근 7일 숫자를 믿을 수 있나」라는 물음에 맞는 답이 된다.
    ★ 시각을 못 읽는 줄은 **센다**(안전한 쪽). 그 줄들은 회전이 청소한다(`_prune_error_log`).
    """
    n = 0
    for p in _error_paths(dirpath):
        try:
            if not os.path.exists(p) or not _is_plain_file(p):
                continue      # 보통 파일이 아니면 열지 않는다(위 `_is_plain_file`)
            with open(p, encoding="utf-8", errors="replace") as f:
                for ln in f:
                    if not ln.strip():
                        continue
                    m = _ERROR_LINE_RE.match(ln)
                    if since and m and m.group(1) < str(since):
                        continue
                    n += 1
        except Exception:  # noqa: BLE001
            continue
    return n


def read_misfires(since=None, path=None, root=None) -> list:
    rows = []
    try:
        p = str(path or misfire_log(root))
        if not os.path.exists(p) or not _is_plain_file(p):
            return rows
        with open(p, encoding="utf-8", errors="replace") as f:
            for ln in f:
                ln = ln.strip()
                if not ln:
                    continue
                try:
                    row = json.loads(ln)
                except Exception:  # noqa: BLE001
                    continue
                if since and str(row.get("at") or "") < since:
                    continue
                rows.append(row)
    except Exception:  # noqa: BLE001
        pass
    return rows


def summary(days: int = DEFAULT_WINDOW_DAYS, since=None, until=None,
            dirpath=None, misfire_path=None, root=None, now=None) -> dict:
    """장부 집계 **산식 정본**. 창구(`number_desk.guard_activity`)와 검진이 이것만 부른다.

    한 곳에서만 세는 이유는 헌법 §1-2 ② 다 — 같은 값을 두 곳에서 세면 언젠가 갈라지고,
    갈라진 것을 아무도 못 본다.
    """
    d = str(dirpath or ledger_dir(root))
    t = float(now if now is not None else time.time())
    if not since:
        since = _now_str(t - max(1, int(days)) * 86400)
    rows = read_events(since=since, until=until, dirpath=d)

    by_kind = {k: 0 for k in KINDS}
    by_device = {}
    for r in rows:
        k = r.get("kind")
        if k in by_kind:
            by_kind[k] += 1
        name = str(r.get("by") or "?")
        box = by_device.setdefault(name, {"total": 0, "block": 0, "ms_sum": 0,
                                          "ms_n": 0, "ms_max": 0})
        box["total"] += 1
        if k == KIND_BLOCK:
            box["block"] += 1
        ms = r.get("ms")
        if isinstance(ms, int):
            box["ms_sum"] += ms
            box["ms_n"] += 1
            box["ms_max"] = max(box["ms_max"], ms)

    slowest = None
    for name, box in by_device.items():
        if not box["ms_n"]:
            continue
        avg = box["ms_sum"] / float(box["ms_n"])
        box["ms_avg"] = round(avg, 1)
        if slowest is None or (avg, box["ms_max"]) > (slowest["ms_avg"], slowest["ms_max"]):
            slowest = {"by": name, "label": DEVICE_LABEL.get(name, name),
                       "ms_avg": round(avg, 1), "ms_max": box["ms_max"], "n": box["ms_n"]}

    drops = dropped(d)
    hit = [x for x in drops
           if str(x.get("month") or "") >= since[:7]
           and (not until or str(x.get("month") or "") <= until[:7])]
    months = months_present(d)

    mis = read_misfires(since=since, path=misfire_path, root=root)
    quiet = [n for n in DEVICES if n not in by_device]
    # 지운 달의 건수: 「모른다」(events_unknown)와 「0건」을 섞지 않는다 — 위 `prune` 참조.
    dropped_events, dropped_unknown = 0, 0
    for x in hit:
        v = x.get("events")
        if x.get("events_unknown") or not isinstance(v, int) or v < 0:
            dropped_unknown += 1
        else:
            dropped_events += v
    return {
        "since": since,
        "until": until or _now_str(t),
        "days": int(days),
        "total": len(rows),
        "by_kind": by_kind,
        "by_device": by_device,
        "devices_seen": sorted(by_device),
        "devices_quiet": quiet,
        #: 조용한 것 중 **상시 장치** — 이것만 등급을 올린다(위 `ALWAYS_ON` 주석).
        "always_on_quiet": [n for n in quiet if n in ALWAYS_ON],
        "slowest": slowest,
        "misfires": len(mis),
        "misfire_rows": mis[-5:],
        "write_errors": write_errors(d, since=since),
        #: 열면 안 되는 파일 — 조용히 건너뛰면 「0번 일했습니다」와 구별이 안 된다.
        "unreadable": unreadable_files(d),
        "months": months,
        "covered_from": months[0] if months else "",
        "dropped_months": [str(x.get("month") or "") for x in hit],
        "dropped_events": dropped_events,
        "dropped_unknown": dropped_unknown,
        "truncated": bool(hit),
        "dir": d,
    }


# ─── ④ 검진 한 줄 (사용자가 읽는다 — 쉬운 말) ────────────────────────────────
def findings(days: int = DEFAULT_WINDOW_DAYS, dirpath=None, misfire_path=None,
             root=None, now=None) -> list:
    """[(등급, 이름, 문장)] 한 줄.

    판정선의 근거
      · **[결함] 기록 실패가 있다** — 이 줄 자체가 감지선인데 장부를 못 쓰면 아래 숫자가
        전부 거짓말이 된다. 「막혀 있으니 안전하다」를 근거 없이 말한 실사고와 같은 축이다.
      · **[주의] 잘못 막음 신고가 있다** — 사람이 봐야 할 **상황**이지 기계 고장이 아니다
        (`check_stalled` 의 판정과 같은 이유: 상황을 결함으로 올리면 「결함 0」이 무의미해진다).
      · **[주의] 기간 안 발화가 0건** — 장치가 안 돌았거나 기록이 꺼진 것이다. 새 설치·
        쉬는 날에도 0 이 나오므로 결함까지는 아니다.
      · **[주의] 상시 장치가 한 번도 안 떴다** — 이 일감이 있는 이유가 바로 이 줄이다
        (「기능이 있다」가 아니라 「최근에 실제로 일했다」로 판정선을 옮긴다). 1차 판본은
        이 값을 **계산만 하고 사용자가 보는 자리에 안 내놨고**, 그래서 9종 중 8종이 통째로
        조용해도 [정상]이었다(반증 2026-09-07 · 축 5).
        ★ 등급을 **주의**로 둔 이유: 조용함은 ⓐ 배선이 끊긴 것 ⓑ 그 장치의 사건이 안 일어난 것
          **둘 다**일 수 있어 단정할 수 없다. [결함]은 실패가 실증된 자리(적기 실패)에만 쓴다
          — 안 그러면 늘 켜진 불이 되고, 늘 켜진 불은 안 읽힌다.
        ★ 조용한 장치의 **이름은 등급과 무관하게 언제나 적는다.** 이따금 도는 5종
          (담당 위임·담당 종료·승인 팝업·세션 시작·파일 편집)은 이름만 나오고 등급은 안 오른다.
      · 그 밖에는 [정상].
    """
    try:
        # 읽기 그물은 `_is_plain_file` 이 먼저 친다. 이 제한은 **보조**다 — 응답 없는
        # 마운트처럼 `stat` 자체가 늦는 자리까지 덮는다(주 스레드에서만 걸린다).
        with _Deadline(_timeout_sec("PMCC_GUARD_READ_TIMEOUT", READ_TIMEOUT_SEC)):
            s = summary(days=days, dirpath=dirpath, misfire_path=misfire_path,
                        root=root, now=now)
    except BaseException as e:  # noqa: BLE001
        return [("결함", "안전장치 작동",
                 "장부를 읽지 못했습니다(%s) — 감지선이 꺼진 상태" % type(e).__name__)]

    k = s["by_kind"]
    parts = ["최근 %d일 %s번 일했습니다" % (s["days"], format(s["total"], ",")),
             "통과 %d" % k[KIND_PASS],
             "막음 %d" % k[KIND_BLOCK],
             "알림 중복 %d" % k[KIND_SUPPRESS],
             "할 일 없음 %d" % k[KIND_SILENT],
             "잘못 막음 신고 %d" % s["misfires"]]
    if s["slowest"]:
        parts.append("가장 느린 장치 %s(평균 %sms · 최대 %dms)"
                     % (s["slowest"]["label"], s["slowest"]["ms_avg"], s["slowest"]["ms_max"]))
    if s["truncated"]:
        parts.append("이 기간 앞 %d건은 오래돼 지웠습니다" % s["dropped_events"])
    if s.get("dropped_unknown"):
        parts.append("지운 달 %d개는 몇 건이었는지 못 읽었습니다" % s["dropped_unknown"])

    level = "정상"
    if s["devices_quiet"]:
        # 사용자가 보는 자리에 **반드시** 나온다 — 이 줄이 이 일감의 목적이다.
        parts.append("한 번도 안 뜬 장치: "
                     + " · ".join(DEVICE_LABEL.get(n, n) for n in s["devices_quiet"]))
    if s["total"] == 0:
        level = "주의"
        parts.append("기록이 없습니다 — 장치가 안 돌았거나 적기가 꺼졌습니다")
    if s.get("always_on_quiet"):
        level = "주의"
        parts.append("늘 도는 장치가 조용합니다(%s) — 배선이 끊겼을 수 있습니다"
                     % " · ".join(DEVICE_LABEL.get(n, n) for n in s["always_on_quiet"]))
    if s["misfires"]:
        level = "주의"
    if s["write_errors"]:
        level = "결함"
        parts.append("장부에 적기 실패 %d건 — 위 숫자를 믿을 수 없습니다" % s["write_errors"])
    if s.get("unreadable"):
        # 못 읽은 파일을 **0건으로 세지 않는다** (재검증 2026-09-07 · 재-2 읽기 쪽).
        level = "결함"
        parts.append("장부 파일 %d개를 못 읽었습니다(%s) — 위 숫자를 믿을 수 없습니다"
                     % (len(s["unreadable"]), " · ".join(s["unreadable"])))
    return [(level, "안전장치 작동", " · ".join(parts))]


def render(s: dict) -> str:
    """사람이 명령으로 볼 때의 화면.

    보는 명령은 **이 파일뿐**이다: `python3 command-center/lib/guard_ledger.py [--days N]`.
    ★ 1차 판본 주석은 창구에 같은 이름의 옵션이 있는 것처럼 적었는데 **그런 옵션이 없다**
      (반증 2026-09-07 · 축 5 — 실측 0건). 창구 `number_desk.guard_activity()` 는
      **값만** 내고 문장은 안 만든다.
    """
    k = s["by_kind"]
    out = ["안전장치 작동 — %s ~ %s" % (s["since"], s["until"]),
           "  모두 %s번 · 통과 %d · 막음 %d · 알림 중복 %d · 할 일 없음 %d"
           % (format(s["total"], ","), k[KIND_PASS], k[KIND_BLOCK],
              k[KIND_SUPPRESS], k[KIND_SILENT]),
           "  잘못 막음 신고 %d건 · 적기 실패 %d건" % (s["misfires"], s["write_errors"])]
    if s["slowest"]:
        out.append("  가장 느린 장치: %s 평균 %sms · 최대 %dms (%d번)"
                   % (s["slowest"]["label"], s["slowest"]["ms_avg"],
                      s["slowest"]["ms_max"], s["slowest"]["n"]))
    for name in sorted(s["by_device"]):
        box = s["by_device"][name]
        out.append("  · %-14s %5d번 (막음 %d · 평균 %sms)"
                   % (DEVICE_LABEL.get(name, name), box["total"], box["block"],
                      box.get("ms_avg", "?")))
    if s["devices_quiet"]:
        out.append("  한 번도 안 뜬 장치: "
                   + " · ".join(DEVICE_LABEL.get(n, n) for n in s["devices_quiet"]))
    if s.get("always_on_quiet"):
        out.append("  ※ 늘 도는 장치가 조용합니다: "
                   + " · ".join(DEVICE_LABEL.get(n, n) for n in s["always_on_quiet"]))
    if s["truncated"]:
        out.append("  ※ 이 기간 앞 %d건(%s)은 오래돼 지웠습니다"
                   % (s["dropped_events"], " · ".join(s["dropped_months"])))
    if s.get("dropped_unknown"):
        out.append("  ※ 지운 달 %d개는 몇 건이었는지 못 읽었습니다" % s["dropped_unknown"])
    if s.get("unreadable"):
        out.append("  ※ 못 읽은 장부 파일 %d개: %s — 위 숫자를 믿을 수 없습니다"
                   % (len(s["unreadable"]), " · ".join(s["unreadable"])))
    return "\n".join(out)


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    days = DEFAULT_WINDOW_DAYS
    if "--days" in argv:
        try:
            days = int(argv[argv.index("--days") + 1])
        except Exception:  # noqa: BLE001
            days = DEFAULT_WINDOW_DAYS
    s = summary(days=days)
    if "--json" in argv:
        print(json.dumps(s, ensure_ascii=False, indent=2))
    else:
        print(render(s))
    return 0


if __name__ == "__main__":
    sys.exit(main())
