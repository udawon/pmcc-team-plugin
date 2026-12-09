#!/usr/bin/env python3
"""outbox_capture — 서브에이전트 결과의 하네스 강제 영속 (inbox_capture의 대칭물).

SubagentStop 훅. 서브에이전트가 종료되는 순간, 리드(PM)가 아무것도 하지 않아도
최종 보고 전문을 outbox/<이슈ID>/run-*.md 로 디스크에 남긴다.

설계 근거 (2026-08-04 Phase 1 스파이크 실측 — _spike/RESULTS.md):
  - payload.last_assistant_message = 서브에이전트 최종 보고 전문 (트랜스크립트 파싱 불필요)
  - payload.background_tasks[].description = 위임 description → 이슈ID 추출 원천
  - payload.agent_transcript_path = 서브에이전트 본인 트랜스크립트 (위임 프롬프트 복원용, 비동기 지연 가능)

불변식:
  - 어떤 실패에도 exit 0 (관찰 계층 — 세션 흐름에 개입 금지, fail-open)
  - 이슈ID 미확인 런은 버리지 않고 outbox/_unlinked/ 에 격리
  - 기존 파일 덮어쓰기 없음 (타임스탬프+agent_id 파일명, append-only 성격)
  - ★ 파생 자동 적재 (감사 교정 2026-08-05): 최종 보고의 "## 발견" 섹션을 파싱해
    issues/candidates/CAND-*.json 을 기계 생성한다 — 헌법 §5 의 문구를 실장치로.
    섹션 자체가 없으면 frontmatter discoveries_section: false 로 남겨 doctor 가 잡는다.

오캡처 3종 봉합 (ISS-2026-08-12-pm-pipework ④ · 2026-08-13)
  (a) **대화 파편을 결과로 오인** — _unlinked 에 "기다릴게" 같은 대화 조각 23건이 최종 보고로
      적재됐다(2026-08-11). 실물 분포: 조각은 전부 149자 이하·구조 표시 0, 진짜 보고는
      1,966자 이상이었다. 그래서 길이+구조로 판정해 `suspect:` 로 표시하고 CAND 를 만들지
      않는다. **버리지는 않는다** — 판정이 틀려도 원문은 그대로 남는다.
  (b) **이슈ID 오귀속** — description 이 비면 위임 프롬프트 **본문**에서 ID 를 주웠다. 실물
      (2026-08-13 07:49): 헌법 인용문의 플레이스홀더 `ISS-YYYY-MM-DD-<kebab이슈명>` 이 그대로
      폴더가 됐다(같은 축: `ISS-2026-07-26/`·`ISS-2026-08-05/` — 본문의 날짜 언급).
      이제 귀속 근거는 **description 의 실존 이슈ID 하나뿐**이다. 본문 유추 금지 ·
      형식만 맞는 가짜는 _unlinked (사유를 frontmatter 에 적어 PM 이 다시 조사하지 않게).
      ※ 그 대가: description 이 없는 런은 _unlinked 로 간다. 그중 **대본 하위 호출**은
        아래 「대본(Workflow) 하위 호출 분리」가 따로 처분한다(2026-08-17).
  (c) **번호 목록 발견 누락** — "## 발견" 파서가 `-`/`*`/`•` 만 봤다. 실측: outbox 의 발견
      섹션 19건이 번호 목록만 써서 CAND 0건으로 떨어졌다.

대본(Workflow) 하위 호출 분리 (ISS-2026-08-17-workflow-capture-fix · 2026-08-17)
  위 (b) 의 "그 대가" 가 실제 비용이 됐다. 실측(_unlinked 전수 306건 머리말 파싱 2026-08-17):
  **206건이 대본 하위 호출**이었고 그중 205건은 최종 보고가 빈 껍데기였다. 대본 안 agent() 는
  ⓐ background_tasks 에 항목이 없어 description 이 비고 ⓑ schema 로 **구조화 반환**을 해서
  last_assistant_message 도 빈다. 정보량 0 인 파일이 doctor·세션 백스톱·데몬 에이징의
  「미분류 N건」을 끝없이 부풀렸다.
    · 판정축 1순위 = agent_transcript_path 의 `/subagents/workflows/` (실측 206/206 일치)
    · 판정축 2순위 = agent_type == "workflow-subagent" (08-14 이전 하네스가 내던 값.
      08-17 하네스는 **실제 담당명**을 낸다 — 그래서 이 축 하나로는 오늘부터 다시 샌다)
    · 처분: 빈 응답이면 파일을 안 만들고 `outbox/_workflow_subagents.jsonl` 에 1줄,
      내용이 있으면 `outbox/_workflow_subagents/wfsub-*.md` 로 격리(**버리지 않는다** —
      실물 1건은 5,858자짜리 진짜 검증 보고였다). 파일명이 `run-*.md` 가 아니라서
      소비자(doctor·store·graph·게이트·number_desk 의 `outbox/*/run-*.md` 글롭)에 안 잡힌다.
      **격리한 것을 doctor 가 직접 보고 「주의」로 알린다** — 읽는 곳이 없으면 격리가 아니라
      매장이다(verifier 반증 2026-08-18: 7,000자 보고를 넣고 doctor 를 돌렸더니 초록이었다).
    · 격리 경로에서도 「## 발견」은 CAND 로 올린다 — 아래 capture_workflow_subagent 의 ★ 참조.
    · ★안전 방향: **귀속이 되는 런은 절대 억제하지 않는다** — description 에 실존 이슈ID가
      있으면 평소 경로 그대로다. 억제는 「어차피 _unlinked 로 갈 것」에만 적용된다.
    · 대본 하위의 정본 기록은 workflow_settle 이 만드는 run-*-workflow.md 다(헌법 §3).

유령 SubagentStop 억제 (ISS-2026-08-17-workflow-capture-fix · 사용자 승인 2026-08-18)
  미분류의 **나머지 축**이다. PM 이 백그라운드 위임·대본을 걸어 둔 채 대화 한 턴을 끝내면
  몇 초 뒤 SubagentStop 이 한 번 더 온다. 그 신호에는 담당도 위임 카드도 트랜스크립트 실물도
  없고, `last_assistant_message` 자리에는 **사용자 의 직전 발화**("계속 진행해줘")나 대화 압축
  요약문이 들어온다. 훅은 그것을 「이슈ID 없는 결과」로 읽어 파일을 한 건씩 만들었다.
  (세션 1개에서 「백그라운드를 남긴 채 끝낸 턴 28번 = 파일 28건」이 1:1 로 대조됐다.)
    · 실측 (2026-08-18 · _unlinked 전수 315건 머리말 파싱): 210건이 대본 하위,
      **105건이 이 유령**이었고 셋이 전부 맞아떨어졌다 —
      `agent_type` 이 **빈 문자열** · `agent_transcript` 가 가리키는 파일이 디스크에 없음 ·
      위임 카드(description) 없음.
    · 오인 위험 실측: **훅이 만든 귀속 run 211건 중 `agent_type` 이 빈 것은 0건.**
      (`agent_type` 필드 자체가 없는 outbox 파일 4건은 훅 산출물이 아니라 사람·스크립트 보고서다.)
    · 판정은 **세 축 AND** 다. 한 축만으로는 위험하다 — 이 훅은 스스로 트랜스크립트의
      비동기 지연을 전제하므로(위 설계 근거) 「파일 없음」 하나로 끊으면 진짜 결과가 날아간다.
    · ★안전판 하나 더: 세 축이 맞아도 **본문이 보고로 보이면 억제하지 않고** 종전 경로
      (_unlinked)로 흘린다. 비용이 비대칭이라 그렇다 — 쓰레기 1건은 doctor 줄 하나지만
      진짜 보고 1건은 지우면 영영 안 보인다. 실물 105건 중 이 갈래로 빠지는 것은 **0건**
      (압축 요약 3건을 뺀 나머지의 최대 길이가 261자)이라 안전판을 달아도 치울 것은 다 치워진다.
    · ★예외: `<analysis>` 로 시작하는 **대화 압축 요약문**은 길어도 억제한다. 그 형식은 하위
      담당이 만들 수 없는 글이고(대화를 압축하는 본 세션이 낸다) 사용자 발화·경로가 통째로 들어
      있어 남기는 쪽이 위험하다. 실물 3건이 17,000~30,000자였다.
    · 흔적은 `outbox/_phantom_stops.jsonl` 에 남기되 **본문은 안 적는다**(지문만).
      ★대본 축의 `_workflow_subagents.jsonl` 에 합치지 않은 이유: 그 파일은 「대본 안에서
      돈 담당」의 감사 흔적으로 뜻이 정해져 있고 스스로 agent_type 의미를 경고하고 있다.
      성격이 다른 현상을 같은 줄에 섞으면 두 장부 다 못 읽게 되고, 나중에 그 파일로 무엇을
      세든 값이 오염된다. 장부는 현상 하나에 하나다.
    · ★안 만든 것: doctor 줄. 여기서는 **아무것도 보관하지 않으므로** 사람이 처분할 것이
      없고, 영구히 늘어나는 「억제 N건」 줄은 곧 아무도 안 읽는 노이즈가 된다
      (대본 격리는 파일을 **들고 있어서** doctor 줄이 필요했다 — 그 차이다).

출력 계약 점검 (ISS-2026-08-17-report-contract-checks · 2026-08-17)
  담당 계약이 **출력물 층에만 검사가 없었다.** 스키마는 필드 존재만, 이 훅은 발견 추출만,
  `tests/test_agent_defs.py` 는 정의 .md 안의 문자열만 본다 — 그래서 2026-08-17 시운전에서
  나온 위반(민감도 0회로 선올림 게이트 미발화 · 필수 절 누락 · 「이 수리가 새로 만들 수 있는
  오류」 한 줄 누락)이 **시험 239건 전부 초록인 채 통과했다.**
    · `lib/report_contract.py` 가 담당별 출력 계약을 한 표에 들고 있고(정본은 담당 정의),
      이 훅은 보고가 디스크에 남는 순간 그 표로 대조해 머리말 `contract_check` ·
      `contract_violations` · `contract_notices` · `contract_returns` 와 본문 말미 절을 남긴다.
      (`contract_returns` = 되던짐 — 위반이 아니라 **PM 이 재발주해야 하는 상태**다 · 2026-08-19)
    · ★**막지 않는다.** 위반이 있어도 보고는 그대로 저장된다 — 거부하면 결과가 유실되고,
      그것이 이 훅의 존재 이유와 정면으로 충돌한다.
    · 세는 곳은 doctor(`check_report_contract`)다 — 읽는 곳이 없으면 표시가 아니다.
"""
import glob
import hashlib
import json
import os
import re
import sys
import time

ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()
OUTBOX = os.path.join(ROOT, "outbox")
ERRLOG = os.path.join(OUTBOX, "_errors.log")

