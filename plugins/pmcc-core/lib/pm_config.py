"""pm_config — PM 폴더 설정 한 곳(.pmcc/config.json)을 읽는다. (pmcc-core 공유본에서 새로 씀)

왜 있나
  · **이 플러그인은 PM 폴더에서만 일한다.** 설정 파일이 없는 폴더(제품 저장소·다른 프로젝트)에서는
    훅이 전부 쉰다. 앞 실험에서 플러그인을 전역으로 켜자 모든 저장소의 담당 결과가
    `outbox/_unlinked/` 로 쌓였다 — 그 사고를 이 한 줄 판정으로 막는다.
  · **골라 쓰기 부품은 여기서 켜고 끈다.** 파일을 지워서 끄면 안 된다 — 훅 등록은 남고 파일만
    없으면 흐름이 조용히 꺼지거나(공유본) 모든 저장이 막힌다(원본 구조 · 2026-11-27 실측).
  · **창고(지식 노트 폴더) 위치도 여기서 받는다.** 안전 가드가 그 자리를 지킨다.

읽기만 한다(바꾸는 것은 tools/pm_config_set.py). 설정이 깨져 있으면 부품은 기본값(전부 켬)으로 돌지만
**창고 위치를 못 읽으므로 창고 보호는 꺼진다** — `_error` 를 채우고 자가진단·세션 시작 점검이 그렇게 알린다.
그래서 설정을 깨뜨리는 고치기는 안전 가드가 막는다(guard_toggle_violation · 재검증 2026-11-27 길 2).
표준 라이브러리만 쓰고 python 3.9 에서 돈다.
"""
import json
import os

CONFIG_REL = os.path.join(".pmcc", "config.json")
#: PM 폴더의 기록 자리(결정 장부·정정 장부·안전장치 장부). 원본은 command-center/state/ 였다 —
#: 팀원에게 뜻 없는 이름이라 설정 옆으로 옮겼다(검증 2026-11-27 ⑪).
STATE_REL = os.path.join(".pmcc", "state")
FORMAT = 1
ACK_ENV = "PMCC_SAFETY_ACK"

#: 골라 쓰기 부품 — 이름: (기본값, 한 줄 설명). 이 표가 설정 파일 「parts」 칸의 정본이다.
PARTS = {
    "constitution": (True, "세션 시작 때 팀용 헌법(작업 규칙)을 넣는다"),
    "session_backstop": (True, "세션 시작 때 미정산 결과·미처분 후보·결과 안 온 위임을 보여 준다"),
    "safety_guard": (True, "위험한 명령(홈 통째 삭제·강제 push 등)과 보호 파일 쓰기를 막는다"),
    "done_gate": (True, "이슈를 끝낼 때 빠진 정산·남은 결정을 알려 준다"),
    "report_contract": (True, "담당 보고가 정해진 양식을 지켰는지 결과 파일 머리말에 적는다"),
    "cand_watch": (True, "같은 발견이 다시 오면 새 후보 대신 기존 후보에 「몇 번째」로 합친다"),
    "close_gate": (True, "메인 이슈를 끝낼 때 살아 있는 서브가 있으면 막고, 명령줄로 닫은 것은 알린다(헌법 §4)"),
}

#: 훅 이름 → 그 훅을 끄는 부품 이름. 여기 없는 훅(위임 관문·결과 저장·상태 점검)은 **끌 수 없다** —
#: 기본 흐름 자체라서다(빼 보기 실험: 위임 관문을 빼면 F2, 결과 저장을 빼면 F4 에서 흐름이 끊긴다).
HOOK_PART = {
    "safety_guard": "safety_guard",
    "done_gate": "done_gate",
    "session_backstop": "session_backstop",
    "session_context": "constitution",
    "close_gate": "close_gate",
    "close_watch": "close_gate",
}

ROLES = ("nondev", "dev")

#: 기본 흐름에 꼭 필요한 플러그인 파일 — (상대경로, 없으면 무슨 일이 나나). 자가진단·세션 시작 점검이 읽는다.
CORE_FILES = [
    ("hooks/hooks.json", "훅이 하나도 안 돈다 — 위임 관문·결과 저장·안전 가드가 전부 꺼진다"),
    ("hooks/run.py", "등록된 모든 훅이 실패한다 — 파이썬이 종료코드 2 를 내 모든 저장·위임이 막힌다"),
    ("hooks/delegation_gate.py", "위임 관문이 꺼진다 — 이슈ID 없는 위임·미정산 3건 차단·위임 장부가 사라진다"),
    ("hooks/outbox_capture.py", "담당 결과가 저장되지 않는다 — 결과·발견이 대화에만 남고 사라진다"),
    ("hooks/session_health.py", "세션 시작 때 부품 빠짐을 알리는 점검이 꺼진다"),
    ("lib/pm_config.py", "PM 폴더 판정·부품 켜고 끄기가 안 된다"),
    ("lib/number_desk.py", "위임 관문이 장부 없이 통과하고 미정산 브레이크가 꺼진다"),
    ("lib/delegation_watch.py", "결과 안 온 위임을 셀 수 없다"),
    ("tools/archive_issue.py", "끝난 이슈를 보관 폴더로 옮길 수 없다 — 이슈를 끝낼 때마다 허락 창이 뜨거나 막힌다"),
    (".claude-plugin/plugin.json", "담당 이름 대조(오타 차단)가 꺼진다"),
]


