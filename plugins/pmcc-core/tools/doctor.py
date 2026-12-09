#!/usr/bin/env python3
"""doctor (pmcc-core 자가진단) — 기본 흐름이 살아 있는지 한 명령으로 본다.

원본: PMCC doctor.py. 이 판은 흐름 점검 몇 종만 원본에서 그대로 떼어 왔다
(관리용 build.py 의 extract — 줄 출처는 관리용 CHANGES.md · 공유 저장소 밖). 아래는 새로 썼다:
  · 훅 배선 — 플러그인 hooks/hooks.json 을 읽는다(원본은 .claude/settings.json 의 절대경로를 읽는다)
  · 핵심 부품 — 흐름에 꼭 필요한 파일이 다 있고 불러와지는가(숫자 창구가 없으면 **결함** — 필수 수리 ③)
  · PM 폴더 설정 — .pmcc/config.json 이 있고 읽히는가 · 꺼 둔 부품 · 창고 위치
  · 발견 유실 — 「## 발견 / 없음」 보고에 헛경보를 내지 않게 항목 수를 본다
사용: python3 <플러그인>/tools/doctor.py   (결함 0 이면 exit 0, 결함이 있으면 exit 1)
"""
import glob
import json
import os
import re
import sys

try:  # pmcc-core: 하위 폴더 세션이어도 위의 PM 폴더를 뿌리로(.git 경계에서 멈춤 · 검증 2026-11-27)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lib import pm_config as _pmc_root
    _pmc_root.adopt_root()
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 종전대로 지금 폴더
    pass
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()
PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, PLUGIN_ROOT)
try:
    from lib import number_desk as _desk
except Exception:  # noqa: BLE001 — 진단 도구는 어떤 경우에도 실행돼야 한다
    _desk = None
try:
    from lib import pm_config as _pmc
except Exception:  # noqa: BLE001
    _pmc = None


OK, WARN, FAIL = "정상", "주의", "결함"


_results = []


#: 이슈를 못 찾은 **대본** 결과가 가는 폴더. 정본은 `tools/workflow_settle.UNLINKED_DIR` 이고
#: 계약 시험이 둘을 대조한다 — 검진이 옛 이름을 보면 폴더가 통째로 안 보인다(1차 발견).
WORKFLOW_UNLINKED_DIR = "_unlinked-workflow"


def _brief(items, limit: int = 5) -> str:
    """목록 한 줄 — **자른 만큼 「외 N건」이 붙는다** (서식 정본 = lib/number_desk.brief).

    실측 2026-08-14: 검진이 "N건"이라 말하고 앞 몇 개만 나열하는 자리가 7곳이었고,
    나머지 건수를 밝히는 곳은 「멈춘 일감」 한 줄뿐이었다. 서식을 여기서 다시 만들지
    않는 이유가 그 사고다 — 규칙이 두 벌이면 한쪽만 고쳐진다.
    창구를 못 불러오면 **자르지 않고 전부** 보여 준다(숨긴 건수를 모르는 줄은 안 만든다).
    """
    if _desk is not None:
        return _desk.brief(items, limit)
    return " · ".join(str(x) for x in (items or []))


def check(level: str, name: str, detail: str) -> None:
    icon = {"정상": "[OK]  ", "주의": "[주의] ", "결함": "[결함] ", "정보": "[정보] "}[level]
    _results.append((level, f"{icon}{name} — {detail}"))