# 출력 계약 검사 (ISS-2026-08-17-report-contract-checks) — 담당 정의의 출력 양식과 대조한다.
#   **막지 않는다.** 위반이 있어도 보고는 그대로 저장되고, 결과만 머리말·본문에 적힌다
#   (거부하면 결과가 유실된다 — 헌법 §3 「유실이 구조적으로 불가능」이 이 훅의 존재 이유다).
#   못 불러와도 훅 본체는 돈다 — 관찰 계층의 fail-open 불변식이 검사보다 위다.
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
try:
    from lib import report_contract as _contract
except Exception:  # noqa: BLE001
    _contract = None


# 발화 장부 — 판정·동작에는 관여하지 않는다 (ISS-2026-09-07-guard-activity-ledger).
try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001 — 장부가 없어도 이 훅 본연의 일은 그대로 돈다
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None) -> None:
    """장부에 판정을 적어 둔다 — 줄은 `__main__` 이 한 번에 쓴다."""
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool)

# 재등장 판정 (ISS-2026-09-05-pmcc-self-audit · 사용자 결정 D3 2026-09-06) — 같은 발견이 다시
#   오면 새 카드를 만들지 않고 기존 카드에 「몇 번째」로 적는다. 판정 규칙의 정본은 lib/cand_watch.
#   **못 불러오면 종전 동작**(카드를 새로 만든다) — 관찰 계층의 fail-open 이 이 판정보다 위다.
try:
    from lib import cand_watch as _recur
except Exception:  # noqa: BLE001
    _recur = None

# pmcc-core: PM 폴더 설정(.pmcc/config.json) — 골라 쓰기 부품 켜고 끄기·창고 위치
try:
    from lib import pm_config as _pmc
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 기본값(전부 켬)으로 돈다
    _pmc = None
if _pmc is not None:
    # 골라 쓰기 — 끈 부품은 「못 불러온 것」과 같게 다룬다(원본의 fail-open 갈래를 그대로 탄다)
    if not _pmc.part_on(ROOT, "report_contract"):
        _contract = None
    if not _pmc.part_on(ROOT, "cand_watch"):
        _recur = None

# 이슈ID: ISS-... (구형·신형 공통), 잡무는 MISC-... — description 어디에 있든 첫 매치
_ID_RE = re.compile(r"\b((?:ISS|MISC)-[A-Za-z0-9][A-Za-z0-9-]*)")


def _log_err(msg: str) -> None:
    """관찰 계층의 실패는 세션을 막지 않되 조용히 사라지지도 않는다 — outbox/_errors.log."""
    try:
        os.makedirs(OUTBOX, exist_ok=True)
        with open(ERRLOG, "a", encoding="utf-8") as f:
            f.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} {msg}\n")
    except Exception:
        pass


CAND_DIR = os.path.join(ROOT, "issues", "candidates")
_DISC_RE = re.compile(r"^##\s*발견.*?$(.*?)(?=^##\s|\Z)", re.M | re.S)
_NONE_RE = re.compile(r"^(없음|none)[.!]?$", re.I)
# 표의 **번호 칸** — `| 1 | 없음 |` 을 「없음 행」으로 알아보려면 번호를 먼저 걷어내야 한다.
#   셀을 ` · ` 로 이은 뒤에는 `1 · 없음` 이라 `_NONE_RE(^없음$)` 가 안 문다 (반증 2026-08-19 뚫림 4).
_ORDINAL_CELL_RE = re.compile(r"^(?:#|\d{1,3}[.)]?|[①-⑳]|[-–—·]|\*+)$")


def _is_none_row(cells):
    """표 한 행이 「없음」 뿐인가 — 번호 칸을 뺀 나머지가 전부 「없음/none」일 때만 참.

    좁게 잡는다. 한 칸이라도 진짜 내용이면 발견으로 남긴다(`| 1 | 없음 | 높음 |` 은 항목이다) —
    발견을 지우는 판정이라 넓히면 유실이 되고, 유실은 후보 더미의 부스러기보다 비싸다.
    """
    rest = [c for c in cells if c and not _ORDINAL_CELL_RE.match(c)]
    return bool(rest) and all(_NONE_RE.match(c) for c in rest)


# 항목의 시작 표시 — 글머리표(-·*·•)와 **번호**(1. / 2) / ①) 를 같은 자격으로 본다.
#   실사고: 파서가 글머리표만 알아서, 번호 목록으로 쓴 발견 섹션 19건이 CAND 0건이 됐다
#   (프로필 발견 3건은 사람이 손으로 옮겼다). 보고 형식을 사람이 외워서 맞추게 하는 대신
#   파서가 실제로 쓰이는 표기를 받아들인다.
_ITEM_RE = re.compile(r"^\s*(?:[-*•]|\d{1,3}[.)]|[①-⑳])\s+(.*)$")

# 표(table) 형식 — 위 (c) 와 **같은 실패가 형식만 바꿔 재발**했다 (표본 조사 2026-08-19).
#   담당들이 08-16 부터 「## 발견」을 표로 쓰기 시작했고, 위 `_ITEM_RE` 는 `|` 로 시작하는 줄을
#   항목으로 보지 않는다. 실측: 최신 보고 4건(154046=5 · 170034=5 · 171752=10 · 173505=4)의
#   **24항목이 통째로 후보에 안 올랐다.**
#   ★판정을 **구분행(|---|) 유무**에 건다 — 「`|` 로 시작하면 표」로 넓히지 않는 이유:
#     글머리 항목의 이어지는 설명 줄에 파이프가 섞이는 일이 흔한데(비교표·경로·정규식),
#     그 줄이 항목으로 승격되면 후보 더미가 부스러기로 오염된다. 마크다운 표는 구분행이
#     **필수**라, 이 조건은 진짜 표만 통과시키면서 종전 동작을 그대로 남긴다.
_TABLE_ROW_RE = re.compile(r"^\s*\|")
_TABLE_SEP_CELL_RE = re.compile(r"^:?-{1,}:?$")

# 코드펜스(``` / ~~~) — 표 지원이 **구 파서에 없던 오적재**를 하나 열었다 (반증 2026-08-19 뚫림 2).
#   발견 절에서 「표가 이렇게 생겼다」를 펜스로 감싸 인용하면 그 행들이 그대로 후보가 된다.
#   현 outbox 255건 실측: 펜스가 있는 발견 절 3건, 그 안에 표는 0건 — 「지금 새고 있다」가 아니라
#   「이 입력이 오면 샌다」다. 그래서 **표만** 막는다.
#   ★펜스 안 글머리표·번호 목록은 손대지 않는다 — 그건 표 지원 이전부터 같았고(구·신 동일),
#     거기까지 넓히면 이미 적재된 253건의 파싱 결과가 같이 바뀐다.
_FENCE_RE = re.compile(r"^\s{0,3}(`{3,}|~{3,})")


