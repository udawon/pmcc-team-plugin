"""report_contract — 담당 보고(출력물)의 최소 기계 검사 (ISS-2026-08-17-report-contract-checks).

**무엇을 고치는가.** PMCC 의 담당 계약은 세 층에 있는데 **출력물 층만 비어 있었다**:
  · 정의 층  — `.claude/agents/*.md` (정본). `tests/test_agent_defs.py` 가 **정의 파일 안에
                문자열이 있는지**를 본다. 예: `test_stop_condition_required` 는 "중단 기준"이라는
                글자가 정의 파일에 있는지만 확인한다 — 보고서는 쳐다보지 않는다
  · 반환 층  — `schemas/subagent_report.json`. **필드 존재**만 본다(summary·artifacts·
                discoveries·open_questions)
  · 출력물 층 — **검사 없음** ← 이 모듈이 메우는 자리

실측 근거 (2026-08-17 시운전 · verifier V2): 담당 9종을 실제로 돌렸더니 출력 계약 위반이
나왔는데 **시험 239건이 전부 초록인 채 통과했다.** 그중 문자열로 잡히는 것:
  ① marketing-agent — 보고 전체에 「민감도」 0회. 헌장 :59 「민감한 건은 3안 쓰기 전 PM 선올림」
     게이트가 **발화조차 못 했다**. 「요청 분석」·「참조한 정본」 절도 없었다
  ② community-cs-agent — 민감도 **높음**을 스스로 적어 놓고 3안을 먼저 썼다(절차 역전)
  ③ business-analyst — 산출 형식의 「무엇을 물었나」·「참조한 정본」 절 없음
  ④ builder — 「이 수리가 새로 만들 수 있는 오류」 한 줄 없음

**설계 원칙 셋.**
1. **정본은 담당 정의다 — 이 표는 사본이다.** 사본이 낡는 것이 이 저장소의 반복 실패라,
   규칙마다 근거(`source`)와 **정의에 실재해야 하는 문자열**(`charter_needles`)을 들고 다니고
   `tests/test_report_contract.py` 가 매 실행 대조한다. 계약이 바뀌면 시험이 먼저 빨개진다.
2. **막지 않는다 — 알리기만 한다.** 보고를 거부하면 결과가 유실된다(헌법 §3 「유실이 구조적으로
   불가능」). 위반은 run 파일 머리말·본문에 적히고 doctor 가 그 수를 센다.
3. **오탐이 가장 큰 위험이다.** 정상 보고에 경고가 붙으면 그 표시는 곧 안 읽힌다(§8-1 「신호가
   죽는다」). 그래서 ⓐ 규칙을 적은 담당만 검사하고 ⓑ 짧은 단답은 검사 대상이 아니며
   ⓒ 단정할 수 없는 것은 「위반」이 아니라 **「확인」** 등급으로 낸다.

**등급이 둘인 이유.** 「위반」은 문자열만으로 확정되는 것(필수 절·필수 문구 부재)이고,
「확인」은 문자열만으로는 확정 못 하는 것이다 — 예컨대 민감도 높음 건에서 3안이 함께 오면
ⓐ 선올림 게이트를 건너뛴 것일 수도, ⓑ PM 에 올린 뒤 지시를 받아 쓴 것일 수도 있다.
단정하면 그것이 곧 오탐이므로 **사람에게 확인을 청하는 등급**으로 분리했다.

**안 하는 것(못 하는 것).** 이 검사는 문자열 층이다. 시운전에서 나온 것 중
 · 창고 정가표 상한을 넘긴 견적 · 산술 오류 · 창고 원문의 단서 탈락 ·
 · 「중단 기준 칸은 있는데 [모름]에 의존해 오늘은 판정 불가」
는 **잡지 못한다.** 그것들은 원본 대조·재계산이 필요해 `verifier` 의 몫이다.
이 모듈이 있다고 반증을 건너뛰면 안 된다.

표준 라이브러리만 쓴다(헌법 「안전 가드」 — 본체 무의존).
"""
import re
from collections import namedtuple

VIOLATION = "위반"      # 문자열만으로 확정되는 계약 위반
NOTICE = "확인"         # 문자열만으로는 확정 못 함 — 사람이 봐야 하는 것
RETURN = "반환"         # 되던짐 — 필수 입력이 없어 **착수하지 않았다**. 위반이 아니다

SECTION_TITLE = "## 출력 계약 점검"

