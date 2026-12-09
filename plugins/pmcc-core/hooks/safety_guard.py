#!/usr/bin/env python3
"""PreToolUse 안전 가드 훅 — 파괴적 명령·보호 영역 쓰기를 결정론적으로 차단.

구 ProjectManager safety_guard(검증본) 이식 + PMCC 보호 영역 확장:
  ① 파괴적 git·rm : git reset --hard · force-push · rm -rf(홈·repo·vault 급 대상)
  ② 보호 영역 쓰기 : vault raw/ (원본 보존) · 구 ProjectManager (현역 시스템 — 헌법 §10)
                     · PMCC/_migration/ (구 시스템 백업 유일본) · second-me/raw/ (사용자 개인 발화)
     — Write/Edit 대상 또는 Bash 리다이렉트·변형 명령이 겨냥하면 차단. 읽기는 전부 허용.
  ③ 구역별 차등 보호 (ISS-2026-08-12-safety-hardening) — **전면 차단이 답이 아닌 곳**:
     · issues/candidates/  = 파일 삭제·이동 차단. 처분(승격/기각 = status 수정)은 Edit/Write 라
       그대로 통과한다 — 헌법 §5 는 '기각 → status: rejected + 사유 1줄, 삭제 금지'다.
       근거 실사고: 파생 후보 63건 조용한 유실(2026-08-06)
       ★ 개정 (PM 재검증 2026-08-13): 처음엔 '3건 이상 = 대량'으로 세었으나, 계수기는
         **파서가 알아본 대상만** 세므로 생략기호·중괄호 확장·변수 경유로 임계를 밑돌아
         통과했다(실측). 계수는 폐기하고 '구역에 닿으면 차단'으로 단순화했다.
     · .claude/agents/ · .claude/skills/ = 삭제·이동만 차단(편집·신규 작성은 통과)
     · (pmcc-core: 소유자 회사 전용 원장 폴더 보호 한 줄은 공개본에서 뺐다. 팀원 맥에는 없는 자리다)
  ④ 커밋 전 검사 우회 차단 (ISS-2026-08-13-repo-safety ②) — `git commit --no-verify|-n`,
     `git -c core.hooksPath=… commit`. 열쇠·개인정보 검사 본체는 git 의 pre-commit 훅이
     한다(인덱스가 확정된 뒤라야 '무엇이 커밋될지'를 볼 수 있다 — PreToolUse 는 그 전이다).
     여기서는 그 게이트를 한 글자로 끄는 문만 막는다.
     ★ 같은 절에 **몰아넣기 커밋 방지턱**을 더했다 (2026-08-19 · ISS-2026-08-14-foundation-audit P10):
       `git add -A|--all|.` 는 차단한다 — 헌법 「안전 가드」의 *커밋은 명시 파일 지정으로만* 이
       글로만 있고 코드가 안 막던 자리다(실사고 a156da7·8b04f54). 미리보기(`--dry-run`·`-n`)와
       경로를 적은 `git add <경로>` 는 그대로 통과한다. 못 막는 형태는 `_add_sweep_token` 위 주석.
       ★ 2차 반증(같은 날)이 **git 표준 표기 6종**이 그대로 뚫리는 것을 실사격으로 찾아내
         뒤이어 막았다: `:/` · `:(top)` · `--al`/`--a` · `"*"` · `./.` · `:`(빈 매직).
         전부 임시 저장소에서 전량 스테이징을 확인하고 넣었다 — 판정은 `_is_whole_tree_pathspec`
         (경로지정자)과 `_long_opt_prefix`(긴 옵션 축약)가 한다.
       ★ 2026-08-27 에 **남은 여섯 형태**를 마저 막았다(`_check_stage_sweep`):
         `git commit -a` · `git add -u`(경로 없음) · 저장소 뿌리를 경로로 지정 · 별표 부분 지정 ·
         제외만 적기 · `--pathspec-from-file`. `git commit --only <경로>` 는 그대로 통과한다.
  ⑤ **사유를 적으면 통과하는 문** (2026-08-16 — 헌법이 금지하는데 코드가 안 막던 세 구멍):
     헌법에만 적혀 있고 코드가 안 막던 셋을 막되, **하드 차단이 아니라 사유 통로**를 둔다
     (선례: `PMCC_COMMIT_SCAN_ACK="사유" git commit`). 사유는 흔적으로 남는다
     (`.pmcc/state/guard_acks.jsonl` · 경로는 PMCC_GUARD_ACK_LOG 로 주입 가능).
       · 창고(vault) 쓰기      = `PMCC_VAULT_ACK`  — 헌법 §6-1 "쓰기는 PM 만, 사용자 승인 후"
         ★ 단 `raw/` 는 사유로도 안 열린다(위 ② 하드 차단이 먼저 판정한다)
       · `git push`            = `PMCC_PUSH_ACK`   — PMCC git 은 로컬 전용, push 는 사용자 승인
         ★ force-push 는 원격 이력을 덮는 파괴적 명령이라 사유로도 안 열린다(①이 먼저 판정)
       · git 경유 **변경 버리기** = `PMCC_DISCARD_ACK` (2026-08-27) — `git stash`(-u 포함) ·
         경로를 적은 `git checkout` · `git restore`(작업 트리) · `git apply` · `git switch -f`
         ★ 읽기·가지 이동·`git restore --staged`·`git apply --check` 는 사유 없이 통과한다
       · 헌법·담당 정의 통째 덮어쓰기 = `PMCC_CANON_ACK` — CLAUDE.md · .claude/agents/*.md
         ★ **Edit(부분 수정)·이어붙이기(>>)·새 파일 만들기는 통과**한다. 한 줄 고치기까지
           막으면 아무 일도 못 한다 — 여기서 막는 것은 '삭제와 같은 효과'인 통째 교체뿐이다
     사유 전달 두 갈래: ⓐ 훅 프로세스 환경변수(세션 시작 때 열어두는 문)
                        ⓑ Bash 명령 안의 대입 토큰 `PMCC_VAULT_ACK="사유" cp …`
     ★ 이 문은 **인가 장치가 아니라 속도 방지턱 + 기록**이다. 훅은 누가 그 사유를 적었는지
       알 수 없다 — 무심결의 실행을 멈추고, 한 일을 남기는 것이 목적이다.
     ★ 사유는 **대입 자리**에 있을 때만 인정한다 (2026-08-17) — 주석이나 `echo` 문자열 안에
       적어도 열렸던 것이 실측 결함이다. 그 자리에 적으면 셸이 환경변수를 안 만든다.
  ⑥ **한 겹 감싼 명령을 풀어서 다시 본다** (2026-08-17 · 2차 반증 「깨짐 1」의 처방):
     `bash -c "…"` 한 겹이면 위 ①~⑤ 가 **통째로 꺼졌다**(창고 원본 삭제·구 시스템 수정·
     강제 push·reset --hard·커밋 검사 끄기가 전부 통과 — 실측). 감싼 문자열이 shlex 에게
     토큰 하나라 그 안이 한 번도 안 읽혔기 때문이다. 지금은 `bash/sh/zsh -c` · `eval` 의
     안쪽을 꺼내 같은 검사에 태우고, `cd <폴더> &&` 는 **기준 폴더를 따라간다**.
     `cmd; cmd` 처럼 붙은 세미콜론도 뗀다(shlex 가 앞 토큰에 붙여 놔서 뒤쪽이 안 읽혔다).
  ⑦ **경로 판정은 대소문자를 안 가린다** (2026-08-17 · 맥 파일시스템 실측):
     `/…/pmcc` 와 `/…/PMCC` 는 같은 폴더다(아이노드 동일). 철자만 바꾸면 보호 경로가
     전부 빠져나갔다. `os.path.normcase` 는 POSIX 에서 아무 일도 안 하므로(실측)
     **파일시스템에 직접 물어** 접는다(`_fs_ignores_case`).

★ 이 장치의 한계 (헌법 안전 가드 절 · 사용자 확정 2026-08-17):
  **무심결의 실행을 멈추는 방지턱이지, 작정한 우회를 막는 자물쇠가 아니다.**
  못 막는 형태는 `_inner_commands` 위 주석에 이름으로 적어 두었고(python -c · 스크립트 파일 ·
  셸 함수 · 변수/명령 치환), `tests/test_guard_gaps.py::KnownGapsDocumented` 가 그것을
  **시험으로** 못 박는다 — 나중에 막히면 그 시험이 빨개져서 주석을 고치게 된다.
  막았다고 믿는 것이 안 막는 것보다 비싸다.

exit 2 = 도구 호출 차단 + stderr 를 모델에 전달. 정상 명령엔 침묵(exit 0).
실패 모드 = fail-open (훅 버그가 모든 작업을 마비시키지 않게) — 단 shlex 실패 시엔
raw 문자열 정규식 폴백으로 한 번 더 검사한다. 표준 라이브러리만 사용.
"""
from __future__ import annotations

import json
import os
import re
import shlex
import sys
import time
from pathlib import Path

# pmcc-core: 이 파일은 플러그인 폴더에 있다 — 부품(lib)은 플러그인 뿌리에서, 보호 대상은 PM 폴더 뿌리에서.
_PLUGIN_ROOT = Path(__file__).resolve().parents[1]
_REPO_ROOT = Path(os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()).resolve()
_OLD_PM = "/nonexistent/pmcc-core/old-system"  # pmcc-core: 소유자 맥의 옛 시스템 경로 — 규칙은 두고 대상은 없는 자리

# 발화 장부 — **판정에는 관여하지 않는다.** 못 불러와도 이 훅은 그대로 돈다
# (ISS-2026-09-07: 지금까지 이 가드는 「사유로 통과한 것」만 적고 막은 것은 안 적었다).
if str(_PLUGIN_ROOT) not in sys.path:
    sys.path.insert(0, str(_PLUGIN_ROOT))
# pmcc-core: PM 폴더 설정(.pmcc/config.json) — 골라 쓰기 부품 켜고 끄기·창고 위치
try:
    from lib import pm_config as _pmc
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 기본값(전부 켬)으로 돈다
    _pmc = None
try:
    from lib import guard_ledger as _gl
except Exception:  # noqa: BLE001 — 기록 계층이 없어도 안전 판정은 그대로다
    _gl = None


def _lg(kind=None, rule=None, detail=None, session=None, tool=None, target=None) -> None:
    """장부에 판정을 적어 둔다(줄은 `__main__` 이 한 번에 쓴다). 실패해도 조용하다."""
    if _gl is not None:
        _gl.note(kind, rule=rule, detail=detail, session=session, tool=tool,
                 target=target)


def _ledger_zones() -> list:
    """장부에 남길 **구역 이름표** — 어디가 창고이고 어디가 구 시스템인지는 이 훅이 안다.

    장부 모듈은 이 지식을 안 갖는다(두 곳에 두면 갈라진다). 이름표만 넘겨서, 집 아래
    절대경로가 장부에 그대로 적히는 일이 없게 한다.

    ★ 이름 앞에 `_ledger_` 를 붙인 이유: 이 파일에는 이미 **다른 뜻의 `_zones()`**
      (보호 구역 판정 표)가 있다. 처음에 같은 이름으로 넣었더니 뒤에 오는 정의가
      조용히 이겨서 대상이 통째로 안 좁혀졌다 — 계약 시험이 잡았다(2026-09-07).
    """
    return [(_vault_root(), "<지식 창고>"), (_OLD_PM, "<구 시스템>"),
            (os.path.join(os.path.expanduser("~"), ".claude"), "<도구 설정>")]


def _lg_target(tool_name: str, tool_input) -> str:
    """장부에 남길 좁은 대상. **명령 인자 원문은 절대 안 넘긴다.**

    반증 2026-09-07 축 3: 1차 판본은 판정 사유에 명령이 통째로 실려 차단 239줄 중 168줄에
    명령 조각이 남았다. 이제 사유는 장부가 훑고(`safe_detail`), **무엇을 막았나**는 여기서
    좁힌 값으로만 남긴다 — 저장소 안이면 상대경로, 밖이면 구역 이름표.
    """
    if _gl is None or not isinstance(tool_input, dict):
        return ""
    try:
        if tool_name == "Bash":
            return _gl.safe_command(tool_input.get("command") or "", zones=_ledger_zones())
        for key in ("file_path", "notebook_path", "path"):
            val = tool_input.get(key)
            if val:
                return _gl.safe_target(str(val), zones=_ledger_zones())
    except Exception:  # noqa: BLE001 — 기록 보조가 판정을 죽이지 않는다
        return ""
    return ""


def _vault_root() -> str:
    """창고(지식 노트 폴더) 위치. PM 폴더 설정(.pmcc/config.json 의 vault_root) > env PMCC_VAULT_ROOT > 없는 자리.

    pmcc-core: 원본은 소유자 설정 파일과 소유자 창고 기본 경로를 읽었다. 공유본은 팀원이 설치 때
    (/pmcc-core:setup) 알려 준 자리를 지킨다 — 비워 두면 창고 보호는 꺼진다(자가진단이 「주의」로 알린다).
    """
    if _pmc is not None:
        try:
            v = _pmc.vault_root(str(_REPO_ROOT))
        except Exception:  # noqa: BLE001
            v = ""
        if v:
            return v
    env = os.environ.get("PMCC_VAULT_ROOT", "").strip()
    if env:
        return os.path.expanduser(env)
    return "/nonexistent/pmcc-core/vault"


def _norm(path: str) -> str:
    return os.path.normpath(os.path.realpath(os.path.abspath(os.path.expanduser(path))))


def _resolve(target: str, cwd: str) -> str:
    t = os.path.expanduser(os.path.expandvars(target))
    if not os.path.isabs(t):
        t = os.path.join(cwd or os.getcwd(), t)
    return _norm(t)


# ── 대소문자 (맥 파일시스템 · 실측 2026-08-17) ────────────────────────────────
# `…/pmcc` 와 `…/PMCC` 는 맥에서 **같은 폴더**다(아이노드 동일).
# 그런데 아래 비교가 대소문자를 가리는 문자열 비교라, 철자만 바꾸면 보호 경로가 전부
# 빠져나갔다(3차 검증에서 실측). 고칠 때 두 함수는 도움이 안 된다 —
#   os.path.normcase('/a/B') == '/a/B'   ← POSIX 에서는 아무것도 안 한다
#   os.path.realpath('/…/pmcc')          ← 맥에서 철자를 바로잡지 않는다
# 그래서 **파일시스템에 직접 물어서**(실측) 접을지 말지 정한다. 대소문자를 가리는
# 파일시스템에서 접으면 그쪽이 오차단이 되므로, 짐작하지 않는다.
_CASE_INSENSITIVE_FS: bool | None = None


def _fs_ignores_case() -> bool:
    global _CASE_INSENSITIVE_FS
    if _CASE_INSENSITIVE_FS is None:
        _CASE_INSENSITIVE_FS = False
        try:
            probe = str(_REPO_ROOT)
            swapped = probe.swapcase()
            if swapped != probe and os.path.exists(swapped):
                _CASE_INSENSITIVE_FS = os.path.samefile(probe, swapped)
        except OSError:
            _CASE_INSENSITIVE_FS = False
    return _CASE_INSENSITIVE_FS


def _fold(path: str) -> str:
    """비교용 표기. **판정에만** 쓰고 사람에게 보이는 문구에는 원문을 그대로 쓴다."""
    return path.casefold() if _fs_ignores_case() else path


def _under(path_abs: str, root_abs: str) -> bool:
    p, r = _fold(path_abs), _fold(root_abs)
    if p == r:
        return True
    return p.startswith(r.rstrip(os.sep) + os.sep)


def _protected_dirs() -> list[tuple[str, str]]:
    """(정규화 경로, 차단 사유) — 쓰기 금지 보호 영역."""
    return [
        (_norm(os.path.join(_vault_root(), "raw")),
         "vault 의 raw/ 는 절대 수정 금지 영역입니다(원본 보존 계층 — 참조 read 만)."),
        (_norm(_OLD_PM),
         "구 ProjectManager 는 현역 시스템입니다 — PMCC 세션에서 수정 금지(헌법 §10). 읽기·복사만 허용."),
        (str(_REPO_ROOT / "_migration"),
         "_migration/ 은 구 시스템 백업의 유일본입니다 — 수정 금지(헌법 §10). 읽기만 허용."),
        (str(_REPO_ROOT / "second-me" / "raw"),
         "second-me/raw/ 는 사용자 발화 원문(개인정보·0600·git 비추적)입니다 — 쓰기·삭제 금지, "
         "포착 데몬만 적재합니다. 읽기는 허용."),
    ]


# ─── 구역별 차등 보호 (전면 차단이 아니라 '파괴만' 차단) ─────────────────────
_ZONE_NO_DELETE = "no_delete"            # 삭제·이동 금지 (편집은 허용)
_ZONE_NO_DESTRUCTIVE = "no_destructive"  # 삭제·이동·전체 덮어쓰기 금지 (갱신·추가는 허용)

# `find … -exec rm` · `… | xargs rm` 처럼 **대상 토큰이 없는 자리**에서 "삭제하는 명령인가"만
# 물을 때 쓴다. 구역 판정의 대상 뽑기는 `_mutation_targets` 가 한다(판정자는 하나다).
_DESTROY_CMDS = {"rm", "rmdir", "mv", "shred", "unlink", "truncate", "dd"}

# 구역 경로가 토큰 안에 문자 그대로 보이면, 경로 해석이 실패해도 삭제로 본다(2차 방어 — _marker_re).


def _zones() -> list[tuple[str, str, str, str]]:
    """(정규화 루트, 모드, 차단 사유, 경로 표식).

    표식 = 경로 해석이 빗나갔을 때 토큰에서 문자 그대로 찾을 문자열(2차 방어).
    second-me/raw 는 _protected_dirs(쓰기 전면 차단)에도 있지만 여기에도 둔다 —
    저쪽은 '쓰기'를, 이쪽은 '삭제 표기 우회'를 담당한다(역할이 다르다).
    """
    return [
        (str(_REPO_ROOT / "issues" / "candidates"), _ZONE_NO_DELETE,
         "issues/candidates/ 의 파일 삭제·이동은 금지입니다 — 후보 처분은 status 수정(승격/기각)이지 "
         "파일 삭제가 아닙니다(헌법 §5: '기각 → status: rejected + 사유 1줄, 삭제 금지'). "
         "status 수정(Edit/Write)은 그대로 통과합니다. 실제 삭제가 필요하면 사용자 승인이 먼저입니다. "
         "(근거: 파생 후보 63건 조용한 유실 2026-08-06)", "issues/candidates"),
        (str(_REPO_ROOT / ".claude" / "agents"), _ZONE_NO_DELETE,
         ".claude/agents/ 는 에이전트 정의 원본입니다 — 삭제·이동 금지(편집·신규 작성은 허용). "
         "제거가 필요하면 사용자 승인이 먼저입니다.", ".claude/agents"),
        (str(_REPO_ROOT / ".claude" / "skills"), _ZONE_NO_DELETE,
         ".claude/skills/ 는 절차 정본입니다 — 삭제·이동 금지(편집·신규 작성은 허용). "
         "제거가 필요하면 사용자 승인이 먼저입니다.", ".claude/skills"),
        (str(_REPO_ROOT / "second-me" / "raw"), _ZONE_NO_DELETE,
         "second-me/raw/ 는 사용자 발화 원문(개인정보·0600·git 비추적)입니다 — 삭제·이동 금지. "
         "포착 데몬만 적재하고, 읽기는 허용합니다.", "second-me/raw"),
        # pmcc-core: 소유자 회사 전용 원장 폴더 보호 한 줄은 공개본에서 뺐다(팀원 맥에는 없는 자리)
    ]


def _target_info(tgt: str, cwd: str) -> tuple[str, str, bool]:
    """(글롭 포함 그대로 해석한 절대경로, 글롭 앞까지 자른 절대경로, 글롭 여부).

    따옴표·백틱은 떼고 본다 — shlex 를 통과한 뒤에도 `` `ls issues/candidates` `` 처럼
    치환 문법의 잔재가 토큰에 붙어 경로 해석을 어긋나게 한다(PM 재검증 2026-08-13).
    """
    raw = str(tgt).strip("`'\"").rstrip("/")
    has_glob = any(ch in raw for ch in "*?[{")
    literal = _resolve(raw or "/", cwd)
    if has_glob:
        head = re.split(r"[*?\[{]", raw, 1)[0].rstrip("/") or "/"
        prefix = _resolve(head, cwd)
    else:
        prefix = literal
    return literal, prefix, has_glob


def _marker_re(marker: str):
    """구역 표식용 정규식 — 경계(^ 또는 /)를 요구해 'backup-of-issues/candidates-x' 오탐 차단.

    대소문자를 안 가리는 파일시스템에서는 표식도 안 가린다(`.claude/AGENTS` 가 같은 폴더다).
    """
    flags = re.I if _fs_ignores_case() else 0
    return re.compile("(?:^|/)" + re.escape(marker) + "(?:/|$|[^A-Za-z0-9_.-])", flags)


def _zone_verdict(targets: list[str], cwd: str, zones: list,
                  delete: bool = False, overwrite: bool = False) -> str | None:
    """대상 목록이 구역 규칙을 위반하는지 판정. 위반이면 사유 문자열.

    ★ 여기에 '몇 건 이상이면' 같은 계수는 두지 않는다 (PM 재검증 2026-08-13).
      계수기는 **파서가 알아본 대상만** 셀 수 있어서 생략기호·중괄호 확장·변수 경유로
      얼마든지 임계를 밑돌 수 있었다 — 한 건이라도 구역에 닿으면 그것으로 판정한다.
    """
    for root, mode, reason, marker in zones:
        inside, covers_root = [], False
        mre = _marker_re(marker)
        for t in targets:
            literal, prefix, _has_glob = _target_info(t, cwd)
            if _under(root, prefix):     # 대상이 구역 자체이거나 그 상위 경로 = 구역 전체를 덮는다
                covers_root = True
            elif _under(literal, root):  # 구역 안의 개별 대상
                inside.append(t)
            elif delete and mre.search(str(t)):
                # 경로 해석은 빗나갔지만 토큰에 구역 경로가 그대로 보인다 → 보수적으로 구역 안으로 본다
                inside.append(t)
        if not inside and not covers_root:
            continue
        if delete and mode in (_ZONE_NO_DELETE, _ZONE_NO_DESTRUCTIVE):
            return f"[안전 가드] '{(inside or [root])[0]}' 삭제·이동을 차단합니다 — {reason}"
        if overwrite and mode == _ZONE_NO_DESTRUCTIVE:
            for t in inside:
                literal, _, has_glob = _target_info(t, cwd)
                if has_glob or os.path.isfile(literal):
                    return f"[안전 가드] '{t}' 전체 덮어쓰기를 차단합니다 — {reason}"
    return None


# ─── 「이 판정이 틀렸다」 신고 통로 (ISS-2026-09-07-guard-activity-ledger) ────
# 왜 있나 (실측): 오차단이 나면 담당이 **창고 승인 사유를 지어 붙여** 지나갔다.
#   `state/guard_acks.jsonl` 98줄 중 8줄(45~52행)이 「창고를 만졌다」는 기록인데
#   실제로는 창고와 무관한 오차단이었다(대부분 `{` 토큰을 창고 경로로 오인).
#   안전장치가 만든 기록이 안전장치의 근거를 오염시켰다 — 거짓말할 필요를 없앤다.
# ★ **판정은 안 바뀐다**: 이 통로가 여는 문은 이미 ACK 로 열려 있던 문뿐이고,
#   갈래를 반드시 적게 해 **한 열쇠가 문 여럿을 열지 못하게** 했다(ACK 와 같은 넓이).
_MISFIRE_REPORT = (
    "  이 판정이 틀렸다면(오차단) 신고해 주세요 — 신고는 **통과시키지 않고 기록만** 합니다:\n"
    '    python3 command-center/tools/guard_misfire.py --why "실제로 무엇을 하려 했는지"')
# ★ 아래 안내는 **사유로 열리는 문이 있는 차단에만** 붙인다.
#   1차 판본은 모든 차단에 붙였고, 그래서 `git reset --hard` 처럼 **사용자 사전 승인**이라
#   실제로는 어떤 갈래로도 안 열리는 자리에까지 「이렇게 하면 지나갈 수 있다」고 알렸다.
#   틀린 안내인 데다 우회 열쇠 다섯 개의 이름을 그 자리에서 알려 주는 셈이었다
#   (반증 2026-09-07 · 축 4 부분 판정).
_MISFIRE_DOOR = (
    '  사유로 통과하는 문이라, PMCC_GUARD_MISFIRE="<갈래>: 사유" 로도 지나갈 수\n'
    "  있습니다 — 그러면 승인 기록이 아니라 오차단 신고로 따로 적힙니다\n"
    "  (갈래: vault · push · canon · safety · discard).")


