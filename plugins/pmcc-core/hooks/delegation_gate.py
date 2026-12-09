#!/usr/bin/env python3
"""delegation_gate — 위임 게이트 (PreToolUse, Task/Agent/**Workflow** 매처).

검사 3종 (헌법 §3):
  ① **이슈ID 게이트**: description 에 이슈ID(`ISS-…`)/잡무 표식(`MISC-…`) 없으면 차단.
     구 시스템 준수율 76.9% 관행을 100% 결정론으로 승격 — outbox 자동 귀속의 열쇠.
  ② **미정산 브레이크** (사용자 승인 2026-08-04 · 동시 상한 3→6 확대의 조건): 미정산
     outbox run(integrated: false)이 3건 이상 쌓이면 신규 위임을 차단한다 — "저장은 기계가
     하지만 검토는 PM 몫"이라 검토 적체를 방치하면 상한 확대가 품질 저하로 이어지기 때문.
     정산(§6: 이슈에 요약+링크 기입, integrated: true 마킹)하면 즉시 풀린다.
  ③ **담당 실물 대조** (ISS-2026-08-16 · 아래 ★★): `subagent_type` 이 실재하지 않으면 차단.
     그 위임은 하네스에서 어차피 죽는데, 게이트가 안 보고 있어서 **장부에는 「위임했다」고
     남았다** — doctor 의 위임-결과 대조가 영영 안 오는 결과를 기다리게 된다.

★ Workflow 트랙 (ISS-2026-08-12-pm-pipework ③ · 실측 근거 CAND-20260806-161618)
  매처가 `Task|Agent` 뿐이라 **Workflow 도구 호출에는 이 훅이 아예 안 붙었다.** 실측:
  위임 27건 중 22건(Workflow)이 장부에 안 남음 → 그래프 "작업 중" 배지와 doctor 위임-결과
  대조가 Workflow 를 못 봤고, 이슈ID 규율·브레이크도 그 트랙에선 무법이었다.
  Workflow 의 tool_input 에는 description 칸이 없다(실측: script / scriptPath[+resumeFromRunId]).
  그래서 이슈ID 원천은 **대본 본문 또는 대본 경로**다 — 대본 meta.description·agent() label 에
  이슈ID 를 넣는 것이 workflow-delegate 스킬의 규약이므로 그 규약이 곧 게이트가 된다.

  브레이크도 Workflow 를 센다: journal 은 30일 뒤 삭제되므로 workflow_settle 로 outbox 에
  옮기지 않으면 결과가 통째로 증발한다. 유예(6시간·doctor 위임-결과 대조와 같은 값)를 넘겼는데
  그 이슈에 run 이 하나도 안 온 Workflow 위임은 **미정산으로 세고** 브레이크에 합산한다.
  유예 안쪽은 "작업 중"이지 적체가 아니므로 세지 않는다.

★★ 담당 실물 대조 (ISS-2026-08-16 · verifier 가 찾은 결함 · PM 재현 확인)
  수정 전 게이트는 `subagent_type` 을 **아예 읽지 않았다.** 오타든 퇴역한 이름이든 통과했고,
  통과했으니 ③ 장부 기록까지 남았다. 그 위임은 하네스가 `agent type '…' not found` 로 죽이므로
  결과 run 이 영영 안 오고, 장부에는 미완의 위임이 쌓인다.

  **이 검사의 최대 위험은 오차단이다** — 잘못 막으면 PM 이 아무 위임도 못 한다. 그래서 「아는
  이름」을 **네 곳에서 모으고**, 하나라도 못 읽으면 대조를 포기한다(fail-open):
    ⓐ 이 저장소 `.claude/agents/*.md`      — 편성 실물 (없거나 비면 **대조 자체를 안 한다**)
    ⓑ 집 폴더 `~/.claude/agents/*.md`      — 사용자 전역 담당
    ⓒ **켜져 있는** 플러그인의 `agents/`    — 지금은 0건이지만 켜지는 순간 오차단이 날 자리
    ⓓ `.pmcc/state/extra_agent_types.txt` — 코드를 안 고치고 푸는 문(비상구)
  내장 담당은 파일이 없으므로 목록으로 갖는다. 그 목록의 근거는 **하네스가 스스로 낸 문구**다:

      $ grep -rho "Available agents: [^\"]*" ~/.claude/projects/ | sort | uniq -c | sort -rn
        10 Available agents: claude, Explore, <전역 담당>, general-purpose, Plan, statusline-setup, <탐침 담당>
         2 Available agents: claude, claude-code-guide, Explore, <전역 담당>, general-purpose, Plan, statusline-setup

  (<탐침 담당> 은 2026-08-06 탐침이 임시로 주입한 것이고, <전역 담당> 은 내장이 아니라 ⓑ 다.)
  이름 대조는 **대소문자를 안 가린다** — `explore` 를 통과시켜도 하네스가 판정할 뿐이지만,
  막으면 그 자리에서 사고가 되기 때문이다(막는 쪽으로 틀리지 않는다).

fail-open: 페이로드 파싱 실패 등 예외 시 통과 (게이트 버그가 위임 자체를 마비시키지 않게).
"""
import datetime
import difflib
import glob
import json
import os
import re
import sys
import time