# ══════════════════════════════════════════════════════════════════
# 되던짐(반환) 계약 — ISS-2026-08-19-openwiki-benchmark (사용자 확정 2026-08-19)
#
# **왜 등급이 하나 더 필요한가.** 담당 정의 11종에 「필수 입력 — 안 받았으면 시작하지 않는다」
# 절이 생겼다. 실측 근거 3건은 전부 「부하가 시작 전에 되던졌으면 안 났을 일」이다 —
#   2026-08-14 색 후보 위임(시트 실재 5색 미기재 → 충돌 추천) ·
#   2026-08-17 흐름 분석(코드 가지 미명시 → 배포 안 된 화면 분석) ·
#   2026-08-18 발표덱 발주(실행 권한 미개방 → 빌드 막힘).
#
# 그런데 되던짐 보고는 출력 양식의 절(요청 분석·참조한 정본 …)을 **가질 수 없다** —
# 일을 시작하지 않았기 때문이다. 그대로 두면 **정직한 되던짐마다 「위반 N건」이 찍힌다.**
# 벌을 받는 쪽이 잘한 쪽이 되고, 그 표시는 곧 안 읽힌다(이 모듈의 「오탐이 가장 큰 위험」 축).
#
# 그래서 되던짐은 **위반이 아니라 「반환」 통지**로 갈라 낸다. PM 이 할 일은 고치라고 시키는
# 것이 아니라 **빠진 것을 채워 재발주**하는 것이다.
#
# ★ 표지·문장의 정본은 **여기 한 곳**이다. `tests/test_agent_defs.py` 가 이 상수를 불러다
#   담당 정의 11종에 그대로 실려 있는지 대조한다 — 두 곳에 적으면 정의는 A 라 쓰고
#   검사기는 B 를 찾는 상태가 되고, 그 어긋남은 「되던졌는데 위반으로 집계됨」으로만 드러난다.
# ══════════════════════════════════════════════════════════════════
RETURN_MARKER = "반환 — 필수 입력 누락"

#: 담당 정의 11종의 「필수 입력」 절에 **글자 그대로** 실리는 되던짐 규칙
BOUNCE_SENTENCE = (
    "**이 중 하나라도 위임문에 없으면 작업을 시작하지 말고 되던진다.** "
    "짐작으로 메꾸지 않는다. "
    f"보고 첫 줄을 **「{RETURN_MARKER}: <무엇>」** 으로 시작해 PM 에 반환한다 "
    "— 무엇이 빠졌는지 이름을 적는다."
)

RETURN_RULE_ID = "반환-필수입력누락"
RETURN_MALFORMED_RULE_ID = "반환-서식-확인"

# ── 되던짐의 두 모양 (반증 2026-08-19 「뚫림」의 처방) ─────────────
#
# 처음 판본은 「첫 줄이 표지면 규칙표를 아예 안 돈다」였다. 반증이 그것을 뚫었다:
#     같은 4,232자 marketing 보고 · 첫 줄 한 줄 차이
#       표지 없음 → 위반 3건 ['민감도-누락','절-누락:요청 분석','절-누락:참조한 정본']
#       표지 있음 → 위반 0건 ['반환-필수입력누락']            ← 검사가 통째로 꺼졌다
#     legal-research 에서는 헌법 §6 이 이름으로 지목한 「법률 자문이 아닌 리서치 정리」 고지
#     누락까지 함께 사라졌다.
#
# **분류와 면제를 갈라야 한다.** 되던짐이라고 **부르는 것**은 옳았고, 그 때문에 출력 계약을
# **면제한 것**이 틀렸다. 면제해야 하는 것은 「일을 시작하지 않은 보고」뿐이다.
#
# 그래서 되던짐을 두 모양으로 가른다:
#   · 순수 반환  — 본문이 반환 사유뿐이다. 출력 양식 절을 **가질 수 없다** → 규칙 면제
#   · 반환+작업물 — 「착수하지 않았다」면서 작업물이 실려 있다 → **평소 규칙 그대로**
#     (착수하지 않았다는 말과 4,000자 본문은 같이 참일 수 없다)
#
# 가르는 신호 둘 (OR):
#   ⓐ **길이** — 순수 되던짐은 「무엇이 빠졌는지」 + 몇 줄이라 짧다. 문턱은 출력 계약과 같은
#      값을 쓴다(둘이 갈리면 「검사 대상은 아닌데 혼합형」이라는 말이 안 되는 칸이 생긴다)
#   ⓑ **출력 양식 절의 실재** — 짧게 쓰되 절만 붙이는 우회를 막는다. 이 신호는 **길이 문턱을
#      넘어선다** — 되던짐이 아닌 짧은 보고는 지금처럼 면제되고, 되던졌다면서 절을 들고 온
#      보고만 검사한다
#
# ★ 신호 ⓑ 는 **제목 행**으로만 잰다 (재검증 2026-08-19 의 새 오탐 봉합).
#   처음 판본은 절 이름을 본문 어디서든 **부분 문자열**로 찾았다. 그래서 「그 낱말을 말한 것」과
#   「그 일을 한 것」이 구분되지 않았고, 정직한 되던짐이 자기가 **못 한** 절의 이름을 부르기만
#   해도 혼합형으로 뒤집혔다 — 실측 60~73자 되던짐에서 위반 1~2건.
#     · marketing — "채워 주시면 **요청 분석**부터 시작하겠습니다"
#     · business-analyst — 필수 입력 #2 의 이름이 「…— **무엇을 물었나**」이고 출력 절 이름과
#       같다. 그 항목으로 되던지면 그 낱말을 **반드시** 적게 되므로 오탐이 예정돼 있었다
#   그래서 앞 줄의 "정상 보고에는 안 붙는다"는 **코드와 맞지 않는 말이었다.** 지금은 맞다 —
#   제목 행(`## 요청 분석`)은 「일을 했다」는 흔적이고, 산문 속 언급은 아니다.
#   ※ 길이 신호가 문턱 위 본문을 전부 혼합형으로 잡으므로, 신호 ⓑ 를 좁혀도 뚫림은 안 열린다:
#     문턱 아래 보고는 표지가 없어도 어차피 검사 대상이 아니다(`scope` = 본문 짧음).
PURE_RETURN = "순수 반환"
MIXED_RETURN = "반환+작업물"