def check_outbox() -> None:
    """outbox 미통합 run / 미연결 run / 훅 오류 로그."""
    outbox = os.path.join(ROOT, "outbox")
    runs = glob.glob(os.path.join(outbox, "*", "run-*.md"))
    # 산식 정본 = 창구(lib/number_desk.unsettled_runs) — 게이트·백스톱·store·데몬과 같은 함수.
    #   고치기 전에는 이 자리가 `outbox/*` 를 통째로 세어 **미분류까지 미정산에 합산**했다
    #   (2026-08-14 실측: 검진 40건 · 나머지 0건). 미분류는 아래 제 줄에서 따로 말한다.
    #   (P7 · ISS-2026-08-14-foundation-audit · DEC-20260903-49)
    if _desk is None:
        check(FAIL, "outbox 정산", "숫자 창구(lib/number_desk)를 못 불러와 셀 수 없습니다 — 0건이 아닙니다 · "
                                   "위임 관문도 장부 없이 통과하고 미정산 브레이크가 꺼집니다")
        unintegrated = []
    else:
        unintegrated = _desk.unsettled_runs(ROOT)
        if unintegrated:
            check(WARN, "outbox 정산", f"미통합(integrated: false) run {len(unintegrated)}건 — 세션 체크리스트 §6 정산 필요")
        else:
            check(OK, "outbox 정산", f"run {len(runs)}건 전부 통합됨" if runs else "run 없음")

    unlinked = glob.glob(os.path.join(outbox, "_unlinked", "run-*.md"))
    if unlinked:
        check(WARN, "outbox 연결", f"이슈ID 미확인 run {len(unlinked)}건 — 수동 분류 필요")

    # 대본(Workflow) 쪽 미분류 — 폴더가 따로다(두 트랙은 미분류의 원인도 처방도 다르다).
    #   폴더 이름이 위 줄에 박혀 있어 이 폴더는 검진에서 **아예 안 보였다**
    #   (ISS-2026-08-27-workflow-autosettle 1차 발견 · 자동 영속이 채우는 폴더라 더 빨리 쌓인다).
    unlinked_wf = glob.glob(os.path.join(outbox, WORKFLOW_UNLINKED_DIR, "run-*.md"))
    if unlinked_wf:
        check(WARN, "outbox 연결(대본)",
              f"어느 일감의 것인지 모르는 대본 결과 {len(unlinked_wf)}건이 "
              f"outbox/{WORKFLOW_UNLINKED_DIR}/ 에 있습니다 — 열어서 일감을 정해 주십시오")

    # 대본(Workflow) 하위 호출 격리분 — **읽는 곳이 없으면 격리가 아니라 매장이다**
    #   (ISS-2026-08-17-workflow-capture-fix · verifier 반증 2026-08-18: 7,000자짜리 진짜
    #    검증 보고를 격리 폴더에 두고 이 함수를 돌렸더니 「run 없음」 초록이었다).
    #   ★파일명을 `run-*.md` 로 바꿔 기존 산식에 태우면 안 된다 — 그러면 store·graph·게이트·
    #     number_desk·데몬까지 7곳이 이것을 「결과 run」으로 세기 시작한다. 여기서 **직접** 본다.
    #   등급이 「주의」인 이유: 격리분은 대개 참고 자료라 결함으로 올리면 초록불이 영영 안 켜지고
    #     그러면 아무도 이 줄을 안 믿는다(§8-1 의 「신호가 죽는다」).
    wfsub = glob.glob(os.path.join(outbox, "_workflow_subagents", "wfsub-*.md"))
    if wfsub:
        newest = max(os.path.basename(p) for p in wfsub)
        check(WARN, "대본 하위 격리",
              f"대본 안에서 돈 담당의 보고 {len(wfsub)}건이 outbox/_workflow_subagents/ 에 있습니다"
              f" (최근 {newest}) — 이슈 귀속이 안 된 것들입니다. 읽어서 필요하면 해당 이슈"
              f" outbox 로 옮기고, 아니면 지우십시오. 대본 결과의 정본은 workflow_settle 이"
              f" 만드는 run-*-workflow.md 입니다")

    no_disc = 0
    for p in runs:
        try:
            head = open(p, encoding="utf-8", errors="replace").read(2000)
            if re.search(r"^discoveries_section:\s*false", head, re.M):
                no_disc += 1
        except OSError:
            continue
    if no_disc:
        check(WARN, "발견 보고", f"'## 발견' 섹션 없는 run {no_disc}건 — 위임 프롬프트의 보고 형식 요구 점검")

    # 위 줄의 **반대편** — 발견을 적었는데 후보가 0건인 run (아래 함수 머리말에 근거)
    for level, name, detail in discovery_loss_findings(outbox):
        check(level, name, detail)

    errlog = os.path.join(outbox, "_errors.log")
    if os.path.exists(errlog) and os.path.getsize(errlog) > 0:
        check(FAIL, "outbox 훅", f"훅 오류 기록 있음: {errlog}")