# PMCC_ROOT 는 시험 주입용 — 평소엔 이 파일 위치로 repo 루트를 잡는다(done_gate 와 같은 방식).
# 이 줄이 없어서 훅을 하위 프로세스로 띄우는 시험이 **진짜** outbox/_delegations.jsonl 에
# 「MISC-x 잡무」를 적었다(146줄 · 2026-09-07~09 · ISS-2026-09-09-test-ledger-pollution).
# 그 줄은 그래프 「작업 중」 배지·검진의 위임-결과 대조·계기판 숫자를 그대로 부풀린다.
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()

# 「외 N건」 서식은 한 곳에서만 정한다 (ISS-2026-08-14-number-desk).
sys.path.insert(0, os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
try:
    from lib import number_desk as _desk
except Exception:  # noqa: BLE001 — 게이트 본체는 남의 모듈 없이도 돈다
    _desk = None


try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001 — 장부가 없어도 이 훅 본연의 일은 그대로 돈다
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None) -> None:
    """장부에 판정을 적어 둔다 — 줄은 `__main__` 이 한 번에 쓴다 (ISS-2026-09-07)."""
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool)


def _brief(items, limit: int = 5) -> str:
    """대상 목록 한 줄 — 자르면 「외 N건」이 붙는다. 창구가 없으면 **안 자른다**."""
    if _desk is not None:
        return _desk.brief(items, limit)
    return " · ".join(str(x) for x in (items or []))


_MISFIRE_REPORT = (
    "  이 판정이 틀렸다면(오차단) 신고해 주세요 — 신고는 **통과시키지 않고 기록만** 합니다:\n"
    '    python3 "' + os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               'tools', 'guard_misfire.py') + '" --by delegation_gate --why "…"')

_ID_RE = re.compile(r"\b(?:ISS|MISC)-[A-Za-z0-9][A-Za-z0-9-]*")
_RUN_TS_RE = re.compile(r"run-(\d{8}-\d{6})")
BRAKE_THRESHOLD = 3
WORKFLOW_SETTLE_GRACE_SEC = 6 * 3600      # doctor 의 위임-결과 대조와 같은 유예
_SCRIPT_SCAN_BYTES = 200_000              # 대본 파일에서 이슈ID 를 찾을 때 읽는 상한
WORKFLOW_TOOLS = ("Workflow",)
#: 대본 **안**에서 돈 담당 호출에 정산 브리지가 붙이는 도구 이름
#: (`tools/workflow_settle.WF_AGENT_TOOL` 과 같은 문자열 · 계약 시험이 둘을 대조한다).
#: 이 줄들은 위임이 아니라 **한 위임의 내역**이다 — 재촉 산식이 세면 대본 하나가 위임
#: 여럿으로 보여 결과를 다 정산해도 재촉이 안 풀린다.
WORKFLOW_INNER_TOOL = "Workflow:agent"

