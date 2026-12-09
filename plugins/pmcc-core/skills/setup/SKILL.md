---
name: setup
description: 지금 폴더를 PM 폴더로 만든다(pmcc-core 처음 설정). 사용자가 「셋업」「처음 설정」「PM 폴더 만들기」라고 하거나, 이 플러그인 기능이 안 돈다고 할 때 쓴다. 이미 PM 폴더면 지금 설정을 보여 준다.
---

# setup — PM 폴더 만들기

pmcc-core 는 **PM 폴더에서만** 일한다(설정 파일 `.pmcc/config.json` 이 있는 폴더). 제품 저장소 안이 아니라
따로 만든 빈 폴더를 쓴다 — 제품 저장소에 issues/·outbox/ 가 섞이지 않게.

1. 먼저 지금 상태를 본다:
   `python3 "${CLAUDE_PLUGIN_ROOT}/tools/pm_setup.py" --show`
   이미 PM 폴더면 그 출력을 사용자께 보여 주고 끝낸다. 설정을 바꾸려면 설정 파일을 손으로 고치지 말고 설정 도구를 쓴다:
   `python3 "${CLAUDE_PLUGIN_ROOT}/tools/pm_config_set.py" --off <부품>` · `--on <부품>` · `--vault "<폴더>"`
   안전 가드 끄기·있던 창고 위치 바꾸기는 사용자께 이유를 여쭙고 `--reason "사용자 말"` 을 붙인다.
2. 아니면 사용자께 **한 번에** 세 가지를 묻는다(쉬운 말로):
   ① 개발자이신가요, 아니신가요? → `dev` / `nondev`
   ② 지식 노트 폴더(옵시디언 등)가 있으면 그 위치 — 없으면 「없음」도 괜찮다
   ③ 팀 페르소나 아이디(있으면 · 없으면 건너뜀)
3. 실행한다:
   `python3 "${CLAUDE_PLUGIN_ROOT}/tools/pm_setup.py" --role <dev|nondev> (--vault "<폴더>" | --no-vault) [--user-id <아이디>]`
4. 출력을 그대로 보여 드리고 이렇게 안내한다: 「지금 세션을 닫고 이 폴더에서 새로 여세요. 터미널이면 `/exit` 뒤
   같은 폴더에서 `claude`, 데스크톱 앱 Code 화면이면 같은 폴더(Local)로 새 세션을 엽니다. 그때부터 작업 규칙과
   자동 기록이 이 폴더에서 일합니다.」 (작업 규칙은 세션을 열 때만 들어가므로 새 세션이 필요하다)
5. 다음 세션에서 자가진단으로 확인한다: `python3 "${CLAUDE_PLUGIN_ROOT}/tools/doctor.py"` — 결함 0 이면 준비 끝.