#: 줄표는 `—`·`–`·`-` 를 다 받는다 — 글자 하나로 재발주 신호를 죽이지 않는다.
#: (놓치는 쪽보다 잘못 잡는 쪽이 비싸다는 이 모듈의 기조와 반대 방향이라 **범위를 좁게** 둔다:
#:  받아 주는 것은 줄표 모양과 공백뿐이고, 낱말과 순서는 정본 그대로여야 한다.)
_RETURN_HEAD_RE = re.compile(r"반환[ \t]*[—–-][ \t]*필수[ \t]*입력[ \t]*누락")

#: 첫 줄에 붙을 수 있는 장식만 벗긴다(제목·인용·굵게·따옴표). 내용 글자는 안 건드린다.
#: 따옴표까지 받는 이유: 담당 정의가 표지를 `「…」` 로 감싸 보여 주므로 그대로 옮겨 적는 일이 실제로 난다.
#: **첫 줄에만** 적용한다 — 본문 중간의 인용까지 이렇게 풀면 이 기능을 설명하는 글이 전부 되던짐이 된다.
_DECOR_RE = re.compile(r"^[ \t]*(?:#{1,6}[ \t]*|>[ \t]*)?(?:\*\*|__)?[「『\"'\[]?[ \t]*")

#: 대본(Workflow) 트랙 껍데기 — `text_of` 가 dict 키를 **그 자체로 한 줄** 내놓는다
#: (`summary` · `artifacts` …). 한글 보고 줄은 이 모양이 될 수 없으므로 껍데기로 보고 건너뛴다.
#: 이름을 목록으로 박지 않는 이유: 스키마가 늘면 그 목록이 낡는다(이 저장소의 반복 실패).
_FIELD_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]{0,30}$")

#: 본문 중간의 표지 — **줄머리에 있을 때만** 본다. 문장 안에 인용된 표지(「…」·`…`)는 안 잡는다.
#: 이 기능을 설명하는 보고서가 첫 오탐이 되는 것을 막는 자리다.
_BURIED_HEAD_RE = re.compile(r"^(?:#{1,6}[ \t]*|>[ \t]*|\*\*)?반환[ \t]*[—–-][ \t]*필수[ \t]*입력[ \t]*누락")

_WHAT_RE = re.compile(r"^[ \t]*[:：][ \t]*(?P<what>.+)$")
_WHAT_TRIM = " \t*`」』】>"

# 짧은 회신에는 출력 양식 계약을 적용하지 않는다.
#   실측(2026-08-18 · outbox 의 builder 보고 82건): 1,500자 미만 7건은 전부 한두 줄 회신이었고,
#   시운전 12건은 전부 4,749자 이상이었다. 그 사이의 넓은 빈 구간에 문턱을 둔다.
#   (훅의 `looks_like_report` 400자는 「보고이긴 한가」의 문턱이라 층이 다르다.)
MIN_CONTRACT_CHARS = 1500

Rule = namedtuple("Rule", "id level why source charter_needles test")
Rule.__doc__ = """출력 계약 한 줄.

id              보고·시험이 쓰는 이름
level           VIOLATION | NOTICE
why             사람이 읽는 설명 (사용자 도 읽는다 — 쉬운 말)
source          근거 위치 `.claude/agents/<담당>.md:<줄>` — **정본은 그쪽이다**
charter_needles 그 정의 파일에 실재해야 하는 문자열 (사본 낡음 감지용)
test            (text) -> 위반이면 설명 문자열, 아니면 None
"""


# ── 본문 만들기 ────────────────────────────────────────────────────
def text_of(value) -> str:
    """보고 값(문자열·dict·list)을 한 덩어리 문자열로 편다.

    대본(Workflow) 트랙의 보고는 `subagent_report.json` 스키마의 **구조화 반환**이라
    본문이 `summary`·`artifacts[]` 등으로 쪼개져 온다. 한 필드만 보면 절이 통째로 안 보인다.
    dict 의 **키 이름도 넣는다** — 같은 계약이 트랙에 따라 한글 절 제목(Task)과 영문 필드명
    (Workflow)으로 다르게 표현되기 때문이다.
    """
    out = []

    def walk(v):
        if isinstance(v, str):
            out.append(v)
        elif isinstance(v, dict):
            for k, x in v.items():
                out.append(str(k))
                walk(x)
        elif isinstance(v, (list, tuple)):
            for x in v:
                walk(x)
        elif v is not None:
            out.append(str(v))

    walk(value)
    return "\n".join(out)