def _fenced_line_indices(lines):
    """코드펜스 **안**의 줄 인덱스 집합. ★**닫힌 펜스만** 센다.

    안 닫힌 펜스를 절 끝까지로 보는 것이 마크다운 관례지만, 그러면 오탈자 ``` 하나가 그 뒤의
    진짜 발견을 통째로 지운다 — **무성 유실**이다. 이 저장소의 판단 기준은 「중복은 처분 2택으로
    걸러지지만 유실은 영영 안 보인다」(훅 상단 capture_workflow_subagent ★ 참조)이므로,
    안 닫힌 펜스는 없는 셈 친다. 대가: 그 경우 펜스 안 표가 후보가 될 수 있다(처분에서 걸린다).
    """
    out, open_at, marker = set(), None, ""
    for i, ln in enumerate(lines):
        m = _FENCE_RE.match(ln)
        if not m:
            continue
        if open_at is None:
            open_at, marker = i, m.group(1)[0]
        elif m.group(1)[0] == marker:      # 같은 종류의 펜스로만 닫힌다 (``` 안의 ~~~ 는 본문)
            out.update(range(open_at, i + 1))
            open_at, marker = None, ""
    return out
# 칸 구분은 **앞에 역슬래시가 없는** `|` 뿐이다 (`\|` 는 본문의 파이프).
#   ★치환 문자(sentinel)를 안 쓰는 이유 — 자기 리뷰 2026-08-19: 무엇을 고르든 본문에 그 문자가
#     들어오면 칸 구분으로 둔갑한다. 적대 입력 시험(널 바이트 제목)이 이미 저장소에 있다.
_CELL_SPLIT_RE = re.compile(r"(?<!\\)\|")


def _table_cells(line):
    """표 한 줄 → 셀 목록. `\\|`(이스케이프)는 칸 구분이 아니라 본문의 `|` 다."""
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in _CELL_SPLIT_RE.split(s)]


def _is_separator_row(line):
    cells = _table_cells(line)
    return bool(cells) and all(_TABLE_SEP_CELL_RE.match(c) for c in cells)


# 발견이 **아닌** 표 — 머리행으로 알아본다.
#   담당 정의 8종이 보고 말미에 「창고 아카이빙 후보」 표를 요구하는데
#   (`.claude/agents/builder.md:131`), 그 표가 `## 발견` 절 **안**에 붙는 일이 흔하다
#   (구분선 `---` 뒤 · `## ` 머리가 아니라 절이 안 끊긴다). 실측 2026-08-19: outbox 254건 중
#   **13건 · 행 52개**가 그 모양이었다. 아카이빙 제안은 발견이 아니다 — 처분 2택의 대상이 아니라
#   창고 절차의 재료라, 후보 더미에 섞이면 처분자가 매번 걸러 내야 한다.
#   ★머리행 **두 낱말의 동시 등장**으로 알아본다 — 칸 수·순서·표기 흔들림에 안 깨지고,
#     발견 표(내용·성격·심각도)와는 절대 안 겹친다. 「제목」 하나로는 좁히기 어렵다.
#   ★비교는 **공백을 지우고** 한다 (반증 2026-08-19 뚫림 3ⓐ): 「재사용가치」·「제안위치」처럼
#     공백만 빠져도 필터가 통과해 아카이빙 행이 후보로 샜다. 주석은 "표기 흔들림에 안 깨지고"
#     라고 적혀 있었는데 실제로는 공백 하나에 깨졌다 — 주석이 아니라 코드를 문구에 맞춘다.
#     정의 쪽 문구가 바뀌는 방향은 `tests/test_outbox_table_discoveries.py` 의
#     `ArchivingHeaderMatchesAgentDefinitions` 가 `.claude/agents/*.md` 실물을 읽어 잡는다.
_NON_DISCOVERY_HEADERS = (("재사용 가치", "제안 위치"),)
_WS_RE = re.compile(r"\s+")


def _fold(text):
    """비교용 정규화 — 공백(전각 공백 포함)과 강조 기호를 지운다."""
    return _WS_RE.sub("", (text or "").replace("　", " ")).strip("*").strip()


_NON_DISCOVERY_FOLDED = tuple(tuple(_fold(w) for w in sig) for sig in _NON_DISCOVERY_HEADERS)


def _is_non_discovery_header(line):
    cells = {_fold(c) for c in _table_cells(line)}
    return any(set(sig) <= cells for sig in _NON_DISCOVERY_FOLDED)


def _split_tables(lines, i, j):
    """연속 `|` 묶음 [i, j) → 표 단위 [(머리행 시작, 구분행, 끝), …].

    마크다운 표의 머리행은 **구분행 바로 앞 한 줄**이다. 그래서 구분행이 둘이면 표도 둘이다 —
    빈 줄 없이 붙은 두 표(반증 2026-08-19 뚫림 3ⓑ)가 그 모양이다. 종전에는 묶음 하나를 표
    하나로 봐서, 앞이 아카이빙 표면 **뒤의 진짜 발견 표까지 통째로 사라졌다**(무성 유실).

    ★구문만으로는 「새 표의 머리행」과 「기형 구분행 앞의 데이터 행」이 구분되지 않는다.
      그래서 이 분할을 **언제 쓸지**는 호출부가 정한다 — `_classify_table_lines` 의 ★ 참조.
    """
    seps = [k for k in range(i, j) if _is_separator_row(lines[k])]
    out = []
    for idx, s in enumerate(seps):
        start = i if idx == 0 else max(s - 1, out[-1][2] + 1)
        if start > s:                       # 앞 표가 이미 삼킨 구분행 — 새 표로 세지 않는다
            continue
        end = j - 1 if idx == len(seps) - 1 else max(seps[idx + 1] - 2, s)
        out.append((start, s, end))
    return out


def _classify_table_lines(lines):
    """줄 인덱스 → 'skip'(머리행·구분행) | 'data'(항목이 되는 행). 표가 아닌 줄은 안 담는다.

    연속된 `|` 줄 묶음 안에 구분행이 있을 때만 표로 본다. 구분행 앞 = 머리행(항목 아님),
    뒤 = 데이터 행. 구분행이 없는 묶음은 손대지 않는다(= 종전 동작).
    코드펜스 안의 줄은 표 판정에서 아예 뺀다 — 그 줄들도 손대지 않는 쪽(= 종전 동작)이다.

    ★**분할은 아카이빙 표가 낄 때만 쓴다** (자기 리뷰 2026-08-19 — 내가 만든 회귀를 되돌린 자리).
      구분행 개수로 늘 쪼개면, 표 하나 안에 구분행이 잘못 두 번 들어간 **기형 표**에서 데이터 행
      하나가 머리행으로 오인돼 조용히 사라진다(실측: `| 1 | 앞 |` 유실 — 수리 전에는 안 사라졌다).
      고치려던 것은 아카이빙 표의 오적재·무성 유실 하나이므로, 분할도 거기서만 켠다.
      대가: **진짜 발견 표 둘이 빈 줄 없이 붙으면** 뒤 표의 머리행이 항목으로 샌다 —
      그건 종전과 같은 동작이라 회귀가 아니고, 유실이 아니라 오적재라 처분 2택에서 걸린다.
    """
    kinds, fenced, i, n = {}, _fenced_line_indices(lines), 0, len(lines)
    while i < n:
        if i in fenced or not _TABLE_ROW_RE.match(lines[i]):
            i += 1
            continue
        j = i
        while j < n and j not in fenced and _TABLE_ROW_RE.match(lines[j]):
            j += 1
        tables = _split_tables(lines, i, j)
        if not any(_is_non_discovery_header(lines[k])
                   for start, sep, _end in tables for k in range(start, sep)):
            tables = tables[:1] and [(i, tables[0][1], j - 1)]     # 종전 동작 — 묶음 하나 = 표 하나
        for start, sep, end in tables:
            # 머리행이 「발견이 아닌 표」면 그 표는 통째로 항목에서 뺀다(줄은 그대로 소비한다 —
            # 안 그러면 표 뒤 산문처럼 앞 항목에 이어붙는다)
            skip_all = any(_is_non_discovery_header(lines[k]) for k in range(start, sep))
            for k in range(start, end + 1):
                kinds[k] = ("skip" if (skip_all or k <= sep or _is_separator_row(lines[k]))
                            else "data")
        i = j
    return kinds