def _has_ack_door(reason: str) -> bool:
    """이 차단에 **사유로 열리는 문이 있나** — 판정 문구가 그 문의 이름을 대는가로 본다.

    문이 있는 차단은 예외 없이 `PMCC_*_ACK="사유"` 안내를 문구에 담는다(`_ack_areas`·
    `_check_push`·`_DISCARD_HINT`). 하드 차단은 안 담는다 — 열 수 없어서다.
    별도 인자를 심는 대신 문구를 보는 이유: `_analyze()` 는 **문자열 하나**를 돌려주는
    계약이고, 그 계약을 바꾸면 판정 경로 전체를 건드리게 된다(이 수리의 합격선은 「판정
    불변」이다). `PMCC_COMMIT_SCAN_ACK` 은 이 다섯에 안 들어가 여기 안 걸린다 — 맞다,
    그 문은 오차단 신고로 안 열린다.
    """
    return any(name in reason for name in _ACK_SCOPE)


def _block(reason: str) -> None:
    tail = _MISFIRE_REPORT + ("\n" + _MISFIRE_DOOR if _has_ack_door(reason) else "")
    sys.stderr.write(reason + "\n" + tail + "\n")
    sys.exit(2)


# ─── 셸 문법 낱말 (ACK 판정과 파괴적 명령 판정이 함께 쓴다) ──────────────────
# ★ `"\n"` 은 2026-08-17 3차 반증 전까지 **죽은 코드**였다: shlex 는 공백만 보고 자르므로
#   줄바꿈 토큰을 아예 만들지 않는다. 그래서 여러 줄 명령이 세그먼트 하나로 뭉쳤고
#   둘째 줄부터 판정이 통째로 꺼졌다. 지금은 `_split_statements` 가 이 토큰을 만든다 —
#   목록에서 지우는 대신 **만드는 쪽을 고쳤다**(지웠으면 줄바꿈을 영영 안 봤을 것이다).
# ★ `{`·`}` 는 2026-09-03(마지막 재검증)에 넣었다: `{ rm -rf ~; }` 의 명령 이름이 `{` 라
#   어떤 규칙에도 안 걸렸다(실측 rc=0). 셸 문법상 그룹 중괄호는 **낱말 하나**여야 하므로
#   (`{rm` 은 셸도 명령 이름으로 읽는다) 토큰이 정확히 `{`·`}` 일 때만 여기 걸린다 —
#   `find … -exec rm {} \;` 의 `{}` · `xargs -I{}` 는 다른 토큰이라 영향이 없다.
_SHELL_OPS = {"&&", "||", ";", "|", "&", "(", ")", "{", "}", "|&", ";;", "\n"}
_WRAPPERS = {"sudo", "command", "env", "nohup", "time", "nice", "builtin", "exec", "then", "do",
             # ★ 2026-09-03 4차 반증: 이름이 목록에 없는 감싸는 말은 **훅을 통째로 껐다.**
             #   `timeout 5 rm -rf ~` · `timeout 5 git reset --hard` · `timeout 5 git push` ·
             #   `gtimeout 5 rm …` · `stdbuf -oL rm …` 이 전부 통과했다(실측 rc=0).
             #   2026-08-17 에 봉합한 `nice -n` 과 **같은 실패 모드**이고, 셋 다 이 맥에 깔려 있다.
             #   ★ 2026-09-03 재검증: 같은 축의 `gstdbuf`(homebrew coreutils)가 빠져 있었다 —
             #   `gtimeout` 은 넣고 `gstdbuf` 는 안 넣어서 `gstdbuf -oL rm -rf ~` 가 통과했다.
             "timeout", "gtimeout", "stdbuf", "gstdbuf",
             # ★ 2026-09-30 반증 X1 (ISS-2026-09-30-jest-self-replication-guard): **셸 예약어**가
             #   명령 이름으로 읽혀 뒤의 명령이 통째로 안 보였다 — `if rm -rf ~; then :; fi` ·
             #   `else rm -rf ~` · `! rm -rf ~` · `while/until rm …` 전부 rc=0(실측). `then`·`do` 는
             #   예전부터 여기 있었고 나머지가 빠져 있었다. 예약어는 옵션을 안 받으므로 옵션 건너뛰기가
             #   손댈 것이 없다(`if [ -f x ]` 의 `[` 는 명령 이름으로 그대로 남는다).
             "if", "elif", "else", "while", "until", "!",
             # ★ 같은 반증: 이 맥에 깔린 감싸는 말 셋(caffeinate·arch·script — 실측 `which`)과
             #   watch(procps). 긴 시험 때 잠들지 말라고 `caffeinate -i` 를 붙인 실사용이 7일 2건이다.
             "caffeinate", "arch", "script", "watch"}

# 감싸는 말이 옵션 **뒤에 위치 인자**를 더 받는 경우 — 그만큼 더 건너뛴다.
# `timeout [옵션…] DURATION 명령 …` 의 DURATION 이 그것이다. 옵션만 건너뛰면 명령 이름이
# `5` 가 되고, 그 순간 `-n` 사고와 똑같이 이 파일의 판정이 전부 무력해진다.
# `script [옵션…] <기록파일> 명령 …`(BSD `man script`)의 기록 파일도 같다.
_WRAPPER_POSITIONALS = {"timeout": 1, "gtimeout": 1, "script": 1}
# 옵션을 **낱글자로 쪼개 읽으면 안 되는** 감싸는 말 — 토큰 전체로 값옵션 여부를 본다.
# `arch -arm64 <명령>` 의 `-arm64` 는 아키텍처 이름(값 없음)이고, 값을 받는 것은 `-arch <이름>` ·
# `-d <변수>` · `-e <변수=값>` 셋뿐이다(`man arch`). 낱글자로 읽으면 `-arm64e` 의 `e` 를 값옵션으로
# 오인해 명령을 삼킨다.
_WRAPPER_EXACT_VALUE_OPTS = {"arch": {"-arch", "-d", "-e"}}
_ASSIGN_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


# ─── 사유를 적으면 통과하는 문 (ACK) ─────────────────────────────────────────
# 선례 = `PMCC_COMMIT_SCAN_ACK="사유" git commit` (tools/precommit_scan.py).
# 그쪽과 같은 계약을 쓴다: **비어 있지 않은 사유면 통과 + 기록**. 길이·형식은 따지지 않는다
# (형식 검사는 우회를 못 막고 정상 작업만 성가시게 한다 — 남는 기록이 실제 방어선이다).
_ACK_VAULT = "PMCC_VAULT_ACK"
_ACK_PUSH = "PMCC_PUSH_ACK"
_ACK_CANON = "PMCC_CANON_ACK"
_ACK_SAFETY = "PMCC_SAFETY_ACK"      # 안전장치 자신을 지우거나 통째로 갈아끼울 때
_ACK_DISCARD = "PMCC_DISCARD_ACK"    # git 을 거쳐 **저장 안 된 변경을 버리는** 명령
_ACK_SCOPE = {_ACK_VAULT: "vault", _ACK_PUSH: "push", _ACK_CANON: "canon",
              _ACK_SAFETY: "safety", _ACK_DISCARD: "discard"}

# 대상에 가하는 행위의 종류 — 구역마다 어디까지 막을지가 다르다.
_KIND_WRITE = "write"     # 만들기·부분 수정·이어붙이기
_KIND_WHOLE = "whole"     # 통째 교체(있던 내용이 사라진다)
_KIND_DELETE = "delete"   # 삭제·다른 곳으로 이동

_AREA_ANY_WRITE = "any_write"    # 어떤 쓰기든 사유 필요 (창고)
_AREA_WHOLE_ONLY = "whole_only"  # 통째 교체·삭제만 사유 필요 (헌법·담당 정의)

_COPYLIKE_CMDS = {"cp", "install", "ln", "rsync", "link"}

# 같은 명령의 **다른 이름** — 판정을 그대로 태운다(GNU coreutils 의 homebrew `g` 접두).
# ★ 2026-09-03 4차 반증: `cp -l` 은 막는데 `gcp -l` 은 이름이 달라 통째로 빠졌다(실측 rc=0).
#   ★ 이것도 **이름 목록**이라 여전히 빠뜨린다 — `grm`·`gmv`·`gln`·`ginstall`·`gsed` 는 아직
#     열려 있고, `_inner_commands` 위 주석 ⓔ 와 `test_guard_gaps.py` 가 그것을 못 박아 둔다.
_CMD_ALIASES = {"gcp": "cp"}


def _ack_log_path() -> str:
    """사유 기록 파일. env PMCC_GUARD_ACK_LOG 는 **시험 주입용**."""
    env = os.environ.get("PMCC_GUARD_ACK_LOG", "").strip()
    if env:
        return os.path.expanduser(env)
    return str(_REPO_ROOT / ".pmcc" / "state" / "guard_acks.jsonl")


def _ack_reason(env_name: str, tokens: list[str] | None) -> str:
    """사유를 찾는다 — ⓐ 훅 프로세스 환경변수 ⓑ 명령 안의 `NAME=사유` **대입 토큰**.

    ★ ⓑ 로 넘어오는 것은 `_assignment_tokens()` 가 **대입 자리에서만** 걸러 낸 토큰이다.
      예전엔 명령의 아무 토큰이나 봤고, 그래서 주석(`# PMCC_PUSH_ACK="x"`)이나
      `echo "PMCC_PUSH_ACK=x"` 로도 문이 열렸다(실측 2026-08-16). 그 자리에 적으면
      **셸은 환경변수를 만들지 않는다** — 판정만 속고 실제로는 아무 권한도 안 생긴다.
    """
    v = str(os.environ.get(env_name) or "").strip()
    if v:
        return v
    prefix = env_name + "="
    for t in tokens or []:
        if isinstance(t, str) and t.startswith(prefix):
            val = t[len(prefix):].strip().strip("'\"")
            if val:
                return val
    return ""


# 대입 앞에 올 수 있는 말들 — 여기까지는 건너뛰고 계속 대입을 찾는다.
# `export A=1 && …` · `env A=1 cmd` · `sudo A=1 cmd` 는 전부 진짜 환경변수를 만든다.
_ACK_PREFIX_WORDS = _WRAPPERS | {"export", "declare", "typeset", "local", "readonly"}


def _assignment_tokens(units: list[tuple[list[str], str]]) -> list[str]:
    """명령 앞머리의 `NAME=값` **대입만** 모은다 (사유 인정 자리).

    한 세그먼트에서 명령 이름이 나오는 순간 멈춘다 — 그 뒤는 전부 인자이지 대입이 아니다.
    """
    out: list[str] = []
    for seg, _cwd in units:
        for t in seg:
            if _ASSIGN_RE.match(t):
                out.append(t)
                continue
            if os.path.basename(t) in _ACK_PREFIX_WORDS:
                continue
            break
    return out


def _mask(text: str) -> str:
    """기록에 열쇠 값이 섞이지 않게 한 겹 덮는다. 마스킹 모듈이 없으면 원문 그대로."""
    try:
        cc = str(_PLUGIN_ROOT)
        if cc not in sys.path:
            sys.path.insert(0, cc)
        from lib import secret_scan  # noqa: PLC0415 — 사유 통과 때만 부르는 지연 임포트
        return secret_scan.mask(text or "")
    except Exception:  # noqa: BLE001 — 기록 보조 기능이 판정을 죽이면 안 된다
        return text or ""


def _log_ack(scope: str, env_name: str, reason: str, tool: str, detail: str) -> None:
    """사유를 붙여 통과한 일을 남긴다 — 값은 남기지 않는다(선례: commit_scan_acks.jsonl)."""
    p = Path(_ack_log_path())
    try:
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "scope": scope,
                "env": env_name,
                "reason": _mask(reason)[:300],
                "tool": tool,
                "target": _mask(detail)[:300],
            }, ensure_ascii=False) + "\n")
    except OSError:
        pass   # 기록 실패가 작업을 막지는 않는다(사유는 이미 사람이 댄 행위다)


_ACK_MISFIRE = "PMCC_GUARD_MISFIRE"   # 「이 판정이 틀렸다」 — 승인이 아니라 신고다


def _misfire_split(value: str):
    """`"<갈래>: 사유"` 를 (갈래, 사유) 로 가른다. 규칙 정본은 `lib/guard_ledger` 다.

    모듈을 못 불러오면 **문이 안 열린다**(빈 값) — 문에 대해서는 fail-closed 가 맞다.
    """
    if _gl is None:
        return ("", "")
    try:
        return _gl.misfire_scope(value)
    except Exception:  # noqa: BLE001
        return ("", "")


def _log_misfire(scope: str, reason: str, tool: str, detail: str) -> None:
    """신고를 적는다. `detail` 은 **명령 원문**(`" ".join(cmd)[:200]`)이 올 수 있는 자리라
    여기서 좁힌다 — 신고 장부도 장부와 같은 등급의 파일이다(반증 2026-09-07 · 축 3)."""
    if _gl is None:
        return
    try:
        # `safe_command` 는 경로 하나만 온 경우(Write·Edit 의 file_path)도 함께 처리한다.
        _gl.misfire("safety_guard", scope, reason, tool=tool,
                    target=_gl.safe_command(detail, zones=_ledger_zones()))
    except Exception:  # noqa: BLE001 — 기록이 판정을 죽이지 않는다
        pass


def _ack_or_misfire(env_name: str, tokens, tool: str, detail: str, raw: str = "") -> str:
    """사유를 찾아 통과시키고 **어느 통로였는지 구분해** 기록한다.

    ⓐ 그 문의 ACK(`PMCC_*_ACK`)  → 승인 기록(`guard_acks.jsonl`)
    ⓑ 오차단 신고(`PMCC_GUARD_MISFIRE="<갈래>: 사유"`) → 신고 장부(`guard_misfires.jsonl`)

    ⓑ 는 **그 문의 갈래와 일치할 때만** 연다. 갈래를 안 적거나 다른 갈래를 적으면 안 열린다
    — 열쇠 하나가 문 다섯 개를 여는 것은 지금 ACK 보다 느슨해지는 것이라 안 된다.
    """
    scope = _ACK_SCOPE.get(env_name, env_name)
    got = _raw_ack(raw, env_name) if raw else _ack_reason(env_name, tokens)
    if got:
        _log_ack(scope, env_name, got, tool, detail)
        _lg("pass", rule="ack:" + scope)
        return got
    claim, why = _misfire_split(_raw_ack(raw, _ACK_MISFIRE) if raw
                               else _ack_reason(_ACK_MISFIRE, tokens))
    if claim and claim == scope:
        _log_misfire(scope, why, tool, detail)
        _lg("pass", rule="misfire:" + scope)
        return why
    return ""


def _ack_areas() -> list[tuple[str, str, str, str]]:
    """(뿌리 경로, 모드, ACK 환경변수, 안내 문구).

    창고 raw/ 는 여기 없다 — `_protected_dirs()` 의 하드 차단이 먼저 판정한다(사유로 안 열림).
    """
    return [
        (_norm(_vault_root()), _AREA_ANY_WRITE, _ACK_VAULT,
         "지식 창고(vault)는 PM 이 사용자 승인을 받은 뒤에만 씁니다 — 에이전트 직접 쓰기 금지"
         "(헌법 §6-1). 정상 경로는 창고 세션에서 `/ingest` 입니다. raw/ 는 사유로도 열리지 "
         "않습니다."),
        (str(_REPO_ROOT / "CLAUDE.md"), _AREA_WHOLE_ONLY, _ACK_CANON,
         "CLAUDE.md 는 이 설치본의 헌법입니다 — 통째 덮어쓰기·삭제는 사용자 확정 사항입니다. "
         "한 줄 고치기(Edit)·이어붙이기(>>)는 그대로 통과합니다."),
        (str(_REPO_ROOT / ".claude" / "agents"), _AREA_WHOLE_ONLY, _ACK_CANON,
         ".claude/agents/ 는 담당 정의 원본입니다 — 통째 덮어쓰기는 삭제와 같은 효과입니다. "
         "부분 수정(Edit)·새 담당 만들기는 그대로 통과합니다."),
        # ── 안전장치 자신 (2026-08-17 · 3차 반증) ────────────────────────────
        # *"한 줄로 끄고, 끈 뒤엔 안 남는다"* 의 **앞부분(끄는 명령)**을 막는다.
        # ★ 하드 차단이 아닌 이유: 훅을 고치는 것은 정상 업무다(이 수리가 그 예다).
        #   그래서 **삭제·통째 교체만** 사유를 묻고, Edit·이어붙이기·새 파일은 통과시킨다.
        #   fail-open 도 그대로 둔다 — 훅 버그가 전 작업을 마비시키는 쪽이 더 위험하다.
        *[(p, _AREA_WHOLE_ONLY, _ACK_SAFETY,
           "이 파일은 안전장치 자신입니다 — 지우거나 통째로 갈아끼우면 이후의 모든 판정이 "
           "사라집니다(그리고 그 사실이 어디에도 안 남습니다). 한 줄 고치기(Edit)·"
           "이어붙이기(>>)·새 파일 만들기는 그대로 통과합니다.")
          for p in (str(_PLUGIN_ROOT / "hooks"),
                    str(_REPO_ROOT / "command-center" / "githooks"),
                    str(_REPO_ROOT / "command-center" / "tools" / "precommit_scan.py"),
                    str(_REPO_ROOT / ".claude" / "settings.json"),
                    str(_REPO_ROOT / ".claude" / "settings.local.json"),
                    str(_REPO_ROOT / ".pmcc" / "config.json"))],
        # pmcc-core: 플러그인 설치본 전체(담당·스킬·헌법·lib·도구·서식) — 필수 수리 ②.
        #   고치면 다음 업데이트 때 조용히 사라지고, 지우면 흐름이 멈춘다(숫자 창구 하나만 지워도
        #   위임 관문이 장부 없이 통과한다 — 검증 2026-11-27 실측). 원본은 hooks/ 만 지켰다.
        (str(_PLUGIN_ROOT), _AREA_ANY_WRITE, _ACK_SAFETY,
         "이 파일은 pmcc-core 플러그인 설치본입니다 — 고치면 다음 업데이트 때 사라지고, 지우면 "
         "기본 흐름(위임 관문·결과 저장·자가진단)이 멈출 수 있습니다. 부품을 끄려면 PM 폴더의 "
         ".pmcc/config.json 에서 끄십시오. 공유본 저장소에서 고치는 것이 정상 경로입니다."),
    ]


def _ack_hit(path_abs: str, kind: str, areas: list[tuple[str, str, str, str]]):
    for root, mode, env_name, reason in areas:
        inside = _under(path_abs, root)
        # 위에서 통째로 덮치는 경우(구역을 품은 상위 경로를 지우거나 옮김)도 잡는다
        covers = kind in (_KIND_DELETE, _KIND_WHOLE) and _under(root, path_abs)
        if not inside and not covers:
            continue
        if mode == _AREA_ANY_WRITE or kind in (_KIND_WHOLE, _KIND_DELETE):
            return root, mode, env_name, reason
    return None


def _ack_verdict(targets: list[tuple[str, str]], cwd: str, tokens: list[str] | None,
                 tool: str) -> str | None:
    """(대상, 행위종류) 목록을 ACK 구역 규칙으로 판정. 사유가 있으면 통과시키고 기록한다."""
    if not targets:
        return None
    areas = _ack_areas()
    for tgt, kind in targets:
        if not isinstance(tgt, str) or not tgt.strip():
            continue
        literal, prefix, has_glob = _target_info(tgt, cwd)
        p = prefix if has_glob else literal
        hit = _ack_hit(p, kind, areas)
        if not hit:
            continue
        _root, _mode, env_name, reason = hit
        if _ack_or_misfire(env_name, tokens, tool, str(tgt)):
            continue
        # 조사까지 넣어 둔다 — 이 문구는 사용자 도 읽는다(헌법 §1-1 쉬운 말)
        what = {"write": "쓰기를", "whole": "통째 덮어쓰기를", "delete": "삭제·이동을"}.get(kind, "변경을")
        return (f"[안전 가드] '{tgt}' {what} 차단합니다 — {reason}\n"
                f"  꼭 필요하면 사유를 붙여 통과하세요(사유는 기록에 남습니다):\n"
                f'    {env_name}="사유" <명령>        # Bash\n'
                f'    또는 세션 시작 전 `export {env_name}="사유"`  # Write·Edit 도구까지 함께\n'
                f"  기록: {_ack_log_path()}")
    return None


# ─── 파괴적 git·rm 탐지 (구 시스템 검증 로직 그대로) ─────────────────────────
# ※ _SHELL_OPS·_WRAPPERS·_ASSIGN_RE 는 ACK 절이 먼저 쓰므로 이 파일 위쪽에 있다.
# ★ 여기 있던 `_MUTATING_CMDS`(이름만 맞으면 인자를 전부 대상으로 보는 집합)는
#   2026-08-17 에 **지웠다.** 그것이 이 파일의 두 번째 판정자였고, 올바른 판정자
#   `_mutation_targets` 와 어긋나서 읽기(`sed -n`·`cp` 밖으로)를 막았다.
#   되살리지 말 것 — 대상 판정은 `_mutation_targets` 하나뿐이다.


def _split_segments(tokens: list[str]) -> list[list[str]]:
    """토큰을 셸 연산자로 가른다 (폴더 추적이 필요 없는 자리용 — 본 검사는 `_walk_segments`)."""
    segs, cur = [], []
    for t in tokens:
        if t in _SHELL_OPS:
            if cur:
                segs.append(cur)
            cur = []
        else:
            cur.append(t)
    if cur:
        segs.append(cur)
    return segs


# ─── 「옵션의 값」과 「파일」을 가르는 **한 자리** (2026-08-17 · 3차 반증의 처방) ───
#
# 실측 결함 셋이 원인이 같았다 — 값과 파일을 구분 못 하는 자리가 흩어져 있었다:
#   · `install -m 644 src <실원장>` → `644` 를 출발지로 세어 도착지를 **폴더로 오해** →
#     실파일 경로가 판정 목록에 아예 안 떴다. **공백 한 칸** 차이였다(`-m644` 는 막혔다).
#   · `sed --expression='…' -i <보호파일>` → 첫 비플래그 인자를 치환식으로 간주하는 규칙이
#     치환식이 옵션에 들어간 순간 **파일을 잘라 먹었다**(`perl -pi -e'…'` 도 같음 — 표준 관용구다).
#   · `nice -n 19 rm -rf ~` → 감싸는 말의 옵션에서 멈춰 명령 이름이 `-n` 이 됐다(안전장치 전면 정지).
# 그래서 표를 **여기 한 곳**에 두고 `_operands`·`_skip_wrapper_options` 만 쓰게 한다.
#
# ★ 표는 틀릴 수 있다(명령마다 옵션이 다르고 BSD·GNU 도 다르다). 그래서 두 겹으로 받친다:
#   ⓐ 표에 없는 옵션의 값은 **파일로 남는다**(= 대상이 늘어난다 = 안전한 방향)
#   ⓑ 표가 값을 잘못 먹어 도착지가 밀려도 `_copy_parts` 가 **도착지 자신을 항상** 대상으로 센다
_SHORT_VALUE_FLAGS: dict[str, set[str]] = {
    # 파일을 다루는 명령
    "cp": set("t"),                 # -t DIR
    "mv": set("t"),
    "ln": set("t"),
    "install": set("Bfgmolt"),      # -m 644 · -o 사용자 · -g staff · -l h(하드링크) …
    "rsync": set("e"),              # -e ssh   ※ rsync 의 -t 는 '시각 보존'이라 값이 없다
    # 자리에서 파일을 고치는 해석기
    "sed": set("ef"),               # -e 치환식 · -f 스크립트파일
    "perl": set("eEIMm"),
    "ruby": set("eEIrC"),
    # 감싸는 말
    "sudo": set("ugpChrtUD"),       # ※ -n(비대화)·-i·-s 는 값이 없다 — 넣으면 명령을 먹는다
    "env": set("uCSP"),             # ※ -i(환경 비우기)는 값이 없다
    #                                 -P 는 **BSD 전용**(`-P utilpath` — 실행 파일을 찾을 경로).
    #                                 이 맥의 /usr/bin/env 가 BSD 판이라 `env -P /bin rm -rf ~`
    #                                 가 실제로 돌고, 표에 없어서 `/bin` 이 명령 이름이 됐다
    #                                 (실측 2026-09-03 rc=0). GNU env 는 `-P` 를 아예 거절한다
    "nice": set("n"),
    "time": set("o"),
    "exec": set("a"),
    "timeout": set("ks"),           # -k 3(추가 유예) · -s KILL(신호)
    #                                 ※ -v·--foreground·--preserve-status 는 값이 없다
    "gtimeout": set("ks"),
    "stdbuf": set("ioe"),           # -i0 · -oL · -e0 (붙여 쓰기가 흔하다)
    "gstdbuf": set("ioe"),
    "caffeinate": set("tw"),        # -t 초 · -w pid (`man caffeinate`)
    "script": set("tT"),            # -t 초 · -T 형식 (`man script` — BSD)
    "watch": set("nq"),             # -n 초 · -q 횟수(procps). ※ -d 는 값이 선택(붙여 쓸 때만)
}
_LONG_VALUE_FLAGS: dict[str, set[str]] = {
    "cp": {"--target-directory", "--suffix"},
    "mv": {"--target-directory", "--suffix"},
    "ln": {"--target-directory", "--suffix"},
    "install": {"--target-directory", "--mode", "--owner", "--group", "--suffix",
                "--strip-program"},          # ※ --backup 은 값이 선택이라 넣지 않는다
    "rsync": {"--link-dest", "--compare-dest", "--copy-dest", "--exclude", "--include",
              "--exclude-from", "--include-from", "--files-from", "--filter", "--rsh",
              "--temp-dir", "--partial-dir", "--backup-dir", "--suffix", "--chmod", "--chown"},
    "sed": {"--expression", "--file"},
    "sudo": {"--user", "--group", "--prompt", "--chdir", "--host", "--role", "--type",
             "--other-user", "--close-from"},
    "env": {"--unset", "--chdir", "--split-string"},
    "nice": {"--adjustment"},
    "time": {"--output", "--format"},
    "timeout": {"--kill-after", "--signal"},
    "gtimeout": {"--kill-after", "--signal"},
    "stdbuf": {"--input", "--output", "--error"},
    "gstdbuf": {"--input", "--output", "--error"},
    "watch": {"--interval", "--equexit"},
}