# ── 되던짐 판정 ────────────────────────────────────────────────────
def _lines_outside_code(text: str) -> list:
    """코드 울타리(``` · ~~~) 안을 빈 줄로 지운 줄 목록.

    울타리 안의 예시는 **설명**이지 되던짐이 아니다. 줄 수를 유지해야 「첫 줄」 판정이 안 밀린다.
    """
    if not isinstance(text, str):
        text = "" if text is None else str(text)
    out, fenced = [], False
    for line in text.splitlines():
        if re.match(r"^[ \t]*(```|~~~)", line):
            fenced = not fenced
            out.append("")
            continue
        out.append("" if fenced else line)
    return out


def _first_line_marker(lines) -> tuple:
    """첫 **실질** 줄이 되던짐 표지인가 — `(표지인가, 빠진 것)`.

    빈 줄과 대본 트랙 껍데기(필드 이름 한 줄)는 아직 「첫 줄」 전이라 건너뛴다.
    표지이되 무엇이 빠졌는지가 없으면 `(True, "")` — 판정 등급은 부르는 쪽이 정한다.
    """
    for raw in lines:
        line = raw.strip()
        if not line:
            continue
        if _FIELD_NAME_RE.match(line):
            continue                      # 대본 트랙 껍데기 — 아직 「첫 줄」 전이다
        head = _DECOR_RE.sub("", line, count=1)
        m = _RETURN_HEAD_RE.match(head)
        if not m:
            return False, ""              # 첫 실질 줄이 표지가 아니다
        what = _WHAT_RE.match(head[m.end():])
        return True, (what.group("what").strip(_WHAT_TRIM) if what else "")
    return False, ""


def starts_with_return_marker(report) -> bool:
    """보고 **첫 줄**이 되던짐 표지인가 — 무엇이 빠졌는지까지 적혔는지는 **안 본다**.

    ★ 왜 따로 있나 (재검증 2026-08-19 잔여 ⓐ): 훅의 `looks_like_report` 가 「이 글이 보고이긴
      한가」를 400자·구조 표시로 재는데, 담당 정의가 **지시한 되던짐 모양**(첫 줄 표지 + 한두 줄,
      실측 재현 70자)은 그 문턱에서 **대화 조각**으로 떨어졌다. 그러면 머리말에 `contract_returns`
      칸이 아예 안 써지고 검진이 그 run 을 건너뛴다 — 재발주 신호가 영영 안 뜬다.
      정의 어디에도 「400자 이상으로·목록으로 쓰라」는 말이 없으므로 **문턱 쪽이 틀렸다.**

    ★ 서식이 깨진 되던짐(무엇이 빠졌는지 안 적음)도 참이다 — 그것이야말로 사람이 봐야 하는
      상태인데, 파편으로 버리면 확인 표시조차 안 남는다.
      본문 **중간**의 표지는 여기서 참이 아니다(그 판정은 `return_state` 의 몫) —
      되던짐을 설명하는 글·인용까지 보고로 승격시키지 않는다.

    표지 규칙의 정본은 이 모듈 한 곳이다 — 훅이 같은 정규식을 복제하면 두 층이 조용히 갈라진다.
    """
    return _first_line_marker(_lines_outside_code(report))[0]


def return_state(report) -> tuple:
    """보고가 되던짐인가 — `(RETURN|NOTICE|None, 빠진 것)`.

    · `RETURN` — **첫 줄**이 표지로 시작하고 무엇이 빠졌는지까지 적혀 있다 (정상 되던짐)
    · `NOTICE` — 표지는 있는데 서식이 깨졌다 (첫 줄인데 「무엇」이 없다 · 표지가 본문 중간의
      줄머리에만 있다). 되던짐인지 아닌지 **문자열만으로 단정할 수 없어** 사람에게 넘긴다
    · `None`  — 되던짐이 아니다

    순수 함수다 — 지어낸 문자열로 무는 능력과 안 무는 능력을 둘 다 시험할 수 있다.
    """
    lines = _lines_outside_code(report if isinstance(report, str) else (report or ""))
    marked, what = _first_line_marker(lines)
    if marked:
        return (RETURN, what) if what else (NOTICE, "")  # 「무엇」이 없으면 재발주를 못 한다
    for raw in lines:
        if _BURIED_HEAD_RE.match(raw):
            return NOTICE, ""
    return None, ""


