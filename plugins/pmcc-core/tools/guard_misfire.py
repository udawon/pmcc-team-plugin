#!/usr/bin/env python3
"""guard_misfire — 「안전장치가 잘못 막았다」를 신고한다 (ISS-2026-09-07-guard-activity-ledger).

**이 명령은 아무것도 통과시키지 않는다.** 기록만 남긴다.

왜 있나 (실측 2026-09-07)
------------------------
오차단이 나면 담당이 지나갈 길이 「승인 사유를 지어 붙이기」밖에 없었다. 그래서
`.pmcc/state/guard_acks.jsonl` 98줄 중 8줄(45~52행)이 「창고를 만졌다」는
기록인데 실제로는 창고와 무관한 오차단이었다. 안전장치가 만든 기록이 안전장치의
근거를 오염시킨 것이다 — 거짓말할 필요를 없애는 것이 이 통로의 존재 이유다.

두 길이 있다
  ① 지나갈 필요가 없다(막힌 채로 두고 신고만) → **이 명령**
  ② 사유로 통과하는 문이 있는 자리다 → `PMCC_GUARD_MISFIRE="<갈래>: 사유" <명령>`
     (그러면 승인 기록이 아니라 신고 장부에 적힌다 — 안전 가드가 그렇게 가른다)

사용
    python3 command-center/tools/guard_misfire.py --why "실제 대상은 e2e/_probe.spec.ts 다"
    python3 command-center/tools/guard_misfire.py --why "…" --by delegation_gate --scope push
    python3 command-center/tools/guard_misfire.py --list          # 최근 신고 보기
"""
from __future__ import annotations

import json
import os
import sys

_HERE = os.path.dirname(os.path.abspath(__file__))
_CC = os.path.dirname(_HERE)
try:  # pmcc-core: 하위 폴더 세션이어도 위의 PM 폴더를 뿌리로(.git 경계에서 멈춤 · 검증 2026-11-27)
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from lib import pm_config as _pmc_root
    _pmc_root.adopt_root()
except Exception:  # noqa: BLE001 — 설정 모듈이 없으면 종전대로 지금 폴더
    pass
ROOT = os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("PMCC_ROOT") or os.getcwd()  # pmcc-core: 장부는 PM 폴더에
if _CC not in sys.path:
    sys.path.insert(0, _CC)

from lib import guard_ledger  # noqa: E402


def _opt(argv, name, default=""):
    if name in argv:
        i = argv.index(name)
        if i + 1 < len(argv):
            return argv[i + 1]
    return default


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if "--list" in argv:
        rows = guard_ledger.read_misfires(root=ROOT)
        if not rows:
            print("잘못 막음 신고 — 아직 없습니다.")
            return 0
        print("잘못 막음 신고 %d건 (최근 10건)" % len(rows))
        for r in rows[-10:]:
            print("  %s · %s · %s — %s"
                  % (r.get("at", "?"),
                     guard_ledger.DEVICE_LABEL.get(r.get("by"), r.get("by", "?")),
                     r.get("scope") or "(갈래 없음)", r.get("reason", "")))
        return 0

    why = _opt(argv, "--why").strip()
    if not why:
        sys.stderr.write(
            "무엇이 잘못됐는지 한 줄 적어 주세요 — 사유 없는 신고는 셀 수 없습니다.\n"
            '  예: --why "실제 대상은 e2e/_probe.spec.ts 인데 창고로 판정됐다"\n')
        return 2

    by = _opt(argv, "--by", "safety_guard").strip() or "safety_guard"
    scope = _opt(argv, "--scope").strip()          # 비워도 된다(문을 여는 것이 아니므로)
    target = _opt(argv, "--target").strip()
    ok = guard_ledger.misfire(by, scope, why, tool=_opt(argv, "--tool", "").strip(),
                              target=target, root=ROOT)
    if not ok:
        sys.stderr.write("신고를 적지 못했습니다 — %s 를 쓸 수 있는지 확인하세요.\n"
                         % guard_ledger.misfire_log(ROOT))
        return 1
    print("신고를 적었습니다 — %s" % guard_ledger.misfire_log(ROOT))
    print("  이 명령은 막힌 것을 통과시키지 않습니다. 지나가야 한다면 그 문의 사유"
          "(PMCC_*_ACK)나 PMCC_GUARD_MISFIRE=\"<갈래>: 사유\" 를 쓰세요.")
    if "--json" in argv:
        print(json.dumps({"ok": True, "path": guard_ledger.misfire_log(ROOT)},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