def _operands(name: str, args: list[str]) -> tuple[list[str], set[str], dict[str, str]]:
    """(파일 자리 토큰들, 나온 옵션 이름들, {옵션: 값}) — 옵션과 **그 값**을 걷어낸 결과.

    · 빈 토큰은 파일이 아니다 — 버린다. BSD `sed -i '' 's/a/b/' <파일>` 의 `''` 가 그것이고,
      버려야 "첫 비플래그 인자 = 치환식" 규칙이 GNU·BSD 양쪽에서 같게 맞는다.
    · 붙여 쓴 값(`-m644` · `-e's/a/b/'`)은 그 글자 뒤 전부가 값이다.
    · `--` 뒤는 전부 파일이다.
    """
    short = _SHORT_VALUE_FLAGS.get(name, set())
    long_v = _LONG_VALUE_FLAGS.get(name, set())
    ops: list[str] = []
    seen: set[str] = set()
    vals: dict[str, str] = {}
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            ops.extend(x for x in args[i + 1:] if x)
            break
        if a.startswith("--"):
            head, eq, val = a.partition("=")
            seen.add(head)
            if eq:
                vals[head] = val
            elif head in long_v and i + 1 < n:
                vals[head] = args[i + 1]
                i += 2
                continue
            i += 1
            continue
        if a.startswith("-") and a != "-":
            letters = a[1:]
            pos = next((j for j, ch in enumerate(letters) if ch in short), None)
            head = letters if pos is None else letters[:pos + 1]
            for ch in head:
                seen.add("-" + ch)
            if pos is not None:
                key = "-" + letters[pos]
                attached = letters[pos + 1:]
                if attached:
                    vals[key] = attached
                elif i + 1 < n:
                    vals[key] = args[i + 1]
                    i += 2
                    continue
            i += 1
            continue
        if a:
            ops.append(a)
        i += 1
    return ops, seen, vals


def _long_value_opt(head: str, long_v: set[str]) -> bool:
    """긴 옵션 `head` 가 **값을 먹는 옵션**인가 — 완전 일치 + **축약형**까지 본다.

    GNU getopt_long 은 모호하지 않은 앞부분을 다 받는다: `timeout --kill 3 5 …` 는
    `--kill-after 3` 이고 `--sig KILL` 은 `--signal KILL` 이다(실측 coreutils 9.11).
    완전 일치만 보던 예전 판정은 이 표기에서 값을 안 먹어 **명령 이름이 한 칸 밀렸다.**
    판정 자체는 이 파일이 이미 git 쪽에서 쓰던 `_long_opt_prefix`(아래 정의)를 재사용한다
    — 같은 문제를 두 번 다르게 푸는 것이 이 파일의 반복된 실패 모양이었다.

    ★ 접두가 표의 **여러 옵션에 걸리면(모호) 값을 먹는 쪽으로 본다.** 후보가 전부 값옵션이라
      「값을 먹는다」는 사실은 어느 쪽이어도 같고(어느 것인지만 모른다), 안 먹는 쪽으로 읽으면
      뒤따르는 진짜 명령을 놓친다 — 안전장치는 놓치는 것이 더 비싸다. 게다가 모호한 축약은
      실제 getopt_long 이 거절하므로 그 줄은 애초에 실행되지 않는다.
    ★ 반대로 **값이 없는 옵션의 축약이 값옵션의 앞부분과 겹치면** 다음 토큰을 잘못 먹는다.
      감싸는 말 8종의 `--help` 를 **실제로 돌려** 대조한 결과(2026-09-03) 그런 자리는 셋뿐이다:
      `sudo --h`(help|host) · `--p`(preserve-env|preserve-groups|prompt) ·
      `--r`(remove-timestamp|reset-timestamp|role). **셋 다 실제 sudo 가 모호하다며 거절한다**
      (= 실행되지 않는 줄). timeout·gtimeout·stdbuf·gstdbuf·nice·env·time 에는 겹치는 자리가 없다.
      ※ `env --block-signal[=SIG]` 처럼 **값이 선택**인 옵션은 다음 토큰을 안 먹으므로 표에 없는
        것이 맞다(실측 확인) — 표의 누락이 아니다.
    ★ 이 함수가 **못 닫는 자리**(표에 이름이 없는 값옵션 — 이 수리 이전부터 같음, 실측 rc=0):
      `sudo --chroot <경로> <명령>` · `-R <경로>` · `-T <초>`(`--command-timeout`).
      값을 받는데 표에 없어 명령 이름이 한 칸 밀린다. **이름을 더하는 일**이라 알고리즘 수리와
      갈래가 다르고, 별건 후보로 남긴다(이름 목록 구조 한계 = `_inner_commands` 위 주석 ⓔ).
    """
    if head in long_v:
        return True
    return any(_long_opt_prefix(head, full) for full in long_v)


#: 감싸는 말이 **작업 폴더를 바꾸는** 옵션 — 값이 그대로 `cd <폴더>` 와 같은 뜻이다.
#: (실측 2026-09-03 재검증: `env -C <창고raw> rm orig.md` 는 표에 값옵션으로 있어 값은
#:  정확히 건너뛰었는데, **그 값이 작업 폴더**라 상대 경로 `orig.md` 가 저장소 루트 기준으로
#:  풀렸다. 같은 뜻의 `cd <폴더> && rm orig.md` 는 예전부터 막힌다 — 한쪽만 열려 있었다.)
_WRAPPER_CHDIR_SHORT = {"env": "C", "sudo": "D"}
_WRAPPER_CHDIR_LONG = {"env": "--chdir", "sudo": "--chdir"}


def _skip_wrapper_options(tokens: list[str], i: int, wrapper: str,
                          chdir_sink: list[str] | None = None) -> int:
    """감싸는 말의 **옵션과 그 값**을 건너뛰고 진짜 명령이 시작하는 자리를 돌려준다.

    `chdir_sink` 를 주면 **작업 폴더를 바꾸는 옵션의 값**을 거기 담는다
    (`env -C <폴더>` · `sudo -D <폴더>` — 위 `_WRAPPER_CHDIR_*`). 건너뛰기와 같은 한 번의
    훑기에서 뽑는다 — 같은 것을 두 번 다르게 세면 두 판정이 어긋난다(이 파일의 반복된 실패 모양).

    ★ 실측 2026-08-17 (3차 반증): 전에는 옵션을 만나면 그냥 멈춰서 명령 이름이 `-n` 이 됐다.
      `nice -n 19 rm -rf ~` · `env -i rm -rf <창고>` · `sudo -n rm -rf /` 한 줄이면
      **모든 판정이 통째로 꺼졌다**(어떤 규칙에도 `-n` 이라는 명령은 없으니까).

    ★ 실측 2026-09-03 (재검증): 옵션을 건너뛰기는 하는데 **몇 개를 건너뛸지**를 두 자리에서
      틀렸고, 둘 다 위와 같은 「명령 이름이 밀린다」로 끝났다.
      ① 짧은 옵션을 **끝글자**로 판정했다(`letters[-1] in short`). `timeout -k3s 5 rm -rf ~`
         의 끝글자 `s` 가 신호 옵션으로 읽혀 `5` 를 값으로 먹고, 위치 인자 건너뛰기가 `rm` 을
         DURATION 으로 삼켜 명령 이름이 `-rf` 가 됐다(실측 rc=0). 같은 파일 `_operands` 는
         처음부터 **첫 값글자** 방식이라 이 결함이 없었다 — 그 방식으로 통일한다.
         값글자 뒤에 글자가 더 있으면 그것이 값이다(`-k3s`·`-uroot`) → 다음 토큰은 안 먹는다.
         값글자가 토큰 끝이면(`-k 3`·`-fk 3`) 다음 토큰이 값이다.
      ② 긴 옵션을 완전 일치로만 봤다 → `_long_value_opt` 로 축약까지 본다.
      ①은 `timeout` 만의 문제가 아니었다 — `sudo -uroot rm -rf /` · `env -uLC rm -rf ~`
      가 같은 원인으로 통과했다(실측). 한 함수라 함께 닫힌다.

    ★ 실측 2026-09-03 (마지막 재검증): **맨 `-`** 에서 멈춰 명령 이름이 `-` 가 됐다
      (`env - rm -rf ~` · `env - rm <창고raw>` · `env - git push` 전부 rc=0). BSD·GNU 의
      `env -` 는 `-i`(환경 비우기)와 같은 뜻이고 값을 안 받는다 — 그래서 **그냥 넘긴다.**
      다른 감싸는 말에 맨 `-` 를 쓰는 표기는 실물에 없다(`sudo -` 는 sudo 가 어떻게 읽는지
      암호 없이는 확인 못 했다 — 넘겨서 뒤의 진짜 명령을 보는 쪽이 놓치는 것보다 싸다).
    """
    short = _SHORT_VALUE_FLAGS.get(wrapper, set())
    long_v = _LONG_VALUE_FLAGS.get(wrapper, set())
    cd_letter = _WRAPPER_CHDIR_SHORT.get(wrapper)
    cd_long = _WRAPPER_CHDIR_LONG.get(wrapper)
    exact = _WRAPPER_EXACT_VALUE_OPTS.get(wrapper)
    n = len(tokens)
    while i < n:
        a = tokens[i]
        if a == "--":
            return i + 1
        if exact is not None and a.startswith("-"):
            i += 2 if (a in exact and i + 1 < n) else 1   # `arch -arch arm64` · `arch -arm64`
            continue
        if a.startswith("--"):
            head, eq, val = a.partition("=")
            takes = "=" not in a and _long_value_opt(head, long_v) and i + 1 < n
            if chdir_sink is not None and cd_long and (
                    head == cd_long or _long_opt_prefix(head, cd_long)):
                if eq:
                    chdir_sink.append(val)
                elif takes:
                    chdir_sink.append(tokens[i + 1])
            i += 2 if takes else 1
            continue
        if a == "-":
            i += 1              # `env -` = `-i`. 값을 안 받는다 — 넘겨야 뒤의 명령이 보인다
            continue
        if a.startswith("-"):
            letters = a[1:]
            pos = next((j for j, ch in enumerate(letters) if ch in short), None)
            glued = pos is not None and pos < len(letters) - 1   # 값이 붙어 있다
            if chdir_sink is not None and cd_letter and pos is not None \
                    and letters[pos] == cd_letter:
                if glued:
                    chdir_sink.append(letters[pos + 1:])
                elif i + 1 < n:
                    chdir_sink.append(tokens[i + 1])
            i += 2 if (pos is not None and not glued and i + 1 < n) else 1
            continue
        return i
    return i


def _peel(tokens: list[str]) -> tuple[list[str], list[str]]:
    """(감싸는 말을 벗긴 **실제 명령**, 그 감싸는 말이 지정한 **작업 폴더** 값들).

    ★ 여는 괄호가 붙은 형태도 벗긴다 (`(cd /x && rm y)` — 실측 2026-08-17):
      shlex 는 `(` 를 특수문자로 안 봐서 `(cd` 가 **토큰 하나**로 온다. 안 벗기면 명령 이름이
      `(cd` 라 어떤 규칙에도 안 걸렸다.
    ★ 벗기는 **차례**가 중요하다 (실측 2026-09-03 마지막 재검증): 예전에는 괄호를 감싸는 말
      풀기가 **끝난 뒤**에 벗겨서 `(sudo rm -rf /)` · `(timeout 5 rm -rf ~ )` 의 이름이
      `(sudo`·`(timeout` 인 채로 감싸는 말 판정을 지나갔고, 그래서 안 벗겨졌다(rc=0).
      그래서 지금은 **맨 앞에서 먼저** 벗긴다. 중괄호 그룹(`{ rm …; }`)의 `{` 도 같다.
    ★ 열었으면 **닫는 글자도 떼어 낸다**: `(rm -rf ~)` 의 마지막 토큰은 `~)` 라 경로 대조가
      통째로 빗나갔다(홈·창고 원본·구 시스템 삭제가 전부 rc=0). 떼는 것은 **열었을 때만**이다
      — 무턱대고 떼면 `-m '메시지 (근거)'` 같은 정상 인자의 마지막 글자가 사라진다.
      (평소에는 `_space_groups` 가 문자열 단계에서 괄호를 띄워 주므로 여기까지 오지 않는다.
       이 자리는 그 앞을 안 지나온 토큰을 위한 **받침**이다.)
    ★ 감싸는 말의 **옵션도 함께 벗긴다** (`_skip_wrapper_options`) — 안 벗기면 옵션 자리에서
      멈춰 명령 이름이 `-n` 이 되고, 그 순간 이 파일의 판정이 전부 무력해진다(실측).
    ★ 옵션 뒤의 **위치 인자**도 벗긴다 (`_WRAPPER_POSITIONALS` — 실측 2026-09-03 4차 반증):
      `timeout 5 rm -rf ~` 는 옵션이 아예 없어서 옵션 건너뛰기가 손도 못 댔고, 명령 이름이
      `timeout` 으로 남아 rm·`git reset --hard`·`git push`·`xargs` 판정이 전부 꺼졌다.
    """
    toks = list(tokens)
    opened = False
    while toks:                                   # ① 감싸기 괄호·중괄호를 **먼저** 벗긴다
        head = toks[0]
        if head in ("(", "{"):
            toks = toks[1:]
            opened = True
            continue
        if head.startswith("("):
            toks = [head.lstrip("(")] + toks[1:]
            opened = True
            if not toks[0]:
                toks = toks[1:]
            continue
        break
    i = 0
    chdirs: list[str] = []
    while i < len(toks):                          # ② 대입 접두와 감싸는 말
        t = toks[i]
        if _ASSIGN_RE.match(t):
            i += 1
            continue
        # ★ case 문 (2026-09-30 반증 X1): `case x in x) rm -rf ~;; esac` 는 `case x in` 과
        #   패턴 `x)` 가 명령 이름 자리를 차지해 rm 이 안 보였다(실측 rc=0). 패턴은 `)` 로 끝나는
        #   낱말이다 — `$(…)`·`(x)` 처럼 여는 괄호가 든 낱말은 패턴이 아니라 치환·서브셸이라 뺀다.
        #   `a|x)` 는 문장 가르기가 `|` 에서 갈라 `x)` 로 온다(같은 규칙으로 걸린다).
        if t == "case" and i + 2 < len(toks) and toks[i + 2] == "in":
            i += 3
            continue
        if t.endswith(")") and "(" not in t and i + 1 < len(toks):
            i += 1
            continue
        base = os.path.basename(t)
        if base in _WRAPPERS:
            sink: list[str] = []
            i = _skip_wrapper_options(toks, i + 1, base, sink)
            i += _WRAPPER_POSITIONALS.get(base, 0)   # `timeout [옵션…] 5 <명령>` 의 `5`
            chdirs.extend(sink)
            continue
        break
    out = list(toks[i:])
    if opened and out:                            # ③ 열었으면 닫는 글자를 떼어 낸다
        out[-1] = out[-1].rstrip(")};&")
        if not out[-1]:
            out = out[:-1]
    return out, chdirs


def _effective_cmd(tokens: list[str]) -> list[str]:
    """대입 접두(`FOO=1`)와 감싸는 말(`env`·`sudo`…)을 벗긴 **실제 명령** — `_peel` 참조."""
    return _peel(tokens)[0]


def _segment_cwd(tokens: list[str], cwd: str) -> str:
    """이 세그먼트가 **실제로 도는 폴더** — 감싸는 말의 폴더 이동 옵션을 따라간다.

    `env -C <폴더> rm x` · `sudo -D <폴더> rm x` 는 `cd <폴더> && rm x` 와 같은 뜻이다.
    셸의 `cd` 와 달리 **그 명령 한 줄에만** 적용되므로(다음 세그먼트로 안 이어진다)
    `_walk_segments` 의 `cur_cwd` 는 건드리지 않고 이 세그먼트에만 씌운다.
    """
    for d in _peel(tokens)[1]:
        if d:
            cwd = _resolve(d, cwd)
    return cwd


# ─── 한 겹 감싼 명령 풀기 (2026-08-17 · 2차 반증 「깨짐 1」의 처방) ──────────
#
# 실측 Red: `bash -c "rm <창고>/raw/x"` 한 줄이면 **안전장치가 통째로 꺼졌다.**
# 원인은 감싼 문자열이 shlex 에게 **토큰 하나**라는 것이다 — 그 안은 한 번도 안 읽혔다.
# `cd <폴더> && <명령>` 은 원인이 다르다: 안쪽은 읽혔는데 상대 경로를 풀 **기준 폴더가
# 안 따라가서** 엉뚱한 곳을 가리켰다. 둘 다 아래에서 벗긴다.
#
# ★ 막지 **못하는** 형태 (정직하게 적어 둔다 — 「막았다고 믿는 것」이 더 비싸다):
#   ⓐ 명령을 문자열로 만들어 넘기는 길
#     · `python3 -c "open(…,'w')"` · `python3 -m …`  — 파이썬을 다시 구현해야 한다
#     · 스크립트 파일 실행 (`bash run.sh`)            — 파일 내용은 훅이 안 읽는다
#     · 셸 함수 정의 후 호출 — **인자를 받는 본문만** 남았다(`del() { rm "$1"; }; del <경로>`).
#       본문에 위험한 명령이 글자 그대로 있으면 이제 걸린다(`f() { rm -rf ~; }; f` → rc=2 ·
#       2026-09-03 에 그룹 중괄호를 셸 낱말로 넣으면서 함께 닫혔다)
#     · 별칭(alias) · `env -S "…"`(문자열을 통째로 셸에 넘김)
#     · 변수 경유 (`T=<경로>; rm "$T"`) · 명령 치환 (`rm "$(echo …)"`)
#     · base64·printf 로 만든 명령 문자열
#   ⓑ **목록에 없는 쓰기 도구** (2026-08-17 3차 반증이 이름을 대 준 것들 — 미수리):
#     · `ditto` · `curl -o` · `wget -O` · `sort -o` · `gzip`(원본이 사라진다) · `unzip -d`
#       · `cpio -pd` · `chflags` · `mkfifo` · `gsed -i`(이름이 `sed` 가 아니다)
#     · `tar -xf -C <보호>` · `patch` · `ex -sc wq`
#     · `rsync --remove-source-files <보호>/x /tmp/`(출발지가 지워진다)
#   ⓒ **git 경유 — 2026-08-27 에 막았다**(`_check_worktree_discard` · 사유를 적으면 통과).
#     막은 것: `git stash`(-u 포함)·`stash drop/clear` · 경로를 적은 `git checkout` ·
#       `git restore`(작업 트리 쪽) · `git apply`(검사 전용 옵션 제외) · `git switch -f`.
#     **여전히 안 막는 것**(같은 결과인데 이름이 다른 형제들 — 시험이 이름으로 못 박는다):
#       · `git reset --merge` · `git reset --keep` · `git checkout-index -f`
#         · `git read-tree -u --reset`   ※ `git reset --hard` 는 예전부터 막힌다
#   ⓓ **`find` 의 하드 보호 구역 방어 없음**: `find <_migration|구 시스템> … -delete|-exec rm`
#     — `_check_protected_write_bash` 가 `_find_delete_paths` 를 안 부른다(구역 5곳 목록에도
#       그 둘이 없어 두 겹 다 비어 있다). 창고 raw·후보는 ACK 구역이라 걸리지만, 창고 raw 는
#       **사유(PMCC_VAULT_ACK)로 열린다** — 이 파일 머리말 ⑤ 의 "raw 는 사유로도 안 열린다"와
#       어긋나는 자리다(하드 차단은 `find` 를 안 보기 때문).
#   ⓔ **이름 목록이라 목록에 없는 새 이름은 샌다** (2026-09-03 4차 반증의 실측 — 구조 한계).
#     감싸는 말(`_WRAPPERS`)·복사류(`_COPYLIKE_CMDS`)·별칭(`_CMD_ALIASES`) 셋 다 **이름을
#     적어 두는 방식**이라, 같은 일을 하는 다른 이름이 나오면 판정이 통째로 꺼진다.
#     이번에 `timeout`·`gtimeout`·`stdbuf`(감싸는 말)와 `link`·`gcp`(하드링크)를 넣어 막았지만
#     **그것이 이 한계를 없애지는 못한다** — 아직 열려 있는 형제들:
#       · GNU 별칭 `grm`·`gmv`·`gln`·`ginstall`(`gsed` 는 위 ⓑ 에 이미 있다)
#       · 다른 감싸는 말 `setsid`·`ionice`(전부 실측 rc=0 — 시험이 못 박아 둔다)
#         (`script`·`caffeinate`·`arch`·`watch` 는 2026-09-30 에 표에 넣었다 — 이 한계 자체는 그대로다)
#     근본 처방(이름 목록 대신 실행 대상 자체를 보는 방식)은 **별건**이다.
#   ⓕ **파이프 뒤 삭제는 하드 보호 구역을 안 본다** (실측 2026-09-03 — ⓓ 와 같은 부류).
#     `ls <_migration|구 시스템>/* | xargs rm` 은 감싸는 말이 없어도 통과한다
#     (`_xargs_pipeline_deletes` 의 결과를 구역·ACK 판정만 받고 하드 차단은 안 받는다).
#     창고 raw·후보 구역은 걸린다.
#   ⓐ~ⓕ 는 `command-center/tests/test_guard_gaps.py` 의 `KnownGapsDocumented` ·
#   `KnownWriteToolGapsDocumented` 가 **시험으로 못 박아** 둔다
#   (막히면 그 시험이 빨개져서 이 주석을 고치게 된다).
#   헌법 안전 가드 절: 이 장치는 무심결의 실행을 멈추는 **방지턱**이지 자물쇠가 아니다.
_SHELL_RUNNERS = {"bash", "sh", "zsh", "ksh", "dash", "ash"}
# 실측(2026-08-17): 3겹까지 막고 **4겹은 통과한다.** 상한이 없으면 훅이 느려지는데,
# 훅은 모든 도구 호출 앞에서 돈다. 「몇 겹까지인가」는 산문이 아니라 시험이 잰다
# (`test_guard_gaps.py::KnownGapsDocumented::test_wrap_depth_limit_is_measured`).
_MAX_UNWRAP_DEPTH = 3
_MAX_LAYERS = 24          # 폭주 상한 — 훅은 모든 도구 호출 앞에서 돈다(느려지면 그것도 사고)
# 세그먼트 상한 — 줄 분리를 넣으면서 생긴다. 200줄짜리를 한 번에 붙여 넣으면 세그먼트도
# 200개가 되고, 각 세그먼트가 경로를 실제로 풀어 본다(realpath 는 파일시스템을 친다).
# 넘어가면 **정규식 폴백으로 한 번 더** 본다 — 조용히 통과시키지 않는다.
_MAX_SEGMENTS = 200