def project_root(payload=None):
    """PM 폴더 뿌리 — Claude Code 가 넣어 주는 CLAUDE_PROJECT_DIR > PMCC_ROOT(시험) > 훅 입력의 cwd > 현재 폴더."""
    env = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT")
    if env:
        return env
    if isinstance(payload, dict) and payload.get("cwd"):
        return str(payload["cwd"])
    return os.getcwd()


def config_path(root):
    return os.path.join(root, CONFIG_REL)


def is_pm_folder(root):
    """이 폴더가 PM 폴더인가 — 설정 자리에 **무엇이든 있으면** 참이다(깨진 파일·폴더여도 PM 폴더로 본다).

    깨진 설정을 「PM 폴더 아님」으로 보면 안전 가드·위임 관문이 통째로 쉬게 된다 — 더 위험한 쪽이다.
    설정 자리가 폴더인 경우도 같다(검증 2026-11-27 ⑤ⓒ) — 읽기는 실패하므로 자가진단·세션 점검이 결함으로 알린다.
    """
    try:
        return os.path.exists(config_path(root))
    except Exception:  # noqa: BLE001
        return False


def find_pm_root(start):
    """start 에서 위로 올라가며 PM 폴더를 찾는다 → 경로 또는 None.

    하위 폴더에서 연 세션도 PM 폴더로 일하게 한다(검증 2026-11-27 ⑤ⓑ — 뿌리를 그 하위 폴더로 받으면
    모든 훅이 쉬었다). 단 **git 저장소 경계(.git)를 넘지 않는다** — PM 폴더 안에 둔 제품 저장소는
    PM 폴더가 아니다(거기서 연 세션에 헌법·결과 저장이 끼어들면 안 된다).
    """
    try:
        d = os.path.abspath(str(start or ""))
    except Exception:  # noqa: BLE001
        return None
    for _ in range(64):
        if is_pm_folder(d):
            return d
        if os.path.exists(os.path.join(d, ".git")):
            return None
        parent = os.path.dirname(d)
        if parent == d:
            return None
        d = parent
    return None


def adopt_root(start=None):
    """도구용 — 지금 폴더(또는 start)에서 PM 폴더를 찾아 이 프로세스의 CLAUDE_PROJECT_DIR 로 삼는다.

    상태 모듈들은 가져오는 순간 CLAUDE_PROJECT_DIR 로 뿌리를 정하므로, 그것들을 가져오기 **전에** 부른다.
    못 찾으면 아무것도 바꾸지 않는다 → 원래 값.
    """
    base = start or project_root()
    found = find_pm_root(base)
    if found:
        os.environ["CLAUDE_PROJECT_DIR"] = found
        return found
    return base


def state_dir(root):
    return os.path.join(root, STATE_REL)


def defaults():
    return {"format": FORMAT, "user_role": "nondev", "vault_root": "",
            "parts": {k: v[0] for k, v in PARTS.items()}}


def load(root):
    """설정 → dict (모르는 칸은 기본값으로 채운다). 못 읽으면 기본값 + `_error`."""
    cfg = defaults()
    try:
        with open(config_path(root), encoding="utf-8") as f:
            raw = json.load(f)
    except FileNotFoundError:
        cfg["_error"] = "설정 파일 없음"
        return cfg
    except Exception as e:  # noqa: BLE001
        cfg["_error"] = "%s: %s" % (type(e).__name__, e)
        return cfg
    if not isinstance(raw, dict):
        cfg["_error"] = "설정 파일의 맨 바깥이 {…} 가 아님"
        return cfg
    if raw.get("user_role") in ROLES:
        cfg["user_role"] = raw["user_role"]
    if isinstance(raw.get("vault_root"), str):
        cfg["vault_root"] = raw["vault_root"].strip()
    parts = raw.get("parts")
    if isinstance(parts, dict):
        for k, v in parts.items():
            if k in PARTS and isinstance(v, bool):
                cfg["parts"][k] = v
    return cfg