def extract_discoveries(final_msg):
    """'## 발견' 섹션 → (섹션 존재 여부, 발견 항목 리스트). 데몬 백스톱도 이 함수를 쓴다.

    항목은 **블록**으로 읽는다 — 표시로 시작한 줄부터 다음 표시 전까지가 한 항목이다.
    (번호 목록은 설명이 다음 줄로 이어지는 일이 흔하다. 첫 줄만 세면 제목만 남는다.)

    표는 **행 하나 = 항목 하나**이고 셀은 ` · ` 로 잇는다(위임 확정 규칙 2026-08-19).
    표 행은 이어붙임을 받지 않는다 — 마크다운 표의 행은 그 자체로 완결이라, 이어붙이면
    표 뒤에 붙은 산문이 마지막 행에 달라붙는다(실물 154046 이 그 모양이다).
    """
    m = _DISC_RE.search(final_msg or "")
    if not m:
        return False, []
    lines = m.group(1).strip().splitlines()
    tbl = _classify_table_lines(lines)
    items, cur = [], None
    for idx, ln in enumerate(lines):
        kind = tbl.get(idx)
        if kind is not None:                       # 표 안 — 앞선 글머리 블록은 여기서 끊는다
            if cur is not None:
                items.append(cur)
                cur = None
            if kind == "data":
                cells = [c for c in _table_cells(ln) if c]
                row = " · ".join(cells)
                if row and not _is_none_row(cells):
                    items.append(row)
            continue
        hit = _ITEM_RE.match(ln)
        if hit:
            if cur is not None:
                items.append(cur)
            cur = hit.group(1).strip()
        elif cur is not None:
            tail = ln.strip()
            cur = (cur + " " + tail).strip() if tail else cur
    if cur is not None:
        items.append(cur)
    return True, [t[:300] for t in items if t and not _NONE_RE.match(t)]


# ── 결과다움 판정 (a) ──────────────────────────────────────────────
MIN_REPORT_CHARS = 400
_STRUCT_RE = re.compile(r"^\s*(?:#{1,6}\s|[-*•]\s|\d{1,3}[.)]\s|[①-⑳]\s|```|\||>\s)", re.M)


def is_bounce_report(text) -> bool:
    """되던짐 표지로 **시작**하는가 — 표지 규칙의 정본은 `lib/report_contract` 한 곳이다.

    ★ 여기서 정규식을 복제하지 않는 이유: 표지가 두 곳에 적히면 「정의는 A 라 쓰고 검사기는
      B 를 찾는」 조용한 어긋남이 생기고, 그 어긋남은 「되던졌는데 아무 데도 안 세어짐」으로만
      드러난다(그 실패가 바로 이 수리의 대상이었다).
    ★ 검사기를 못 불러오면 **False** — 관찰 계층의 fail-open 이 이 판정보다 위다.
      그때는 종전 동작(길이·구조)으로 떨어진다.
    """
    if _contract is None:
        return False
    try:
        return bool(_contract.starts_with_return_marker(text))
    except Exception:  # noqa: BLE001 — 검사기 고장이 훅을 멈추게 하지 않는다
        return False


def looks_like_report(text) -> bool:
    """이 문자열이 '에이전트 최종 보고'로 보이는가 — 길이·구조·되던짐 표지 중 하나는 있어야 한다.

    실측(outbox 전수 2026-08-13): 대화 조각 58건은 전부 149자 이하이고 구조 표시가 0 이었다.
    진짜 보고 중 가장 짧은 것도 1,966자였다(그 아래 4건은 세션 인사말·중간 발화 — 역시 보고가
    아니다). 임계 400자는 그 사이의 넓은 빈 구간에 둔다 — 짧아도 제목·목록·코드펜스·표가
    있으면 보고로 본다.

    ★ 셋째 축 **되던짐 표지** (재검증 2026-08-19 잔여 ⓐ): 담당 정의 11종이 지시하는 되던짐은
      「첫 줄에 표지 + 무엇이 빠졌는지」라 짧고 구조 표시가 없다(실측 재현 70자). 그 모양이
      위 두 축에서 **대화 조각**으로 떨어져 `contract_returns` 칸이 아예 안 써졌고,
      `doctor.check_report_contract` 가 그 run 을 건너뛰어 **재발주 신호가 안 떴다.**
      정의 어디에도 길이·목록 요구가 없으므로 문턱이 아니라 판정을 고친다.
      되던짐 **한 갈래만** 여는 것이라 종전의 대화 조각 판정은 그대로다 —
      표지를 문장 안에서 인용한 조각은 첫 줄이 아니므로 여전히 파편이다.
    """
    t = (text or "").strip()
    if not t:
        return False
    if len(t) >= MIN_REPORT_CHARS:
        return True
    if _STRUCT_RE.search(t):
        return True
    return is_bounce_report(t)


# ── 이슈ID 귀속 (b) ────────────────────────────────────────────────
# ISS 는 **날짜 3칸 + 이름**이 있어야 한다: ISS-2026-08-12-pm-pipework.
#   ISS-YYYY-MM-DD-(플레이스홀더) · ISS-2026-08-05(본문의 날짜 언급)는 여기서 걸린다.
_ISS_SHAPE_RE = re.compile(r"^ISS-\d{4}-\d{2}-\d{2}-[A-Za-z0-9][A-Za-z0-9-]*$")
_MISC_SHAPE_RE = re.compile(r"^MISC-[A-Za-z0-9][A-Za-z0-9-]*$")


def _issue_exists(issue_id: str) -> bool:
    """활성 이슈 파일 또는 아카이브(issues/archive/YYYY-MM/) 에 실존하는가."""
    if os.path.exists(os.path.join(ROOT, "issues", issue_id + ".md")):
        return True
    return bool(glob.glob(os.path.join(ROOT, "issues", "archive", "*", issue_id + ".md")))


def resolve_issue_id(description: str):
    """위임 description → (이슈ID | None, 사유). **description 만** 본다.

    본문(위임 프롬프트) 유추를 하지 않는 이유는 실물 사고다: 프롬프트에 인용된 헌법 문구의
    플레이스홀더가 이슈ID 로 접수돼 outbox/ISS-YYYY-MM-DD-/ 폴더가 생겼다(2026-08-13).
    본문에는 남의 이슈ID·날짜·예시가 얼마든지 섞인다 — 귀속 근거로 쓸 수 없다.
    """
    text = description or ""
    if not text.strip():
        return None, "no-description"
    first_reason = None
    for m in _ID_RE.finditer(text):
        cand = m.group(1)
        if cand.startswith("MISC-"):
            if _MISC_SHAPE_RE.match(cand):
                return cand, ""
            reason = "malformed:" + cand
        elif not _ISS_SHAPE_RE.match(cand):
            reason = "placeholder:" + cand          # 형식만 맞는 가짜(YYYY-MM-DD·날짜 언급 등)
        elif not _issue_exists(cand):
            reason = "unknown-issue:" + cand        # 실존하지 않는 이슈 — 오타 또는 인용
        else:
            return cand, ""
        first_reason = first_reason or reason
    return None, first_reason or "no-issue-id"


_DIGEST_RE = re.compile(r"^[0-9a-f]{10}$")

# 카드의 title 이 잘리는 자리. **한 곳에서만 정한다** — 옛 카드(quote 칸이 없는 것)와
# 견주는 자리가 이 값과 어긋나면 그 카드들이 자기 중복을 못 막는다(cand_watch.TITLE_CUT 과 같은 값).
TITLE_LIMIT = 120


def _cand_digest(src_issue, title):
    """(출처, 제목 60자) → 파일명 꼬리 10-hex. 같은 발견은 언제 몇 번을 써도 같은 값."""
    raw = f"{src_issue or ''}\x1f{title[:60]}".encode("utf-8", "replace")
    return hashlib.sha1(raw).hexdigest()[:10]