def _cd_target(seg: list[str]) -> str | None:
    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "cd":
        return None
    for a in cmd[1:]:
        if not a.startswith("-"):
            return a
    return None                      # `cd` · `cd -` — 어디로 가는지 모른다. 안 따라간다


def _walk_segments(tokens: list[str], cwd: str) -> list[tuple[list[str], str]]:
    """[(세그먼트, 그 세그먼트가 **실제로 도는 폴더**)] — `cd` 를 따라간다.

    `( … )` 안의 `cd` 는 괄호를 벗어나면 되돌아온다 — 셸과 같게 맞춘다.
    안 맞추면 `(cd /창고 && ls) && rm 임시파일` 의 뒤쪽이 오차단된다.

    ★ 감싸는 말의 **폴더 이동 옵션**(`env -C` · `sudo -D`)은 그 세그먼트에만 씌운다
      (`_segment_cwd`) — 셸의 `cd` 와 달리 다음 명령으로 이어지지 않기 때문이다.
    """
    out: list[tuple[list[str], str]] = []
    cur: list[str] = []
    cur_cwd = cwd
    stack: list[str] = []
    for t in tokens:
        if t in _SHELL_OPS:
            if cur:
                out.append((cur, _segment_cwd(cur, cur_cwd)))
                tgt = _cd_target(cur)
                if tgt:
                    cur_cwd = _resolve(tgt, cur_cwd)
                cur = []
            if t == "(":
                stack.append(cur_cwd)
            elif t == ")" and stack:
                cur_cwd = stack.pop()
            continue
        cur.append(t)
    if cur:
        out.append((cur, _segment_cwd(cur, cur_cwd)))
    return out


# xargs 의 짧은 옵션 중 **값을 따로 받는 것** — `-n 1` 처럼 떨어져 오면 다음 토큰까지 건너뛴다
_XARGS_VALUE_FLAGS = set("nPLsdaEI")


def _skip_xargs_flags(args: list[str]) -> list[str]:
    """`xargs` 의 옵션을 건너뛰고 **실제로 실행될 명령**만 남긴다."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            return args[i + 1:]
        if not a.startswith("-"):
            break
        if a.startswith("--"):
            i += 1
            continue
        letters = a[1:]
        if len(letters) == 1 and letters in _XARGS_VALUE_FLAGS:
            i += 2          # `-n 1` · `-I {}` — 값이 다음 토큰이다
            continue
        i += 1              # `-I{}` · `-0` · `-t` — 값이 붙어 있거나 값이 없다
    return args[i:]


def _inner_commands(seg: list[str]) -> list[str]:
    """세그먼트 안에 **문자열로 들어 있는 또 다른 명령**을 꺼낸다.

    막는 형태: `bash/sh/zsh -c "…"` · `eval …` · `bash <<< "…"`(here-string) ·
               `xargs [옵션] bash -c "…"`(2026-08-17 3차 반증 지시 ④).
    """
    cmd = _effective_cmd(seg)
    if not cmd:
        return []
    name = os.path.basename(cmd[0])
    args = cmd[1:]
    if name in _SHELL_RUNNERS:
        for i, a in enumerate(args):
            if i + 1 >= len(args):
                break
            # `-c` · 붙여 쓴 `-lc`·`-xc` 까지. 긴 옵션(`--norc`)은 값을 안 받는다
            if a.startswith("-") and not a.startswith("--") and "c" in a[1:]:
                return [args[i + 1]]
            if a == "<<<":                      # here-string 으로 셸에 명령을 먹이는 형태
                return [args[i + 1]]
        return []
    if name == "eval" and args:
        return [" ".join(args)]
    if name == "xargs":
        # `xargs rm <경로>` 는 `_check_xargs_bypass` 가 따로 본다. 여기서 꺼내는 것은
        # **뒤에 셸이 또 오는** 형태다 — 그러면 감싸기가 한 겹 더 있는 것과 같다.
        rest = _skip_xargs_flags(args)
        if rest:
            return _inner_commands(rest)
    return []


#: 명령이 갈리는 자리 — **따옴표 밖**에 있을 때만이다.
#: 줄바꿈 · `;` · 파이프 · `&`(그리고 그것을 두 번 쓴 `&&`·`||`)
_STATEMENT_SEPS = ";\n\r|&"
#: 주석이 시작될 수 있는 자리 — `#` 바로 앞 글자가 이것이거나 줄 맨 앞일 때만 주석이다
#: (`a#b` · `$#` · `${#x}` · URL 의 `/#` 는 주석이 아니다).
_COMMENT_LEAD = " \t\n\r;&|()"


def _join_lines(command: str) -> str:
    """셸이 읽기 전에 하는 두 가지를 먼저 해 둔다 — **역슬래시 줄바꿈 잇기**와 **주석 걷기**.

    ★ 왜 (2026-09-30 반증 X1 · ISS-2026-09-30-jest-self-replication-guard):
      셸은 `rm -rf \\⏎~` 를 `rm -rf ~` 한 줄로 읽는데, 훅은 역슬래시 뒤 줄바꿈을 **이스케이프된
      글자**로 토큰에 붙여 `rm -rf '\\n~'` 처럼 엉뚱한 대상을 봤다 — `rm -rf \\⏎~` ·
      `git reset \\⏎--hard` · `node \\⏎-e "…jest…"` 전부 rc=0(실측). 긴 명령을 이렇게 쓰는
      일이 최근 7일 Bash 3,465건 중 16건이다(반증 실측).
    ★ 주석을 같이 걷는 이유: 주석 안의 역슬래시는 줄을 **안 잇는다.** 그런데 줄 가르기가
      `\\⏎` 를 이스케이프로 삼켜서, `# 메모 \\⏎rm -rf ~` 의 rm 이 주석 속에 숨었다(수리 전부터
      rc=0 — 이 수리 중 시험이 찾았다). 주석 안 홑따옴표(`# don't`)가 따옴표로 읽혀 다음 줄들을
      삼키던 것도 같은 자리에서 닫힌다. 주석은 셸이 실행하지 않으므로 걷어도 판정이 약해지지 않는다.
    · 셸 규칙 그대로: 따옴표 밖·겹따옴표 안의 `\\⏎` 는 사라진다. 홑따옴표 안은 글자 그대로다.
    · `\\\\⏎`(역슬래시 자체를 이스케이프)는 잇지 않는다 — 앞 글자와 짝이 먼저 맞는다.
    · 못 하는 것: heredoc 본문의 인용 규칙은 모른다(`_statement_pairs` 와 같은 한계).
    """
    if "\\\n" not in command and "#" not in command:
        return command
    out: list[str] = []
    quote = ""
    comment = False
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if comment:
            if ch == "\n":
                comment = False
                out.append(ch)
            i += 1
            continue
        if quote == "'":
            out.append(ch)
            if ch == "'":
                quote = ""
            i += 1
            continue
        if ch == "\\":
            nxt = command[i + 1] if i + 1 < n else ""
            if nxt == "\n":
                i += 2                     # 잇기 — 두 글자가 함께 사라진다
                continue
            out.append(ch)
            if nxt:
                out.append(nxt)
            i += 2
            continue
        if quote == '"':
            out.append(ch)
            if ch == '"':
                quote = ""
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch == "#" and (not out or out[-1] in _COMMENT_LEAD):
            comment = True
            i += 1
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _statement_pairs(command: str) -> list[tuple[str, str]]:
    """명령 문자열을 **따옴표를 지키면서** 문장 단위로 가른다 — [(문장, 그 뒤에 온 구분자)].

    ★ 구분자를 함께 돌려주는 이유 (2026-08-27 · 3차 반증 「오차단」의 처방):
      예전에는 어떤 구분자로 갈렸든 토큰 줄에 똑같이 `"\\n"` 을 넣어서, 뒤에서
      **파이프(`|`)와 그냥 나열(`;`·`&&`)을 구별할 수 없었다.** 그 탓에 `xargs` 판정이
      한 호출 안의 무관한 두 문장을 이어 붙여 유령 `xargs rm` 을 지어냈고, 평범한 명령이
      막혔다. 구분자 종류는 **여기서만** 알 수 있다 — 토큰이 된 뒤에는 이미 사라진 정보다.
      붙어 온 구분자(`&&`·`||`·`|&`)는 앞 문장의 것에 이어 붙인다. 그래야 파이프 하나(`|`)와
      OR(`||`)가 갈린다(둘 다 같은 글자라 개수로만 구별된다).

    ★ 왜 문자열 단계인가 (실측 2026-08-17 · 3차 반증):
      `shlex.split` 은 줄바꿈을 **공백처럼 먹어 없앤다.** 그래서 `echo x⏎rm -rf ~` 가
      `['echo','x','rm','-rf','~']` 한 뭉치로 와서 **첫 줄 명령 이름으로만** 판정됐고,
      둘째 줄부터는 안전장치가 통째로 꺼졌다(`rm -rf ~` · `reset --hard` · 강제 push ·
      창고 원본 삭제 · 커밋 검사 우회 전부 통과 — 실제 커밋 성사까지 확인).
      토큰을 아무리 잘 잘라도 **이미 사라진 구분자는 복원할 수 없다** — 그래서 shlex 앞에서 가른다.
      (`_SHELL_OPS` 의 `"\\n"` 이 한 번도 안 맞는 죽은 코드였던 것도 같은 이유다.
       목록에서 지우는 대신 **만드는 쪽**을 여기서 고쳤다.)

    ★ 반대편 오차단도 같은 원인이었다: `rm /tmp/x⏎cat <창고>/raw/note.md` 에서 **뒷줄의 읽기**가
      앞줄 때문에 막혔다. 줄이 갈리면 그것도 함께 풀린다.

    ★ 따옴표 안은 **건드리지 않는다.** 그래서 이런 것들이 안전하다 —
      `python3 -c "import os; print(x)"` · `grep -E "rm|mv" <파일>` · 여러 줄 커밋 메시지.
      (첫 수리에서는 토큰 단계에서 `;` 만 뗐고, 그 방식은 따옴표 안까지 떼서 `|` 는
       위험해 못 뗐다. 문자열 단계로 옮기면서 그 제약이 사라졌다 — `|`·`&` 도 함께 가른다.)

    ★ 못 가르는 것: `$(…)` 안쪽 · 백틱 안쪽 · heredoc 본문의 인용 규칙.
      본문 줄은 각각 독립 문장으로 보이므로 오히려 검사가 더 걸린다(안전한 방향).
    """
    parts: list[list[str]] = []
    buf = ""
    quote = ""
    esc = False
    for ch in command:
        if esc:
            buf += ch
            esc = False
            continue
        if ch == "\\" and quote != "'":       # 홑따옴표 안에서는 역슬래시도 그냥 글자다
            buf += ch
            esc = True
            continue
        if quote:
            buf += ch
            if ch == quote:
                quote = ""
            continue
        if ch in "\"'":
            quote = ch
            buf += ch
            continue
        if ch in _STATEMENT_SEPS:
            # ★ `>|` 는 파이프가 아니라 **덮어쓰기 강제** 연산자다 (실측 2026-08-17 · 3차 반증).
            #   여기서 갈라 버리면 `echo x >| <보호파일>` 이 두 문장이 되어 리다이렉트가
            #   사라진다 — 정규식은 `>|` 를 처리하도록 쓰여 있는데 **그 자리에 도달을 못 했다.**
            #   「막는다고 코드가 믿는데 안 막히는」 유형이라 특히 무겁다.
            if ch == "|" and buf.rstrip().endswith(">"):
                buf += ch
                continue
            if buf.strip():
                parts.append([buf, ch])
            elif parts:
                parts[-1][1] += ch            # `&&`·`||` — 앞 문장의 구분자에 이어 붙는다
            buf = ""
            continue
        buf += ch
    if buf.strip():
        parts.append([buf, ""])
    return [(s, sep) for s, sep in parts] or [(command, "")]


def _space_groups(command: str) -> str:
    """서브셸 괄호를 **띄어서** 돌려준다 (`(rm -rf ~)` → `( rm -rf ~ )`).

    ★ 실측 2026-09-03 (마지막 재검증): 괄호 서브셸 24종 중 **12종이 통과**했다 —
      `(rm -rf ~)` · `(rm -rf "$HOME")` · `(sudo rm -rf /)` · `(git reset --hard)` ·
      `(cd /tmp && rm -rf ~)` · `true && (rm -rf ~)` · `(rm -rf ~) &` 전부 rc=0.
      shlex 가 `(` 를 특수문자로 안 봐서 `(rm` 이 토큰 하나가 되고, 닫는 `)` 는 **경로에 붙어**
      `~)` 가 됐다. 서브셸 괄호는 **무심결에 흔히 쓰는 표기**라 이 구멍이 제일 넓었다.
      띄워 놓으면 `(`·`)` 가 토큰이 되고, 그 순간 `_walk_segments` 가 예전부터 갖고 있던
      괄호 처리(폴더 되돌리기)와 세그먼트 가르기가 **그대로 맞아 든다** — 판정 규칙을
      새로 만드는 대신 이미 있는 자리에 닿게 하는 수리다.

    · 따옴표 안은 건드리지 않는다 — `echo "(rm -rf ~)"` · `git commit -m '문구 (근거)'` 는 그대로다.
      (그래서 이 자리가 문자열 단계다. 토큰이 된 뒤에는 따옴표였는지 알 수 없다.)
    · **치환 괄호는 건드리지 않는다**: `$(…)` · `<(…)` · `>(…)` 와 산술 `$((…))`.
      띄우면 명령 치환 안쪽이 별개 문장으로 갈려 `rm $(echo <보호경로>)` 의 대상이 사라진다
      (= 판정이 약해지는 방향). 짝을 스택으로 기억해 **연 방식 그대로** 닫는다.
    · 짝이 안 맞는 `)`(예: `case x)` 의 패턴 끝)는 손대지 않는다 — 모르는 것은 안 건드린다.
    """
    out: list[str] = []
    stack: list[str] = []          # "grp" = 서브셸 · "sub" = 치환·산술
    quote = ""
    esc = False
    prev = ""                      # 바로 앞 글자(공백 포함) — `$(`·`<(`·`$((` 판별용
    for ch in command:
        if esc:
            out.append(ch)
            esc = False
            prev = ch
            continue
        if ch == "\\" and quote != "'":
            out.append(ch)
            esc = True
            prev = ch
            continue
        if quote:
            out.append(ch)
            if ch == quote:
                quote = ""
            prev = ch
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            prev = ch
            continue
        if ch == "(":
            # ★ `prev` 가 빈 글자면 **줄 맨 앞**이다 — `prev in "$<>"` 는 빈 글자에도 참이라
            #   (파이썬의 부분문자열 규칙) 맨 앞 `(` 가 전부 치환으로 읽혔다. `prev and` 필수.
            if (prev and prev in "$<>") or (prev == "(" and stack and stack[-1] == "sub"):
                stack.append("sub")
                out.append(ch)
            else:
                stack.append("grp")
                out.append(" ( ")
        elif ch == ")":
            kind = stack.pop() if stack else None
            out.append(" ) " if kind == "grp" else ch)
        else:
            out.append(ch)
        prev = ch
    return "".join(out)


#: 구분자가 **파이프**인가 — `a | b` · `a |& b`. `a || b`(OR) 는 파이프가 아니다.
def _is_pipe_sep(sep: str) -> bool:
    return sep.strip() in ("|", "|&")


def _space_redirects(command: str) -> str:
    """붙여 쓴 리다이렉트를 **띄어서** 돌려준다 (`:>파일` · `x>파일` · `>>파일`).

    ★ 실측 2026-08-17 (3차 반증): `:> <보호파일>`(붙여 쓴 비우기)이 모든 보호 구역에서
      통과했다. shlex 가 `:>` 를 토큰 하나로 주는데 리다이렉트 정규식은 앞에 숫자·`&` 만
      허용했기 때문이다. 정규식에 `:` 를 하나 더 끼워 넣는 대신 **연산자 앞뒤를 띄우는 한 자리**를
      둔다 — 그래야 `cat>파일`·`:>>파일` 같은 사촌들이 같은 수리로 함께 닫힌다
      (반증자 지적: *"잠근 것은 떠올린 형태뿐"*).

    · 따옴표 안은 건드리지 않는다 — `echo "a > b"` · 여러 줄 커밋 메시지는 그대로다.
    · `2>&1` · `&>` · `>&2` 는 연산자 전체를 한 덩어리로 지킨다(fd 표기를 쪼개면 안 된다).
    · 읽기(`<`)는 손대지 않는다 — 이 훅이 막는 것은 쓰기다.
    · 셸과 같은 해석이다: bash 도 `echo a>b` 를 「a 를 b 에 쓴다」로 읽는다.
    """
    out: list[str] = []
    quote = ""
    esc = False
    i, n = 0, len(command)
    while i < n:
        ch = command[i]
        if esc:
            out.append(ch)
            esc = False
            i += 1
            continue
        if ch == "\\" and quote != "'":
            out.append(ch)
            esc = True
            i += 1
            continue
        if quote:
            out.append(ch)
            if ch == quote:
                quote = ""
            i += 1
            continue
        if ch in "\"'":
            quote = ch
            out.append(ch)
            i += 1
            continue
        if ch != ">":
            out.append(ch)
            i += 1
            continue

        # 연산자 시작 자리 찾기 — 바로 앞의 fd 숫자(`2>`)나 `&`(`&>`)는 연산자의 일부다
        k = len(out)
        if k and out[k - 1] == "&":
            k -= 1
        else:
            while k and out[k - 1].isdigit():
                k -= 1
        if k and not out[k - 1].isspace():
            out.insert(k, " ")
        # 연산자 본체: `>` · `>>` · 뒤따르는 `|`(덮어쓰기 강제) · `&1`·`&-`(fd 복제)
        out.append(">")
        i += 1
        if i < n and command[i] == ">":
            out.append(">")
            i += 1
        if i < n and command[i] == "|":
            out.append("|")
            i += 1
        if i + 1 < n and command[i] == "&" and (command[i + 1].isdigit() or command[i + 1] == "-"):
            out.append("&")
            i += 1
            while i < n and command[i].isdigit():
                out.append(command[i])
                i += 1
            if i < n and command[i] == "-":
                out.append("-")
                i += 1
        if i < n and not command[i].isspace():
            out.append(" ")
    return "".join(out)


def _bash_layers(command: str, cwd: str) -> tuple[list[tuple[list[str], str, list]], list[str]]:
    """([(그 층의 토큰 전체, 그 층 시작 폴더, [(세그먼트, 폴더)])], [파싱 실패한 조각]).

    맨 위 줄이 안 읽히면 층이 하나도 안 나온다 — 호출부가 예전처럼 raw 정규식 폴백으로 넘긴다.
    """
    layers: list[tuple[list[str], str, list]] = []
    unparsed: list[str] = []
    queue: list[tuple[str, str, int]] = [(command, cwd, 0)]
    while queue and len(layers) < _MAX_LAYERS:
        cmd_str, base_cwd, depth = queue.pop(0)
        # 역슬래시 줄바꿈 잇기·주석 걷기 — 감싼 안쪽 문자열(`bash -c '…'`)도 셸이 다시 읽으므로 층마다.
        cmd_str = _join_lines(cmd_str)
        # ★ 문장을 **먼저** 가르고(따옴표 밖 구분자), 각 문장을 따로 shlex 에 넘긴다.
        #   shlex 에 통째로 넘기면 줄바꿈이 공백으로 먹혀 사라진다(3차 반증의 원인).
        #   갈린 자리에는 `"\n"` 토큰을 넣어 세그먼트 경계로 삼는다(`_SHELL_OPS` 에 있다).
        try:
            toks: list[str] = []
            # 붙여 쓴 리다이렉트를 먼저 띄운다(`:>파일` → `: > 파일`) — 안 띄우면 shlex 가
            # 토큰 하나로 줘서 리다이렉트 판정에 안 걸린다(실측 2026-08-17).
            # ★ 갈린 자리에 넣는 토큰은 **파이프면 `"|"`, 그 밖은 `"\n"`** 이다(2026-08-27).
            #   둘 다 `_SHELL_OPS` 라 세그먼트 경계 판정은 예전과 같고, 대신 뒤쪽
            #   `xargs` 판정이 「이 둘이 같은 파이프라인인가」를 알 수 있게 된다.
            # ★ 서브셸 괄호도 먼저 띄운다(`(rm -rf ~)` → `( rm -rf ~ )` — 2026-09-03).
            #   `_space_groups` 를 **먼저** 돌리는 이유: 치환 괄호(`>(…)`·`<(…)`) 판별이
            #   `>`·`<` 가 바로 앞에 붙어 있는지를 보는데, 리다이렉트 띄우기가 먼저 돌면
            #   그 `>` 가 떨어져 나가 치환을 서브셸로 오해한다.
            prev_sep = "\n"
            for i, (stmt, sep) in enumerate(
                    _statement_pairs(_space_redirects(_space_groups(cmd_str)))):
                if i:
                    toks.append(prev_sep)
                toks.extend(shlex.split(stmt, comments=False, posix=True))
                prev_sep = "|" if _is_pipe_sep(sep) else "\n"
        except ValueError:
            unparsed.append(cmd_str)
            continue
        units = _walk_segments(toks, base_cwd)
        layers.append((toks, base_cwd, units))
        if depth >= _MAX_UNWRAP_DEPTH:
            continue
        # 감싼 명령 꺼내기 — 문장 가르기가 **따옴표 안을 안 건드리므로** `-c "…"` 인자는
        # 통째로 남아 있다. 안쪽 문자열의 구분자는 다음 층에서 갈린다.
        for seg, seg_cwd in units:
            for inner in _inner_commands(seg):
                queue.append((inner, seg_cwd, depth + 1))
    return layers, unparsed


# ─── git 전역 옵션 표 (2026-08-27 · 3차 반증 축① 「정면 우회」의 처방) ─────────
#
# 무엇이 뚫려 있었나: 이 파서가 「값을 뒤 토큰으로 받는 전역 옵션」을 `-C`·`-c` **둘만**
# 알았다. 그래서 `git --git-dir .git stash` 에서 값 토큰(`.git`)을 하위 명령으로 오독했고,
# 진짜 하위 명령이 **모든 검사를 빠져나갔다.** 이 파서를 쓰는 검사가 전부 함께 뚫렸다 —
# 버리기·쓸어담기만이 아니라 `reset --hard`·강제 push·push·`core.hooksPath`·`--no-verify`
# 까지(반증자가 임시 저장소에서 실제로 실행해 성사되는 것을 확인했다).
# `=` 형(`--git-dir=.git`)은 막혔고 **공백형만** 뚫렸다 — 위장이 아니라 man 에 있는 정면 표기다.
#
# 목록은 git 2.50.1 에서 **실측**했다(임시 저장소에서 값을 먹는지 하나씩 확인):
#   값을 받는다   -C · -c · --git-dir · --work-tree · --namespace · --config-env ·
#                 --shallow-file · --attr-source     (+ 구버전에만 있던 --super-prefix)
#   값을 안 받는다 --no-pager 류 · --bare · --*-pathspecs · --exec-path(맨 형태는 경로만 찍고 끝)
#   `=` 형(`--exec-path=…`·`--list-cmds=…`)은 토큰 하나라 여기 목록이 필요 없다.
_GIT_GLOBAL_VALUE_OPTS = {
    "-C", "-c", "--git-dir", "--work-tree", "--namespace", "--config-env",
    "--shallow-file", "--attr-source", "--super-prefix",
}
_GIT_GLOBAL_FLAG_OPTS = {
    "--", "--version", "--help", "--exec-path", "--html-path", "--man-path", "--info-path",
    "--paginate", "--no-pager", "--no-replace-objects", "--no-lazy-fetch",
    "--no-optional-locks", "--no-advice", "--bare", "--literal-pathspecs",
    "--glob-pathspecs", "--noglob-pathspecs", "--icase-pathspecs",
}
# 모르는 전역 옵션이 끼었을 때 「값인가 하위 명령인가」를 가르는 잣대.
# 전량 목록일 필요는 없다 — 이 자리는 **모르는 옵션 뒤에서만** 쓰인다(아래 주석 참조).
_GIT_SUBCOMMANDS = {
    "add", "am", "annotate", "apply", "archive", "bisect", "blame", "branch", "bundle",
    "cat-file", "check-ignore", "checkout", "checkout-index", "cherry", "cherry-pick",
    "clean", "clone", "commit", "config", "count-objects", "describe", "diff", "difftool",
    "fetch", "filter-branch", "for-each-ref", "format-patch", "fsck", "gc", "grep",
    "hash-object", "help", "init", "log", "ls-files", "ls-remote", "ls-tree", "merge",
    "merge-base", "mergetool", "mv", "notes", "pull", "push", "range-diff", "read-tree",
    "rebase", "reflog", "remote", "repack", "replace", "reset", "restore", "revert",
    "rev-list", "rev-parse", "rm", "shortlog", "show", "show-ref", "sparse-checkout",
    "stash", "status", "stripspace", "submodule", "switch", "symbolic-ref", "tag",
    "update-index", "update-ref", "var", "verify-pack", "whatchanged", "worktree",
    "write-tree",
}


def _git_subcommand(args: list[str]) -> tuple[str | None, list[str]]:
    """git 전역 옵션을 건너뛰고 (하위 명령, 그 뒤 인자들) 을 돌려준다.

    ★ 모르는 전역 옵션을 만나면 **막는 쪽으로 기운다**: 값을 먹는지 알 수 없으므로,
      바로 뒤 토큰이 아는 하위 명령이면 그것을 쓰고(정상 통과), 아니면 그 토큰을 값으로 보고
      계속 찾는다. 이렇게 하면 앞으로 git 에 새 전역 옵션이 생겨도 같은 자리가 다시 안 뚫린다.
      대가: 없는 옵션을 적은 줄에서 뒤쪽 토큰이 하위 명령으로 읽힐 수 있다 — 그 줄은 git 자신도
      "unknown option" 으로 거절하므로 잃는 것이 없다.
    """
    i = 0
    unknown_global = False
    while i < len(args):
        a = args[i]
        if a in _GIT_GLOBAL_VALUE_OPTS:
            i += 2                                   # `--git-dir .git` — 다음 토큰은 값이다
            continue
        if a.startswith("-"):
            if (a.startswith("--") and "=" not in a and a not in _GIT_GLOBAL_FLAG_OPTS):
                unknown_global = True                # 값을 먹는지 모른다
            i += 1
            continue
        if unknown_global and a not in _GIT_SUBCOMMANDS:
            i += 1                                   # 모르는 옵션의 **값**일 수 있다 — 더 찾는다
            continue
        return a, args[i + 1:]
    return None, []


def _is_recursive_rm(flags_tokens: list[str]) -> bool:
    for t in flags_tokens:
        if t in ("--recursive", "-R"):
            return True
        if t.startswith("-") and not t.startswith("--"):
            if "r" in t or "R" in t:
                return True
    return False


def _rm_targets(args: list[str]) -> list[str]:
    targets, only_targets = [], False
    for a in args:
        if only_targets:
            targets.append(a)
            continue
        if a == "--":
            only_targets = True
            continue
        if a.startswith("-"):
            continue
        targets.append(a)
    return targets


def _system_danger_roots() -> list[str]:
    sys_dirs = ["/", "/Users", "/home", "/etc", "/usr", "/var", "/bin", "/sbin",
                "/lib", "/opt", "/System", "/Library", "/Applications", "/private", "/tmp"]
    roots = [_norm(d) for d in sys_dirs]
    roots.append(_norm("~"))
    roots.append(str(_REPO_ROOT))
    roots.append(_norm(_vault_root()))
    roots.append(_norm(_OLD_PM))
    roots.append(str(_REPO_ROOT / "_migration"))
    return roots


def _dangerous_delete_target(target: str, cwd: str, danger_roots: list[str]) -> bool:
    raw = target.rstrip("/")
    if "*" in raw or "?" in raw:
        raw = raw.split("*")[0].split("?")[0].rstrip("/") or "/"
    p = _resolve(raw, cwd)
    if _fold(p) in {_fold(r) for r in danger_roots}:
        return True
    home = _norm("~")
    for child in (home, str(_REPO_ROOT), _norm(_vault_root()), _norm(_OLD_PM), str(_REPO_ROOT / "_migration")):
        if _under(_norm(child), p):      # 대상이 그 뿌리를 통째로 덮는가
            return True
    return False


def _check_destructive_git_rm(seg: list[str], cwd: str) -> str | None:
    cmd = _effective_cmd(seg)
    if not cmd:
        return None
    name = os.path.basename(cmd[0])
    if name == "git":
        sub, rest = _git_subcommand(cmd[1:])
        if sub == "reset" and "--hard" in rest:
            return ("[안전 가드] `git reset --hard` 는 되돌리기 어려운 파괴적 명령입니다 — "
                    "사용자 사전 승인이 필요합니다. 사용자께 확인 후 진행하세요.")
        if sub == "push" and any(
            f == "-f" or f == "--force" or f.startswith("--force-with-lease")
            or f == "--force-if-includes" for f in rest
        ):
            return ("[안전 가드] force-push 는 원격 히스토리를 덮는 파괴적 명령입니다 — "
                    "사용자 사전 승인이 필요합니다. (PMCC git 은 로컬 전용 — push 자체가 계약 밖입니다.)")
    if name == "rm":
        args = cmd[1:]
        if _is_recursive_rm(args):
            danger_roots = _system_danger_roots()
            for tgt in _rm_targets(args):
                if _dangerous_delete_target(tgt, cwd, danger_roots):
                    return (f"[안전 가드] `rm -r` 대상 '{tgt}' 가 홈·repo·vault·백업 급의 위험 경로입니다 — "
                            "사용자 사전 승인이 필요합니다. (깊은 하위 폴더·scratch 등은 막지 않습니다.)")
    return None


# ─── git 경유 「저장 안 된 변경 버리기」 방지턱 (ISS-2026-08-27 · 한계 🔴 5번) ─
#
# 왜 필요한가: 결과가 셸 `rm` 과 같은데 형제 명령(`git rm`·`git mv`·`git clean`)만 골라 막혀
# 있었다. 작업 사본에 저장 안 된 변경이 1,642건 있다고 보고된 저장소에서 한 줄에 통째로
# 날아갈 수 있는 자리다(감사 2026-08-14 · 실측으로 rc=0 통과 확인).
#
# 경계 = **「작업 사본의 저장 안 된 변경을 지울 수 있는 형태」**. 그 하나로 긋는다:
#   · 막는다 — 작업 트리를 덮어쓰거나 치우는 형태, 그리고 쌓아 둔 stash 를 지우는 형태
#     (stash 안의 것도 아직 커밋 안 된 유일본이다)
#   · 안 막는다 — 읽기(`git stash list|show`) · 가지 이동/생성(`checkout -b`·`switch <가지>`) ·
#     되살리는 쪽(`stash pop|apply` — git 이 덮어쓸 상황이면 스스로 거절한다) ·
#     **인덱스만** 되돌리기(`git restore --staged`) · 적용 없이 검사만(`git apply --check`)
#   ★ `git restore --staged` 를 살려 두는 것은 취향이 아니다 — 커밋 검사에 걸렸을 때
#     이 파일과 lib/secret_scan.py 가 **그 명령을 안내문으로 권한다**. 막으면 안내가 거짓이 된다.
#
# 하드 차단이 아니라 **사유를 적으면 통과**하는 문이다(`PMCC_PUSH_ACK` 와 같은 계약).
# 근거: 파생 후보 CAND-20260819-010204 가 *"stash 는 차단 대신 경고가 맞을 수 있다"* 를
# 미결로 남겨 뒀다. 사유 통로는 그 둘의 중간이다 — 멈칫하게 하고 기록을 남긴다.
_DISCARD_HINT = (
    "[안전 가드] `git {what}` — 저장 안 된 작업 사본 변경을 지울 수 있는 명령입니다.\n"
    "  {why}\n"
    "  이 저장소는 커밋 안 된 변경을 많이 안고 돕니다 — 한 줄로 통째로 날아가는 자리라 "
    "멈춥니다(헌법 「안전 가드」: 파괴적 git 은 사용자 사전 승인).\n"
    "  무엇이 사라지는지 먼저 보세요: `git status --porcelain` · `git diff --stat`\n"
    "  승인을 받았다면 사유를 붙여 통과하세요(사유는 기록에 남습니다):\n"
    '    {ack}="사용자 승인 …" git {what}')

# `git apply` 중 **적용하지 않고 보기만** 하는 옵션 — 이것만 통과한다.
_APPLY_READONLY = ("--check", "--stat", "--summary", "--numstat")
# `git stash` 의 읽기 전용·되살리기 하위 명령 — 작업 트리를 지우지 않는다.
_STASH_SAFE_SUBS = ("list", "show", "pop", "apply", "branch", "create", "store")


def _stash_discards(rest: list[str]) -> bool:
    """`git stash …` 가 작업 트리를 치우거나 쌓아 둔 것을 지우는 형태인가.

    맨 `git stash`(하위 명령 없음)는 `git stash push` 와 같다 — 그래서 기본이 「지운다」다."""
    for a in rest:
        if not a.startswith("-"):
            return a not in _STASH_SAFE_SUBS
    return True


def _checkout_discards(rest: list[str], cwd: str) -> bool:
    """`git checkout …` 이 **경로를 겨냥한 되돌리기**인가(가지 이동은 아니다).

    가지 이름과 경로를 가르는 방법: `--` 뒤 · 강제/조각 선택 옵션 · 통째 표기 ·
    매직 경로지정자 · **실제로 있는 파일·폴더** · 피연산자 2개 이상(`<커밋> <경로>`).

    ★ 가지를 **만드는** 옵션이 있으면 피연산자는 <새 가지> <출발점> 이지 경로가 아니다
      (`git checkout -b feat/x origin/main`). 이 예외가 없으면 그 평범한 작업이 막힌다
      — 자기 리뷰에서 잡은 오차단이다. 강제 옵션이 함께 있으면 예외를 안 준다."""
    ops, after, force, branching = [], False, False, False
    for a in rest:
        if after:
            ops.append(a)
            continue
        if a == "--":
            after = True
            continue
        if a.startswith("--"):
            if a in ("--force", "--patch"):
                force = True
            elif a in ("--orphan", "--track", "--no-track"):
                branching = True
            continue
        if a.startswith("-") and a != "-":
            letters = a[1:]
            if "f" in letters or "p" in letters:
                force = True
            if "b" in letters or "B" in letters or "t" in letters:
                branching = True
            continue
        ops.append(a)
    if force:
        return True
    if after and ops:
        return True
    if branching:
        return False                                 # 가지 만들기 — 경로가 아니다
    if len(ops) >= 2:
        return True
    for op in ops:
        if _is_whole_tree_pathspec(op) or op.startswith(":"):
            return True
        if os.path.exists(_resolve(op, cwd)):
            return True
    return False


def _restore_discards(rest: list[str]) -> bool:
    """`git restore …` 가 **작업 트리**를 되돌리는가. 기본값이 작업 트리다(그래서 기본이 참)."""
    staged = worktree = False
    for a in rest:
        if a == "--":
            break
        if a.split("=", 1)[0] == "--staged":
            staged = True
        elif a.split("=", 1)[0] == "--worktree":
            worktree = True
        elif a.startswith("-") and not a.startswith("--") and a != "-":
            letters = a[1:]
            if "S" in letters:
                staged = True
            if "W" in letters:
                worktree = True
    return worktree or not staged


def _apply_discards(rest: list[str]) -> bool:
    """`git apply …` 가 실제로 적용하는가. 검사 전용 옵션이 하나라도 있으면 아니다.

    ★ 토큰이 **정확히 일치**할 때만 검사 전용으로 본다 — `--check=no` 같은 표기로 판정만
      비껴가는 길을 막는다(자기 두들기기에서 통과하던 형태. git 자신은 그 표기를 거절한다)."""
    return not any(a in _APPLY_READONLY for a in rest)


def _switch_discards(rest: list[str]) -> bool:
    """`git switch …` 가 변경을 버리고 옮기는가(`checkout -f` 의 현대 표기)."""
    for a in rest:
        if a == "--":
            break
        if a in ("--discard-changes", "--force"):
            return True
        if a.startswith("-") and not a.startswith("--") and a != "-" and "f" in a[1:]:
            return True
    return False


_DISCARD_WHY = {
    "stash": "작업 트리의 변경을 치웁니다(`-u` 면 추적 안 된 새 파일까지). "
             "`git stash drop|clear` 는 치워 둔 것을 지웁니다.",
    "checkout": "경로를 적은 checkout 은 그 파일의 저장 안 된 변경을 되돌립니다.",
    "restore": "restore 는 기본이 **작업 트리**입니다 — 인덱스만 되돌리려면 `--staged` 를 쓰세요.",
    "apply": "패치가 작업 트리의 파일을 덮어씁니다(`--check`·`--stat` 은 그대로 통과합니다).",
    "switch": "변경을 버리고 가지를 옮깁니다(`checkout -f` 와 같은 일).",
}


def _check_worktree_discard(seg: list[str], cwd: str, ack_tokens: list[str]) -> str | None:
    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "git":
        return None
    sub, rest = _git_subcommand(cmd[1:])      # `git -C <경로> stash -u` 도 여기서 풀린다
    hit = ((sub == "stash" and _stash_discards(rest))
           or (sub == "checkout" and _checkout_discards(rest, cwd))
           or (sub == "restore" and _restore_discards(rest))
           or (sub == "apply" and _apply_discards(rest))
           or (sub == "switch" and _switch_discards(rest)))
    if not hit:
        return None
    what = " ".join([sub] + list(rest))[:120]
    if _ack_or_misfire(_ACK_DISCARD, ack_tokens, "Bash", " ".join(cmd)[:200]):
        return None
    return _DISCARD_HINT.format(what=what, why=_DISCARD_WHY[sub], ack=_ACK_DISCARD)


# ─── 커밋 전 검사 우회 차단 (ISS-2026-08-13-repo-safety ②) ──────────────────
# 값을 뒤 토큰으로 받는 짧은 옵션 — 그 값 안의 글자는 플래그가 아니다(메시지 오차단 방지).
_COMMIT_VALUE_FLAGS = set("mFCctu")
_COMMIT_SCAN_HINT = (
    "[안전 가드] 커밋 전 열쇠·개인정보 검사를 우회하는 옵션입니다 — 차단합니다.\n"
    "  검사에 걸렸다면 섞인 것을 인덱스에서 빼거나(`git restore --staged <경로>`), "
    "지어낸 값이라 확실하면 사유를 붙여 통과하세요:\n"
    '    PMCC_COMMIT_SCAN_ACK="사유" git commit -m "…"\n'
    "  (검사가 실제로 무엇을 잡았는지는 커밋을 그냥 실행하면 stderr 로 나옵니다 — 값은 출력되지 않습니다.)")


def _commit_bypass_flag(args: list[str]) -> bool:
    """`git commit` 인자에 --no-verify / -n 이 있는가. 옵션 **값**은 건너뛴다."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            break
        if a.startswith("--"):
            if a == "--no-verify":
                return True
            i += 1
            continue
        if a.startswith("-") and len(a) > 1:
            letters = a[1:]
            if "n" in letters:
                return True
            if letters[-1] in _COMMIT_VALUE_FLAGS:
                i += 2      # 다음 토큰은 메시지·파일명 — 플래그로 읽지 않는다
                continue
            i += 1
            continue
        i += 1
    return False