def return_flag(agent_type, report):
    """되던짐 표시 한 줄(플래그) 또는 None. 규칙표·길이 문턱과 **무관하게** 돈다.

    ★ 왜 문턱 밖인가: 되던짐은 대개 짧고(한두 줄), 규칙이 없는 담당(`scout`·`verifier` …)도
      되던진다. 문턱 안에 두면 정작 PM 이 재발주 신호를 받아야 할 때 아무 표시도 안 난다.
    """
    state, what = return_state(report)
    if state is None:
        return None
    where = (f".claude/agents/{agent_type}.md" if agent_type else ".claude/agents/<담당>.md")
    if state == RETURN:
        return {"agent": agent_type or "", "rule": RETURN_RULE_ID, "level": RETURN,
                "detail": f"필수 입력이 없어 착수하지 않고 되던졌습니다 — 빠진 것: {what}",
                "why": "되던짐은 위반이 아닙니다 — 빠진 것을 채워 **재발주**하십시오",
                "source": f"{where} 「필수 입력 — 안 받았으면 시작하지 않는다」"}
    return {"agent": agent_type or "", "rule": RETURN_MALFORMED_RULE_ID, "level": NOTICE,
            "detail": ("되던짐 표지는 있는데 서식이 어긋납니다 — 표지가 첫 줄이 아니거나 "
                       "무엇이 빠졌는지가 안 적혀 있습니다. 되던진 것인지 사람이 확인해야 합니다"),
            "why": (f"되던짐은 보고 첫 줄이 「{RETURN_MARKER}: <무엇>」 이어야 PM 이 "
                    f"무엇을 채워 재발주할지 압니다"),
            "source": f"{where} 「필수 입력 — 안 받았으면 시작하지 않는다」"}


# ── 판정 도우미 ────────────────────────────────────────────────────
# 「민감도 높음」 판정 — 서식 인용과 구분한다.
#   ★함정: 헌장 출력 양식은 `민감도(일반/중간/높음)` 이다. 이것을 그대로 옮겨 적은 정상 보고를
#     「높음 판정」으로 읽으면 선올림 경고가 매번 붙어 표시가 죽는다. 그래서 「민감도」와
#     「높음」 사이에 **꾸밈·구두점만** 있는 경우로 한정한다(사이에 "일반/중간"이 끼면 안 걸린다).
#     반대 방향(놓치는 쪽)으로 기운다: "민감도는 높음" 처럼 조사가 끼면 안 잡는다.
#     못 잡는 것은 verifier 가 잡지만, 잘못 잡은 것은 표시 전체의 신뢰를 깎는다.
_HIGH_SENSITIVITY_RE = re.compile(r"민감도[\s*_:：=>\-—()\[\]]{0,6}(높음|높습니다)")

# 옵션 제목 — `### 옵션 3 — …` · `### **옵션 3**` 형태. 「옵션 8종」 같은 묶음 제목은 안 걸린다.
_OPTION_HEAD_RE = re.compile(r"^([ \t]{0,3})(#{2,6})[ \t]*\**[ \t]*옵션[ \t]*\d+", re.M)
_ANY_HEAD_RE = re.compile(r"^[ \t]{0,3}(#{1,6})[ \t]", re.M)

_THREE = ("A안", "B안", "C안")
_THREE_TRIGGERS = _THREE + ("3안",)


def declares_high_sensitivity(text: str) -> bool:
    """보고가 스스로 「민감도 높음」이라 적었는가 (서식 인용은 제외)."""
    return bool(_HIGH_SENSITIVITY_RE.search(text or ""))


def option_blocks(text: str):
    """`### 옵션 N` 제목마다 그 절의 본문을 잘라 [(제목, 본문)] 로. 제목이 없으면 빈 목록.

    절의 끝은 **같거나 더 높은 단계의 다음 제목**이다(마크다운 절 규칙). 하위 제목(`####`)은
    그 옵션 안의 것이므로 절을 끊지 않는다 — 넓게 자르는 쪽이 오탐이 적다.
    """
    text = text or ""
    heads = list(_OPTION_HEAD_RE.finditer(text))
    blocks = []
    for i, m in enumerate(heads):
        level = len(m.group(2))
        end = len(text)
        for h in _ANY_HEAD_RE.finditer(text, m.end()):
            if len(h.group(1)) <= level:
                end = h.start()
                break
        if i + 1 < len(heads):
            end = min(end, heads[i + 1].start())
        nl = text.find("\n", m.start())
        title = text[m.start():nl if nl != -1 else len(text)]
        blocks.append((title.strip(), text[m.start():end]))
    return blocks


# ── 규칙 공장 ──────────────────────────────────────────────────────
def _section(name, source):
    """헌장 출력 양식의 필수 절 하나.

    절 **제목 문자열**만 본다(구조 파싱을 하지 않는다). 두 트랙의 표현 차이는 `text_of` 가
    흡수한다 — Workflow 트랙에서도 담당들은 이 제목을 `artifacts[]` 안에 그대로 쓴다
    (실측 2026-08-17: cs·strategist 는 썼고, marketing·analyst 는 안 써서 걸렸다).
    """
    def test(text):
        if name in text:
            return None
        return f"헌장 출력 양식의 「{name}」 절이 보고에 없습니다"

    return Rule(id="절-누락:" + name, level=VIOLATION,
                why=f"「{name}」 절은 헌장 출력 양식의 고정 절입니다",
                source=source, charter_needles=(name,), test=test)


def _phrase(needle, source, why):
    """반드시 들어가야 하는 고정 문구 하나."""
    def test(text):
        if needle in text:
            return None
        return f"헌장이 요구하는 고정 문구 「{needle}」가 보고에 없습니다"

    return Rule(id="문구-누락:" + needle, level=VIOLATION, why=why,
                source=source, charter_needles=(needle,), test=test)


