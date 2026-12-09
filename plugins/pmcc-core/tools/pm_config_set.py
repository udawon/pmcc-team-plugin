#!/usr/bin/env python3
"""pm_config_set — PM 폴더 설정(.pmcc/config.json)의 부품 켜고 끄기·창고 위치를 바꾼다. (pmcc-core 공유본에서 새로 씀)

왜 도구인가 (재검증 2026-11-27 길 2)
  전에는 안내서가 비개발 팀원에게 설정 파일을 텍스트 편집기로 직접 고치게 했다. 쉼표 하나만 틀려도 설정을 못 읽고,
  그러면 창고(노트 폴더) 보호가 아무 알림 없이 꺼졌다. `.pmcc` 는 점으로 시작하는 폴더라 Finder 에 보이지도 않았다.
  이 도구는 **읽히는 설정만** 받고, 바꾼 뒤 다시 읽어 본 다음 **한 번에 갈아 끼운다**(쓰다 멈춰도 반쯤 쓴 파일이 남지 않는다).

사용:
  python3 <플러그인>/tools/pm_config_set.py                               # 지금 설정 보기
  python3 <플러그인>/tools/pm_config_set.py --off done_gate [--on cand_watch …]
  python3 <플러그인>/tools/pm_config_set.py --off safety_guard --reason "사용자 말: …"
  python3 <플러그인>/tools/pm_config_set.py --vault "/절대/경로" [--reason "…"]
  python3 <플러그인>/tools/pm_config_set.py --no-vault --reason "…"
지키는 것:
  · 안전 가드 끄기 · 있던 창고 위치를 바꾸거나 비우기는 --reason(공백 아닌 글)이 있어야 한다. 사유는 .pmcc/state/config_changes.jsonl 에 남는다
  · 창고 위치를 처음 정하는 것(빈칸 → 폴더)은 보호를 더하는 일이라 사유가 필요 없다
  · 설정이 깨져 있으면 아무것도 바꾸지 않는다(이 도구는 깨진 파일을 고치지 않는다 — 한 줄 고치기로 되살린다)
  · 모르는 칸(설명 등)은 그대로 둔다
종료코드: 0 바꿈(또는 바뀐 것 없음) · 2 거절(설정은 그대로).
"""
import argparse
import datetime
import json
import os
import sys
import tempfile

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)

REFUSED = "설정을 바꾸지 않았습니다 — "


def _refuse(msg):
    print(REFUSED + msg, file=sys.stderr)
    return 2


def _onoff(v):
    return "켬" if v else "끔"


def show(root, raw, pm_config):
    parts = raw.get("parts") if isinstance(raw.get("parts"), dict) else {}
    print("PM 폴더: %s" % root)
    print("  창고 위치: %s" % ((raw.get("vault_root") or "").strip() or "없음(창고 보호 꺼짐)"))
    for name, (default, desc) in sorted(pm_config.PARTS.items()):
        v = parts.get(name, default)
        print("  부품 %-17s %s — %s" % (name, _onoff(v is not False), desc))