def _check_commit_bypass(seg: list[str], _cwd: str = "") -> str | None:
    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "git":
        return None
    args = cmd[1:]
    sub, rest = _git_subcommand(args)
    if sub != "commit":
        return None
    if _commit_bypass_flag(rest):
        return _COMMIT_SCAN_HINT
    # `git -c core.hooksPath=… commit` — 훅 경로를 갈아끼워 게이트를 통째로 끄는 우회
    for a in args:
        if "core.hookspath" in a.lower():
            return _COMMIT_SCAN_HINT
    return None


# ─── git 훅 경로 갈아끼우기 차단 (2026-08-17 · 3차 반증 지시 ②) ──────────────
# `core.hooksPath` 를 바꾸면 커밋 검사(열쇠·개인정보)가 통째로 꺼진다. `git -c …` 형태는
# 예전부터 `git commit` 에 한해 막고 있었는데, ⓐ `git config` 로 **영구히** 바꾸는 길과
# ⓑ `GIT_CONFIG_KEY_*` 환경변수로 같은 일을 하는 길이 열려 있었다(둘 다 동등 경로).
_HOOKSPATH_CANON = "command-center/githooks"      # tools/precommit_scan.py HOOKS_PATH_VALUE
_HOOKSPATH_READ_FLAGS = {"--get", "--get-all", "--get-regexp", "--get-urlmatch", "--list", "-l"}
_HOOKSPATH_SCOPE_FLAGS = {"--global", "--system", "--worktree", "--file", "-f"}
_HOOKSPATH_UNSET_FLAGS = {"--unset", "--unset-all", "--remove-section"}
_HOOKSPATH_HINT = (
    "[안전 가드] git 훅 경로(core.hooksPath)를 바꾸는 명령입니다 — 차단합니다.\n"
    "  이 값이 바뀌면 커밋 전 열쇠·개인정보 검사가 통째로 꺼집니다(끄는 순간 흔적도 안 남습니다).\n"
    f"  정본 값으로 되돌리는 것은 그대로 통과합니다: `git config core.hooksPath {_HOOKSPATH_CANON}`\n"
    "  읽기(`git config --get core.hooksPath`)도 통과합니다.")


def _mentions_hookspath(text: str) -> bool:
    return "core.hookspath" in str(text).lower()


def _check_hookspath(seg: list[str], ack_tokens: list[str]) -> str | None:
    """훅 경로를 갈아끼우는 세 가지 길(`-c` · `git config` · 환경변수)을 함께 본다."""
    # ⓒ 환경변수 형태는 명령이 무엇이든 본다 — `export …` 로 미리 깔아 두는 길이 있다
    for t in ack_tokens or []:
        if t.upper().startswith("GIT_CONFIG_KEY_") and _mentions_hookspath(t):
            return _HOOKSPATH_HINT

    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "git":
        return None
    args = cmd[1:]

    # ⓐ `git -c core.hooksPath=… <무엇이든>` — 그 실행에만 갈아끼운다(commit 외 hook 도 있다)
    for i, a in enumerate(args):
        if a == "-c" and i + 1 < len(args) and _mentions_hookspath(args[i + 1]):
            return _HOOKSPATH_HINT
        if a.startswith("-c") and len(a) > 2 and _mentions_hookspath(a):
            return _HOOKSPATH_HINT

    # ⓑ `git config …`
    sub, rest = _git_subcommand(args)
    if sub != "config" or not any(_mentions_hookspath(a) for a in rest):
        return None
    flags = {a.lower() for a in rest if a.startswith("-")}
    if flags & _HOOKSPATH_READ_FLAGS:
        return None                                   # 읽기다
    if flags & (_HOOKSPATH_UNSET_FLAGS | _HOOKSPATH_SCOPE_FLAGS):
        return _HOOKSPATH_HINT
    values = [a for a in rest if not a.startswith("-") and not _mentions_hookspath(a)]
    if not values:
        return None                                   # 값이 없으면 읽기(옛 표기)
    # ★ 정본 값으로 되돌리는 것은 통과 — 복구 경로까지 막으면 고칠 길이 없어진다
    canon = _norm(str(_REPO_ROOT / _HOOKSPATH_CANON))
    if all(_under(_resolve(v, str(_REPO_ROOT)), canon) for v in values):
        return None
    return _HOOKSPATH_HINT


# ─── 몰아넣기 커밋 방지턱 (ISS-2026-08-14-foundation-audit P10) ──────────────
# 헌법 「안전 가드」: *커밋은 명시 파일 지정으로만* (`git add <개별 경로>` — `add -A`·`add .` 금지).
# 그 규칙은 2026-08-12 에 헌법에 올랐는데 **코드는 안 막고 있었다**(실측: 이 수리 전 통과).
# 근거 실사고 2건 — 병렬 세션·위임이 도는 중에 스윕으로 담아 **남의 작업이 쓸려 들어간**
# 커밋 a156da7 · 8b04f54.
#
# ★ 2차 반증(2026-08-19)이 실사격으로 찾아낸 **git 표준 표기** 6종을 뒤이어 막았다:
#   `:/` · `:(top)` · `--al`/`--a`(긴 옵션 축약) · `"*"` · `./.` · `:`(빈 매직).
#   전부 임시 저장소에서 **실제로 전량 스테이징되는 것을 확인**하고 넣었다(git 2.50.1).
#   위장이 아니라 정면 경로라서 「변수 경유·python 경유」와 같은 급으로 둘 수 없었다.
#
# ★ 못 막는 형태 (자물쇠가 아니라 방지턱이다 — `tests/test_safety_guard.py::AddSweepKnownGaps`
#   가 이름으로 못 박는다). **아래는 전부 실제 git 으로 확인하고 적은 것이다**:
#   ⓐ 위장 계열 — 변수 경유(`A="-A"; git add $A`) · 명령 치환 · 스크립트 파일 ·
#      셸 함수/별칭 · `python3 -c` 경유
#   ⓑ 다른 명령이라 이 검사 밖 — `git commit -a`(추적 파일 전량) · `git add -u`(경로 없음) ·
#      저장소 뿌리를 경로로 지정(`git add /…/PMCC`)
#   ⓒ 전량은 아니지만 「명시 파일 지정」도 아닌 것 — 별표 부분 스윕(`git add "*.py"` 는 하위
#      폴더까지 훑는다) · `:(glob)*`(맨 위 한 겹) · 제외만 적기(`git add ":!x"` = 나머지 전량) ·
#      경로 목록을 파일에서 읽기(`--pathspec-from-file=…` — 훅은 그 파일 안을 못 본다)
#   ⓑ·ⓒ 는 결과가 스윕과 같거나 비슷하지만 **이번 위임 범위 밖**이라 손대지 않았다.
_SWEEP_HINT = (
    "[안전 가드] `git {sub} {tok}` — 한꺼번에 몰아 담는 커밋을 차단합니다({why}).\n"
    "  커밋은 **명시 파일 지정으로만** 합니다(헌법 「안전 가드」).\n"
    "  근거: 병렬 세션·위임이 도는 중에 쓸어 담아 **남의 작업이 쓸려 들어간** 실사고 3건 "
    "— a156da7 · 8b04f54 · 2026-08-20(이름을 댄 add 2개에 남의 파일 9개가 함께 봉인됨).\n"
    "  이렇게 하세요: `git commit --only <경로1> <경로2> …`  (무엇이 바뀌었는지는 먼저 "
    "`git status --porcelain`)\n"
    "  미리보기는 그대로 통과합니다: `git add --dry-run -A` (아무것도 담기지 않습니다)")


# git 문서상 `-A` 와 같은 뜻인 긴 옵션들. **축약형까지 본다** — 아래 `_long_opt_prefix` 참조.
_ADD_SWEEP_LONG = ("--all", "--no-ignore-removal")
_ADD_DRYRUN_LONG = "--dry-run"


def _long_opt_prefix(head: str, full: str) -> bool:
    """`head` 가 긴 옵션 `full` 의 **축약형**인가 — git 은 모호하지 않은 앞부분을 받아 준다.

    실측(git 2.50.1): `git add --al` · `git add --a` 는 `--all` 로 풀려 **전량 스테이징**된다.
    `--no-ignore-r…` 도 같다. 그래서 완전 일치만 보던 예전 판정은 한 글자로 빠져나갔다.

    ★ 너무 짧아 git 이 「모호하다」며 거절할 형태(`--n` 등)까지 걸릴 수 있는데, 그건 어차피
      실행되지 않는 명령이라 막아도 잃는 것이 없다 — 판정은 단순한 쪽이 안전하다.
    ★ 반대 방향(`--no-all` = `--ignore-removal`, 스윕이 **아님**)은 여기 안 걸린다:
      `--no-a` 는 `--no-ignore-removal` 의 앞부분이 아니다(다섯째 글자에서 갈린다).
    """
    return len(head) >= 3 and full.startswith(head)