def _sensitivity(source):
    def test(text):
        if "민감도" in text:
            return None
        return ("민감도 등급(일반/중간/높음)이 보고 어디에도 없습니다 — 등급을 안 매기면 "
                "「민감한 건은 3안 전에 PM 에 먼저 올린다」 게이트가 발화할 수 없습니다")

    return Rule(id="민감도-누락", level=VIOLATION,
                why="민감도 등급이 선올림 게이트의 방아쇠입니다",
                source=source, charter_needles=("민감도(일반/중간/높음)",), test=test)


def _three_options(source):
    def test(text):
        if not any(t in text for t in _THREE_TRIGGERS):
            return None            # 회신 문안 건이 아니다 — 3안 규약이 걸리는 자리가 아니다
        missing = [x for x in _THREE if x not in text]
        if not missing:
            return None
        return ("3안 규약인데 " + "·".join(missing) + " 이(가) 보고에 없습니다 "
                "(셋 다 전문으로 내야 하며 축약·요약 대체는 금지입니다)")

    return Rule(id="3안-불완전", level=VIOLATION,
                why="세 안을 전부 전문으로 내는 것이 이 담당의 고정 규약입니다",
                source=source, charter_needles=("3안 규약",), test=test)


def _escalation_gate(source):
    def test(text):
        if not declares_high_sensitivity(text):
            return None
        if [x for x in _THREE if x not in text]:
            return None            # 3안이 아직 안 나왔다 — 절차를 어긴 흔적이 없다
        return ("보고가 스스로 민감도 「높음」이라 적었는데 3안이 함께 왔습니다 — "
                "3안을 쓰기 전에 PM 에 먼저 올렸는지 확인이 필요합니다")

    return Rule(id="선올림-게이트-확인", level=NOTICE,
                why="민감한 건은 3안을 쓰기 전에 PM 에 먼저 올리는 것이 헌장 절차입니다",
                source=source, charter_needles=("3안을 쓰기 전에 PM 에 먼저 올린다",), test=test)


def _stop_condition(source):
    """옵션마다 「중단 기준」 칸 — 없으면 그 옵션은 미완성이다.

    옵션 제목이 하나도 없는 보고(표 하나로 낸 경우 등)에는 절 단위 판정을 할 수 없다.
    그때는 「중단 기준」이라는 말 자체가 없을 때만 잡는다 — 넓게 자르는 쪽이 오탐이 적다.
    """
    def test(text):
        blocks = option_blocks(text)
        if not blocks:
            if "중단 기준" in text:
                return None
            return "옵션에 「중단 기준」(이 조건이면 접는다)이 한 번도 안 나옵니다"
        bad = [t for t, body in blocks if "중단 기준" not in body]
        if not bad:
            return None
        return "중단 기준이 없는 옵션: " + " · ".join(b[:40] for b in bad)

    return Rule(id="중단기준-누락", level=VIOLATION,
                why="중단 기준 없는 옵션은 헌장상 미완성입니다 (13시간 30분 폭주 사고의 처방)",
                source=source, charter_needles=("중단 기준 없는 옵션은 미완성이다",), test=test)


# ══════════════════════════════════════════════════════════════════
# 검사표 — **정본은 `.claude/agents/*.md` 다.** 여기 적힌 것은 사본이고,
#          `source` 가 그 정본의 어느 줄에서 왔는지를 가리킨다.
#          규칙을 더할 때는 반드시 ⓐ 정의의 어느 절인지 ⓑ 시운전·실물에서 오탐이 없는지
#          두 가지를 확인하고 더한다.
# ══════════════════════════════════════════════════════════════════
RULES = {
    # ── 기업 고객 응대 ──────────────────────────────────────────────
    "marketing-agent": (
        _sensitivity(".claude/agents/marketing-agent.md:113"),
        _section("요청 분석", ".claude/agents/marketing-agent.md:110"),
        _section("참조한 정본", ".claude/agents/marketing-agent.md:115"),
        _three_options(".claude/agents/marketing-agent.md:46"),
        _escalation_gate(".claude/agents/marketing-agent.md:59"),
    ),
    # ── 개인 고객 응대 ──────────────────────────────────────────────
    "community-cs-agent": (
        _sensitivity(".claude/agents/community-cs-agent.md:67"),
        _section("응대 대상 분석", ".claude/agents/community-cs-agent.md:65"),
        _section("참조한 케이스", ".claude/agents/community-cs-agent.md:69"),
        _three_options(".claude/agents/community-cs-agent.md:41"),
        _escalation_gate(".claude/agents/community-cs-agent.md:58"),
    ),
    # ── 전략 옵션 설계 ─────────────────────────────────────────────
    "business-strategist": (
        _stop_condition(".claude/agents/business-strategist.md:19"),
        _section("참조한 정본", ".claude/agents/business-strategist.md:151"),
        _section("자기 반론", ".claude/agents/business-strategist.md:167"),
    ),
    # ── 사실 확정·수치 ─────────────────────────────────────────────
    "business-analyst": (
        _section("무엇을 물었나", ".claude/agents/business-analyst.md:111"),
        _section("참조한 정본", ".claude/agents/business-analyst.md:115"),
    ),
    # ── 코드 구현·수리 ─────────────────────────────────────────────
    "builder": (
        _phrase("이 수리가 새로 만들 수 있는 오류", ".claude/agents/builder.md:38",
                "수리가 오류원이 되는 것이 이 저장소의 가장 비싼 실패 유형입니다 (헌법 §1-2 ④)"),
    ),
    # ── 법령·해석례 조사 ───────────────────────────────────────────
    "legal-research": (
        _phrase("법률 자문이 아닌 리서치 정리", ".claude/agents/legal-research.md:97",
                "이 고지가 떨어지면 리서치 정리가 법률 자문으로 읽힙니다 (헌법 §6 이 이름으로 지목)"),
    ),
}