# ── ③ 담당 실물 대조 ────────────────────────────────────────────────────
# 내장 담당 = 파일이 없는 담당. 아래 목록의 근거는 모듈 머리말 ★★ 의 실측 명령이다.
# **통과 방향으로만 틀릴 수 있게** 짜여 있다 — 여기에 없는 진짜 내장이 있으면 오차단이 나므로
# 관측되지 않은 이름도 몇 개 선제로 넣어 두었다(넣어서 생기는 손해는 오타 하나를 놓치는 것뿐).
BUILTIN_AGENT_TYPES = frozenset({
    # ── 실측(하네스가 낸 목록에 그대로 있었다 · 2026-08-16 수집) ──
    "claude", "claude-code-guide", "Explore", "general-purpose", "Plan", "statusline-setup",
    # ── 짐작(이 머신 기록에서는 관측 못 했다 — 통과 방향이라 안전) ──
    "output-style-setup",
})

#: 집 폴더 담당 정의 위치 (시험이 갈아 끼울 수 있게 모듈 변수로 둔다)
USER_AGENT_DIRS = [os.path.expanduser("~/.claude/agents")]

#: 오차단 비상구 — 한 줄에 이름 하나, `#` 로 시작하면 주석
EXTRA_TYPES_REL = os.path.join(".pmcc", "state", "extra_agent_types.txt")


def _agent_names_in(dirpath: str) -> set:
    """폴더 안의 `*.md` 를 담당 이름으로 읽는다 (`_` 로 시작하는 것은 담당이 아니다)."""
    names = set()
    if not dirpath:
        return names
    for p in glob.glob(os.path.join(dirpath, "*.md")):
        base = os.path.basename(p)[:-3]
        if base and not base.startswith("_"):
            names.add(base)
    return names


def _own_plugin_agent_names() -> set:
    """pmcc-core: 이 플러그인이 싣는 담당 — Claude Code 는 `<플러그인>:<이름>` 으로 부른다(앞 실험 관찰)."""
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    try:
        with open(os.path.join(here, ".claude-plugin", "plugin.json"), encoding="utf-8") as f:
            pname = str(json.load(f).get("name") or "").strip()
    except Exception:
        return set()
    return {pname + ":" + n for n in _agent_names_in(os.path.join(here, "agents"))} if pname else set()


def live_agent_names() -> set:
    """이 저장소의 편성 실물 — 차단 문구에 보여 주는 목록도 이것이다.

    pmcc-core: 프로젝트 `.claude/agents` 에 이 플러그인의 담당(앞붙이기 이름)을 더한다."""
    return _agent_names_in(os.path.join(ROOT, ".claude", "agents")) | _own_plugin_agent_names()


def plugin_agent_names() -> set:
    """**켜져 있는** 플러그인이 얹는 담당 — 지금 0건이지만 켜지는 순간이 오차단 지점이다."""
    names = set()
    try:
        enabled = {}
        for p in (os.path.expanduser("~/.claude/settings.json"),
                  os.path.join(ROOT, ".claude", "settings.json"),
                  os.path.join(ROOT, ".claude", "settings.local.json")):
            try:
                with open(p, encoding="utf-8") as f:
                    enabled.update(json.load(f).get("enabledPlugins") or {})
            except Exception:      # 설정 한 곳이 깨져도 나머지는 본다
                continue
        with open(os.path.expanduser("~/.claude/plugins/installed_plugins.json"),
                  encoding="utf-8") as f:
            installed = json.load(f).get("plugins") or {}
        for key, recs in installed.items():
            if not enabled.get(key):
                continue
            for rec in recs or []:
                found = _agent_names_in(os.path.join(rec.get("installPath", ""), "agents"))
                names |= found | {key.split("@", 1)[0] + ":" + n for n in found}  # pmcc-core: 앞붙이기 이름
    except Exception:
        pass                       # 플러그인 사정으로 위임이 막히지 않는다
    return names