def _is_whole_tree_pathspec(a: str) -> bool:
    """경로지정자가 **통째**(저장소 전체·현재 폴더 전체)를 가리키는가.

    잡는 것 — 전부 임시 저장소에서 전량 스테이징을 확인하고 넣었다(git 2.50.1):
      · `.` `./` `./.` `././` — 돌려 적은 현재 폴더(`os.path.normpath` 로 접는다)
      · `*` `**` — **셸이 아니라 git 이** 푸는 와일드카드라 하위 폴더까지 담긴다
      · `:` `:/` `:(top)` `:(top)*` — 매직 경로지정자의 「뿌리부터 전부」 형태

    안 잡는 것(= 명시 지정이거나 전량이 아니다):
      · `:/command-center` `:(top)repos.md` — 매직 **뒤에 경로가 붙으면** 그 대상만이다
      · `:(glob)*` `:(top,glob)*` — glob 매직이 붙으면 별표가 폴더 경계를 안 넘는다(실측: 맨 위 한 겹)
      · `:!x` `:(exclude)x` — 제외 표기. **실측상 나머지 전량이 담기지만** 이번 범위 밖이라
        막지 않고 `AddSweepKnownGaps` 에 이름으로 남겼다
      · `..` `/` `""` — 통째가 아니거나 git 이 스스로 거절한다
    """
    magic = False
    glob_magic = False
    if a.startswith(":"):
        magic = True
        body = a[1:]
        if body.startswith("("):
            end = body.find(")")
            if end < 0:
                return False                      # 깨진 매직 표기 — 판정하지 않는다
            glob_magic = "glob" in [w.strip() for w in body[1:end].split(",")]
            body = body[end + 1:]
        elif body.startswith("/"):
            body = body[1:]
        elif body.strip():
            return False                          # `:!x` 등 — 위 주석 참조
        a = body
    a = a.strip()
    if not a:
        return magic                              # `:` `:/` `:(top)` = 전량 / 빈 토큰은 대상 아님
    if a in ("*", "**") and not glob_magic:
        return True
    return os.path.normpath(a) == "."


def _add_sweep_token(args: list[str]) -> str | None:
    """`git add` 인자가 **스윕**이면 그 표기를 돌려준다(아니면 None).

    스윕으로 보는 것: `-A`(붙여 쓴 `-Av` 포함) · `--all`·`--no-ignore-removal`(git 문서상 -A 와
    동의) **와 그 축약형**(`--al`·`--a`) · 통째를 가리키는 경로지정자(`_is_whole_tree_pathspec`
    — `.` `./.` `*` `:/` `:(top)` …). `--` 뒤도 같다.

    ★ `--dry-run`·`-n` 이 있으면 **스윕이 아니다** — 그 형태는 목록만 찍고 인덱스를 안 건드린다.
      읽기까지 막으면 "무엇이 담길지 미리 보는" 정상 경로가 사라지고, 오차단은 규칙을 죽인다.
      미리보기도 축약된다(`--d`·`--dry`) — 실측: 인덱스가 안 바뀐다. 그래서 축약형도 미리보기로 본다.
    ★ 짧은 옵션을 글자 단위로 보는 것이 안전한 이유: `git add` 의 짧은 옵션 중 **값을 받는 것이
      없다**(-n -v -f -i -p -e -u -A -N). 그래서 `-Av` 를 쪼개 읽어도 남의 값을 먹지 않는다.
    """
    sweep = None
    dry = False
    after_dashdash = False
    for a in args:
        if after_dashdash:
            if _is_whole_tree_pathspec(a):
                sweep = sweep or a
            continue
        if a == "--":
            after_dashdash = True
            continue
        if a.startswith("--"):
            head = a.split("=", 1)[0]
            if any(_long_opt_prefix(head, full) for full in _ADD_SWEEP_LONG):
                sweep = sweep or a
            elif _long_opt_prefix(head, _ADD_DRYRUN_LONG):
                dry = True
            continue
        if a.startswith("-") and a != "-":
            letters = a[1:]
            if "A" in letters:
                sweep = sweep or a
            if "n" in letters:
                dry = True
            continue
        if _is_whole_tree_pathspec(a):
            sweep = sweep or a
    return None if dry else sweep


# ─── 남은 몰아 담기 형태 (ISS-2026-08-27-risk-fixes-small · 한계 🔴 6번) ─────
#
# 위 방지턱이 막던 것은 「전량 표기」(-A·--all·`.`·`:/`…)뿐이었고, **결과가 같은 여섯 형태**가
# 남아 있었다. 전부 실제 git 으로 확인하고 적는다(git 2.50.1):
#   ⓐ `git commit -a` — 인덱스를 건너뛰고 **추적 중인 파일 전량**을 담는다. 2026-08-20 실사고의
#      처방이 `--only` 였는데, 그 반대편 문이 열려 있었다
#   ⓑ `git add -u`(경로 없음) — 추적 중인 파일의 변경 전량. 경로를 적으면 명시 지정이라 통과
#   ⓒ 저장소 뿌리를 경로로 — `git add <저장소>` · `git add ..`(상위로 올라가 통째로 덮는 형태)
#   ⓓ 별표 — `git add "*.py"` 는 git 이 풀어서 **하위 폴더까지** 훑는다. 셸이 푸는 `lib/*.py` 도
#      「사람이 이름을 댄 것」이 아니라 그때 있던 파일 목록이라 같은 자리에 둔다(오차단 감수 —
#      대안이 분명하다: 파일을 하나씩 적으면 된다)
#   ⓔ 제외만 적기 — `git add ":!x"` 는 **나머지 전량**이 담긴다. 양성 경로가 하나라도 있으면 통과
#   ⓕ `--pathspec-from-file=…` — 훅은 그 파일 안을 못 본다. 원리적으로 판정 불가라 막는다
#
# ★ 여전히 안 막는 것: **경로를 안 적는 평범한 커밋**(`git commit -m "…"`). 인덱스에 이미
#   담긴 것을 그대로 봉인하는 길이라 2026-08-20 실사고의 형태이지만, 여기서 막으면 모든 커밋이
#   막힌다. 헌법이 `--only` 를 규약으로 세운 자리이지 훅이 막는 자리가 아니다(방지턱의 경계).
_EXCLUDE_MAGIC_WORDS = ("exclude",)
_PATHSPEC_FROM_FILE = "--pathspec-from-file"


def _pathspec_body(a: str) -> tuple[str, bool]:
    """(매직 표기를 벗긴 경로 부분, 제외 표기인가). `_is_whole_tree_pathspec` 와 같은 문법."""
    if not a.startswith(":"):
        return (a, False)
    body = a[1:]
    if body.startswith("("):
        end = body.find(")")
        if end < 0:
            return (body, False)                     # 깨진 매직 — 경로로만 본다
        words = [w.strip() for w in body[1:end].split(",")]
        return (body[end + 1:], any(w in _EXCLUDE_MAGIC_WORDS for w in words))
    if body[:1] in ("!", "^"):
        return (body[1:], True)
    if body.startswith("/"):
        return (body[1:], False)
    return (body, False)


def _sweep_path_reason(a: str, cwd: str) -> str | None:
    """이 경로지정자가 「몰아 담기」인가 — 사람이 읽는 사유 또는 None."""
    if _is_whole_tree_pathspec(a):
        return "저장소 전체를 가리키는 표기"
    body, excluded = _pathspec_body(a)
    if excluded:
        return None                                  # 제외는 아래 「제외만 적기」가 센다
    if any(ch in body for ch in "*?"):
        return "별표(와일드카드) — 그때 있던 파일이 통째로 담긴다"
    if not body.strip():
        return None
    p = _resolve(body, cwd)
    here = _norm(cwd or os.getcwd())
    if _fold(p) == _fold(str(_REPO_ROOT)) or _under(str(_REPO_ROOT), p):
        return "저장소 뿌리를 경로로 지정"
    if _fold(p) == _fold(here) or _under(here, p):
        return "지금 폴더를 통째로 덮는 상위 경로"
    if os.path.isdir(os.path.join(p, ".git")):
        return "저장소 뿌리를 경로로 지정"
    return None


def _has_substitution(args: list[str]) -> bool:
    """명령 치환(`$(…)`·백틱)이 낀 줄인가 — 그러면 **토큰 경계를 믿을 수 없다.**"""
    return any(("$(" in a or "`" in a) for a in args)


def _add_operands(args: list[str]) -> list[str]:
    """`git add` 인자에서 경로지정자만. 짧은 옵션은 값을 받지 않는다(위 `_add_sweep_token` ★)."""
    out, after = [], False
    for a in args:
        if after:
            out.append(a)
            continue
        if a == "--":
            after = True
            continue
        if a.startswith("-") and a != "-":
            continue
        out.append(a)
    return out


# `git commit` 의 긴 옵션 중 **값을 뒤 토큰으로 받는 것** — 그 값은 경로가 아니다.
_COMMIT_VALUE_LONG = ("--message", "--file", "--reuse-message", "--reedit-message",
                      "--author", "--date", "--cleanup", "--untracked-files",
                      "--gpg-sign", "--squash", "--fixup", "--trailer", "--pathspec-from-file")


def _commit_operands(args: list[str]) -> list[str]:
    """`git commit` 인자에서 경로지정자만 — 옵션 **값**(메시지 등)은 경로가 아니다."""
    out, after, i = [], False, 0
    while i < len(args):
        a = args[i]
        if after:
            out.append(a)
            i += 1
            continue
        if a == "--":
            after = True
            i += 1
            continue
        if a.startswith("--"):
            i += 2 if ("=" not in a and a in _COMMIT_VALUE_LONG and i + 1 < len(args)) else 1
            continue
        if a.startswith("-") and a != "-":
            letters = a[1:]
            i += 2 if (letters and letters[-1] in _COMMIT_VALUE_FLAGS and i + 1 < len(args)) else 1
            continue
        out.append(a)
        i += 1
    return out


def _add_flag(args: list[str], long_names: tuple[str, ...], short: str = "") -> str | None:
    """`git add` 인자에서 옵션을 찾는다 — 이 명령의 짧은 옵션은 **값을 받지 않는다**."""
    for a in args:
        if a == "--":
            break
        if a.startswith("--"):
            head = a.split("=", 1)[0]
            if any(_long_opt_prefix(head, full) for full in long_names):
                return a
            continue
        if short and a.startswith("-") and a != "-" and short in a[1:]:
            return a
    return None


def _commit_flag(args: list[str], long_names: tuple[str, ...], short: str = "") -> str | None:
    """`git commit` 인자에서 옵션을 찾는다 — 옵션 **값**(메시지·작성자)은 건너뛴다.

    안 건너뛰면 `git commit -m "-abc"` 의 메시지가 `-a` 로 읽혀 오차단이 난다(실측 위험).

    ★ 붙여 쓴 묶음은 **왼쪽부터** 읽다가 값을 먹는 글자에서 멈춘다 — `-ma` 는 「-a 와 -m」이
      아니라 **메시지가 'a'** 다(git 문법). 안 멈추면 `git commit -mabc` 가 오차단된다."""
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--":
            break
        if a.startswith("--"):
            head = a.split("=", 1)[0]
            if any(_long_opt_prefix(head, full) for full in long_names):
                return a
            i += 2 if ("=" not in a and a in _COMMIT_VALUE_LONG and i + 1 < len(args)) else 1
            continue
        if a.startswith("-") and a != "-":
            letters = a[1:]
            value_at = None
            for idx, ch in enumerate(letters):
                if short and ch == short:
                    return a
                if ch in _COMMIT_VALUE_FLAGS:
                    value_at = idx
                    break
            if value_at is None:
                i += 1
            else:
                # 값이 붙어 있으면(`-mfix`) 다음 토큰은 값이 아니다
                i += 1 if value_at < len(letters) - 1 else 2
            continue
        i += 1
    return None


def _check_stage_sweep(seg: list[str], cwd: str = "") -> str | None:
    """`git add`·`git commit` 이 「명시 파일 지정」이 아닌 형태인가."""
    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "git":
        return None
    sub, rest = _git_subcommand(cmd[1:])      # `git -C <경로> add -A` 도 여기서 풀린다
    if sub not in ("add", "commit"):
        return None

    finder = _add_flag if sub == "add" else _commit_flag
    if sub == "add":
        tok = _add_sweep_token(rest)          # 기존 판정(-A·--all·통째 경로지정자)
        if tok:
            return _SWEEP_HINT.format(sub="add", tok=tok, why="저장소 전체")
        if _add_flag(rest, (_ADD_DRYRUN_LONG,), short="n"):
            return None                       # 미리보기 — 인덱스를 안 건드린다
        ops = _add_operands(rest)
        update = _add_flag(rest, ("--update",), short="u")
        if update and not ops:
            return _SWEEP_HINT.format(sub="add", tok=update,
                                      why="추적 중인 파일의 변경 전량 · 경로를 안 적었다")
    else:
        if _commit_flag(rest, (_ADD_DRYRUN_LONG,)):   # `git commit --dry-run` — 담지 않는다
            return None
        allf = _commit_flag(rest, ("--all",), short="a")
        if allf:
            return _SWEEP_HINT.format(sub="commit", tok=allf,
                                      why="인덱스를 건너뛰고 추적 중인 파일 전량")
        ops = _commit_operands(rest)

    if finder(rest, (_PATHSPEC_FROM_FILE,)):
        return _SWEEP_HINT.format(sub=sub, tok=_PATHSPEC_FROM_FILE,
                                  why="경로 목록을 파일에서 읽는다 — 훅은 그 안을 못 본다")
    if _has_substitution(rest):
        # ★ 명령 치환이 끼면 **토큰 경계가 실제 셸과 다르다** — 경로 판정을 하지 않는다.
        #   실측(자기 두들기기 2026-08-27): 여러 줄 커밋 본문을 `-m "$(cat <<'EOF' …)"` 로
        #   넘길 때 본문 안의 따옴표에서 shlex 가 토큰을 잘못 끊고, 그렇게 갈라진 조각에
        #   별표가 들어 있으면 **정상 커밋이 막혔다**(이 수리의 커밋 자체가 막혔다).
        #   여기서 잃는 것: 치환이 낀 줄의 경로 판정. 그 형태는 원래 「위장 계열」로
        #   못 막는다고 적어 둔 자리다(AddSweepKnownGaps) — 새로 생기는 구멍이 아니다.
        #   플래그 판정(-a·-u·-A·--pathspec-from-file)은 **위에서 이미 끝났다.**
        return None
    excluded = 0
    positive = 0
    for op in ops:
        _body, is_excl = _pathspec_body(op)
        if is_excl:
            excluded += 1
            continue
        positive += 1
        why = _sweep_path_reason(op, cwd)
        if why:
            return _SWEEP_HINT.format(sub=sub, tok=op, why=why)
    if excluded and not positive:
        return _SWEEP_HINT.format(sub=sub, tok="제외 표기만",
                                  why="빼는 것만 적으면 나머지가 전량 담긴다")
    return None


def _check_push(seg: list[str], ack_tokens: list[str]) -> str | None:
    """`git push` — 사유 없이는 차단. force-push 는 앞선 파괴적 판정이 이미 하드 차단한다."""
    cmd = _effective_cmd(seg)
    if not cmd or os.path.basename(cmd[0]) != "git":
        return None
    sub, _rest = _git_subcommand(cmd[1:])
    if sub != "push":     # `git stash push` 는 sub == "stash" 라 여기 안 걸린다
        return None
    if _ack_or_misfire(_ACK_PUSH, ack_tokens, "Bash", " ".join(cmd)[:200]):
        return None
    return ("[안전 가드] PMCC git 은 로컬 전용입니다 — push 는 사용자 승인 사항입니다(헌법 §3-1·§8).\n"
            "  제품 레포도 같습니다: 로컬 커밋까지가 에이전트 몫이고 push·PR 은 사용자가 정합니다.\n"
            "  승인을 받았다면 사유를 붙여 통과하세요(사유는 기록에 남습니다):\n"
            f'    {_ACK_PUSH}="사용자 승인 …" git push …\n'
            f"  기록: {_ack_log_path()}")


# ─── node -e 로 jest 띄우기 차단 (ISS-2026-09-30-jest-self-replication-guard) ───
# 무엇이 일어났나 (원인 보고 outbox/MISC-2026-09-30-mac-reboot/run-20260930-122106-*.md · 확인함):
#   검증 담당이 「cd 금지」를 지키려고 `node -e "process.chdir(…); require(…/react-scripts/scripts/test.js)"`
#   로 시험을 띄웠다. jest 작업자는 `execArgv: process.execArgv` 로 뜨므로(jest-worker 23.2.0
#   `build/worker.js:90`) 자식도 `-e <스크립트>` 를 받아 **작업자 대신 jest 전체를 다시 돌린다.**
#   자식마다 13개(코어 14 - 1)씩 → 약 8분 만에 node 1,187개 → 메모리 바닥 → 감시 기능이 맥을
#   재시작(2026-09-30 11:17·11:42 두 번). (소유자 맥 고유 사정은 공유본에서 뺌)
# 판정: 세그먼트의 실제 명령이 node 이고, **스크립트 이름보다 앞에** -e·-p·--eval·--print
#   (붙여 쓴 `-pe` · `--eval=…` 포함)가 있고, 그 세그먼트(또는 명령의 대입 자리)에 jest 계열
#   낱말이 보이면 막는다. 스크립트 **뒤**의 `-e` 는 그 스크립트의 인자라 안 본다(jest 의 `-e` =
#   --expand). `-e` 없이 node 로 스크립트를 부르는 것은 작업자가 `-e` 를 물려받지 않아 막지 않는다.
# ★ 하드 차단이다 — 사유 문(ACK)을 두지 않는다. 같은 일을 하는 안전한 한 줄이 있고
#   (아래 `_SAFE_FE_TEST_LINE` · 2026-09-30 실측), 사유로 열면 그 자리에서 맥이 멈춘다.
# ★ 2026-09-30 재수리(반증 X1): npx·`npm exec`·xargs·`find -exec`·parallel 뒤의 node 는 `_node_calls`
#   가 이 규칙 안에서 푼다. caffeinate·arch·script·watch·`if`·`!`·`while`·`case` 패턴·역슬래시
#   줄바꿈은 공용 자리(`_WRAPPERS`·`_peel`·`_join_lines`)에서 고쳐 다른 규칙도 함께 닫혔다.
# ★ 못 막는 것(방지턱이지 자물쇠가 아니다 — 시험이 이름으로 못 박는다):
#   코드를 변수·명령 치환으로 넘기기(`node -e "$CODE"`) · `-r ./파일` 로 미리 부르는 파일 안에서
#   jest 를 돌리기 · 표에 없는 값옵션이 `-e` 앞에서 숫자 아닌 값을 공백으로 받는 경우 · 다른 실행기
#   (bun·deno·`yarn node`·`pnpm exec`) · 셸 따옴표로 숨긴 옵션(`node $'-e' …`) · 글자를 쪼개 숨긴 jest
#   (`'je'+'st'` · `e`) · 명령을 **문자열 하나**로 넘기는 실행기(`npx -c '…'` · `watch -n 5 '…'`) ·
#   node 이름을 변수·치환으로 부르기(`$(which node) -e …` · `"$NODE" -e …`).
#   반대로 **더 막는 것**: heredoc 본문 한 줄이 `node -e … jest` 로 시작하면 커밋 메시지여도 막힌다
#   (본문 줄을 독립 문장으로 보는 기존 규칙 — `_statement_pairs` 주석). `-m "…"` 나 `-F <파일>` 로 쓰면 된다.
_NODE_NAMES = {"node", "nodejs"}
# node 가 **다음 토큰을 값으로 받는** 옵션(`node --help` v22.22.3 에서 `=...` 로 표시된 것).
# 건너뛰지 않으면 그 값이 스크립트 이름으로 읽혀 뒤의 `-e` 를 놓친다(= 놓치는 방향).
_NODE_VALUE_OPTS = {
    "-r", "--require", "--import", "--loader", "--experimental-loader", "-C", "--conditions",
    "--input-type", "--env-file", "--env-file-if-exists", "--title", "--icu-data-dir",
    "--openssl-config", "--redirect-warnings", "--disable-warning", "--dns-result-order",
    "--unhandled-rejections", "--watch-path", "--max-http-header-size", "--snapshot-blob",
    "--report-filename", "--report-signal", "--diagnostic-dir", "--cpu-prof-dir",
    "--cpu-prof-name", "--heap-prof-dir", "--heap-prof-name", "--secure-heap",
    "--secure-heap-min", "--trace-event-categories", "--trace-event-file-pattern",
    "--tls-cipher-list", "--tls-keylog", "--inspect-publish-uid", "--disable-proto",
    "--experimental-default-type", "--use-largepages", "--heapsnapshot-signal",
    "--localstorage-file", "--allow-fs-read", "--allow-fs-write", "--stack-size",
    "--max-old-space-size", "--max-semi-space-size",
}
# jest 계열 낱말. `majestic` · `JEST_WORKER_ID` 같은 낱말 안의 글자는 호출이 아니라 뺀다.
_JEST_MARK_RE = re.compile(
    r"(?i:(?<![A-Za-z0-9_])jest(?![A-Za-z0-9_])"
    r"|react-scripts"
    r"|(?<![A-Za-z0-9_.-])scripts[/\\]+test(?:\.[cm]?js)?(?![A-Za-z0-9_-]))")
# 제품 저장소 시험을 cd 없이 안전하게 돌리는 한 줄 — 2026-09-30 실측(ISS-2026-09-30-jest-self-replication-guard).
_SAFE_FE_TEST_LINE = ("CI=true npm --prefix <저장소 절대경로> test -- "
                      "--watchAll=false --runInBand <시험 경로>")
_NODE_EVAL_JEST_HINT = (
    "[안전 가드] `node -e`(-p·--eval·--print) 로 jest·react-scripts 를 띄우는 명령입니다 — 차단합니다.\n"
    "  이유: jest 작업자가 부모의 `-e` 를 물려받아 jest 를 통째로 다시 띄우는 자기복제가 일어납니다"
    "(2026-09-30 11:17·11:42 맥 재부팅 2회 · node 1,187개).\n"
    "  제품 저장소 시험은 이 한 줄로 돌리세요(cd 없이 됩니다):\n"
    f"    {_SAFE_FE_TEST_LINE}\n"
    "  다른 저장소면 --prefix 뒤 경로만 바꿉니다. 시험 경로는 맨 끝에 적습니다.")


def _node_eval_flag(args: list[str]) -> bool:
    """node 의 인자에서 **스크립트 이름 앞에** 평가 옵션(-e·-p·--eval·--print)이 있는가."""
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--" or a == "-":
            return False                     # 그 뒤는 스크립트(또는 표준입력) — node 옵션이 아니다
        if a.startswith("--"):
            head, eq, _val = a.partition("=")
            if head in ("--eval", "--print"):
                return True
            i += 2 if (not eq and head in _NODE_VALUE_OPTS) else 1
            continue
        if a.startswith("-") and len(a) > 1:
            letters = a[1:]
            if "e" in letters or "p" in letters:
                return True                  # -e · -p · 붙여 쓴 -pe
            i += 2 if a in _NODE_VALUE_OPTS else 1
            continue
        if a.isdigit():
            i += 1                           # 표에 없는 값옵션의 숫자 값(`--max-foo 4096`) — 스크립트 이름일 리 없다
            continue
        return False                         # 스크립트 이름 — 여기서부터는 스크립트의 인자다
    return False


# ── node 를 **대신 실행해 주는** 명령들 (2026-09-30 재수리 · 반증 X1 #3·#4) ──────────
# `npx node -e …` · `npm exec -- node -e …` · `… | xargs node -e …` · `find … -exec node -e … \;` ·
# `parallel node -e … ::: a` 는 명령 이름이 node 가 아니라서 지나갔다. 이 다섯은 **공용 감싸는 말
# 표에 안 넣는다** — 인자 모양이 앞머리 감싸기가 아니고(find 는 중간 · parallel 은 `:::` 앞까지),
# npx·npm 은 node 말고도 온갖 것을 돌려 다른 규칙이 그 뒤를 어떻게 읽을지 이번에 다 따져 보지 못했다.
# 그래서 **이 규칙 안에서만** 풀어 본다. 옵션 표는 흔한 것만 — 표에 없는 값옵션이면 놓친다(한계).
_NPX_VALUE_OPTS = {"-p", "--package", "-c", "--call", "-w", "--workspace", "--prefix", "-C",
                   "--registry", "--cache", "--userconfig", "--loglevel", "--node-options"}
