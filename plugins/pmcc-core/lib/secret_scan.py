"""커밋 전 열쇠·개인정보 전수 검사 — 순수 판정부 (ISS-2026-08-13-repo-safety ②).

구 ProjectManager `command-center/tools/release.py` 의 HARD 게이트를 새집 커밋 경로로 이식했다.
구에서 그대로 지킨 계약(§8-1 ③ — 옛 코드가 그 모양인 데는 이유가 있다):

  ① **값은 절대 출력하지 않는다.** 보고는 '파일 + 패턴 이름 + 줄번호' 까지만.
     실패 메시지로 두 번 새지 않게 `mask()` 로 한 겹 더 덮는다(구 32번 항목).
  ② **staged 의 *추가 라인*만 본다.** 문맥·삭제 라인을 보면 과거의 것이 매 커밋 재발화한다.
  ③ **경로 게이트와 값 게이트는 별개다.** 이름만으로 아는 것(.env·*.token)은 내용을 안 열고 막는다.

구에서 **일부러 안 가져온 것**: 구 목록의 개인데이터 스윕(`issues/` 전면 금지 · reports/ ·
`*.png` · OWNER.md 등). 새집은 issues·outbox 를 **일부러 추적한다**(.gitignore 1행) —
구 목록을 그대로 붙이면 정상 커밋이 전부 막힌다. 대신 새집의 실제 개인정보 경로
(inbox/ · second-me/* · .pmcc/state/)만 골랐다.

자기유지형 그물: 그 명단에 없어도 **`.gitignore` 가 막고 있는 파일이 staged 면 STOP** 한다
(`git add -f` 경로). 오늘 실측 기준 추적 1,775건 중 gitignore 에 걸리는 파일은 0건이라
이 규칙은 오차단을 만들지 않는다.

부수 효과 없음 — 이 모듈은 파일을 쓰지 않는다. git 호출은 `tools/precommit_scan.py` 담당.
"""
from __future__ import annotations

import re