def write_candidates(items, src_issue, run_ref, cand_dir=None, stats=None, now=None):
    """발견 항목 → CAND-*.json (출처+**글 전문** 중복 방지). 디스크에 생긴 건수 반환.

    ★중복 판정은 **글 전문**으로 한다 (재반증 실측 2026-09-07 · 실물 유실 1건).
      2026-09-06 까지의 열쇠는 `(src_issue, t[:60])` 이었다. 같은 일감에서 앞 60글자만
      같으면 뒤가 아무리 달라도 여기서 버려졌는데, 그 자리는 `cand_watch.mark_seen`
      (합쳐도 글자는 남긴다)보다 **위**라 새 보호가 원리상 안 닿았다. 카드도 seen_texts
      도 안 생기고 `created`·`recurred` 둘 다 안 늘어 **계기판에도 안 잡혔다.**
      · 실물: `ISS-2026-09-01-archive-account-gate` 결과함의 한 문장이 그렇게 사라졌다.
      · 한 보고 안에서도 샜다 — 같은 머리말의 항목 3개 중 첫째만 남았다.
      옛 카드 36장에는 `quote` 칸이 없어 제목(120자)으로 견준다 — 그 36장에 한해
      120글자 앞부분 일치가 남아 있다(60 → 120 으로 좁아졌지만 0 은 아니다).

    파일명 = CAND-{초}-{내용해시10}.json
      · 유실 사고 교정 2026-08-06 (ISS-2026-08-06-cand-filename-collision):
        구 규칙 `CAND-{초}-{pid}-{i+1:02d}` 은 i 가 호출마다 1부터 재시작해, 같은 초·같은
        프로세스에서 연속 호출하면 뒤 호출이 앞 호출을 덮어썼다 (workflow_settle 이 에이전트
        N명분을 연속 호출한다). 실측: 71건 보고 / 8건 잔존 = 63건 유실.
      · 꼬리를 순번이 아닌 **내용 해시**로 바꾸면 호출 순서·프로세스·시각과 무관하게
        "다른 발견 = 다른 파일 / 같은 발견 = 같은 파일" 이 성립한다 (멱등이 파일명 층에서 보장).
      · ★그 해시도 재료가 **앞 60글자**다. 그래서 2026-09-07 부터 이 꼬리는 **건너뛰기
        열쇠가 아니다** — 못 읽는 카드에만 쓴다(오늘 실측 0장). 멱등은 글 전문 대조가
        더 세게 보장한다: 같은 보고를 다시 돌리면 글이 같으니 새 파일이 안 생긴다.
      · 초 프리픽스는 유지 — 정렬 순서(graph.py 는 glob 을 sorted 한다)와 육안 판독을 위해.
      · [A-Za-z0-9-] 만 쓴다 — graph.issue_detail 의 `^(ISS|CAND)-[A-Za-z0-9-]+$` 계약,
        그리고 제목에 슬래시·`..` 가 있어도 경로 탈출이 불가능하다.
      · 구 형식(CAND-…-72041-01.json)과 이름이 겹치지 않고, 소비자는 전부 `CAND-*.json`
        글롭이라 그대로 동작한다 (doctor·session_backstop·store·graph·daemon 확인).

    cand_dir: 목적지 주입(테스트·복구도구). 미지정이면 모듈 상수 CAND_DIR — 기존 호출부 무변경.
    stats:    호출부가 넘기면 {"created", "recurred"} 를 채워 돌려준다. 반환값의 뜻은 그대로
              「새로 만든 파일 수」다 — workflow_settle·doctor 가 그 뜻으로 읽는다(두 벌 금지).
    now:      시각 주입(시험). 파일명·found_at·재등장 기록이 같은 시각을 쓴다.

    ★**재등장은 새 카드를 만들지 않는다** (사용자 결정 D3 2026-09-06):
      같은 발견의 지문(lib/cand_watch)이 이미 후보 더미에 있으면 — 기각된 것이라도 —
      새 파일 대신 그 카드에 「몇 번째」를 적는다. 후보가 4,360건까지 불어난 원인의 한 축이
      「같은 발견이 일감을 바꿔 가며 새 카드로 다시 들어오는 것」이었다.
      · 판정이 애매하면(지문이 안 나오면) **종전대로 새 카드**를 만든다 — 잘못 합치면 다른
        발견이 조용히 사라지고, 그 손해가 카드 한 장보다 비싸다.
      · 적기에 실패해도 새 카드로 떨어진다(유실 금지).
      · ★**합칠 때도 들어온 글 원문을 그 카드 안에 통째로 넣는다**(cand_watch._keep_text).
        판정은 추정이라 언제든 틀릴 수 있는데, 2026-09-06 반증이 그 추정 위에 유실이
        얹혀 있음을 실물로 보였다 — 서로 다른 두 발견이 한 장이 되고 둘째 글이
        어디에도 안 남았다. 이제 **판정이 틀려도 글자는 남는다.**
    """
    if not items:
        return 0
    d = cand_dir or CAND_DIR
    os.makedirs(d, exist_ok=True)
    now = time.time() if now is None else float(now)
    counts = stats if isinstance(stats, dict) else {}
    counts.setdefault("created", 0)
    counts.setdefault("recurred", 0)

    existing = set()        # (src_issue, 글 **전문**) — 앞 60글자로 견주면 뒤엣글이 사라진다
    legacy = set()          # (src_issue, 제목) — quote 칸이 없는 옛 카드뿐(2026-09-07 실측 36장)
    broken = set()          # **못 읽은** 카드의 파일명 꼬리 — 그 카드는 내용으로 견줄 수가 없다
    fp_index = {}           # 지문 → [경로] (재등장 판정 · _recur 가 없으면 빈 채로 둔다)
    for p in glob.glob(os.path.join(d, "CAND-*.json")):
        tail = os.path.splitext(os.path.basename(p))[0].rsplit("-", 1)[-1]
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                c = json.loads(f.read())
            if not isinstance(c, dict):
                raise ValueError("카드가 사전이 아니다")
            quote = c.get("quote")
            title = c.get("title")
            # ★양끝 공백을 떼고 담는다 — 들어오는 항목은 이미 떼고 오는데(아래 t.strip())
            #   카드 쪽은 그렇지 않은 경로가 있다(lib/daemon.py:958 의 메모 후보는 quote 를
            #   안 떼고 넣는다). 안 맞추면 같은 글이 중복 카드로 한 장 더 생긴다.
            if isinstance(quote, str) and quote.strip():
                existing.add((c.get("src_issue"), quote.strip()))
            elif isinstance(title, str) and title.strip():
                legacy.add((c.get("src_issue"), title.strip()))
            elif _DIGEST_RE.match(tail):
                broken.add(tail)          # 글이 아예 없는 카드 — 파일명으로만 막는다
            if _recur is not None:
                cn = _recur.card_norm(c)
                fp = _recur.bucket_key(cn)
                if fp:
                    fp_index.setdefault(fp, []).append((p, c, cn))
        except Exception:
            if _DIGEST_RE.match(tail):
                broken.add(tail)
            continue

    n = 0
    ts = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    for t in items:
        t = (t if isinstance(t, str) else str(t or "")).strip()
        if not t:            # 빈 줄·공백만 있는 항목은 후보가 아니다
            continue
        # ★**글자 그대로 같은 것만** 건너뛴다 (재반증 실측 2026-09-07 · 유실 1건 실물).
        #   종전 열쇠는 `(src_issue, t[:60])` 이었다. 앞 60글자만 같으면 뒤가 아무리 달라도
        #   여기서 `continue` 로 버려졌고 — mark_seen 도 _keep_text 도 안 불려 —
        #   카드도 seen_texts 도 없이 사라졌다. created·recurred 둘 다 안 늘어 계기판에도
        #   안 잡혔다. 한 보고 안의 항목 3개면 첫째만 남고 둘·셋이 통째로 증발했다.
        #   실 저장소 실물: ISS-2026-09-01-archive-account-gate 의 보고 한 줄이 그렇게 사라졌다.
        #   ★고침의 원칙은 cand_watch._keep_text 와 같다 — **판정이 틀려도 글자는 남는다.**
        #     같은 글이면 잃을 것이 없으니 건너뛰고, 다르면 아래에서 합치거나(글 보존)
        #     새 카드를 만든다.
        key = (src_issue, t)
        digest = _cand_digest(src_issue, t)
        if (key in existing or (src_issue, t[:TITLE_LIMIT].strip()) in legacy
                or digest in broken):
            continue
        if _recur is not None:
            try:
                norm = _recur.normalize(t[:_recur.TITLE_CUT])
                fp = _recur.bucket_key(norm)
                # 묶음으로 좁히고, **앞부분 포함 관계**로 최종 판정한다(애매하면 새 카드)
                same = [(p, c) for p, c, n in fp_index.get(fp, [])
                        if _recur.same_finding(norm, n)]
                if same:
                    target = _recur.pick_target(same)
                    # ★들어온 글 **원문**을 함께 넘긴다 — 합치더라도 글자는 안 사라진다.
                    #   (반증 실측 2026-09-06: 「1번」과 「4번」이 한 장으로 합쳐지면서
                    #    둘째 글이 후보 더미 어디에도 안 남았다 — 헌법 §5 정면 위반)
                    if target and _recur.mark_seen(target, run=run_ref,
                                                   src_issue=src_issue, now=now, text=t):
                        existing.add(key)
                        counts["recurred"] += 1
                        continue
            except Exception as e:  # noqa: BLE001 — 판정 고장은 적재를 막지 않는다
                _log_err(f"cand_recur {type(e).__name__}: {e}")
        existing.add(key)
        # ★파일명 꼬리(digest)는 **더 이상 건너뛰기 열쇠가 아니다** — 그 값도 앞 60글자에서
        #   나오므로 여기에 담으면 같은 머리말의 다음 항목이 또 버려진다(위 실측).
        #   같은 이름이 실제로 겹치는 것은 아래 os.path.exists 가 파일 체계에서 직접 본다.
        base = f"CAND-{ts}-{digest}"
        path = os.path.join(d, base + ".json")
        bump = 0
        while os.path.exists(path):   # 해시 충돌(사실상 불가) — 조용한 덮어쓰기만은 금지
            bump += 1
            path = os.path.join(d, f"{base}-{bump}.json")
        rec = {
            "title": t[:TITLE_LIMIT], "quote": t,
            "src_issue": src_issue, "source": "outbox", "run": run_ref,
            "found_at": time.strftime("%Y-%m-%d %H:%M", time.localtime(now)),
            "status": "candidate",
        }
        if _recur is not None:
            # 첫 등장을 카드에 적어 둔다 — 다음 회차의 「몇 번째」가 여기서 시작한다
            rec.update(_recur.first_seen_fields(now, run=run_ref, src_issue=src_issue))
        try:
            with open(path, "w", encoding="utf-8") as f:
                json.dump(rec, f, ensure_ascii=False, indent=1)
        except OSError as e:  # 한 건 실패가 run 영속 전체를 죽이지 않게 — 단 조용히 넘기지 않는다
            _log_err(f"write_candidates {os.path.basename(path)}: {type(e).__name__}: {e}")
            continue
        if _recur is not None:
            cn = _recur.card_norm(rec)
            fp = _recur.bucket_key(cn)
            if fp:                       # 같은 회차 안의 재등장도 이 카드가 받는다
                fp_index.setdefault(fp, []).append((path, rec, cn))
        n += 1
        counts["created"] += 1
    return n