_PARALLEL_VALUE_OPTS = {"-j", "-P", "-S", "-a", "-d", "-E", "-I", "-L", "-n", "-N", "-s", "-C",
                        "--jobs", "--sshlogin", "--arg-file", "--delimiter", "--max-lines",
                        "--max-args", "--max-chars", "--colsep", "--joblog", "--results",
                        "--tmpdir", "--workdir", "--wd", "--delay", "--timeout", "--retries",
                        "--basefile", "--bf", "--return", "--memfree", "--load", "--halt",
                        "--tagstring", "--tag-string", "--env", "--sshloginfile", "--slf",
                        "--arg-sep", "--arg-file-sep", "--nice", "--termseq"}
_FIND_EXEC = {"-exec", "-execdir", "-ok", "-okdir"}
_NODE_VERSIONED_RE = re.compile(r"^(?:node|nodejs)@[\w.^~<>=*-]+$")   # `npx node@8 …`


def _first_positional(args: list[str], value_opts: set[str]) -> int:
    """옵션(과 그 값)을 건너뛴 **첫 위치 인자**의 자리. `--` 뒤는 바로 위치 인자다."""
    i, n = 0, len(args)
    while i < n:
        a = args[i]
        if a == "--":
            return i + 1
        if a.startswith("-") and a != "-":
            head = a.partition("=")[0]
            i += 2 if ("=" not in a and head in value_opts) else 1
            continue
        return i
    return n


def _node_calls(cmd: list[str], depth: int = 0) -> list[list[str]]:
    """이 명령이 **실제로 띄우는 node** 들의 인자 목록 — node 자신이면 [인자], 대행자면 그 뒤를 푼다."""
    if not cmd or depth > 3:
        return []
    name = os.path.basename(cmd[0])
    args = cmd[1:]
    if name in _NODE_NAMES or (depth and _NODE_VERSIONED_RE.match(name)):
        return [args]
    inner: list[list[str]] = []
    if name == "xargs":
        inner.append(_skip_xargs_flags(args))
    elif name == "npx":
        inner.append(args[_first_positional(args, _NPX_VALUE_OPTS):])
    elif name == "npm":
        k = _first_positional(args, _NPX_VALUE_OPTS)
        if k < len(args) and args[k] in ("exec", "x"):
            rest = args[k + 1:]
            inner.append(rest[_first_positional(rest, _NPX_VALUE_OPTS):])
    elif name == "parallel":
        rest = args[_first_positional(args, _PARALLEL_VALUE_OPTS):]
        cut = next((j for j, a in enumerate(rest) if a.startswith(":::")), len(rest))
        inner.append(rest[:cut])
    elif name == "find":
        for j, a in enumerate(args):
            if a in _FIND_EXEC:
                tail = args[j + 1:]
                cut = next((k for k, b in enumerate(tail) if b in (";", "\\;", "+")), len(tail))
                inner.append(tail[:cut])
    out: list[list[str]] = []
    for sub in inner:
        out.extend(_node_calls(_effective_cmd(sub), depth + 1))
    return out


def _check_node_eval_jest(seg: list[str], ack_tokens: list[str]) -> str | None:
    calls = _node_calls(_effective_cmd(seg))
    if not any(_node_eval_flag(a) for a in calls):
        return None
    # 세그먼트 전체(앞머리 대입 포함)와 명령 전체의 대입 자리 — `T=…/test.js node -e "require(process.env.T)"`
    for t in list(seg) + list(ack_tokens):
        if _JEST_MARK_RE.search(t):
            return _NODE_EVAL_JEST_HINT
    return None


def _redirect_targets_ex(tokens: list[str]) -> list[tuple[str, bool]]:
    """[(대상, 이어붙이기(>>) 인가)] — '>' 는 전체 덮어쓰기, '>>' 는 추가라 구역 규칙이 다르다."""
    out = []
    i = 0
    while i < len(tokens):
        t = tokens[i]
        if re.fullmatch(r"(?:\d*|&)>{1,2}\|?", t):
            if i + 1 < len(tokens) and tokens[i + 1] not in _SHELL_OPS:
                out.append((tokens[i + 1], ">>" in t))
                i += 2
                continue
        m = re.match(r"^(?:\d*|&)(>{1,2})\|?(.+)$", t)
        if m:
            out.append((m.group(2), m.group(1) == ">>"))
        i += 1
    return out


def _redirect_targets(tokens: list[str]) -> list[str]:
    return [t for t, _append in _redirect_targets_ex(tokens)]


def _find_delete_paths(name: str, args: list[str]) -> list[str] | None:
    """`find <경로들> ... -delete|-exec rm` → 삭제 대상 경로들. 아니면 None."""
    if name != "find":
        return None
    if "-delete" not in args and not (
        "-exec" in args and any(os.path.basename(a) in _DESTROY_CMDS for a in args)
    ):
        return None
    paths = []
    for a in args:
        if a.startswith("-"):
            break
        paths.append(a)
    return paths


def _check_zones_bash(seg: list[str], cwd: str, zones: list[tuple[str, str, str]]) -> str | None:
    """구역별 차등 규칙(대량 삭제·삭제·파괴적 명령) 판정."""
    cmd = _effective_cmd(seg)
    if not cmd:
        return None
    name = os.path.basename(cmd[0])
    args = cmd[1:]

    fpaths = _find_delete_paths(name, args)
    if fpaths is not None:
        r = _zone_verdict(fpaths, cwd, zones, delete=True)
        if r:
            return r

    # git 경유 삭제 — 셸 rm 과 결과가 같다(파일이 사라진다). 우회로를 열어두면 규칙이 무의미하다.
    if name == "git":
        sub, rest = _git_subcommand(args)
        if sub in ("rm", "mv"):
            r = _zone_verdict(_rm_targets(rest), cwd, zones, delete=True)
            if r:
                return r
        elif sub == "clean":
            paths = _rm_targets(rest) or ["."]   # 경로가 없으면 cwd 전체가 대상
            r = _zone_verdict(paths, cwd, zones, delete=True)
            if r:
                return r

    # ★ 2026-08-17 수리 — 여기도 `_mutation_targets` 로 모았다.
    #   전에는 `cp`·`mv` 의 인자를 **전부** 대상으로 봐서 출발지까지 걸렸다:
    #     · `cp <실원장> /tmp/…`            ← 밖으로 복사(읽기)가 「전체 덮어쓰기」로 차단
    #     · `mv /tmp/x issues/candidates/`  ← 후보를 **넣는** 이동이 「삭제·이동」으로 차단
    #   구역 규칙이 지키는 것은 "구역 안의 것이 사라지거나 통째로 갈리는 것"이지
    #   "구역이 명령줄에 등장하는 것"이 아니다.
    pairs = _mutation_targets(name, args, cwd)
    if pairs:
        dels = [p for p, k in pairs if k == _KIND_DELETE]
        wholes = [p for p, k in pairs if k == _KIND_WHOLE]
        # 내용을 통째로 비우는 명령은 결과가 삭제와 같다 — 삭제 금지 구역에서도 막는다.
        # (예전에 `truncate`·`dd` 가 _DESTROY_CMDS 에 있었던 이유가 이것이다.)
        if name in ("truncate", "dd"):
            dels = dels + wholes
        r = _zone_verdict(dels, cwd, zones, delete=True) if dels else None
        if r:
            return r
        r = _zone_verdict(wholes, cwd, zones, overwrite=True) if wholes else None
        if r:
            return r

    for tgt, append in _redirect_targets_ex(seg):
        if append:
            continue     # >> 는 추가 — 원장 갱신 경로라 막지 않는다
        r = _zone_verdict([tgt], cwd, zones, overwrite=True)
        if r:
            return r
    return None


def _copy_parts(name: str, args: list[str], cwd: str) -> tuple[list[str], list[tuple[str, str]]]:
    """cp·mv·install·ln·rsync 를 (출발지들, [(도착지, 행위종류)]) 로 가른다.

    ★ 출발지는 '바꾸는 대상'이 아니다 — 창고에서 밖으로 복사하는 것은 읽기다. 인자를 전부
      대상으로 보면 조사 업무(창고 → /tmp 복사)가 통째로 막힌다(오차단이 규칙을 죽인다).
      단 mv 는 출발지에서 파일이 사라지므로 호출부가 그것을 삭제로 따로 센다.
      하드링크를 다는 형태(`ln`·`cp -l`·`rsync --link-dest`)도 출발지가 대상이다
      (`_hardlink_origins` 가 따로 센다 — 사본과 달리 **원본이 함께 바뀐다**).
    """
    ops, _seen, vals = _operands(name, args)
    target_dir = vals.get("--target-directory") or vals.get("-t")
    rest = ops

    if target_dir:
        srcs, dest = rest, target_dir
    elif len(rest) >= 2:
        srcs, dest = rest[:-1], rest[-1]
    else:
        return rest, []

    dest_abs = _resolve(dest, cwd)
    dest_is_dir = os.path.isdir(dest_abs)
    if len(srcs) > 1 or dest.endswith("/") or dest_is_dir:
        finals = [os.path.join(dest.rstrip("/"), os.path.basename(s.rstrip("/"))) for s in srcs]
        # ★ 마지막 방어 (2026-08-17 · `install -m 644` 실사고): 위 표에 없는 옵션의 값이
        #   출발지로 섞이면 출발지가 2개 이상이 되어 **도착지를 폴더로 오해**한다. 그러면
        #   실파일 경로가 판정 목록에서 통째로 빠진다(실원장이 갈렸다). 폴더가 아닌 것이
        #   확실하면 도착지 자신도 대상으로 센다 — 표 하나가 틀려도 실파일이 안 빠지게.
        if not dest_is_dir and not target_dir:
            finals.append(dest)
    else:
        finals = [dest]
    out = []
    for f in finals:
        # 이미 있는 파일에 덮으면 '통째 교체', 없으면 '새로 만들기'
        kind = _KIND_WHOLE if os.path.isfile(_resolve(f, cwd)) else _KIND_WRITE
        out.append((f, kind))
    return srcs, out


def _sed_inplace(args: list[str]) -> bool:
    """자리 수정(`-i`) 플래그가 있는가 — sed·perl·ruby 가 같은 표기를 쓴다(`-i` · `-i.bak` · `-pi`)."""
    for a in args:
        if a == "--in-place" or a.startswith("--in-place="):
            return True
        if a.startswith("-") and not a.startswith("--") and "i" in a[1:]:
            return True
    return False


# 자리에서 파일을 고치는 해석기들 — `-i` 가 있을 때만 '바꾸는 명령'이다.
# ★ 없으면 읽기다(`perl -ne 'print' <파일>`). 무조건 대상으로 보면 조사 업무가 막힌다.
_INPLACE_CMDS = {"perl", "ruby"}


def _short_flags(name: str, args: list[str]) -> set[str]:
    """짧은 옵션 **이름**만 (`-l`·`-t`…) — 붙여 쓴 **값 안의 글자는 안 센다.**

    ★ 실측 2026-09-03 (마지막 재검증): `gcp -t/tmp/logs <창고raw>/orig.md` 가 막혔다.
      `-t<DIR>`(도착 폴더)의 값 `/tmp/logs` 안에 있는 `l` 을 `-l`(하드링크)로 읽어
      **읽기 목적의 복사가 오차단**된 것이다. 값과 이름을 가르는 자리는 이 파일에 이미
      하나 있다(`_operands` — 첫 값글자 방식) → 그것을 그대로 쓴다. 같은 것을 두 번
      다르게 세지 않는다.
    """
    _ops, seen, _vals = _operands(name, args)
    return {s for s in seen if not s.startswith("--")}


def _ln_symbolic(args: list[str]) -> bool:
    """`ln` 이 심볼릭 링크인가 (`-s` · `-sf` · `--symbolic`).

    ★ `-t<폴더>` 의 값 안에 있는 `s` 를 `-s` 로 읽으면 **하드링크를 심볼릭으로 오해**해
      보호 구역 원본이 열린다(위 `_short_flags` 와 같은 부류 · 방향만 반대라 더 무겁다).
    """
    if any(a == "--symbolic" for a in args):
        return True
    return "-s" in _short_flags("ln", args)


def _hardlink_origins(name: str, args: list[str], srcs: list[str]) -> list[str]:
    """**하드링크**를 다는 형태에서, 새 이름으로 쓰면 함께 바뀌는 원본 경로들.

    하드링크는 같은 파일에 이름을 하나 더 다는 것이라 사본이 아니다 — 새 이름으로 쓰면
    보호 구역의 원본이 바뀌는데, 그 쓰기는 경로를 되짚어도(realpath) 원본에 안 닿아
    **다음 단계에서 못 잡는다.** 그래서 다는 순간을 대상으로 본다.

    ★ 2026-08-17 3차 반증: 이 판정이 `ln` 에만 있었고 **`cp -l` 에 그대로 구멍이 남아 있었다**
      (실증: `cp -l <창고raw>/note.md /tmp/hard` 통과 → `/tmp/hard` 에 쓰니 창고 원본이 바뀜).
      심볼릭 링크(`ln -s`·`cp -s`)는 realpath 가 원본으로 되짚어 주므로 여기서 셀 필요가 없다.
      옵션 없는 `cp`·`rsync`·`install` 은 **따로 떨어진 사본**이라 원본과 무관하다.
    ★ 2026-09-03 4차 반증: `ln`·`cp -l` 을 막아 놓고 **`link`(/bin/link · 맥 기본 설치)**를
      빠뜨렸다 — 같은 하드링크를 다는 다른 이름이다(실측 rc=0). `link` 는 심볼릭 선택지가
      아예 없어 **언제나** 하드링크다.
    """
    if name == "link":
        return list(srcs)
    if name == "ln":
        return [] if _ln_symbolic(args) else list(srcs)
    if name == "cp":
        for a in args:
            # `--link` · `--lin` · `--li` · `--l` — GNU cp 도 유일한 앞부분을 받는다
            # (실측 2026-09-03: `gcp --lin a b` 가 같은 inode·링크 수 2 를 만든다).
            # rsync 의 `--link-dest` 는 이름이 다른 갈래라 여기 안 걸린다.
            if a == "--link" or _long_opt_prefix(a, "--link"):
                return list(srcs)
        # `-l` · `-al` · `-rl` — 대문자 `-L`(심볼릭 따라가기)과는 다르다.
        # ★ 값 안의 글자는 세지 않는다 (`-t/tmp/logs` 의 `l` — 실측 오차단 · `_short_flags`)
        return list(srcs) if "-l" in _short_flags(name, args) else []
    if name == "install":
        # BSD `install -l h` = 하드링크(`s` 면 심볼릭). 값을 읽어야 알 수 있다.
        _ops, _seen, vals = _operands(name, args)
        return list(srcs) if "h" in str(vals.get("-l", "")) else []
    if name == "rsync":
        # `--link-dest=DIR` — DIR 안의 파일이 도착지에 **하드링크로** 걸린다
        _ops, _seen, vals = _operands(name, args)
        v = vals.get("--link-dest")
        return [v] if v else []
    return []


def _mutation_targets(name: str, args: list[str], cwd: str) -> list[tuple[str, str]]:
    """명령이 실제로 **바꾸는** 대상만 (경로, 행위종류) 로 뽑는다.

    ★ 별칭은 여기서 한 번만 편다(`_CMD_ALIASES`) — 이 함수가 모든 판정 경로의 입구다
      (구역·ACK·하드 보호·파이프 뒤 삭제가 전부 여기를 지난다).
    """
    name = _CMD_ALIASES.get(name, name)
    out: list[tuple[str, str]] = []
    if name in ("rm", "rmdir", "shred", "unlink"):
        return [(t, _KIND_DELETE) for t in _rm_targets(args)]
    if name == "mv":
        srcs, dests = _copy_parts(name, args, cwd)
        out.extend(dests)
        out.extend((s, _KIND_DELETE) for s in srcs)   # 옮기면 원래 자리에서는 사라진다
        return out
    if name in _COPYLIKE_CMDS:
        if name == "install":
            ops, seen, _v = _operands(name, args)
            # `install -d <경로>` 는 **폴더 만들기**다(mkdir 과 같은 행위). 출발지/도착지로
            # 가르면 인자가 하나뿐이라 대상이 통째로 빠졌다 — 같은 자리를 고치는 김에 닫는다.
            if seen & {"-d", "--directory"}:
                return [(t, _KIND_WRITE) for t in ops]
        srcs, dests = _copy_parts(name, args, cwd)
        return list(dests) + [(s, _KIND_WRITE) for s in _hardlink_origins(name, args, srcs)]
    if name == "tee":
        append = any(a in ("-a", "--append") for a in args)
        return [(t, _KIND_WRITE if append else _KIND_WHOLE) for t in _rm_targets(args)]
    if name == "truncate":
        return [(t, _KIND_WHOLE) for t in _rm_targets(args)]
    if name == "dd":
        return [(a.split("=", 1)[1], _KIND_WHOLE) for a in args if a.startswith("of=")]
    if name == "sed" or name in _INPLACE_CMDS:
        if not _sed_inplace(args):
            return []                                  # -i 없으면 읽기다
        ops, seen, _vals = _operands(name, args)
        # 치환식이 **옵션으로** 주어졌으면(-e·--expression·-f·--file) 남은 것은 전부 파일이다.
        # 아니면 첫 비플래그 인자가 치환식이고 그 뒤가 파일이다.
        # ★ 2026-08-17 3차 반증: 여기서 무조건 첫 인자를 잘라내는 바람에
        #   `sed --expression='…' -i <파일>` · `perl -pi -e'…' <파일>`(표준 관용구)에서
        #   **파일이 통째로 대상에서 빠졌다.**
        script_given = bool(seen & {"-e", "--expression", "-f", "--file"})
        files = ops if script_given else ops[1:]
        return [(t, _KIND_WRITE) for t in files]
    if name in ("touch", "mkdir", "chmod", "chown", "xattr"):
        return [(t, _KIND_WRITE) for t in _rm_targets(args)]
    return out


def _check_ack_bash(seg: list[str], ack_tokens: list[str], cwd: str) -> str | None:
    """Bash 한 토막이 ACK 구역(창고·헌법·담당 정의)을 건드리는지 판정."""
    targets: list[tuple[str, str]] = []
    cmd = _effective_cmd(seg)
    if cmd:
        name = os.path.basename(cmd[0])
        args = cmd[1:]
        targets.extend(_mutation_targets(name, args, cwd))
        fpaths = _find_delete_paths(name, args)
        if fpaths:
            targets.extend((p, _KIND_DELETE) for p in fpaths)
        if name == "git":
            sub, rest = _git_subcommand(args)
            if sub in ("rm", "mv"):
                targets.extend((t, _KIND_DELETE) for t in _rm_targets(rest))
            elif sub == "clean":
                targets.extend((t, _KIND_DELETE) for t in (_rm_targets(rest) or ["."]))
    for tgt, append in _redirect_targets_ex(seg):
        targets.append((tgt, _KIND_WRITE if append else _KIND_WHOLE))
    return _ack_verdict(targets, cwd, ack_tokens, "Bash")


def _pipelines(tokens: list[str], cwd: str) -> list[list[tuple[list[str], str]]]:
    """토큰 줄을 **파이프라인 단위**로 가른다 — `|` 로 이어진 것만 한 묶음이다.

    돌려주는 것: [파이프라인[(단계 토큰, 그 단계가 도는 폴더)]]. `;`·`&&`·줄바꿈은 끊는다.
    `cd` 를 따라가는 것은 `_walk_segments` 와 같다 — 상대 경로를 그 자리에서 풀어야
    `cd <구역> && ls * | xargs rm` 을 직접 `rm` 과 같게 판정할 수 있다.
    """
    out: list[list[tuple[list[str], str]]] = []
    stages: list[tuple[list[str], str]] = []
    cur: list[str] = []
    cur_cwd = cwd
    stack: list[str] = []
    for t in tokens:
        if t in _SHELL_OPS:
            stages.append((cur, cur_cwd))
            tgt = _cd_target(cur)
            if tgt:
                cur_cwd = _resolve(tgt, cur_cwd)
            cur = []
            if t == "|":
                continue                       # 파이프는 **같은 묶음**을 이어 간다
            if any(seg for seg, _c in stages):
                out.append(stages)
            stages = []
            if t == "(":
                stack.append(cur_cwd)
            elif t == ")" and stack:
                cur_cwd = stack.pop()
            continue
        cur.append(t)
    stages.append((cur, cur_cwd))
    if any(seg for seg, _c in stages):
        out.append(stages)
    return out


def _stage_targets(stage: list[str], cwd: str) -> list[str]:
    """앞 단계가 **내놓는 것** — 파이프 뒤 삭제가 지울 목록.

    앞 단계의 피연산자를 그대로 본다. 즉 `ls <무엇> | xargs rm` 을 `rm <무엇>` 과 같게
    판정한다 — 결과가 같으므로 판정도 같아야 한다(직접 형태는 예전부터 그렇게 막힌다:
    실측 `rm *.json`·`cd <구역> && rm *.json` 전부 차단).
    피연산자가 없으면(`ls | xargs rm`) **서 있는 폴더 전체**가 대상이다.
    """
    cmd = _effective_cmd(stage)
    if not cmd:
        return []
    skip = set(_redirect_targets(stage))
    ops = [a for a in cmd[1:]
           if not a.startswith("-") and a not in _SHELL_OPS and a not in skip]
    return ops or [cwd]


def _xargs_pipeline_deletes(tokens: list[str], cwd: str) -> list[tuple[str, str]]:
    """`… | xargs [옵션] rm` — 파이프 뒤 삭제의 [(대상 표기, 그 표기를 풀 폴더)]. 아니면 빈 목록.

    파이프 뒤 삭제는 대상이 stdin 으로 흘러 들어와 세그먼트 검사에 안 잡힌다. 그래서
    **같은 파이프라인 앞 단계**가 내놓는 것을 대상으로 본다.

    ★ 왜 「같은 파이프라인」으로 좁히나 (오차단 실측 2026-08-27 · 3차 반증 부수 발견):
      전에는 한 Bash 호출 안에 `xargs` 와 삭제 명령이 **아무 자리에나** 함께 있으면
      유령 `xargs rm` 으로 보고 명령줄 전체에서 경로처럼 생긴 토큰을 긁었다. 그래서
      `rm -rf /tmp/작업폴더; ls <저장소>/… | xargs -n1 basename` 같은 평범한 명령이 막혔다
      (반증자가 자기 작업 중 실제로 걸렸다). 헌법 「안전 가드」: 오차단은 규칙을 죽인다.

    ★ 좁히면서 잃지 않는 것: 진짜 형태는 그대로 잡히고, 오히려 **더 잡는다** —
      앞 단계의 폴더를 따라가므로 `cd <구역> && ls *.json | xargs rm` ·
      `cd issues && ls candidates/* | xargs rm` 이 이제 걸린다(예전 판정은 둘 다 놓쳤거나
      우연히 걸렸다). 감싸는 말(`sudo`)·붙여 쓴 xargs 옵션(`-I{}`)·절대경로 표기(`/bin/rm`)도 푼다.

    ★ 여전히 못 잡는 것: 목록을 **파일에 적어 두고 되읽는** 형태(`ls <구역>/* > /tmp/목록;
      cat /tmp/목록 | xargs rm`). 훅은 그 파일 안을 못 읽는다 — 「변수 경유·파일 경유」와
      같은 부류다(`test_guard_xargs_scope.py` 가 이름으로 못 박아 둔다).
    """
    out: list[tuple[str, str]] = []
    for stages in _pipelines(tokens, cwd):
        for j, (stage, stage_cwd) in enumerate(stages):
            cmd = _effective_cmd(stage)
            if not cmd or os.path.basename(cmd[0]) != "xargs":
                continue
            run = _effective_cmd(_skip_xargs_flags(cmd[1:]))
            if not run:
                continue
            name = os.path.basename(run[0])
            if name not in _DESTROY_CMDS:
                continue      # `xargs basename`·`xargs grep` — 삭제가 아니다
            for src, src_cwd in stages[:j]:
                out.extend((t, src_cwd) for t in _stage_targets(src, src_cwd))
            # xargs 줄에 직접 적은 대상도 함께 본다(`xargs rm <경로>`).
            # `mv -t <도착지>` 의 도착지는 지워지는 것이 아니라 `_mutation_targets` 가 가른다.
            out.extend((p, stage_cwd) for p, kind in _mutation_targets(name, run[1:], stage_cwd)
                       if kind == _KIND_DELETE)
    return out


def _by_cwd(pairs: list[tuple[str, str]]) -> list[tuple[str, list[str]]]:
    """[(대상, 폴더)] → [(폴더, 대상들)] — 판정 함수가 폴더 하나씩 받기 때문이다."""
    grouped: dict[str, list[str]] = {}
    for tgt, base in pairs:
        grouped.setdefault(base, []).append(tgt)
    return list(grouped.items())