def part_on(root, name):
    """골라 쓰기 부품이 켜져 있나. 모르는 이름은 켜진 것으로 본다(끄는 쪽으로 틀리지 않는다)."""
    if name not in PARTS:
        return True
    return bool(load(root)["parts"].get(name, PARTS[name][0]))


def hook_enabled(root, hook_name):
    part = HOOK_PART.get(hook_name)
    return True if part is None else part_on(root, part)


def vault_root(root):
    v = load(root).get("vault_root") or ""
    return os.path.expanduser(v) if v else ""


def user_role(root):
    return load(root).get("user_role", "nondev")


# ── 안전 가드를 조용히 끄는 설정 고치기 (검증 2026-11-27 ⑤ⓐ) ──────────────────────────────
#: Bash 명령이 설정 파일(또는 .pmcc 폴더 자체)을 쓰거나 지우거나 옮기는 꼴인가.
#: 읽기(cat·grep·head)는 통과. 모양을 다 막을 수는 없다 — 방지턱이다(우회 예: 변수로 경로 만들기).
import re as _re  # noqa: E402

_CFG_TOKEN = _re.compile(r"\.pmcc(?:/config\.json|/?(?=[\s'\";|&)]|$))")
_WRITE_MARK = _re.compile(r"(?:\bsed\b[^|;&]*\s-i|>|\btee\b|\bmv\b|\bcp\b|\brm\b|\bpython[0-9.]*\b|\bperl\b"
                          r"|\bruby\b|\bnode\b|\btruncate\b|\bdd\b|\bln\b|\bchmod\b|\bunlink\b|\brsync\b)")
_ACK_PREFIX = _re.compile(r"(?:^|[\s;&|(])" + ACK_ENV + r"=(?:\"([^\"]*)\"|'([^']*)'|([^\s;&|]*))")


def _guard_view(text):
    """설정 글 → (안전 가드 켜짐?, 창고 위치) — 못 읽으면 (True, None): 깨진 설정은 전부 켬으로 돈다."""
    try:
        raw = json.loads(text)
    except Exception:  # noqa: BLE001
        return True, None
    if not isinstance(raw, dict):
        return True, None
    parts = raw.get("parts") if isinstance(raw.get("parts"), dict) else {}
    on = parts.get("safety_guard", True)
    vault = raw.get("vault_root") if isinstance(raw.get("vault_root"), str) else ""
    return (on is not False), vault.strip()


def _valid_config(text):
    """설정 글이 읽히는가(JSON 이고 맨 바깥이 {…}) — 아니면 load() 가 창고 위치를 잃는다."""
    try:
        return isinstance(json.loads(text), dict)
    except Exception:  # noqa: BLE001
        return False


def _same_file(a, b):
    """두 경로가 같은 파일인가 — 둘 다 있으면 파일 시스템에 직접 묻는다(맥의 대소문자 무시·하드링크·링크까지).

    글자(realpath)로만 견주면 맥에서 `.PMCC/CONFIG.JSON` 이 다른 파일로 보였다(재검증 2026-11-27 길 1).
    한쪽이 없으면 글자 비교로 물러선다 — 설정 파일이 있는데 대상이 없다면 다른 파일이다.
    """
    try:
        if os.path.exists(a) and os.path.exists(b):
            return os.path.samefile(a, b)
        return os.path.realpath(a) == os.path.realpath(b)
    except Exception:  # noqa: BLE001
        return False


def is_config_target(target, payload, root):
    """도구가 고치려는 경로가 이 PM 폴더의 설정 파일인가.

    상대 경로는 훅 입력의 cwd · 세션 폴더(CLAUDE_PROJECT_DIR) · PM 폴더 기준으로 모두 풀어 본다 — 하위 폴더에서 연
    세션의 `../../.pmcc/config.json` 도 같은 판정을 받는다(재검증 2026-11-27 길 1).
    """
    target = os.path.expanduser(str(target or ""))
    if not target:
        return False
    cfg = config_path(root)
    if os.path.isabs(target):
        cands = [target]
    else:
        bases = []
        for b in ((payload or {}).get("cwd") if isinstance(payload, dict) else None,
                  os.environ.get("CLAUDE_PROJECT_DIR"), os.environ.get("PMCC_ROOT"), root, os.getcwd()):
            if b and b not in bases:
                bases.append(str(b))
        cands = [os.path.join(b, target) for b in bases]
    return any(_same_file(c, cfg) for c in cands)


def _bash_ack(command):
    for m in _ACK_PREFIX.finditer(command or ""):
        if any(g and g.strip() for g in m.groups()):
            return True
    return False