def check_ledger_orphans() -> None:
    """결과 없는 위임 — 장부에 있는데 outbox run 이 영영 안 온 건 (시효 없이, 감사 교정).

    ★ 산식은 **lib/delegation_watch 한 곳**이다 (ISS-2026-09-05-away-session-record).
      전에는 같은 대조를 이 함수와 `lib/store.strip_counts` 가 각각 손으로 구현했고,
      새 창 시작 안내가 세 번째 사본을 만들 참이었다. 같은 값을 세 곳에서 세면 갈린다
      (헌법 §1-2 ② — 하루에 네 번 다르게 센 사고의 처방이 「창구 한 곳」이었다).
      여기서는 6시간 **밖**(stale)만 본다 — 안쪽은 「아직 도는 중일 수 있다」라 화면 몫이다.
    """
    try:
        from lib import delegation_watch as _deleg
    except Exception as e:  # noqa: BLE001
        check(FAIL, "위임-결과 대조", f"산식 모듈을 못 불러왔습니다 — 0건이 아닙니다 ({type(e).__name__})")
        return
    got = _deleg.pending(root=ROOT)
    if not got["ledger"]:
        check(OK, "위임-결과 대조", "장부 없음 (위임 이력 없음)")
        return
    orphans = [f"{r['issue_id']}({r['ts'][:16]})" for r in got["stale"]]
    # 못 읽은 줄은 **건수에 섞지 않는다** — 「결과 없는 위임 N건」의 N 이 오염되면
    # 그 숫자를 인용한 보고가 조용히 틀린다. 대신 꼬리에 따로 붙여 0 과 「모른다」를 가른다.
    tail = f" · 못 읽은 장부 줄 {got['unreadable']}건(0건이 아니라 모른다는 뜻)" if got["unreadable"] else ""
    if orphans:
        check(WARN, "위임-결과 대조",
              f"결과 없는 위임 {len(orphans)}건 — 유실 또는 중단 확인: " + _brief(orphans, 4) + tail)
    elif got["unreadable"]:
        check(WARN, "위임-결과 대조", "결과 없는 위임 0건" + tail)
    else:
        check(OK, "위임-결과 대조", "장부의 전 위임에 결과 도착 확인")


def check_candidates() -> None:
    """파생 후보 대기 — 방치 상태 없음이 원칙(헌법 §5) + 무결성 감지선."""
    pending = []
    for p in glob.glob(os.path.join(ROOT, "issues", "candidates", "CAND-*.json")):
        try:
            with open(p, encoding="utf-8") as f:
                c = json.load(f)
            if c.get("status", "candidate") == "candidate":
                pending.append(p)
        except Exception:
            pending.append(p)  # 파싱 불가도 대기로 취급 — 조용히 넘기지 않는다
    if pending:
        check(WARN, "파생 후보", f"미처분 CAND {len(pending)}건 — 승격/기각 2택 처분 필요")
    else:
        check(OK, "파생 후보", "대기 없음")



def check_issue_refs() -> None:
    """이슈 관계 무결성 — dangling parent/discovered_in (구 시스템 6건 사고 유형)."""
    issues_dir = os.path.join(ROOT, "issues")
    files = [p for p in glob.glob(os.path.join(issues_dir, "**", "ISS-*.md"), recursive=True)]
    ids = {os.path.splitext(os.path.basename(p))[0] for p in files}
    dangling = []
    for p in files:
        with open(p, encoding="utf-8") as f:
            head = f.read(1500)
        for field in ("parent", "discovered_in"):
            m = re.search(rf"^{field}:\s*(ISS-\S+)", head, re.M)
            if m and m.group(1) not in ids:
                dangling.append(f"{os.path.basename(p)} → {field}: {m.group(1)}")
    if dangling:
        for d in dangling:
            check(FAIL, "이슈 참조", f"존재하지 않는 이슈를 참조(dangling): {d}")
    else:
        check(OK, "이슈 참조", f"이슈 {len(files)}건, dangling 0건")


def check_archive_discipline() -> None:
    """done/cancelled 이슈의 활성 폴더 잔류 — 구 시스템 미집행률 96% 사고 유형."""
    stale = []
    for p in glob.glob(os.path.join(ROOT, "issues", "ISS-*.md")):
        with open(p, encoding="utf-8") as f:
            head = f.read(1200)
        m = re.search(r"^status:\s*(done|cancelled)", head, re.M)
        if m:
            stale.append(os.path.basename(p))
    if stale:
        check(FAIL, "아카이브 규율", f"종결 이슈 {len(stale)}건이 활성 폴더 잔류 — archive/YYYY-MM/ 이동 필요: " + _brief(stale, 5))
    else:
        check(OK, "아카이브 규율", "활성 폴더에 종결 이슈 없음")