# ── 대본(Workflow) 하위 호출 격리 ──────────────────────────────────
WF_SUB_DIRNAME = "_workflow_subagents"          # 격리 폴더 (파일명은 run-*.md 가 **아니다**)
WF_SUB_LOGNAME = "_workflow_subagents.jsonl"    # 억제 장부 — 파일을 안 만들어도 흔적은 남는다
WF_SUB_AGENT_TYPE = "workflow-subagent"         # 08-14 이전 하네스가 내던 값


def is_workflow_subagent(agent_transcript_path: str, agent_type: str = "") -> bool:
    """대본 안에서 불린 하위 담당인가 — 하네스가 낸 두 표식 중 하나라도 맞으면 그렇다.

    경로를 1순위로 두는 이유는 실측이다: agent_type 은 하네스 버전에 따라 값이 바뀌었고
    (08-06~14 `workflow-subagent` → 08-17 실제 담당명), 경로 표식은 206건 전부에서 일치했다.
    둘 다 못 읽으면 **False** — 판정 실패는 종전 동작(_unlinked 격리)으로 떨어진다.
    """
    p = (agent_transcript_path or "").replace("\\", "/")
    if "/subagents/workflows/" in p:
        return True
    return (agent_type or "").strip() == WF_SUB_AGENT_TYPE