def guard_toggle_violation(payload, root):
    """이 도구 호출이 안전 가드를 끄거나 창고 위치를 바꾸는가 → 막을 사유 문장 또는 "".

    사유(PMCC_SAFETY_ACK)가 있으면 "" — Bash 는 명령 앞에 붙인 값, Write·Edit 은 세션 환경의 값.
    Write·Edit·MultiEdit 은 **고친 뒤의 설정을 읽어** 판정한다(낱말 없이 값만 바꾸는 고치기도 잡는다).
    """
    if not isinstance(payload, dict):
        return ""
    tool = payload.get("tool_name") or ""
    ti = payload.get("tool_input") if isinstance(payload.get("tool_input"), dict) else {}
    cfg = config_path(root)
    if tool == "Bash":
        cmd = str(ti.get("command") or "")
        if _CFG_TOKEN.search(cmd) and _WRITE_MARK.search(cmd) and not _bash_ack(cmd):
            return ("PM 폴더 설정(.pmcc/config.json)이나 .pmcc 폴더를 명령으로 쓰거나 지우거나 옮기려 합니다 — "
                    "안전 가드가 조용히 꺼질 수 있는 자리라 사유가 필요합니다. 사용자가 원한 것이면 명령 앞에 "
                    "%s=\"사유\" 를 붙이십시오. 부품 켜고 끄기·창고 위치는 설정 도구(tools/pm_config_set.py)로 "
                    "바꾸십시오 — 안전 가드 끄기·창고 위치 바꾸기는 --reason 이 필요합니다." % ACK_ENV)
        return ""
    if tool not in ("Write", "Edit", "MultiEdit"):
        return ""
    if not is_config_target(ti.get("file_path"), payload, root):
        return ""
    try:
        with open(cfg, encoding="utf-8") as f:
            before = f.read()
    except Exception:  # noqa: BLE001
        before = ""
    after = before
    if tool == "Write":
        after = str(ti.get("content") or "")
    else:
        edits = ti.get("edits") if tool == "MultiEdit" else [ti]
        for e in edits or []:
            if not isinstance(e, dict):
                continue
            old, new = str(e.get("old_string") or ""), str(e.get("new_string") or "")
            if old and old in after:
                after = after.replace(old, new) if e.get("replace_all") else after.replace(old, new, 1)
    # 길 2 — 읽히던 설정을 못 읽게 만드는 고치기는 사유가 있어도 막는다(깨진 설정을 일부러 원할 일은 없다).
    # 이미 깨진 설정을 한 줄씩 되살리는 고치기는 막지 않는다(더 나빠지지 않는다).
    if _valid_config(before) and not _valid_config(after):
        return ("이 고치기는 설정 파일을 깨뜨립니다(JSON 이 아니게 되거나 맨 바깥이 {…} 가 아님). 설정을 못 읽으면 창고 "
                "보호가 조용히 꺼집니다. 쉼표·따옴표·괄호를 확인하거나, 부품 켜고 끄기·창고 위치는 설정 도구로 바꾸십시오: "
                "python3 \"<플러그인>/tools/pm_config_set.py\" --off <부품> (세션 시작 도구 목록에 절대경로가 있습니다)")
    if (os.environ.get(ACK_ENV) or "").strip():
        return ""
    on_b, vault_b = _guard_view(before)
    on_a, vault_a = _guard_view(after)
    if on_b and not on_a:
        return ("이 고치기는 안전 가드를 끕니다(parts.safety_guard → false). 꺼지면 위험한 명령이 막히지 않습니다. "
                "사용자가 원한 것이면 설정 도구로 사유와 함께 끄십시오: tools/pm_config_set.py --off safety_guard "
                "--reason \"사용자 말\" (또는 세션 시작 전에 export %s=\"사유\")." % ACK_ENV)
    if vault_a is not None and vault_b is not None and vault_a != vault_b:
        return ("이 고치기는 창고 위치(vault_root)를 바꿉니다 — 창고 보호 자리가 옮겨집니다. "
                "사용자가 원한 것이면 설정 도구로 사유와 함께 바꾸십시오: tools/pm_config_set.py --vault \"<폴더>\" "
                "--reason \"사용자 말\" (또는 세션 시작 전에 export %s=\"사유\")." % ACK_ENV)
    return ""


def missing_core(plugin_root):
    """빠진 핵심 파일 → [(상대경로, 없으면 무슨 일이 나나)]."""
    out = []
    for rel, why in CORE_FILES:
        if not os.path.exists(os.path.join(plugin_root, rel)):
            out.append((rel, why))
    agents = os.path.join(plugin_root, "agents")
    try:
        has_agent = any(n.endswith(".md") for n in os.listdir(agents))
    except OSError:
        has_agent = False
    if not has_agent:
        out.append(("agents/*.md", "플러그인 담당이 하나도 없다 — 조사·구현·검증 담당에게 맡길 수 없다"))
    return out