# ── 열쇠 패턴 ────────────────────────────────────────────────────────────
# 이름만 보고에 실린다. 정규식은 '키 형태'로 좁혀 산문 오탐을 줄인다(구 주석 계승).
_SECRET_PATTERNS: list[tuple[str, "re.Pattern[str]"]] = [
    ("ghp_ (GitHub PAT)",              re.compile(r"ghp_[A-Za-z0-9]{20,}")),
    ("gho_ (GitHub OAuth)",            re.compile(r"gho_[A-Za-z0-9]{20,}")),
    ("github_pat_ (GitHub PAT)",       re.compile(r"github_pat_[A-Za-z0-9_]{20,}")),
    # ★ 앞에 낱말 글자가 붙으면 제외 — 'users-ask-chatgpt-...' 의 'sk-' 가 실제로 걸렸다
    #   (2026-08-13 추적 트리 1,775건 실측 오탐 1건). 이 lookbehind 가 그 1건의 처방.
    ("sk- (OpenAI/API key)",           re.compile(r"(?<![A-Za-z0-9_\-])sk-[A-Za-z0-9_\-]{16,}")),
    ("AKIA (AWS access key)",          re.compile(r"AKIA[0-9A-Z]{12,}")),
    ("BEGIN PRIVATE KEY (개인키 블록)", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----")),
    ("xox* (Slack token)",             re.compile(r"xox[bpasr]-[0-9A-Za-z\-]{10,}")),
    ("ntn_ (Notion integration token)", re.compile(r"ntn_[A-Za-z0-9]{20,}")),
    # secret_ 은 산문·변수명(client_secret) 오탐을 피하려 토큰 실길이(40+)로 좁힌다(구 주석 그대로).
    ("secret_ (Notion internal token)", re.compile(r"secret_[A-Za-z0-9]{40,}")),
    # ── 새집 추가분: 새집이 실제로 다루는 열쇠 계열 ──
    ("slack webhook URL",
     re.compile(r"https://hooks\.slack\.com/services/[A-Za-z0-9/_\-]{10,}")),
    ("AIza (Google API key)",          re.compile(r"AIza[0-9A-Za-z_\-]{30,}")),
    ("service_account (구글 SA 키 JSON)",
     re.compile(r'"type"\s*:\s*"service_account"')),
    # HMAC 열쇠·웹앱 열쇠 같은 「이름 = 긴 값」 할당.
    # ★ 값 전체가 연속된 base64/hex 여야 한다 — 대시 섞인 지어낸 픽스처
    #   ("HMAC-SECRET-…-DO-NOT-LEAK")를 막지 않기 위한 의도적 축소(오차단 방지 우선).
    ("열쇠 할당 (hmac_secret·api_key 등)",
     re.compile(r'(?i)["\']?(?:hmac_secret|webapp_secret|client_secret|api[_-]?key|'
                r'access[_-]?token|auth[_-]?token|private_key_id)["\']?\s*[:=]\s*'
                r'["\'][A-Za-z0-9+/=]{24,}["\']')),
]

# 이름만 노출하는 공개 목록(테스트·문서용).
SECRET_PATTERN_NAMES = [name for name, _ in _SECRET_PATTERNS]


def mask(text: str) -> str:
    """혹시라도 메시지에 섞인 열쇠 값을 이름으로 치환(값 유출 마지막 방어선 · 구 32번)."""
    out = text or ""
    for name, rx in _SECRET_PATTERNS:
        out = rx.sub(f"[{name} 마스킹됨]", out)
    return out


# ── 경로 게이트 ──────────────────────────────────────────────────────────
# 새집 개인정보 경로. **선언된 예외**(보존하기로 한 것)는 여기서 먼저 통과시킨다.
_PATH_EXCEPTIONS = {
    # 결정 대기 원장 = 기계 상태가 아니라 사용자가 답할 사람 콘텐츠 (.gitignore 28~29행 선언)
    ".pmcc/state/decisions_pending.json",
}

_PERSONAL_PREFIXES: list[tuple[str, str]] = [
    ("inbox/", "개인정보: 사용자 육성 수신함(inbox/) — 저장소 비추적 대상"),
    ("second-me/raw/", "개인정보: 사용자 발화 원문(second-me/raw/)"),
    ("second-me/state/", "기계 셀프 메모: second-me/state/"),
    ("second-me/facts/", "개인 판단 기록: second-me/facts/"),
    ("second-me/canon/", "개인 판단 기록: second-me/canon/"),
    ("second-me/layers/", "개인 판단 기록: second-me/layers/"),
    ("second-me/readings/", "개인 판단 기록: second-me/readings/"),
    ("second-me/pairs/", "개인 판단 기록: second-me/pairs/"),
    (".pmcc/state/", "기계 상태: .pmcc/state/"),
    ("_migration/transcript-backup-", "개인정보: 구 시스템 트랜스크립트 백업"),
    ("_migration/secondme-backup-", "개인정보: second-me 백업"),
]

_SECRET_FILE_EXACT = {
    ".env", "secrets.json", "credentials.json", "gsheets-sa.json",
    "gcp-oauth.keys.json", ".clasprc.json", ".clasp.json", ".netrc", ".npmrc",
    # 흔한 열쇠 파일 이름 — 이름으로 한 겹 더. (pmcc-core: 소유자 회사 전용 열쇠 파일 이름 4개는 공개본에서 뺐다)
    "slack_webhook.json", "pmcc_env.sh",
}
_SECRET_SUFFIXES = (".token", ".key", ".pem", ".p12", ".pfx", ".jks", ".keystore")
_SECRET_RE_NAMES = [
    re.compile(r"^\.env\..+"),
    re.compile(r".*-service-account.*\.json$"),
    re.compile(r"^gsheets-sa.*\.json$"),
    re.compile(r".*-sa\.json$"),
    re.compile(r".*-cred(ential)?s?\.json$"),
    re.compile(r"^id_(rsa|dsa|ecdsa|ed25519)(\..*)?$"),
]


def classify_path(path: str) -> str | None:
    """staged 경로 1개가 커밋 금지 대상이면 사유, 아니면 None.

    경로는 repo 루트 기준 posix. ★ 새집이 일부러 추적하는 것(issues/·outbox/·코드·문서)은
    반드시 None 이어야 한다 — 오차단은 규칙을 죽인다.
    """
    p = (path or "").strip().strip("/")
    if not p:
        return None
    if p in _PATH_EXCEPTIONS:
        return None
    base = p.split("/")[-1]
    base_low = base.lower()

    for prefix, why in _PERSONAL_PREFIXES:
        if p == prefix.rstrip("/") or p.startswith(prefix):
            return why

    if p == ".claude/settings.local.json":
        return "개인 로컬 오버라이드: .claude/settings.local.json"

    if base_low in _SECRET_FILE_EXACT or base in _SECRET_FILE_EXACT:
        return f"열쇠 파일({base})"
    if base_low.endswith(_SECRET_SUFFIXES):
        return f"열쇠 파일({base})"
    for rx in _SECRET_RE_NAMES:
        if rx.match(base_low):
            return f"열쇠 파일({base})"
    return None


def scan_paths(paths) -> list[tuple[str, str]]:
    """경로 목록 → [(경로, 사유)]. 비면 경로 게이트 통과."""
    hits = []
    for p in paths or []:
        why = classify_path(p)
        if why:
            hits.append((p, why))
    return hits


# ── 값 게이트 (staged diff 의 추가 라인만) ────────────────────────────────
_HUNK_RE = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")


def scan_diff_added(diff_text: str) -> list[tuple[str, str, int]]:
    """staged 통합 diff → [(파일, 패턴이름, 새파일 기준 줄번호)]. **값은 담지 않는다.**

    문맥 라인(' ')·삭제 라인('-')은 보지 않는다 — 이미 있던 것이 매 커밋 다시 울면
    게이트가 소음이 되고, 소음이 된 게이트는 꺼진다.
    """
    hits: list[tuple[str, str, int]] = []
    cur_file = "(unknown)"
    new_lineno = 0
    for line in (diff_text or "").split("\n"):
        if line.startswith("+++ "):
            tail = line[4:].strip()
            cur_file = tail[2:] if tail.startswith("b/") else tail
            new_lineno = 0
            continue
        if line.startswith("--- ") or line.startswith("diff --git "):
            continue
        m = _HUNK_RE.match(line)
        if m:
            new_lineno = int(m.group(1)) - 1
            continue
        if line.startswith("+"):
            new_lineno += 1
            content = line[1:]
            for name, rx in _SECRET_PATTERNS:
                if rx.search(content):
                    hits.append((cur_file, name, new_lineno))
        elif line.startswith("-"):
            continue
        else:
            new_lineno += 1
    return hits


def scan_text(path: str, text: str) -> list[tuple[str, str, int]]:
    """파일 본문 전수 검사(감사용 `--full`). diff 게이트와 같은 패턴·같은 반환 형태."""
    hits = []
    for i, line in enumerate((text or "").split("\n"), 1):
        for name, rx in _SECRET_PATTERNS:
            if rx.search(line):
                hits.append((path, name, i))
    return hits


# ── 종합 판정 ────────────────────────────────────────────────────────────
def gate(staged_paths, diff_text: str, ignored_paths=()) -> dict:
    """커밋 1회 판정. ok=False 면 STOP.

    ignored_paths = staged 인데 `.gitignore` 가 막고 있는 경로(= `git add -f` 로 들어온 것).
    명단에 없어도 무시 목록이 이미 막고 있는 것은 저장소에 들어오면 안 된다(자기유지형 그물).
    """
    path_hits = scan_paths(staged_paths)
    secret_hits = scan_diff_added(diff_text)
    named = {p for p, _ in path_hits}
    ignored_hits = [p for p in (ignored_paths or []) if p not in named]
    return {
        "ok": not (path_hits or secret_hits or ignored_hits),
        "path_hits": [{"path": p, "why": w} for p, w in path_hits],
        "secret_hits": [{"file": f, "pattern": n, "line": ln} for f, n, ln in secret_hits],
        "ignored_hits": [{"path": p} for p in ignored_hits],
        "staged_count": len(list(staged_paths or [])),
    }


def format_report(result: dict) -> str:
    """사람이 읽을 보고문. **값은 한 글자도 들어가지 않는다.**"""
    if result.get("ok"):
        return f"[커밋 검사] 통과 — staged {result.get('staged_count', 0)}건, 열쇠·개인정보 0건"
    lines = ["[커밋 검사] STOP — 커밋을 중단했습니다."]
    for h in result.get("path_hits", []):
        lines.append(f"  · 금지 경로: {h['path']} — {h['why']}")
    for h in result.get("secret_hits", []):
        lines.append(f"  · 열쇠 의심: {h['file']}:{h['line']} — 패턴 [{h['pattern']}] "
                     f"(값은 출력하지 않습니다)")
    for h in result.get("ignored_hits", []):
        lines.append(f"  · .gitignore 가 막는 파일이 staged: {h['path']} "
                     f"(`git add -f` 경로 — 의도한 것이면 무시 목록부터 고치세요)")
    lines.append("")
    lines.append("  해제 절차: ① 섞인 것을 인덱스에서 빼고(`git restore --staged <경로>`) 다시 커밋")
    lines.append("            ② 지어낸 값이라 확실하면 사유를 붙여 1회 통과:")
    lines.append('               PMCC_COMMIT_SCAN_ACK="사유" git commit -m "…"')
    lines.append("  ★ `--no-verify` 로 넘기지 마세요 — 안전 가드가 그 명령을 차단합니다.")
    return "\n".join(mask(ln) for ln in lines)


# 시험용 지어낸 값 — 어떤 실서비스에서도 유효하지 않다. 게이트 생존 확인 전용.
_SELFTEST_LINE = 'TOKEN = "' + "ghp_" + "A" * 30 + '"'


def selftest() -> tuple[bool, str]:
    """게이트가 실제로 잡는가를 스스로 증명한다(doctor 가 호출).

    근거: 새집 알림이 3일간 전멸했는데 아무도 몰랐다 — '떴는지 확인할 방법이 없어서'였다
    (대조 점검 75번). 검사 장치도 같은 병에 걸린다: 조용히 죽으면 아무도 모른다.
    """
    d = (f"--- /dev/null\n+++ b/selftest.py\n@@ -0,0 +1,1 @@\n+{_SELFTEST_LINE}\n")
    hits = scan_diff_added(d)
    if not hits:
        return False, "값 게이트가 지어낸 열쇠를 못 잡습니다 — 검사가 죽어 있습니다"
    if classify_path("inbox/x.jsonl") is None:
        return False, "경로 게이트가 inbox/ 를 못 잡습니다 — 검사가 죽어 있습니다"
    if classify_path("issues/ISS-x.md") is not None:
        return False, "경로 게이트가 정상 이슈 파일을 막습니다 — 오차단(규칙이 죽습니다)"
    return True, f"값 패턴 {len(_SECRET_PATTERNS)}종 · 경로 게이트 정상"