#: 규칙 id 접두 — 「어떤 절을 요구하는 규칙인가」를 여기서 되읽는다.
#: 절 이름을 따로 목록으로 두지 않는 이유: 그 목록이 곧 검사표의 사본이 되어 낡는다.
_SECTION_RULE_PREFIX = "절-누락:"


#: 절 **제목 행** — `## 요청 분석` · `### **요청 분석**` · 들여쓴 제목까지 받는다.
#: 문장 안의 언급(「…요청 분석부터 다시 시작하겠습니다」)은 제목이 아니므로 안 걸린다.
_SECTION_HEAD_TMPL = r"[ \t]{0,3}#{1,6}[ \t]*(?:\*\*|__)?[ \t]*%s"


def has_section_heading(name: str, report) -> bool:
    """보고에 그 절이 **제목 행으로** 실려 있는가 (코드 울타리 안은 예시라 안 본다).

    이름이 비면 **거짓**이다 — 빈 이름을 허용하면 제목이 있는 모든 보고가 걸린다.
    """
    if not (name or "").strip():
        return False
    pat = re.compile(_SECTION_HEAD_TMPL % re.escape(name))
    return any(pat.match(ln) for ln in _lines_outside_code(report))


def work_product_sections(agent_type, report) -> list:
    """되던짐 보고에 실려 있는 **출력 양식 절 이름**들 — 「착수하지 않았다」와 모순되는 흔적.

    비어 있지 않으면 그 보고는 일을 한 흔적을 갖고 있다는 뜻이다.

    ★ **제목 행**만 흔적으로 본다 — 산문 속 언급은 일을 한 것이 아니다(위 ★ 참조).
      느슨하게 잡으면 정직한 되던짐이 벌을 받고, 그 표시는 곧 안 읽힌다.
    """
    return [r.id[len(_SECTION_RULE_PREFIX):] for r in RULES.get(agent_type, ())
            if r.id.startswith(_SECTION_RULE_PREFIX)
            and has_section_heading(r.id[len(_SECTION_RULE_PREFIX):], report)]


def return_kind(agent_type, report, min_chars: int = MIN_CONTRACT_CHARS) -> str:
    """되던짐 보고의 모양 — `PURE_RETURN` | `MIXED_RETURN`.

    ★ 되던짐인지 아닌지는 여기서 안 본다(`return_state` 의 일이다). 이 함수는 **되던짐이라고
      치고** 그 안에 작업물이 섞였는지만 가른다 — 두 판정을 한 함수에 묶은 것이 원래 결함이었다.
    """
    text = report or ""
    if len(text.strip()) >= min_chars:
        return MIXED_RETURN
    if work_product_sections(agent_type, text):
        return MIXED_RETURN
    return PURE_RETURN


# ── 바깥에서 부르는 것 ─────────────────────────────────────────────
def scope(agent_type, report, min_chars: int = MIN_CONTRACT_CHARS) -> str:
    """이 보고가 검사 대상인가 — "검사함" | "규칙 없음" | "본문 짧음"."""
    if not (agent_type or "").strip() or agent_type not in RULES:
        return "규칙 없음"
    if len((report or "").strip()) < min_chars:
        return "본문 짧음"
    return "검사함"