def extra_agent_names() -> set:
    """비상구 파일 — 이 게이트가 틀렸을 때 **코드를 안 고치고** 푸는 문."""
    names = set()
    try:
        with open(os.path.join(ROOT, EXTRA_TYPES_REL), encoding="utf-8") as f:
            for line in f:
                line = line.split("#", 1)[0].strip()
                if line:
                    names.add(line)
    except Exception:
        pass
    return names


def known_agent_types() -> set:
    names = set(BUILTIN_AGENT_TYPES) | live_agent_names() | plugin_agent_names() | extra_agent_names()
    for d in USER_AGENT_DIRS:
        names |= _agent_names_in(d)
    return names


def is_known_agent_type(name: str) -> bool:
    """부수 효과 없는 판정 — 시험과 doctor 가 이 함수를 그대로 부른다.

    두 자리에서 **모르면 통과**시킨다: 이름이 비었을 때(하네스가 기본값을 정한다)와
    편성 실물을 못 읽었을 때(대조의 근거 자체가 없다).
    """
    n = (name or "").strip()
    if not n:
        return True
    if not live_agent_names():
        return True
    known = known_agent_types()
    return n in known or n.lower() in {k.lower() for k in known}


def roster_block_message(name: str) -> str:
    """차단 문구 — **실재 목록과 가까운 이름**을 그 자리에서 보여 준다(오타 즉시 교정)."""
    live = sorted(live_agent_names())
    close = difflib.get_close_matches(name, live + sorted(BUILTIN_AGENT_TYPES), n=2, cutoff=0.6)
    lines = [
        "[위임 게이트 · 헌법 §3-0] `%s` 라는 담당은 없습니다 — 차단합니다.\n" % name,
        "그 이름으로는 하네스가 위임을 띄우지 못합니다(agent type not found). "
        "게이트가 안 막으면 실패한 위임이 장부에만 남습니다.\n",
    ]
    if close:
        lines.append("혹시 이것입니까: " + " · ".join(close) + "\n")
    lines.append("실재하는 담당(%s): %s\n" % (
        os.path.join(".claude", "agents") + "/", " · ".join(live) or "(없음)"))
    lines.append("내장 담당(파일 없이 그대로 통과): "
                 + " · ".join(sorted(BUILTIN_AGENT_TYPES)) + "\n")
    lines.append("배정은 헌법 §3-0 「도메인 매핑」 표가 정합니다. 표에도 없는 일이면 "
                 "사용자 께 담당 신설을 제안하세요.\n")
    lines.append("이 판정이 틀렸다면(내가 모르는 담당이 실재한다면) `%s` 에 이름을 한 줄 "
                 "적으면 통과합니다.\n" % EXTRA_TYPES_REL)
    return "".join(lines)


def _unintegrated_runs() -> list:
    """미정산 결과 — 산식은 창구(lib/number_desk.unsettled_runs)가 정본이다.

    이 자리가 「미정산」의 뜻을 정하던 여섯 곳 중 하나였다. 여기 것이 정본으로 뽑혔지만
    구현은 창구로 옮겼다 — 규칙이 여러 벌이면 한쪽만 고쳐진다
    (P7 · ISS-2026-08-14-foundation-audit · DEC-20260903-49).
    ★창구를 못 불러오면 **0 을 돌려주지 않고** 예외를 낸다. 부르는 쪽의 `except` 가 이 호출을
      통과시키므로 위임은 막히지 않는다 — 즉 그때 브레이크는 **판정을 못 한 것**이지
      「미정산 0건」이 아니다. 아래 stderr 한 줄이 그 사실을 남기지만, 통과(rc=0) 때 이 줄이
      화면에 뜨는지는 **확인하지 못했다**. 같은 상황을 확실히 보여 주는 자리는 검진(doctor)과
      세션 백스톱이고, 둘 다 「셀 수 없습니다 — 0건이 아닙니다」로 말한다.
    """
    if _desk is None:
        sys.stderr.write("[미정산 브레이크] 숫자 창구(lib/number_desk)를 못 불러와 "
                         "미정산을 셀 수 없습니다 — 브레이크가 이번 호출에서 판정하지 못했습니다.\n")
        raise RuntimeError("number_desk unavailable")
    return _desk.unsettled_runs(ROOT)


