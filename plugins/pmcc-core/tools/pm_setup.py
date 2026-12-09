#!/usr/bin/env python3
"""pm_setup — 지금 폴더를 PM 폴더로 만든다. (pmcc-core 공유본에서 새로 씀 · /pmcc-core:setup 이 부른다)

만드는 것 (이미 있으면 건드리지 않는다)
  .pmcc/config.json        설정 한 곳 — 사용자 역할 · 창고 위치 · 골라 쓰기 부품 켜고 끄기
  issues/ · issues/candidates/ · issues/archive/   이슈 · 파생 후보 · 끝난 이슈 보관
  outbox/                  담당 결과가 자동으로 저장되는 곳
  .pmcc/state/             결정 장부·정정 장부·안전장치 장부 같은 기록
  .claude/User.md          (--user-id 를 줬고 파일이 없을 때만) 팀 페르소나 아이디 한 줄

사용:
  python3 <플러그인>/tools/pm_setup.py [--role nondev|dev] [--vault <창고 폴더> | --no-vault] [--user-id <아이디>]
  python3 <플러그인>/tools/pm_setup.py --show        # 지금 설정을 보여 주기만
창고(지식 노트 폴더)는 「없음」도 정상 답이다. 주면 안전 가드가 그 폴더의 raw/ 쓰기를 막고, 그 밖의 쓰기는 사유를 묻는다.
"""
import argparse
import json
import os
import re
import sys

PLUGIN_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PLUGIN_ROOT not in sys.path:
    sys.path.insert(0, PLUGIN_ROOT)

FOLDERS = ["issues", os.path.join("issues", "candidates"), os.path.join("issues", "archive"),
           "outbox", os.path.join(".pmcc", "state")]


def show(root, pm_config):
    cfg = pm_config.load(root)
    print("PM 폴더: %s" % root)
    print("  설정 파일: %s%s" % (pm_config.config_path(root), " (못 읽음: %s)" % cfg["_error"] if cfg.get("_error") else ""))
    print("  사용자 역할: %s" % cfg["user_role"])
    print("  창고 위치: %s" % (cfg["vault_root"] or "없음(창고 보호 꺼짐)"))
    for k in sorted(pm_config.PARTS):
        print("  부품 %-17s %s — %s" % (k, "켬" if cfg["parts"][k] else "끔", pm_config.PARTS[k][1]))


def main(argv=None):
    ap = argparse.ArgumentParser(description="지금 폴더를 PM 폴더로 만든다")
    ap.add_argument("--dir", default="", help="PM 폴더 (기본: CLAUDE_PROJECT_DIR 또는 지금 폴더)")
    ap.add_argument("--role", choices=["nondev", "dev"], default="nondev",
                    help="사용자 역할 — nondev: 비개발자(쉬운 말·기술 결정은 PM) / dev: 개발자")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--vault", default="", help="창고(지식 노트) 폴더 절대경로")
    g.add_argument("--no-vault", action="store_true", help="창고 없음")
    ap.add_argument("--user-id", default="", help="팀 페르소나 아이디(.claude/User.md 에 적는다 · 없으면 안 만듦)")
    ap.add_argument("--show", action="store_true", help="지금 설정만 보여 준다")
    a = ap.parse_args(argv)

    from lib import pm_config
    root = os.path.abspath(a.dir or pm_config.project_root())
    if a.show:
        found = pm_config.find_pm_root(root)     # 하위 폴더에서 열었어도 위의 PM 폴더를 보여 준다
        if not found:
            print("아직 PM 폴더가 아닙니다: %s" % root)
            return 1
        show(found, pm_config)
        return 0
    above = pm_config.find_pm_root(os.path.dirname(root))
    if above and not pm_config.is_pm_folder(root):
        print("이미 위 폴더가 PM 폴더입니다: %s — 그 안에 PM 폴더를 또 만들지 않습니다. 거기서 쓰십시오." % above,
              file=sys.stderr)
        return 2
    if os.path.realpath(root).startswith(os.path.realpath(PLUGIN_ROOT)):
        print("플러그인 폴더 안은 PM 폴더가 될 수 없습니다(업데이트 때 사라집니다): %s" % root, file=sys.stderr)
        return 2
    if os.path.isdir(os.path.join(root, ".git")) and os.listdir(root) != [".git"]:
        print("주의: 이 폴더는 git 저장소입니다. 제품 저장소 안이 아니라 **따로 만든 빈 폴더**를 PM 폴더로 "
              "쓰기를 권합니다(제품 저장소에 issues/·outbox/ 가 섞입니다). 그래도 계속합니다.")

    vault = ""
    if a.vault:
        vault = os.path.abspath(os.path.expanduser(a.vault))
        if not os.path.isdir(vault):
            print("창고 폴더가 없습니다: %s — 경로를 다시 확인하거나 --no-vault 로 건너뛰십시오" % vault, file=sys.stderr)
            return 2

    made = []
    for rel in FOLDERS:
        p = os.path.join(root, rel)
        if not os.path.isdir(p):
            os.makedirs(p)
            made.append(rel + "/")

    cfg_path = pm_config.config_path(root)
    if os.path.exists(cfg_path):
        print("설정 파일이 이미 있어 그대로 둡니다: %s" % cfg_path)
    else:
        cfg = pm_config.defaults()
        cfg["user_role"] = a.role
        cfg["vault_root"] = vault
        cfg["_설명"] = {k: v[1] for k, v in pm_config.PARTS.items()}
        os.makedirs(os.path.dirname(cfg_path), exist_ok=True)
        with open(cfg_path, "x", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
            f.write("\n")
        made.append(os.path.relpath(cfg_path, root))

    if a.user_id:
        if not re.fullmatch(r"[A-Za-z0-9._-]+", a.user_id):
            print("아이디는 영문·숫자·.-_ 만 됩니다: %r" % a.user_id, file=sys.stderr)
            return 2
        up = os.path.join(root, ".claude", "User.md")
        if not os.path.exists(up):
            os.makedirs(os.path.dirname(up), exist_ok=True)
            with open(up, "x", encoding="utf-8") as f:
                f.write(a.user_id + "\n")
            made.append(".claude/User.md")

    print("PM 폴더 준비 끝: %s" % root)
    print("  새로 만든 것: %s" % (", ".join(made) if made else "없음(이미 준비돼 있음)"))
    show(root, pm_config)
    print("다음: 지금 세션을 닫고 이 폴더에서 새로 여십시오 — 터미널이면 /exit 뒤 같은 폴더에서 claude, "
          "데스크톱 앱 Code 화면이면 같은 폴더(Local)로 새 세션. 그때부터 헌법과 훅이 이 폴더에서 일합니다.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