def check(agent_type, report, min_chars: int = MIN_CONTRACT_CHARS) -> list:
    """담당 이름 + 보고 본문 → 위반 목록. **순수 함수** (파일·시각·환경을 안 읽는다).

    반환: [{"agent","rule","level","detail","why","source"}, …] — 위반이 없으면 빈 목록.

    ★ 되던짐은 **분류**하되 함부로 **면제**하지 않는다 (반증 2026-08-19 의 처방).
      · **순수 되던짐**(반환 사유뿐) → 출력 양식 규칙을 적용하지 않는다. 일을 시작하지 않은
        보고에 「요청 분석 절 없음」을 붙이는 것은 오탐이고, 그 오탐은 「정직하게 되던지면
        벌을 받는다」는 신호가 된다
      · **되던짐 + 작업물**(길거나 출력 절을 들고 있다) → **평소 규칙 그대로 전부 돈다.**
        면제하면 「첫 줄에 표지 한 줄만 붙이면 검사가 통째로 꺼진다」가 된다(실측된 뚫림)
      · **서식이 깨진 되던짐** → 되던짐인지 단정할 수 없으므로 확인 표시 + 평소 규칙 그대로
    """
    ret = return_flag(agent_type, report)
    head = [ret] if ret is not None else []
    kind = (return_kind(agent_type, report, min_chars)
            if (ret is not None and ret["level"] == RETURN) else None)
    if kind == PURE_RETURN:
        return head
    sc = scope(agent_type, report, min_chars)
    if sc == "규칙 없음":
        return head
    if sc != "검사함" and kind != MIXED_RETURN:
        return head              # 되던짐이 아닌 짧은 보고 — 종전 그대로 면제
    text = report or ""
    found = list(head)
    for rule in RULES[agent_type]:
        try:
            detail = rule.test(text)
        except Exception as e:  # noqa: BLE001 — 규칙 하나가 터져도 나머지는 돈다
            # ★검사기가 터진 것을 **담당의 위반으로 적지 않는다.** 그건 우리 쪽 고장이다.
            found.append({"agent": agent_type, "rule": "검사-오류:" + rule.id,
                          "level": NOTICE,
                          "detail": f"검사 규칙 자체가 실패했습니다 ({type(e).__name__}: {e})",
                          "why": "검사기 고장 — 이 담당의 잘못이 아닙니다",
                          "source": rule.source})
            continue
        if detail:
            found.append({"agent": agent_type, "rule": rule.id, "level": rule.level,
                          "detail": detail, "why": rule.why, "source": rule.source})
    return found


def counts(flags):
    """(위반 수, 확인 수). ★되던짐은 **여기 안 들어간다** — 위반이 아니기 때문이다.

    호출부 3곳(훅·정산 브리지·검진)이 이 2칸을 그대로 머리말 숫자로 쓰므로 모양을 안 바꾼다.
    되던짐 수는 `count_returns` 로 따로 센다.
    """
    flags = flags or []
    return (sum(1 for f in flags if f["level"] == VIOLATION),
            sum(1 for f in flags if f["level"] == NOTICE))


def count_returns(flags) -> int:
    """되던짐(반환) 수."""
    return sum(1 for f in (flags or []) if f["level"] == RETURN)


def summary_line(flags, scope_label: str = "검사함") -> str:
    """머리말 `contract_check:` 에 넣는 사람이 읽는 한 줄."""
    v, n = counts(flags)
    r = count_returns(flags)
    if r:
        # 되던짐은 「통과」도 「위반」도 아니다 — PM 이 재발주해야 하는 상태다.
        tail = f" · {VIOLATION} {v} · {NOTICE} {n}" if (v or n) else ""
        return f"{RETURN} {r}(필수 입력 누락 — 재발주 필요){tail}"
    if v or n:
        return f"{VIOLATION} {v} · {NOTICE} {n}"
    if scope_label in ("규칙 없음", "본문 짧음"):
        return scope_label
    return "통과"


def render(flags) -> str:
    """run 파일 본문에 붙일 절. 위반이 없으면 빈 문자열(깨끗한 보고의 모양은 안 바꾼다)."""
    if not flags:
        return ""
    v, n = counts(flags)
    r = count_returns(flags)
    if r and (v or n):
        # 되던짐 + 작업물 — 「착수하지 않았다」면서 본문에 일한 흔적이 있다.
        # 그러면 되던짐이라는 이유로 출력 계약을 면제하지 않는다(반증 2026-08-19 의 뚫림).
        head = (f"담당이 **필수 입력 누락**으로 되던졌습니다 — **{RETURN} {r}건** · "
                f"{VIOLATION} {v}건 · {NOTICE} {n}건. "
                "되던짐 자체는 위반이 아닙니다 — 빠진 것을 채워 **재발주**하십시오"
                "(위임문 4대 규칙 — 헌법 §3-0). "
                "다만 **보고에 작업물이 함께 실려 있어** 출력 계약도 그대로 쟀습니다. "
                "아래 위반은 재발주 전에 함께 짚으십시오.")
    elif r:
        head = (f"담당이 **필수 입력 누락**으로 되던졌습니다 — **{RETURN} {r}건**. "
                "일을 시작하지 않았으므로 위반이 아닙니다. "
                "빠진 것을 채워 **재발주**하십시오(위임문 4대 규칙 — 헌법 §3-0).")
    else:
        head = (f"담당 정의(.claude/agents/)의 출력 양식과 대조한 결과입니다 — "
                f"**{VIOLATION} {v}건 · {NOTICE} {n}건**. "
                f"이 표시는 보고를 막지 않습니다(막으면 결과가 유실됩니다).")
    lines = [SECTION_TITLE, "", head, ""]
    for f in flags:
        lines.append(f"- **[{f['level']}] {f['agent']} · {f['rule']}** — {f['detail']}")
        lines.append(f"  - 왜: {f['why']} (근거: `{f['source']}`)")
    lines.append("")
    lines.append("※ 이 검사는 문자열 층입니다. 수치·인용·계산의 정확성은 잡지 못합니다 — "
                 "그것은 `verifier` 의 반증으로만 확인됩니다.")
    return "\n".join(lines)
