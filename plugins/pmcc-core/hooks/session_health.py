#!/usr/bin/env python3
"""session_health — 세션 시작 때 pmcc-core 부품이 다 있는지 본다. (공유본에서 새로 씀 · 끌 수 없음)

조용한 고장을 세션마다 드러내는 자리다. 자가진단(tools/doctor.py)은 누가 돌려야 돌지만, 이 훅은
세션이 열릴 때마다 돈다. 문제가 없으면 아무 말도 하지 않는다(매 세션 같은 줄이 쌓이지 않게).

알리는 것
  · 핵심 파일이 빠졌다(숫자 창구·위임 관문·결과 저장 등) — 무엇이 멈췄는지 한 줄씩
  · 설정 파일이 깨졌다 — 부품은 켜진 채 돌지만 창고 위치를 못 읽어 창고 보호가 꺼져 있다
  · 꺼 둔 부품이 있다 — 한 줄(일부러 끈 것이라도 매 세션 보이게: 끈 사실이 잊히지 않게)
  · 안전 가드가 꺼져 있다 — 따로 ‼ 한 줄(검증 2026-11-27: 「꺼 둔 부품」 줄에 묻혀 조용히 꺼져 있었다)
하위 담당 세션으로 보이는 입력이면 아무것도 출력하지 않는다.
"""
import json
import os
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)


def main():
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except Exception:  # noqa: BLE001
        payload = {}
    if isinstance(payload, dict) and (payload.get("agent_id") or payload.get("agent_type")):
        return 0
    from lib import pm_config
    root = pm_config.find_pm_root(pm_config.project_root(payload)) or pm_config.project_root(payload)
    lines = []
    for rel, why in pm_config.missing_core(PLUGIN_ROOT):
        lines.append("‼ 핵심 부품 없음: %s — %s" % (rel, why))
    for name in ("safety_guard", "done_gate", "session_backstop", "session_context"):
        if not os.path.isfile(os.path.join(PLUGIN_ROOT, "hooks", name + ".py")) and pm_config.hook_enabled(root, name):
            lines.append("‼ 부품 파일 없음: hooks/%s.py — 켜져 있는데 파일이 없어 일하지 않습니다" % name)
    cfg = pm_config.load(root)
    if cfg.get("_error"):
        lines.append("‼ 설정 파일(.pmcc/config.json)을 못 읽음 — %s · 창고(노트 폴더) 위치를 못 읽어 창고 보호가 꺼져 "
                     "있습니다. 안전 가드의 다른 보호와 나머지 부품은 켜진 채입니다. 쉼표·괄호를 고쳐 설정을 되살리십시오"
                     % cfg["_error"])
    off = [k for k in sorted(pm_config.PARTS) if not pm_config.part_on(root, k)]
    if lines:
        print("[pmcc-core 점검] 부품 문제 %d건 — 사용자께 알리고 자가진단(tools/doctor.py)을 돌리십시오:" % len(lines))
        for ln in lines:
            print("  " + ln)
    if "safety_guard" in off:
        # 안전 가드가 꺼진 것은 「꺼 둔 부품」 한 줄에 묻히면 안 된다(검증 2026-11-27 ⑤ⓐ)
        print("[pmcc-core 점검] ‼ 안전 가드가 꺼져 있습니다 — 홈 삭제·강제 push 같은 위험한 명령이 막히지 않습니다. "
              "사용자가 일부러 끈 것인지 첫 보고에서 확인하십시오(.pmcc/config.json 의 parts.safety_guard)")
    if off:
        print("[pmcc-core 점검] 꺼 둔 부품: %s (.pmcc/config.json)" % ", ".join(off))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as e:  # noqa: BLE001 — 점검 자신의 실패도 한 줄은 남긴다
        print("[pmcc-core 점검] 점검 자체가 실패했습니다: %s — 자가진단을 돌리십시오" % type(e).__name__)
        sys.exit(0)