def _log_workflow_subagent(rec: dict) -> None:
    """억제 장부 한 줄 — 무엇이 언제 돌았는지는 파일을 안 만들어도 재현 가능해야 한다.

    ★이 파일은 **감사 흔적**이지 위임 장부가 아니다. `agent_type` 은 하네스가 낸 값 그대로라
      08-14 이전 런은 `workflow-subagent` 같은 가짜 이름이 섞여 있다. 담당별 호출 집계의 정본은
      `outbox/_delegations.jsonl` 이고 거기 쓰는 이름은 workflow_settle 이 meta 로 확인한 것뿐이다
      — 이 파일로 담당 수를 세면 실재하지 않는 이름이 집계에 섞인다.
    """
    try:
        os.makedirs(OUTBOX, exist_ok=True)
        with open(os.path.join(OUTBOX, WF_SUB_LOGNAME), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError as e:
        _log_err(f"workflow_subagent_log: {type(e).__name__}: {e}")


def capture_workflow_subagent(agent_id, agent_type, final_msg, delegation,
                              transcript_path, session_id, ts) -> str:
    """대본 하위 + 귀속 불가 런의 처분. 저장한 상대경로(없으면 None)를 돌려준다.

    ★**「## 발견」은 여기서도 뽑는다** (verifier 반증 2026-08-18 · 회귀 교정).
      처음에는 "발견은 정산 브리지가 discoveries[] 로 만드니 훅이 또 만들면 이중 적재" 라는
      이유로 안 뽑았다. **그 전제가 항상 참이 아니다** — result 가 문자열(스키마 없이 부른
      대본)이거나 dict 인데 `discoveries` 키가 없으면 브리지도 0건이다. 실측으로 수리 전
      CAND 2건이 수리 후 0건이 됐다. 헌법 §5 「발견은 방치 상태가 없다」가 이중 적재보다
      무겁다 — 중복은 처분 2택으로 걸러지지만 유실은 영영 안 보인다.
      · 겹치는 경우는 좁다: 본문이 있다는 것은 schema 없이 자유 텍스트로 반환했다는 뜻이고
        (실측 206건 중 205건은 schema 반환이라 본문이 비었다), 그때 브리지는 discoveries 가
        없어 본문 파싱으로 같은 것을 뽑는다. 브리지는 `src_issue` 가 이슈ID, 훅은 None 이라
        `write_candidates` 의 중복 방지가 안 걸린다 — **드물게 두 벌**이 생길 수 있다.
        그 값을 유실보다 싸다고 판단했다.
      · 파편·빈 응답에서는 뽑지 않는다 — 훅의 기존 규율(오캡처 (a))과 같다.
    """
    saved = None
    suspect = ("empty" if not (final_msg or "").strip()
               else ("" if looks_like_report(final_msg) else "conversation-fragment"))
    has_section, discoveries = extract_discoveries(final_msg)
    cand_stats = {}
    cand_n = 0 if suspect else write_candidates(
        discoveries, None, f"outbox/{WF_SUB_DIRNAME}/wfsub-{ts}-{agent_id}.md",
        stats=cand_stats)
    if (final_msg or "").strip():
        d = os.path.join(OUTBOX, WF_SUB_DIRNAME)
        os.makedirs(d, exist_ok=True)
        path = os.path.join(d, f"wfsub-{ts}-{agent_id}.md")
        body = "\n".join([
            "---",
            f"agent_id: {agent_id}",
            f"agent_type: {agent_type}",
            "source: workflow-subagent",
            f"captured_at: {time.strftime('%Y-%m-%d %H:%M:%S')}",
            f"session_id: {session_id}",
            f"agent_transcript: {transcript_path}",
            f"discoveries_section: {'true' if has_section else 'false'}",
            f"candidates_created: {cand_n}",
            f"candidates_recurred: {cand_stats.get('recurred', 0)}",
        ] + ([f"suspect: {suspect}"] if suspect else []) + [
            "note: 대본 하위 호출 — 정본 기록은 workflow_settle 의 run-*-workflow.md 다",
            "---",
            "",
            "## 위임 프롬프트 (delegation prompt)",
            "",
            delegation if delegation else "_(트랜스크립트 비동기 지연)_",
            "",
            "## 최종 보고 전문 (final report)",
            "",
            final_msg,
            "",
        ])
        try:
            with open(path, "w", encoding="utf-8") as f:
                f.write(body)
            saved = os.path.relpath(path, ROOT)
        except OSError as e:
            _log_err(f"workflow_subagent_quarantine: {type(e).__name__}: {e}")
    _log_workflow_subagent({
        "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
        "agent_id": agent_id,
        "agent_type": agent_type or "",
        "session_id": session_id,
        "agent_transcript": transcript_path,
        "chars": len((final_msg or "").strip()),
        "candidates_created": cand_n,
        "candidates_recurred": cand_stats.get("recurred", 0),
        "saved": saved,
    })
    return saved


# ── 유령 SubagentStop 억제 ────────────────────────────────────────
PHANTOM_LOGNAME = "_phantom_stops.jsonl"    # 억제 장부 — 본문은 안 적는다(지문만)
COMPACTION_PREFIX = "<analysis>"            # 대화 압축 요약문의 머리표 — 하위 담당은 못 내는 형식


def is_phantom_stop(agent_type: str, agent_transcript_path: str, description: str) -> bool:
    """위임이 아니라 **턴 종료가 낸 신호**인가 — 세 축을 전부 만족할 때만 참.

    한 축이라도 어긋나면 False 로 떨어뜨린다(= 종전 동작). 각 축이 단독으로는 위험하기 때문이다:
      · 트랜스크립트 부재는 이 훅이 **스스로 전제한 비동기 지연**과 구분되지 않는다.
      · description 부재는 대본 하위 호출에도 늘 성립한다(그 축은 위에서 따로 처분한다).
      · 담당명 부재만으로 끊으면 하네스가 값을 안 채운 날 진짜 결과가 통째로 날아간다.

    ★`unknown` 은 유령으로 보지 않는다. 이 훅은 키가 없을 때 `unknown` 을 채우고(main 참조),
      데몬 백스톱도 meta 를 못 읽으면 `unknown` 을 **정상 값으로** 쓴다. 실측(2026-08-18)에서
      `unknown` 은 미분류에도 귀속에도 0건이라 억제 근거가 없다 — 근거 없는 값까지 넓히지 않는다.
    """
    if (agent_type or "").strip():                    # ① 담당 이름이 있다 → 진짜 위임
        return False
    if (description or "").strip():                   # ③ 위임 카드가 있다 → 진짜 위임
        return False
    p = (agent_transcript_path or "").strip()          # ② 돌았다는 물증(트랜스크립트)이 있다
    return not p or not os.path.exists(p)


def phantom_body_could_be_a_report(final_msg: str) -> bool:
    """유령 판정이 났어도 **살려 둘 본문**인가 — 안전판. 참이면 억제하지 않는다.

    `looks_like_report` 를 그대로 쓰지 않고 길이 기준만 쓴다. 그 함수는 인용부호(`> `)·목록도
    구조로 보는데, 유령 본문에는 PM 이 나중에 붙인 「> 정산 노트」가 흔해서 구조 축을 켜면
    실물 105건 중 37건이 「보고 같음」으로 새어 나온다 — 치우려던 것이 그대로 남는다.
    길이 축만 쓰면 실물에서 새는 것이 0건이면서, 진짜 보고(가장 짧은 실물이 1,966자)는 전부 걸린다.

    ★길이 외에 **발견 절**도 살림 사유로 본다(자기 리뷰 2026-08-18에서 막은 구멍): 400자 미만의
      발견 보고가 들어오면 길이 축만으로는 통째로 사라지고 헌법 §5「발견은 방치 상태가 없다」가
      조용히 깨진다. 실물 315건 중 발견 절을 가진 것은 **0건**이라 이 갈래를 열어도 치울 것은
      그대로 다 치워진다 — 대가 없이 막을 수 있는 구멍은 막는다.
    """
    t = (final_msg or "").strip()
    if t.startswith(COMPACTION_PREFIX):    # 대화 압축 요약문 — 길어도 보고가 아니다(위 ★예외)
        return False
    if len(t) >= MIN_REPORT_CHARS:
        return True
    _has_section, items = extract_discoveries(t)
    return bool(items)                      # 「## 발견 / 없음」뿐인 조각은 살림 사유가 아니다


def _log_phantom_stop(rec: dict) -> None:
    """억제 장부 한 줄. **본문을 옮겨 적지 않는다** — 유령의 본문은 사용자 의 발화다(개인정보).

    지문(digest)만 남기면 「같은 것이 반복되는가」는 셀 수 있고 내용은 복원되지 않는다.
    """
    try:
        os.makedirs(OUTBOX, exist_ok=True)
        with open(os.path.join(OUTBOX, PHANTOM_LOGNAME), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    except OSError as e:
        _log_err(f"phantom_stop_log: {type(e).__name__}: {e}")


def contract_report(agent_type: str, final_msg: str, suspect: str = ""):
    """출력 계약 검사 → (머리말 줄 목록, 본문에 붙일 절). **어떤 실패에도 예외를 안 낸다.**

    검사기가 없거나 터져도 보고 저장은 계속된다 — 그때는 `contract_check: 검사 못 함` 으로
    남긴다. 「0건」으로 적으면 검사가 죽은 것과 깨끗한 것이 구분되지 않는다(구 시스템의
    조용한 결함 유형: 검사를 만들고 호출자를 안 붙여 한 번도 안 울린 사례가 실재한다).

    ★`suspect`(파편·빈 응답)에는 **집계 필드를 안 쓴다.** 대화 조각에 「양식 위반 0건」을
      찍으면 doctor 의 「점검한 run N건」이 보고가 아닌 것으로 부풀고, 그 수는 곧 안 읽힌다.

    ★`contract_returns` — **되던짐(반환)을 세는 칸** (반증 2026-08-19 「사각」의 처방).
      이 칸이 없던 판본에서는 되던진 run 의 머리말이 `violations 0 / notices 0` 이라
      doctor 가 **「전부 통과」로 집계**했다. 되던짐은 통과가 아니라 **재발주해야 하는 상태**다.
      세 칸을 늘 함께 쓴다 — 하나만 빠지면 검진이 「옛 run」으로 오인해 조용히 건너뛴다.
    """
    if suspect:
        return [f"contract_check: 대상 아님({suspect})"], ""
    if _contract is None:
        return ["contract_check: 검사 못 함(모듈 없음)", "contract_violations: 0",
                "contract_notices: 0", "contract_returns: 0"], ""
    try:
        flags = _contract.check(agent_type, final_msg)
        line = _contract.summary_line(flags, _contract.scope(agent_type, final_msg))
        v, n = _contract.counts(flags)
        r = _contract.count_returns(flags)
        return ([f"contract_check: {line}", f"contract_violations: {v}",
                 f"contract_notices: {n}", f"contract_returns: {r}"], _contract.render(flags))
    except Exception as e:  # noqa: BLE001
        _log_err(f"report_contract: {type(e).__name__}: {e}")
        return ([f"contract_check: 검사 못 함({type(e).__name__})",
                 "contract_violations: 0", "contract_notices: 0",
                 "contract_returns: 0"], "")


def _read_delegation_prompt(agent_transcript_path: str) -> str:
    """서브에이전트 트랜스크립트의 첫 user 메시지(위임 프롬프트 전문). 비동기 지연 시 빈 문자열."""
    try:
        with open(agent_transcript_path, encoding="utf-8") as f:
            for line in f:
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if obj.get("type") != "user":
                    continue
                msg = obj.get("message", {})
                content = msg.get("content")
                if isinstance(content, str):
                    return content
                if isinstance(content, list):
                    parts = [c.get("text", "") for c in content if isinstance(c, dict) and c.get("type") == "text"]
                    if parts:
                        return "\n".join(parts)
    except Exception:
        pass
    return ""


def _meta_description(agent_transcript_path: str, agent_id: str = "", session_id: str = "") -> str:
    """pmcc-core: 전경 위임의 description — 세션 폴더의 담당 meta 파일(`agent-<id>.meta.json`)에서 읽는다.

    SubagentStop 입력의 background_tasks 에는 백그라운드 담당만 실린다(앞 실험 검증 확인함). 그래서 전경 위임은
    description 을 줘도 미분류로 갔다. meta 파일은 Claude Code 내부 형식이라 판이 바뀌면 조용히 빈 값이 된다 —
    그때는 종전 그대로 미분류(no-description)로 떨어진다(더 나빠지지 않는 쪽).

    ★남의 meta 를 읽지 않게 두 가지를 맞춰 본다(검증 2026-11-27 ③ 지적):
      · 기록 파일 이름이 `agent-<이 담당 id>.jsonl` 이어야 한다
      · 기록 파일이 `<세션 id>/subagents/` 아래에 있으면 그 세션 id 가 입력의 세션 id 와 같아야 한다
    ★description 은 문자열일 때만 쓴다(목록·숫자를 글자로 바꿔 귀속하지 않는다).
    """
    p = str(agent_transcript_path or "")
    if not p.endswith(".jsonl"):
        return ""
    if agent_id and os.path.basename(p) != "agent-%s.jsonl" % agent_id:
        return ""
    parent = os.path.dirname(p)
    if session_id and os.path.basename(parent) == "subagents" and \
            os.path.basename(os.path.dirname(parent)) != str(session_id):
        return ""
    try:
        with open(p[:-len(".jsonl")] + ".meta.json", encoding="utf-8") as f:
            meta = json.load(f)
    except Exception:
        return ""
    d = meta.get("description") if isinstance(meta, dict) else None
    return d if isinstance(d, str) else ""


_RETURN_HEAD = re.compile(r"^\s*(?:#{1,6}\s*|\*\*)?반환\s*[—–-]\s*필수\s*입력\s*누락")


def _pure_return(agent_type: str, final_msg: str) -> bool:
    """pmcc-core: 「착수하지 않았다」는 되던짐(반환) 보고인가 — 그 보고의 「## 발견」은 후보로 쌓지 않는다.

    근거(검증 2026-11-27 ①): 실제 녹화의 후보 2건이 되던짐 보고에서 나온 가짜 발견이었다
    (「조사를 시작하지 않았으므로 … 확인한 발견은 없다」). 반환+작업물(일부라도 했다)은 평소대로 쌓는다.
    출력 계약 모듈이 있으면 그 판정(순수 반환)을 쓰고, 없으면 첫 줄 표지만 본다.
    """
    if _contract is not None:
        try:
            st, _what = _contract.return_state(final_msg)
            return st == _contract.RETURN and _contract.return_kind(agent_type, final_msg) == _contract.PURE_RETURN
        except Exception:  # noqa: BLE001
            pass
    first = (final_msg or "").strip().splitlines()[:1]
    return bool(first and _RETURN_HEAD.match(first[0]))


def _named_agent(agent_type) -> bool:
    """pmcc-core: 담당 이름이 **진짜로** 있나 — 빈칸·None·키 없음(→ "unknown")·"none"·"null" 은 이름 없음이다.

    원본은 키가 없으면 agent_type 을 "unknown" 으로 채운다. 그 글자를 이름으로 보면 이름 없는 종료 신호가
    meta 로 이슈에 붙는다(검증 2026-11-27 ①-부분2 · 원본 실측에서는 이 꼴 0건).
    """
    return str(agent_type or "").strip().lower() not in ("", "unknown", "none", "null")


def main() -> int:
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:
        return 0

    _lg(session=str(payload.get("session_id", "") or ""))
    if payload.get("hook_event_name") != "SubagentStop":
        return 0

    agent_id = payload.get("agent_id", "unknown")
    agent_type = payload.get("agent_type", "unknown")
    final_msg = payload.get("last_assistant_message") or ""

    # description: background_tasks 에서 이 agent_id 항목을 찾는다
    description = ""
    for t in payload.get("background_tasks", []) or []:
        if t.get("id") == agent_id:
            description = t.get("description", "") or ""
            break

    # 이슈ID 귀속: description 의 실존 이슈ID만 인정한다 (본문 유추 금지 — 상단 (b) 참조)
    transcript_path = payload.get("agent_transcript_path", "")
    # pmcc-core: 전경 위임은 background_tasks 에 없다 → meta 파일. 단 셋 다 맞을 때만 본다(필수 수리 ①):
    #   ⓐ 담당 이름이 있다 — 이름 없는 종료 신호는 원본의 「유령 종료 신호」 판정 대상이다. meta 로
    #     description 을 채우면 그 억제가 풀려 **사용자 발화가 결과 파일로 저장**된다(검증 ③ 실측 경로)
    #   ⓑ 대본 하위 호출이 아니다 — 원본은 그것을 격리 폴더로 보낸다
    #   ⓒ background_tasks 에서 못 찾았다 — 백그라운드는 원본 그대로
    description_source = "background_tasks" if description else ""
    if (not description and _named_agent(agent_type)
            and not is_workflow_subagent(transcript_path, agent_type)):
        description = _meta_description(transcript_path, str(agent_id or ""),
                                        str(payload.get("session_id", "") or ""))
        description_source = "meta" if description else ""
    delegation = _read_delegation_prompt(transcript_path)
    resolved, reason = resolve_issue_id(description)
    issue_id = resolved or "_unlinked"

    ts = time.strftime("%Y%m%d-%H%M%S")

    # 대본 하위 + 귀속 불가 → _unlinked 를 오염시키지 않는다 (상단 「대본 하위 호출 분리」)
    #   귀속이 되면(resolved) 여기 안 들어온다 — 억제는 어차피 미아가 될 런에만 적용된다.
    if not resolved and is_workflow_subagent(transcript_path, agent_type):
        capture_workflow_subagent(agent_id, agent_type, final_msg, delegation,
                                  transcript_path, payload.get("session_id", ""), ts)
        _lg("suppress", rule="workflow_subagent", detail=str(agent_type))
        return 0

    # 유령 SubagentStop → 파일을 만들지 않는다 (상단 「유령 SubagentStop 억제」)
    #   대본 판정을 **먼저** 두는 이유: 두 축이 겹칠 때는 내용을 격리하는 대본 쪽이 더 안전하다.
    #   억제 조건은 ⓐ 귀속 불가 ⓑ 세 축 AND ⓒ 본문이 보고로 볼 수 없음 — 셋을 다 만족할 때뿐이다.
    if (not resolved and is_phantom_stop(agent_type, transcript_path, description)
            and not phantom_body_could_be_a_report(final_msg)):
        body = (final_msg or "").strip()
        _log_phantom_stop({
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "agent_id": agent_id,
            "session_id": payload.get("session_id", ""),
            "agent_transcript": transcript_path,
            "chars": len(body),
            "digest": hashlib.sha1(body.encode("utf-8", "replace")).hexdigest()[:10],
        })
        _lg("suppress", rule="phantom_stop", detail=str(agent_type))
        return 0

    # 결과다움 판정 — 대화 파편/빈 응답은 결과로 세지 않는다 (상단 (a) 참조)
    suspect = ("empty" if not (final_msg or "").strip()
               else ("" if looks_like_report(final_msg) else "conversation-fragment"))

    run_dir = os.path.join(OUTBOX, issue_id)
    os.makedirs(run_dir, exist_ok=True)
    path = os.path.join(run_dir, f"run-{ts}-{agent_id}.md")

    # 파생 자동 적재 — 헌법 §5 의 장치화 (감사 교정 2026-08-05).
    # 파편·빈 응답에서는 뽑지 않는다 — 대화 조각이 후보 더미를 오염시키면 처분 2택이 마비된다.
    has_section, discoveries = extract_discoveries(final_msg)
    cand_stats = {}
    pure_return = _pure_return(agent_type, final_msg)
    cand_n = 0 if (suspect or pure_return) else write_candidates(
        discoveries, resolved, f"outbox/{issue_id}/run-{ts}-{agent_id}.md", stats=cand_stats)

    # 출력 계약 점검 — 파편·빈 응답에는 걸지 않는다(양식 계약을 물을 자리가 아니다)
    # pmcc-core: 플러그인 담당은 `pmcc-core:builder` 로 온다 — 계약표는 맨 이름으로 찾는다
    contract_head, contract_section = contract_report(str(agent_type).split(":", 1)[-1], final_msg, suspect)

    body = "\n".join([
        "---",
        f"agent_id: {agent_id}",
        f"agent_type: {agent_type}",
        f"issue_id: {issue_id if issue_id != '_unlinked' else 'null'}",
        f"description: {json.dumps(description, ensure_ascii=False)}",
        f"description_source: {description_source or 'none'}",
        f"captured_at: {time.strftime('%Y-%m-%d %H:%M:%S')}",
        f"session_id: {payload.get('session_id', '')}",
        f"agent_transcript: {transcript_path}",
        f"discoveries_section: {'true' if has_section else 'false'}",
        f"candidates_created: {cand_n}",
        # 재등장(기존 카드에 「몇 번째」로 적힌 것) — 새 파일이 안 생겼다고 유실이 아니다.
        # pmcc-core: 공유본 자가진단의 「발견 유실」은 이 칸과 아래 발견 항목 수를 함께 읽는다.
        f"candidates_recurred: {cand_stats.get('recurred', 0)}",
        f"discoveries_items: {len(discoveries)}",
    ] + (["discoveries_skipped: pure-return"] if pure_return and discoveries else []
         ) + contract_head + ([f"unlinked_reason: {reason}"] if not resolved else []
         ) + ([f"suspect: {suspect}"] if suspect else []) + [
        "integrated: false",
        "---",
        "",
        "## 위임 프롬프트 (delegation prompt)",
        "",
        delegation if delegation else "_(트랜스크립트 비동기 지연 — pmcc-core 에는 감시 데몬이 없어 보충되지 않음)_",
        "",
        "## 최종 보고 전문 (final report)",
        "",
        final_msg if final_msg else "_(빈 응답)_",
        "",
    ] + ([contract_section, ""] if contract_section else []))
    with open(path, "w", encoding="utf-8") as f:
        f.write(body)
    _lg("pass", rule="captured", detail=issue_id)
    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("outbox_capture")
    try:
        _rc = main()
    except Exception as e:  # 어떤 오류도 세션을 막지 않는다 — 단 조용히 죽지 않고 로그를 남긴다
        _log_err(f"{type(e).__name__}: {e}")
        _lg("silent", rule="capture_error", detail=type(e).__name__)
        _rc = 0
    if _gl is not None:
        _gl.flush()
    sys.exit(_rc)