def _check_xargs_bypass(tokens: list[str], cwd: str, zones: list[tuple[str, str, str]]) -> str | None:
    """`ls <구역>/* | xargs rm` — 파이프 뒤 삭제를 구역 규칙으로 판정한다."""
    for base, targets in _by_cwd(_xargs_pipeline_deletes(tokens, cwd)):
        reason = _zone_verdict(targets, base, zones, delete=True)
        if reason:
            return reason
    return None


def _check_protected_write_bash(seg: list[str], cwd: str, protected: list[tuple[str, str]]) -> str | None:
    """보호 구역(창고 raw · 구 시스템 · _migration · second-me/raw)을 **바꾸는** 명령만 막는다.

    ★ 2026-08-17 수리 — 판정을 `_mutation_targets` 하나로 모았다.
      전에는 이 함수만 따로 `_MUTATING_CMDS` 에 이름이 있으면 **플래그 아닌 인자를 전부**
      「바꾸는 대상」으로 봤다: `-i` 검사도, 출발지/도착지 구분도 없었다. 그래서
        · `sed -n '92,125p' <구 시스템 파일>`  ← 그냥 읽기인데 차단 (실측 2건)
        · `cp <구 시스템 파일> /tmp/y`         ← 차단 문구가 "읽기·복사만 허용"이라 자기모순
      한 파일 안에 판정자가 둘이면 둘은 반드시 어긋난다 — 그 어긋남이 이 사고였다.

    ★ 정정 (2026-08-17 3차 반증): 여기에는 *"좁아진 만큼 진짜 쓰기가 새지 않는지는 대조표가
      잠근다"* 고 적혀 있었다. **과장이었다** — 대조표가 잠근 것은 **떠올린 형태뿐**이고,
      `cp -l`·`>|`·`:>`·`perl -pi -e'…'`·`install -m 644`(공백형)은 시험에 0건이었다.
      그 다섯이 실제로 새고 있었다. 지금은 형태별로 못 박아 두었지만
      (`ProtectedZoneWriteStillBlocked` · `OptionValueAndWrapperLeaks`),
      **여기 없는 형태는 여전히 안 잠긴다**는 것이 이 표의 정확한 뜻이다
      (막지 못하는 형태 목록 = 이 파일 `_inner_commands` 위 주석 ⓐ~ⓓ).
    """
    for tgt in _redirect_targets(seg):
        p = _resolve(tgt, cwd)
        for root, reason in protected:
            if _under(p, root):
                return f"[안전 가드] 대상 '{tgt}' 쓰기를 차단합니다 — {reason}"
    cmd = _effective_cmd(seg)
    if not cmd:
        return None
    name = os.path.basename(cmd[0])
    # 여기서는 행위 종류를 가리지 않는다 — 이 구역은 만들기·수정·삭제가 **전부** 금지다.
    for val, _kind in _mutation_targets(name, cmd[1:], cwd):
        p = _resolve(val, cwd)
        for root, reason in protected:
            if _under(p, root):
                return f"[안전 가드] 대상 '{val}' 변경을 차단합니다 — {reason}"
    return None


_RE_GIT_RESET_HARD = re.compile(r"\bgit\b[^|;&\n]*\breset\b[^|;&\n]*--hard\b")
_RE_GIT_FORCE_PUSH = re.compile(r"\bgit\b[^|;&\n]*\bpush\b[^|;&\n]*(?:--force\b|--force-with-lease|\s-f\b)")
_RE_RM_DANGER = re.compile(r"\brm\b\s+(?:-\S*[rR]\S*\s+)(?:-\S+\s+)*(?:~|/|\$HOME|/\*|~/\*)(?:\s|$)")
# 파싱이 깨져도 보호 구역 쓸어내기는 놓치지 않는다(보수적 차단 — 오차단 시엔 사용자 승인 후 재실행)
_RE_ZONE_SWEEP = re.compile(
    r"\b(?:rm|rmdir|shred|unlink|mv)\b[^|;&\n]*"
    r"(issues/candidates|\.claude/agents|\.claude/skills|second-me/raw)")
_RE_COMMIT_BYPASS = re.compile(
    r"\bgit\b[^|;&\n]*\bcommit\b[^|;&\n]*(?:--no-verify\b|core\.hooksPath)", re.I)
# 몰아넣기 커밋 — 파싱이 깨진 줄에서도 놓치지 않는다(보수적 차단).
# 짧은 옵션은 붙여 쓸 수 있어 글자로 본다(`-Av`). 미리보기(`--dry-run`·`-n`)는 아래에서 뺀다.
# 긴 옵션의 **축약형**(`--a`·`--al`·`--no-ignore-r…`)과 통째 경로지정자(`:` `:/` `:(top)` `*` `./.`)도
# 같이 본다 — 정식 파서 쪽(`_add_sweep_token`)과 판정을 맞춘 것이다(2026-08-19 2차 반증).
# ★ 그 대가(실측): **따옴표가 깨진 줄에서 언급만 해도 막히는 문자열이 늘었다.**
#   `echo "git add : 는 금지`(따옴표 안 닫힘) → 차단. 예전에는 `-A|--all|.` 언급만 그랬다.
#   이 자리는 원래부터 「파싱 실패 시 보수적 차단」이고 정상 대안(따옴표 닫기)이 있어 유지한다.
#   단 `*.py` 처럼 **전량이 아닌 표기는 통과**한다(위 판정과 같은 경계).
_RE_GIT_ADD_SWEEP = re.compile(
    r"\bgit\b[^|;&\n]*\badd\b[^|;&\n]*?"
    r"(?:\s-[A-Za-z]*A[A-Za-z]*(?=\s|$)"
    r"|\s--al{0,2}(?=[\s=]|$)"                        # --a · --al · --all
    r"|\s--no-ignore-r[a-z-]*(?=[\s=]|$)"             # --no-ignore-removal 과 그 축약
    r"|\s\./?(?=\s|$)|\s(?:\./)+\.?(?=\s|$)"          # . · ./ · ./. · ././
    r"|\s['\"]?:(?:/|\([^)]*\))?['\"]?(?=\s|$)"       # : · :/ · :(top)
    r"|\s['\"]?\*{1,2}['\"]?(?=\s|$))")               # * · **
_RE_GIT_ADD_DRYRUN = re.compile(r"\bgit\b[^|;&\n]*\badd\b[^|;&\n]*?"
                                r"(?:\s--d(?:r(?:y(?:-r?u?n?)?)?)?(?=[\s=]|$)"
                                r"|\s-[A-Za-z]*n[A-Za-z]*(?=\s|$))")
# 남은 몰아 담기 형태(2026-08-27) — 파싱이 깨진 줄에서도 놓치지 않는다(보수적 차단).
#   `git commit -a`·`--all` 과 축약 · `git add -u`·`--update` 와 축약 · 경로를 파일에서 읽기.
#   ★ 대가: 깨진 줄에서 `git add -u <경로>` 처럼 **정상인 형태도** 막힌다(경로 유무를 정규식이
#     못 가린다). 정상 대안이 분명하다 — 따옴표를 닫으면 정식 판정이 돌고 그쪽은 통과한다.
_RE_GIT_COMMIT_SWEEP = re.compile(
    r"\bgit\b[^|;&\n]*\bcommit\b[^|;&\n]*?"
    r"(?:\s-[A-Za-z]*a[A-Za-z]*(?=\s|$)|\s--al{0,2}(?=[\s=]|$))")
_RE_GIT_PATHSPEC_FILE = re.compile(
    r"\bgit\b[^|;&\n]*\b(?:add|commit)\b[^|;&\n]*\s--pathspec-from-file\b")
_RE_GIT_ADD_UPDATE = re.compile(
    r"\bgit\b[^|;&\n]*\badd\b[^|;&\n]*?"
    r"(?:\s-[A-Za-z]*u[A-Za-z]*(?=\s|$)|\s--up?d?a?t?e?(?=[\s=]|$))")
# git 경유 「저장 안 된 변경 버리기」 — 사유가 raw 문자열에 보이면 통과시킨다(아래 ACK 구역).
#   checkout 은 **가지 이동이 평범한 일**이라 통째 표기·강제 옵션이 보일 때만 잡는다.
_RE_GIT_DISCARD = re.compile(
    r"\bgit\b[^|;&\n]*\b(?:stash|restore|switch)\b"
    r"|\bgit\b[^|;&\n]*\bapply\b"
    r"|\bgit\b[^|;&\n]*\bcheckout\b[^|;&\n]*?"
    r"(?:\s\.(?=\s|$)|\s--(?=\s|$)|\s-[A-Za-z]*[fp][A-Za-z]*(?=\s|$)|\s--force\b|\s--patch\b)")
# ACK 구역 — 파싱이 깨진 줄에서도 놓치지 않는다(사유가 raw 문자열에 보이면 통과시킨다)
_RE_GIT_PUSH = re.compile(r"\bgit\b(?![^|;&\n]*\bstash\b)[^|;&\n]*\bpush\b")
_RE_MUTATE_HINT = re.compile(
    r"(?<!>)>(?!>)|>>|\b(?:rm|rmdir|mv|cp|tee|sed|truncate|shred|install|rsync|mkdir|touch|dd)\b")
_RE_CANON_OVERWRITE = re.compile(
    r"(?:(?<!>)>(?!>)\s*|\b(?:rm|mv|cp|tee|truncate|shred|install)\b[^|;&\n]*?)"
    r"(?:\./)?(?:CLAUDE\.md|\.claude/agents/)")
# node -e 로 jest 띄우기 — 따옴표가 깨진 줄에서도 놓치지 않는다(보수적 차단).
#   `-e` 코드 안에는 `;` 가 흔해서 평가 옵션 **뒤**는 줄 끝까지 본다.
#   ★ 대가: 깨진 줄에서는 스크립트 뒤의 `-e`(스크립트 인자)도 막힌다 — 따옴표를 닫으면 정식 판정이 돈다.
_RE_NODE_EVAL_JEST = re.compile(
    r"(?:^|[\s;&|(/])node(?:js)?\s(?:[^|;&\n]*?\s)?"
    r"(?:-[A-Za-z]*[ep][A-Za-z]*|--eval|--print)[\s=][^\n]*?"
    r"(?i:(?<![A-Za-z0-9_])jest(?![A-Za-z0-9_])|react-scripts|scripts[/\\]+test)")


def _raw_ack(command: str, env_name: str) -> str:
    """파싱이 깨진 줄에서 사유를 찾는다 — 환경변수 우선, 그다음 raw 문자열의 대입 표기.

    ★ **대입 자리**만 인정한다: 줄 머리이거나 `;`·`&&`·`|`·`(` 뒤(앞에 `export`·`env` 는 허용).
      주석이나 `echo` 문자열 안의 같은 글자로는 안 열린다 — 그 자리에 적으면 셸이
      환경변수를 안 만든다(파싱이 깨진 줄이라 완벽하진 않다. 방지턱이다).
    """
    v = str(os.environ.get(env_name) or "").strip()
    if v:
        return v
    m = re.search(r"(?:^|[;&|(\n])\s*(?:(?:export|env|sudo)\s+)*" + re.escape(env_name)
                  + r"=(?:\"([^\"]+)\"|'([^']+)'|(\S+))", command)
    if not m:
        return ""
    return (m.group(1) or m.group(2) or m.group(3) or "").strip()


def _fallback_scan(command: str) -> str | None:
    if _RE_GIT_RESET_HARD.search(command):
        return "[안전 가드] `git reset --hard` 로 보이는 파괴적 명령 — 사용자 사전 승인 필요(파싱 실패로 보수적 차단)."
    if _RE_GIT_FORCE_PUSH.search(command):
        return "[안전 가드] force-push 로 보이는 파괴적 명령 — 사용자 사전 승인 필요(파싱 실패로 보수적 차단)."
    if _RE_RM_DANGER.search(command):
        return "[안전 가드] 홈·루트 급 대상 `rm -r` 로 보임 — 사용자 사전 승인 필요(파싱 실패로 보수적 차단)."
    if _RE_NODE_EVAL_JEST.search(command):
        return _NODE_EVAL_JEST_HINT + "\n  (파싱 실패로 보수적 차단)"
    m = _RE_ZONE_SWEEP.search(command)
    if m:
        return (f"[안전 가드] 보호 구역 '{m.group(1)}' 에 대한 삭제·이동으로 보임 — "
                "사용자 사전 승인 필요(파싱 실패로 보수적 차단).")
    if _RE_COMMIT_BYPASS.search(command):
        return _COMMIT_SCAN_HINT
    if _RE_GIT_ADD_SWEEP.search(command) and not _RE_GIT_ADD_DRYRUN.search(command):
        return (_SWEEP_HINT.format(sub="add", tok="-A|--all|.|:/|*", why="저장소 전체")
                + "\n  (파싱 실패로 보수적 차단)")
    if _RE_GIT_COMMIT_SWEEP.search(command):
        return (_SWEEP_HINT.format(sub="commit", tok="-a|--all",
                                   why="인덱스를 건너뛰고 추적 중인 파일 전량")
                + "\n  (파싱 실패로 보수적 차단)")
    if _RE_GIT_ADD_UPDATE.search(command) and not _RE_GIT_ADD_DRYRUN.search(command):
        return (_SWEEP_HINT.format(sub="add", tok="-u|--update",
                                   why="추적 중인 파일의 변경 전량")
                + "\n  (파싱 실패로 보수적 차단 — 경로를 적었는지 여기서는 못 가립니다)")
    if _RE_GIT_PATHSPEC_FILE.search(command):
        return (_SWEEP_HINT.format(sub="add|commit", tok="--pathspec-from-file",
                                   why="경로 목록을 파일에서 읽는다")
                + "\n  (파싱 실패로 보수적 차단)")
    # ── ACK 구역 (사유가 보이면 통과 + 기록) ────────────────────────────────
    if _RE_GIT_DISCARD.search(command):
        if not _ack_or_misfire(_ACK_DISCARD, None, "Bash(파싱실패)",
                               command[:200], raw=command):
            return ("[안전 가드] 저장 안 된 작업 사본 변경을 지울 수 있는 git 명령으로 보임 — "
                    "무엇이 사라지는지 `git status --porcelain` 으로 먼저 확인하세요"
                    f'(파싱 실패로 보수적 차단). 승인을 받았다면 {_ACK_DISCARD}="사유" 를 붙이세요.')
    if _RE_GIT_PUSH.search(command):
        if not _ack_or_misfire(_ACK_PUSH, None, "Bash(파싱실패)",
                               command[:200], raw=command):
            return ("[안전 가드] `git push` 로 보임 — PMCC git 은 로컬 전용이고 push 는 사용자 승인 "
                    f'사항입니다(파싱 실패로 보수적 차단). 승인을 받았다면 {_ACK_PUSH}="사유" 를 붙이세요.')
    # 창고 뿌리는 여러 표기로 명령에 나타난다 — realpath 형(_norm)만 보면 심볼릭 링크가 낀
    # 경로(macOS 의 /var → /private/var)에서 헛다리를 짚는다. 표기 후보를 다 본다.
    vmarks = {_norm(_vault_root()), os.path.expanduser(_vault_root()),
              _vault_root()}
    if any(m and m in command for m in vmarks) and _RE_MUTATE_HINT.search(command):
        if not _ack_or_misfire(_ACK_VAULT, None, "Bash(파싱실패)",
                               command[:200], raw=command):
            return ("[안전 가드] 지식 창고(vault) 를 바꾸는 명령으로 보임 — 창고 쓰기는 사용자 승인 후 "
                    f'PM 만 합니다(헌법 §6-1 · 파싱 실패로 보수적 차단). 필요하면 {_ACK_VAULT}="사유" 를 붙이세요.')
    if _RE_CANON_OVERWRITE.search(command):
        if not _ack_or_misfire(_ACK_CANON, None, "Bash(파싱실패)",
                               command[:200], raw=command):
            return ("[안전 가드] 헌법(CLAUDE.md)·담당 정의를 통째로 바꾸는 명령으로 보임 — "
                    f'사용자 확정 사항입니다(파싱 실패로 보수적 차단). 필요하면 {_ACK_CANON}="사유" 를 붙이세요.')
    return None


def _analyze(tool_name: str, tool_input: dict, cwd: str) -> str | None:
    protected = _protected_dirs()
    zones = _zones()

    if tool_name in ("Write", "Edit", "MultiEdit", "NotebookEdit"):
        fp = tool_input.get("file_path") or tool_input.get("path") or ""
        if isinstance(fp, str) and fp:
            p = _resolve(fp, cwd)
            for root, reason in protected:
                if _under(p, root):
                    return f"[안전 가드] '{fp}' 편집을 차단합니다 — {reason}"
            # Write 만 = 파일 전체 교체. 이미 있는 원장을 통째로 덮는 것은 파괴적 행위다.
            # Edit/MultiEdit 은 국소 수정이라 통과 — 정상 갱신 경로를 막지 않는다.
            if tool_name == "Write":
                for root, mode, reason, _marker in zones:
                    if mode == _ZONE_NO_DESTRUCTIVE and _under(p, root) and os.path.isfile(p):
                        return f"[안전 가드] '{fp}' 전체 덮어쓰기를 차단합니다 — {reason}"
            # 사유를 적으면 통과하는 구역(창고 · 헌법 · 담당 정의).
            # Write 로 **이미 있는** 파일을 겨냥하면 통째 교체, 그 밖은 만들기·부분 수정.
            kind = _KIND_WHOLE if (tool_name == "Write" and os.path.isfile(p)) else _KIND_WRITE
            return _ack_verdict([(fp, kind)], cwd, None, tool_name)
        return None

    if tool_name != "Bash":
        return None

    command = tool_input.get("command", "")
    if not isinstance(command, str) or not command.strip():
        return None
    # 셸과 같이 역슬래시 줄바꿈을 잇고 주석을 걷는다 — 정규식 받침(`_fallback_scan`)도 이 결과를 본다.
    command = _join_lines(command)
    if not command.strip():
        return None

    # 감싼 명령을 한 겹씩 풀어 **안쪽도 같은 검사에 태운다**(2026-08-17).
    layers, unparsed = _bash_layers(command, cwd)
    if not layers:
        return _fallback_scan(command)      # 맨 위 줄이 안 읽힌다 — 예전과 같은 길

    # 사유(ACK)는 **어느 층에 적혀도** 인정한다 — `PMCC_PUSH_ACK="…" bash -c "git push"` 처럼
    # 바깥 대입은 안쪽 셸까지 실제로 전달되기 때문이다. 대신 자리는 대입 자리여야 한다.
    ack_tokens: list[str] = []
    for _toks, _base, units in layers:
        ack_tokens.extend(_assignment_tokens(units))

    checked, truncated = 0, False
    for toks, base_cwd, units in layers:
        for seg, seg_cwd in units:
            if checked >= _MAX_SEGMENTS:
                truncated = True
                break
            checked += 1
            reason = _check_destructive_git_rm(seg, seg_cwd)
            if reason:
                return reason
            reason = _check_node_eval_jest(seg, ack_tokens)
            if reason:
                return reason
            reason = _check_commit_bypass(seg, seg_cwd)
            if reason:
                return reason
            reason = _check_stage_sweep(seg, seg_cwd)
            if reason:
                return reason
            reason = _check_worktree_discard(seg, seg_cwd, ack_tokens)
            if reason:
                return reason
            reason = _check_hookspath(seg, ack_tokens)
            if reason:
                return reason
            reason = _check_protected_write_bash(seg, seg_cwd, protected)
            if reason:
                return reason
            reason = _check_zones_bash(seg, seg_cwd, zones)
            if reason:
                return reason
            reason = _check_push(seg, ack_tokens)
            if reason:
                return reason
            reason = _check_ack_bash(seg, ack_tokens, seg_cwd)
            if reason:
                return reason
        reason = _check_xargs_bypass(toks, base_cwd, zones)
        if reason:
            return reason
        # `ls <창고>/wiki/* | xargs rm` — 파이프 뒤 삭제는 대상 토큰이 없어 세그먼트 검사를
        # 빠져나간다. 구역 규칙(위)과 사유 구역(아래)이 **같은 대상 목록**을 본다.
        for base, targets in _by_cwd(_xargs_pipeline_deletes(toks, base_cwd)):
            reason = _ack_verdict([(p, _KIND_DELETE) for p in targets],
                                  base, ack_tokens, "Bash")
            if reason:
                return reason

    # 안쪽 조각이 안 읽히면(따옴표가 깨진 감싸기) raw 정규식으로라도 한 번 본다
    for frag in unparsed:
        reason = _fallback_scan(frag)
        if reason:
            return reason
    # 세그먼트 상한을 넘겨 뒤쪽을 못 본 경우 — **조용히 통과시키지 않는다.**
    # 정규식 폴백은 세그먼트 수와 무관하게 한 번만 돌아서 싸다(상한의 존재 이유가 성능이므로).
    if truncated:
        # 상한에 걸려 뒤를 못 봤다 = **억제**. 지금까지는 이 사실이 어디에도 안 남았다.
        _lg("suppress", rule="segment_cap",
            detail="세그먼트 상한 %d 을 넘겨 뒤쪽은 정규식으로만 봤습니다" % _MAX_SEGMENTS)
        return _fallback_scan(command)
    return None


# 차단 문구 → 갈래 이름. 장부에서 「무엇을 막았나」를 묶어 세려는 것이고,
# 정확한 문장은 그 줄의 `detail` 에 그대로 들어간다(여기서 못 가려도 잃는 것이 없다).
# ★ 위에서부터 먼저 맞는 것이 이긴다 — 더 좁은 문구를 앞에 둔다. 예: 보호 폴더 차단은
#   `대상 '…' 쓰기를 차단합니다` 라 「쓰기를 차단」과 겹치는데, 앞의 것이 실제 자리다.
_RULE_TAGS = (
    ("자기복제", "node_eval_jest"),
    ("훅 경로(core.hooksPath)", "hookspath"),
    ("커밋 전 열쇠", "commit_scan_bypass"),
    ("몰아 담는 커밋", "stage_sweep"),
    ("작업 사본 변경을 지울", "worktree_discard"),
    ("대상 '", "protected_write"),
    ("편집을 차단", "protected_edit"),
    ("보호 구역", "zone_sweep"),
    ("push", "push"),
    ("reset --hard", "reset_hard"),
    ("`rm -r`", "rm_danger"),
    ("삭제·이동", "zone_delete"),
    ("전체 덮어쓰기", "zone_overwrite"),
    ("쓰기를 차단", "ack_write"),
    ("지식 창고", "vault"),
    ("헌법(CLAUDE.md)", "canon"),
)


def _rule_of(reason: str) -> str:
    for mark, tag in _RULE_TAGS:
        if mark in reason:
            return tag
    return "other"


def main() -> None:
    try:
        raw = sys.stdin.read()
    except Exception:
        sys.exit(0)
    if not raw:
        sys.exit(0)
    try:
        data = json.loads(raw)
    except Exception:
        sys.exit(0)
    try:
        tool_name = data.get("tool_name", "") or ""
        tool_input = data.get("tool_input", {}) or {}
        cwd = data.get("cwd", "") or os.getcwd()
        _lg(session=str(data.get("session_id", "") or ""), tool=str(tool_name))
        if not isinstance(tool_input, dict):
            sys.exit(0)
        reason = _analyze(tool_name, tool_input, cwd)
    except Exception:
        _lg("silent", rule="guard_error")   # 가드가 스스로 넘어진 것도 기록에는 남는다
        sys.exit(0)  # fail-open — 가드 버그가 정상 작업을 마비시키지 않게
    if reason:
        # detail 은 장부가 훑는다(`guard_ledger.safe_detail`) — 여기서 원문을 그대로 넘겨도
        # 명령·인자는 안 남는다. 「무엇을」은 좁힌 `target` 칸이 맡는다.
        _lg("block", rule=_rule_of(reason), detail=reason.splitlines()[0],
            target=_lg_target(tool_name, tool_input))
        _block(reason)
    sys.exit(0)


if __name__ == "__main__":
    # 장부는 **어느 길로 나가든** 한 줄을 남긴다 — `_block()` 의 sys.exit(2) 도 여기를 지난다.
    # 판정을 안 적고 나가면 「침묵」(조건에 안 걸림)으로 적힌다.
    if _gl is not None:
        _gl.start("safety_guard")
    try:
        main()
    finally:
        if _gl is not None:
            _gl.flush()