def _latest_runs() -> dict:
    """이슈별 마지막 run 타임스탬프 — doctor·graph 와 같은 산식."""
    out = {}
    for p in glob.glob(os.path.join(ROOT, "outbox", "*", "run-*.md")):
        iid = os.path.basename(os.path.dirname(p))
        m = _RUN_TS_RE.search(os.path.basename(p))
        if m and out.get(iid, "") < m.group(1):
            out[iid] = m.group(1)
    return out


def _workflow_runs() -> dict:
    """이슈별 **대본 결과** run 의 타임스탬프 목록 (오름차순).

    `_latest_runs()` 를 안 쓰는 이유 (known-limits 🔴 뒷문장 · 2026-08-27 교정):
    그 함수는 **아무 run 이나** 센다. 그래서 같은 일감에 부하 보고(Task 트랙)가 하나만
    나중에 도착해도 대본 미정산이 조용히 지워졌다 — 재촉이 풀린 자리에서 결과가 30일 뒤
    사라진다. 대본 정산이 만드는 파일은 언제나 `run-<ts>-workflow.md` 다(브리지 단일 출처).
    """
    out = {}
    for p in glob.glob(os.path.join(ROOT, "outbox", "*", "run-*-workflow.md")):
        m = _RUN_TS_RE.search(os.path.basename(p))
        if m:
            out.setdefault(os.path.basename(os.path.dirname(p)), []).append(m.group(1))
    for v in out.values():
        v.sort()
    return out