# ── pmcc-core 새로 씀 ─────────────────────────────────────────────
def discovery_loss_findings(outbox_dir: str = None) -> list:
    """발견 항목을 적었는데 파생 후보가 0건인 run → [(level, name, detail)].

    원본(doctor.py)은 머리말의 `discoveries_section: true` + `candidates_created: 0` 을 봤다. 그 조합은
    「## 발견 / 없음」 보고에도 성립해 헛경보를 냈다(실험 2026-11-27 실측 1건). 공유본의 결과 훅은
    `discoveries_items`(발견 항목 수)를 함께 적으므로 **항목이 1개 이상인데 새 후보도 재등장도 0** 이고
    되던짐도 아닐 때만 센다. 그 칸이 없는 옛 run 은 세지 않는다(모르는 것을 유실로 세지 않는다).
    """
    outbox_dir = outbox_dir or os.path.join(ROOT, "outbox")
    runs = glob.glob(os.path.join(outbox_dir, "*", "run-*.md"))
    hits = []
    for p in sorted(runs):
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                head = f.read(20000)
        except OSError:
            continue
        fm = re.match(r"^---\r?\n(.*?)\r?\n---\r?$", head, re.S | re.M)
        if not fm:
            continue
        fm = fm.group(1)
        m = re.search(r"^discoveries_items:\s*(\d+)\s*$", fm, re.M)
        if not m or int(m.group(1)) == 0:
            continue
        if re.search(r"^discoveries_skipped:", fm, re.M) or re.search(r"^suspect:", fm, re.M):
            continue
        made = re.search(r"^candidates_created:\s*(\d+)", fm, re.M)
        again = re.search(r"^candidates_recurred:\s*(\d+)", fm, re.M)
        if (made and int(made.group(1)) == 0) and not (again and int(again.group(1)) > 0):
            hits.append(os.path.basename(p))
    if not hits:
        return [(OK, "발견 유실", "발견 항목을 적고도 후보가 0건인 run 없음 (run %d건 중)" % len(runs))]
    return [(WARN, "발견 유실",
             "발견 항목을 적었는데 파생 후보가 0건인 run %d건 — issues/candidates/ 에 안 들어갔습니다. "
             "해당 run 의 '## 발견' 절을 읽고 승격/기각하십시오(헌법 §5) · " % len(hits) + _brief(hits, 4))]


def _registered_hooks():
    """hooks.json 에 등록된 훅 이름 — 명령은 `run.py <이름>` 꼴이다. → (이름 집합, 직접 등록된 .py 집합)."""
    path = os.path.join(PLUGIN_ROOT, "hooks", "hooks.json")
    with open(path, encoding="utf-8") as f:
        hooks = (json.load(f) or {}).get("hooks") or {}
    names, direct = set(), set()
    for groups in hooks.values():
        for g in groups or []:
            for h in g.get("hooks") or []:
                cmd = h.get("command", "")
                m = re.search(r"\$\{CLAUDE_PLUGIN_ROOT\}/hooks/run\.py\"?\s+([a-z_]+)", cmd)
                if m:
                    names.add(m.group(1))
                for d in re.finditer(r"\$\{CLAUDE_PLUGIN_ROOT\}/(\S+?\.py)", cmd):
                    direct.add(d.group(1))
    return names, direct


def check_hook_wiring() -> None:
    """훅 배선 대조 — hooks.json(run.py <이름>) ↔ hooks/<이름>.py (양방향). 원본 doctor.py 훅 배선의 플러그인판.

    ★등록은 남고 파일이 없으면: 공유본은 run.py 가 받아 「막지 않고 넘김」으로 처리하지만(fail-open),
      그 훅의 일은 조용히 멈춘다 — 그래서 여기서 결함으로 센다. run.py 자신이 없으면 파이썬이
      종료코드 2 를 내 **모든 저장·위임이 막힌다**(실험 2026-11-27 실측) — 그것도 결함이다.
    """
    try:
        names, direct = _registered_hooks()
    except Exception as e:  # noqa: BLE001
        check(FAIL, "훅 배선", "hooks/hooks.json 을 못 읽음 (%s)" % type(e).__name__)
        return
    missing = sorted(d for d in direct if not os.path.exists(os.path.join(PLUGIN_ROOT, d)))
    missing += sorted("hooks/%s.py" % n for n in names
                      if not os.path.exists(os.path.join(PLUGIN_ROOT, "hooks", n + ".py")))
    for w in missing:
        check(FAIL, "훅 배선", "hooks.json 에 등록됐으나 파일 없음: " + w +
              " — 파일만 지우면 안 됩니다. 부품을 끄려면 .pmcc/config.json 에서 끄십시오")
    known = {"hooks/%s.py" % n for n in names} | direct
    dead = sorted(os.path.relpath(p, PLUGIN_ROOT) for p in glob.glob(os.path.join(PLUGIN_ROOT, "hooks", "*.py"))
                  if os.path.relpath(p, PLUGIN_ROOT) not in known)
    for d in dead:
        check(FAIL, "훅 배선", "훅 파일이 있으나 hooks.json 미등록(죽은 코드): " + d)
    if not missing and not dead:
        check(OK, "훅 배선", "훅 %d개 전부 배선, 등록 경로 전부 실존" % len(names))


