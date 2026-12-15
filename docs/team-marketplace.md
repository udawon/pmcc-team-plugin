# 팀이 따로 쓰는 장터에 한 줄로 넣기

팀이 플러그인 장터 저장소(`.claude-plugin/marketplace.json` 이 있는 저장소)를 따로 쓰고 있다면, 그 장터에 pmcc-core 를 한 줄로 넣을 수 있습니다.
이 공유본은 공개 저장소 `udawon/pmcc-team-plugin` 에 둡니다(2026-12-09 결정 · 그 전에는 비공개였습니다). 아래는 팀 장터에 넣기로 했을 때 쓰는 방법 두 가지입니다.
아래의 `<팀 장터 이름>` 은 그 장터 파일의 `name` 값으로 바꿔 읽습니다.

## 방법 A: 이 저장소를 가리킨다 (추천)

팀 장터 파일의 `plugins` 목록에 아래 한 항목을 더합니다. 주소는 이 저장소의 GitHub 주소입니다.

```json
{ "name": "pmcc-core", "source": { "source": "git-subdir", "url": "https://github.com/udawon/pmcc-team-plugin.git", "path": "plugins/pmcc-core" }, "description": "PM 작업 방식 최소판(PMCC 공유본). PM 폴더에서만 일한다. 옵트인." }
```

- 확인한 것: 이 모양의 장터 파일은 `claude plugin validate` 형식 검사를 통과합니다(Claude Code 2.1.322).
- 확인하지 않은 것: 실제로 팀원 맥에서 이 출처로 내려받아 설치되는지. 처음 등록할 때 한 사람이 [설치 안내](../INSTALL.md#2단계-플러그인-설치)의 플러그인 설치를 이 장터 이름으로 해 보고 퍼뜨리십시오.
- 좋은 점: 공유본을 고치면 이 저장소만 올리면 됩니다. 팀 장터 저장소를 다시 고칠 일이 없습니다.

## 방법 B: 팀 장터 저장소 안에 복사해 넣는다

`plugins/pmcc-core` 폴더를 팀 장터 저장소의 `plugins/` 아래에 그대로 복사하고, 목록에 이 한 항목을 더합니다.

```json
{ "name": "pmcc-core", "source": "./plugins/pmcc-core", "description": "PM 작업 방식 최소판(PMCC 공유본). PM 폴더에서만 일한다. 옵트인." }
```

- 좋은 점: 팀 장터의 다른 플러그인과 같은 방식으로 받습니다.
- 나쁜 점: 공유본이 바뀔 때마다 복사를 다시 해야 합니다. 복사를 잊으면 두 곳이 어긋납니다.

## 어느 쪽이든 지킬 것

- 팀 공용 설정의 `enabledPlugins` 에는 **넣지 않습니다.** 넣으면 팀원 전원의 모든 폴더에서 켜집니다.
  pmcc-core 는 PM 폴더가 아니면 아무것도 안 하도록 만들었지만, 원하는 사람만 PM 폴더에서 켜는 것이 맞습니다(옵트인).
- 팀원은 PM 폴더에서 `claude plugin install pmcc-core@<팀 장터 이름> --scope project` 로 설치합니다.
  켜짐 기록은 PM 폴더에 있으므로, 팀 공용 설정을 다시 덮어써도 남습니다(설정 파일 구조로 판단한 것이고, 실제로 덮어쓴 뒤의 동작은 확인하지 않았습니다).
- 플러그인 판번호(`version`)는 `plugins/pmcc-core/.claude-plugin/plugin.json` 에 넣습니다(0.1.0 부터 · 2026-12-04).
  팀원이 `claude plugin list` 로 지금 판을 보고, 「새 판 받기」로 판을 견주게 하려는 것입니다.
  - 대가: 판번호를 박으면 Claude Code 는 **그 글자가 바뀔 때까지** 팀원을 이미 받은 사본에 둡니다(공식 문서 「Versions and updates」).
    내용을 고쳐 올리면서 판번호를 그대로 두면 팀원의 「새 판 받기」가 `already at the latest version` 으로 끝납니다.
  - 그래서 **올릴 때마다 판번호를 올립니다.** 관리 폴더의 판 지킴 도구(`version_stamp.py`)와 시험이 「내용은 바뀌었는데 판번호는 그대로」를 잡습니다.