def _unsettled_workflows(now: datetime.datetime = None) -> list:
    """유예를 넘겼는데 결과가 안 온 Workflow 위임 (journal 30일 삭제 전 정산 압박).

    ★ **실행 단위로 짝을 맞춘다** (2026-08-27 교정): 예전에는 「그 일감에 더 늦은 run 이
      하나라도 있으면 해소」였다. 그러면 대본을 두 번 돌리고 한 번만 정산해도 재촉이
      통째로 풀렸고, 남은 한 벌은 아무도 모르게 30일 뒤 사라졌다. 지금은 위임 하나에
      결과 하나를 소비시켜 **남는 위임만** 재촉한다.
    """
    ledger = os.path.join(ROOT, "outbox", "_delegations.jsonl")
    if not os.path.exists(ledger):
        return []
    now = now or datetime.datetime.now()
    stale = {}
    with open(ledger, encoding="utf-8", errors="replace") as f:
        for line in f:
            try:    # 불량 한 줄이 집계를 멈추면 브레이크가 조용히 과소 표시된다
                rec = json.loads(line)
                ts = datetime.datetime.strptime(rec.get("ts", ""), "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            if rec.get("tool") == WORKFLOW_INNER_TOOL:
                continue                      # 대본 안의 담당 호출 — 위임이 아니라 그 내역이다
            if "resume:" in str(rec.get("description", "")):
                continue                      # 이어 돌린 것(resume) — 결과는 원래 실행 몫 하나뿐이다.
                                              # 두 번 세면 그 뒤 모든 짝이 한 칸씩 밀려, 정산이 끝난
                                              # 일감이 영원히 「미정산」으로 잡힌다(실측 2026-08-28:
                                              # ISS-2026-08-18-secondme-refine-round 위임 10 · 결과 9 —
                                              # 08-20 15:43 resume 한 줄이 원인, 실제 유실은 0건)
            if rec.get("tool") not in WORKFLOW_TOOLS and rec.get("agent_type") != "workflow":
                continue
            if (now - ts).total_seconds() < WORKFLOW_SETTLE_GRACE_SEC:
                continue                      # 아직 도는 중일 수 있다 — 적체가 아니다
            iid = rec.get("issue_id") or ""
            if not iid:
                continue
            stale.setdefault(iid, []).append(ts)

    runs = _workflow_runs()
    out = []
    for iid, times in stale.items():
        free = list(runs.get(iid, []))        # 아직 어느 위임에도 안 붙은 결과
        for ts in sorted(times):
            key = ts.strftime("%Y%m%d-%H%M%S")
            hit = next((i for i, r in enumerate(free) if r >= key), None)
            if hit is None:
                out.append("%s(%s)" % (iid, ts.strftime("%Y-%m-%d %H:%M")))
            else:
                free.pop(hit)                 # 이 결과는 이 위임 것으로 소진
    return out


def _read_head(path: str) -> str:
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(_SCRIPT_SCAN_BYTES)
    except OSError:
        return ""


def _sources(tool_name: str, tool_input: dict) -> list:
    """이슈ID 를 찾을 문자열들 — 도구마다 원천이 다르다(Workflow 엔 description 이 없다)."""
    if tool_name in WORKFLOW_TOOLS:
        script_path = str(tool_input.get("scriptPath", "") or "")
        return [str(tool_input.get("script", "") or ""),
                script_path,
                _read_head(script_path) if script_path else ""]
    return [str(tool_input.get("description", "") or ""),
            str(tool_input.get("prompt", "") or "")]


def _describe(tool_name: str, tool_input: dict) -> str:
    """장부에 남길 한 줄 — Workflow 는 description 이 없으므로 대본 출처를 적는다."""
    if tool_name in WORKFLOW_TOOLS:
        path = str(tool_input.get("scriptPath", "") or "")
        resume = str(tool_input.get("resumeFromRunId", "") or "")
        head = os.path.basename(path) if path else "inline script"
        return ("workflow:%s%s" % (head, (" resume:" + resume) if resume else ""))[:200]
    return str(tool_input.get("description", "") or "")[:200]


def main() -> int:
    try:
        data = json.loads(sys.stdin.read() or "{}")
        tool_name = str(data.get("tool_name", "") or "")
        tool_input = data.get("tool_input", {}) or {}
        if not isinstance(tool_input, dict):
            return 0
        sources = _sources(tool_name, tool_input)
        _lg(session=str(data.get("session_id", "") or ""), tool=tool_name)
    except Exception:
        return 0

    # ① 이슈ID 게이트
    match = None
    for s in sources:
        match = _ID_RE.search(s)
        if match:
            break
    if not match:
        if tool_name in WORKFLOW_TOOLS:
            sys.stderr.write(
                "[위임 게이트 · 헌법 §3] Workflow 대본에 이슈ID가 없습니다 — 차단합니다.\n"
                "교정: 대본의 `export const meta = { description: '<이슈ID> …' }` 와 agent() label 에\n"
                "이슈ID를 넣으세요 (workflow-delegate 스킬 규약). 예: 'ISS-2026-08-04-voc-mail 조사'.\n"
                "(이 ID로 journal→outbox 정산·그래프 작업중 배지·미정산 브레이크가 함께 붙습니다.)\n")
        else:
            sys.stderr.write(
                "[위임 게이트 · 헌법 §3] 위임 description 에 이슈ID가 없습니다 — 차단합니다.\n"
                "교정: description 을 '<이슈ID> <요지>' 형식으로. 예: 'ISS-2026-08-04-voc-mail 카피 3안'.\n"
                "이슈가 아닌 잡무면 'MISC-<주제>' 접두를 쓰세요. 예: 'MISC-web-research 경쟁사 가격 조회'.\n"
                "(이 ID로 서브에이전트 결과가 outbox/<ID>/ 에 자동 귀속됩니다 — 없으면 결과가 미아가 됩니다.)\n")
        sys.stderr.write(_MISFIRE_REPORT + "\n")
        _lg("block", rule="no_issue_id")
        return 2

    # ② 담당 실물 대조 — 브레이크보다 **먼저** 본다.
    #    이유: 이름이 틀린 위임은 정산을 다 해도 여전히 못 뜬다. 브레이크 문구가 먼저 뜨면
    #    PM 이 정산부터 하고 나서야 오타를 만난다(왕복 두 번). 판정 함수가 예외를 내면
    #    통과시킨다 — 대조는 보조 장치이고, 그것 때문에 위임이 마비되면 안 된다.
    if tool_name not in WORKFLOW_TOOLS:
        agent_type = str(tool_input.get("subagent_type", "") or "").strip()
        try:
            unknown = not is_known_agent_type(agent_type)
        except Exception:
            unknown = False
        if unknown:
            sys.stderr.write(roster_block_message(agent_type))
            sys.stderr.write(_MISFIRE_REPORT + "\n")
            _lg("block", rule="unknown_agent_type", detail=agent_type)
            return 2

    # ③ 미정산 브레이크 — outbox 미통합 run + 유예 넘긴 미정산 Workflow
    try:
        backlog = _unintegrated_runs()
        wf_backlog = _unsettled_workflows()
    except Exception:
        return 0  # 브레이크 자체 오류는 위임을 막지 않는다
    if len(backlog) + len(wf_backlog) >= BRAKE_THRESHOLD:
        sys.stderr.write(
            "[미정산 브레이크 · 헌법 §3] 미정산 %d건(outbox run %d · Workflow %d) — "
            "신규 위임을 보류합니다.\n"
            % (len(backlog) + len(wf_backlog), len(backlog), len(wf_backlog)))
        if backlog:
            sys.stderr.write(
                "먼저 정산(§6)하세요: 각 run 을 검토해 이슈 결과에 요약+링크 기입 후 frontmatter\n"
                "integrated: true 로 마킹하면 브레이크가 즉시 풀립니다.\n"
                "대상: " + _brief(backlog, 6) + "\n")
        if wf_backlog:
            sys.stderr.write(
                "Workflow 는 journal 이 30일 뒤 삭제됩니다 — 먼저 정산하세요:\n"
                "  (대본 정산 도구 workflow_settle 은 pmcc-core 에 없다 — 대본 결과를 이슈 outbox 에 직접 옮긴다)\n"
                "대상: " + _brief(wf_backlog, 6) + "\n")
        sys.stderr.write(_MISFIRE_REPORT + "\n")
        _lg("block", rule="unsettled_brake",
            detail="미정산 %d건" % (len(backlog) + len(wf_backlog)))
        return 2

    # ④ 위임 장부 기록 (통과 시) — 그래프 탭 "공 위치" 오버레이의 연료 (사용자 제안 2026-08-04).
    #    위임 시각이 여기 남고, 종료 시각은 outbox run 이 남는다 → 그 사이 = "에이전트 작업 중".
    try:
        rec = {
            "ts": time.strftime("%Y-%m-%d %H:%M:%S"),
            "issue_id": match.group(0),
            "description": _describe(tool_name, tool_input),
            "agent_type": ("workflow" if tool_name in WORKFLOW_TOOLS
                           else str(tool_input.get("subagent_type", "") or "")),
            "tool": tool_name,
        }
        os.makedirs(os.path.join(ROOT, "outbox"), exist_ok=True)
        with open(os.path.join(ROOT, "outbox", "_delegations.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        _lg("pass", rule="delegated", detail=rec["issue_id"])
    except Exception:
        pass  # 장부 기록 실패가 위임을 막지 않는다
    return 0


if __name__ == "__main__":
    if _gl is not None:
        _gl.start("delegation_gate")
    try:
        _rc = main()
    except Exception:  # noqa: BLE001 — 게이트 사고가 위임을 마비시키지 않게
        _rc = 0
    if _gl is not None:
        _gl.flush()
    sys.exit(_rc)