def check_core_parts() -> None:
    """핵심 부품 — 기본 흐름에 꼭 필요한 파일이 있고 불러와지는가 (필수 수리 ③).

    원본 자가진단은 숫자 창구가 없으면 「주의」로만 적었다. 그런데 창구가 없으면 위임 관문이
    **장부를 안 남기고 그냥 통과**시키고 미정산 브레이크도 꺼진다(검증 2026-11-27 재현). 흐름이 꺼진
    것이므로 결함이다.
    """
    if _pmc is None:
        check(FAIL, "핵심 부품", "lib/pm_config.py 를 못 불러옴 — 부품 켜고 끄기·PM 폴더 판정이 안 됩니다")
        return
    miss = _pmc.missing_core(PLUGIN_ROOT)
    for rel, why in miss:
        check(FAIL, "핵심 부품", "%s 없음 — %s" % (rel, why))
    if _desk is None and "lib/number_desk.py" not in [m[0] for m in miss]:
        check(FAIL, "핵심 부품", "숫자 창구(lib/number_desk.py)를 불러오지 못함 — 위임 관문이 장부 없이 통과하고 "
                                 "미정산 브레이크가 꺼집니다")
    if not miss and _desk is not None:
        check(OK, "핵심 부품", "흐름 필수 파일 %d개 전부 있음 · 숫자 창구 불러옴" % len(_pmc.CORE_FILES))


def check_pm_folder() -> None:
    """PM 폴더 설정 — 이 폴더가 PM 폴더인가 · 설정이 읽히는가 · 꺼 둔 부품 · 창고 위치."""
    if _pmc is None:
        return
    if not _pmc.is_pm_folder(ROOT):
        check(FAIL, "PM 폴더", "이 폴더에 .pmcc/config.json 이 없습니다 — 훅이 전부 쉬고 있습니다. "
                               "이 폴더에서 /pmcc-core:setup 을 실행하십시오")
        return
    cfg = _pmc.load(ROOT)
    if cfg.get("_error"):
        check(FAIL, "PM 폴더", "설정 파일을 못 읽음(%s) — 창고 위치를 못 읽어 창고 보호가 꺼져 있습니다. "
              "다른 부품은 켜진 채입니다. 쉼표·괄호를 고쳐 설정을 되살리십시오" % cfg["_error"])
    else:
        off = [k for k in sorted(_pmc.PARTS) if not _pmc.part_on(ROOT, k)]
        check(OK, "PM 폴더", "설정 읽음 · 사용자 역할 %s · 꺼 둔 부품 %s" % (
            _pmc.user_role(ROOT), ", ".join(off) if off else "없음"))
    vault = _pmc.vault_root(ROOT)
    if not vault:
        check(WARN, "창고 보호", "창고(지식 노트 폴더) 위치가 비어 있어 창고 보호가 꺼져 있습니다 — "
                                 "창고가 있으면 .pmcc/config.json 의 vault_root 에 적으십시오")
    elif not os.path.isdir(vault):
        check(WARN, "창고 보호", "설정의 창고 위치가 없는 폴더입니다: %s" % vault)
    else:
        check(OK, "창고 보호", "창고 위치 %s 를 지킵니다(raw/ 쓰기 금지 · 그 밖 쓰기는 사유 필요)" % vault)


def main() -> int:
    for fn in (check_pm_folder, check_core_parts, check_hook_wiring, check_outbox, check_ledger_orphans,
               check_candidates, check_issue_refs, check_archive_discipline):
        try:
            fn()
        except Exception as e:  # 진단 도구 자신이 조용히 죽지 않는다
            check(FAIL, fn.__name__, "진단 자체 실패: %s: %s" % (type(e).__name__, e))
    print("pmcc-core doctor —", ROOT)
    for _, line in _results:
        print(" " + line)
    fails = [r for r in _results if r[0] == FAIL]
    warns = [r for r in _results if r[0] == WARN]
    print(" 요약: 결함 %d · 주의 %d · 정상 %d" % (len(fails), len(warns), len(_results) - len(fails) - len(warns)))
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