def atomic_write(path, data):
    """같은 폴더의 임시 파일에 쓰고 다시 읽어 본 뒤 os.replace 로 한 번에 갈아 끼운다."""
    d = os.path.dirname(path)
    fd, tmp = tempfile.mkstemp(prefix=".config.", suffix=".tmp", dir=d)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write("\n")
            f.flush()
            os.fsync(f.fileno())
        with open(tmp, encoding="utf-8") as f:
            if not isinstance(json.load(f), dict):
                raise ValueError("다시 읽은 설정의 맨 바깥이 {…} 가 아님")
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def main(argv=None):
    ap = argparse.ArgumentParser(description="PM 폴더 설정의 부품 켜고 끄기·창고 위치를 바꾼다")
    ap.add_argument("--on", action="append", default=[], metavar="부품", help="켤 부품(여러 번 가능)")
    ap.add_argument("--off", action="append", default=[], metavar="부품", help="끌 부품(여러 번 가능)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--vault", default=None, metavar="폴더", help="창고(노트 폴더) 절대경로")
    g.add_argument("--no-vault", action="store_true", help="창고 위치를 비운다(창고 보호 꺼짐)")
    ap.add_argument("--reason", default="", help="안전 가드 끄기·창고 위치 바꾸기의 사유(사용자 말)")
    ap.add_argument("--root", default="", help="PM 폴더 (기본: 지금 폴더에서 위로 찾음)")
    a = ap.parse_args(argv)

    from lib import pm_config
    root = os.path.abspath(a.root or pm_config.find_pm_root(pm_config.project_root()) or pm_config.project_root())
    path = pm_config.config_path(root)
    if not os.path.isfile(path):
        return _refuse("PM 폴더 설정 파일이 없습니다: %s (/pmcc-core:setup 부터)" % path)
    try:
        with open(path, encoding="utf-8") as f:
            raw = json.load(f)
    except Exception as e:  # noqa: BLE001
        return _refuse("설정 파일이 깨져 있습니다(%s: %s). 깨진 자리를 한 줄 고치기로 되살린 뒤 다시 하십시오 — "
                       "PM 에게 「설정 파일 고쳐 줘」라고 하면 됩니다." % (type(e).__name__, e))
    if not isinstance(raw, dict):
        return _refuse("설정 파일이 깨져 있습니다(맨 바깥이 {…} 가 아님). 한 줄 고치기로 되살린 뒤 다시 하십시오.")

    if not (a.on or a.off or a.vault is not None or a.no_vault):
        show(root, raw, pm_config)
        return 0

    unknown = sorted(set(a.on + a.off) - set(pm_config.PARTS))
    if unknown:
        return _refuse("모르는 부품 이름: %s (있는 것: %s)" % (", ".join(unknown), ", ".join(sorted(pm_config.PARTS))))
    both = sorted(set(a.on) & set(a.off))
    if both:
        return _refuse("같은 부품을 켜고 끄기를 동시에 했습니다: %s" % ", ".join(both))

    parts = dict(raw.get("parts")) if isinstance(raw.get("parts"), dict) else {}
    old_vault = (raw.get("vault_root") or "").strip() if isinstance(raw.get("vault_root"), str) else ""
    new = dict(raw)
    changes = []
    for name in a.on + a.off:
        want = name in a.on
        cur = parts.get(name, pm_config.PARTS[name][0]) is not False
        if cur != want:
            changes.append("%s %s → %s" % (name, _onoff(cur), _onoff(want)))
        parts[name] = want
    new["parts"] = parts
    new_vault = old_vault
    if a.no_vault:
        new_vault = ""
    elif a.vault is not None:
        new_vault = os.path.abspath(os.path.expanduser(a.vault.strip()))
        if not os.path.isdir(new_vault):
            return _refuse("창고 폴더가 없습니다: %s" % new_vault)
    if new_vault != old_vault:
        changes.append("창고 위치 %s → %s" % (old_vault or "없음", new_vault or "없음"))
    new["vault_root"] = new_vault
    new.setdefault("format", pm_config.FORMAT)

    reason = (a.reason or "").strip()
    old_parts = raw.get("parts") if isinstance(raw.get("parts"), dict) else {}
    guard_off = old_parts.get("safety_guard", True) is not False and parts.get("safety_guard", True) is False
    vault_moved = bool(old_vault) and new_vault != old_vault
    if (guard_off or vault_moved) and not reason:
        what = "안전 가드 끄기" if guard_off else "있던 창고 위치를 바꾸거나 비우기"
        return _refuse("%s는 사유가 있어야 합니다. 사용자께 이유를 여쭙고 --reason \"사용자 말\" 을 붙이십시오." % what)

    if not changes:
        print("바뀐 것 없음 — 이미 그 설정입니다.")
        return 0
    try:
        atomic_write(path, new)
    except Exception as e:  # noqa: BLE001
        return _refuse("쓰다가 실패했습니다(%s: %s) — 원래 설정 그대로입니다." % (type(e).__name__, e))

    try:  # 바꾼 기록 — 실패해도 설정 바꾸기는 이미 끝났다
        state = pm_config.state_dir(root)
        os.makedirs(state, exist_ok=True)
        with open(os.path.join(state, "config_changes.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "by": "pm_config_set",
                                "kind": "config_change", "changes": changes, "reason": reason},
                               ensure_ascii=False) + "\n")
    except OSError as e:
        print("주의: 바꾼 기록을 못 남겼습니다(%s) — 설정은 바뀌었습니다." % e, file=sys.stderr)

    for c in changes:
        print("바꿈: " + c)
    if guard_off:
        print("‼ 안전 가드가 꺼졌습니다 — 세션을 열 때마다 알림이 뜹니다. 다시 켜려면 --on safety_guard")
    print("훅은 다음 명령부터, 헌법 넣기·세션 시작 알림은 다음 세션부터 따릅니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
