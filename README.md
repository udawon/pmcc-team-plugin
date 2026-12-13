# PMCC 팀 공유본 (pmcc-core)

**처음이면 manual.html 을 브라우저로 여세요.** 카드를 하나씩 따라 하면 설치하고 첫 이슈를 맡겨 볼 수 있습니다.

PM 과 대화하며 일하는 방식을 팀원도 쓸 수 있게 만든 공유본입니다.
Claude Code 에 끼우는 확장 기능(플러그인) 하나로 되어 있습니다.

들어 있는 것은 다섯 가지입니다.

- 작업 규칙(헌법): 세션을 열 때마다 PM 이 지킬 규칙을 넣습니다.
- 이슈: 할 일을 `issues/` 폴더에 파일 한 장으로 남깁니다.
- 담당 셋: 조사(`scout`) · 구현(`builder`) · 검증(`verifier`). PM 은 직접 하지 않고 이 담당에게 맡깁니다.
- 자동 기록: 담당이 끝낸 결과를 `outbox/` 폴더에 저장하고, 보고 끝의 「발견」을 `issues/candidates/` 에 쌓습니다.
- 안전장치: 위험한 명령과 보호 파일 쓰기를 막습니다.

부품마다 왜 넣었는지, 빼면 무슨 일이 생기는지는 `docs/decisions/` 에 한 장씩 있습니다.

## 시작하기 전에 알아 둘 것

- **맥에서만** 확인했습니다. 윈도우는 확인하지 않았습니다.
- 이 안내서는 **터미널**에서 Claude Code 를 쓰는 길이 기본입니다.
  Claude 데스크톱 앱의 Code 화면에서 쓰는 분은 아래 [앱의 Code 화면에서 쓰기](#앱의-code-화면에서-쓰기)를 함께 봅니다.
  앱만 쓰는 분도 **준비물 확인(Claude Code·파이썬·git)과 저장소 확인은 터미널에서 한 번** 합니다. 새 판 받기도 지금은 터미널 명령입니다.
- 공유본 저장소는 **공개 저장소**입니다. GitHub 계정이나 로그인 없이 받습니다. git 만 있으면 됩니다.
- 이 기능은 **PM 폴더 안에서만** 일합니다. PM 폴더는 이 안내서 1단계에서 새로 만드는 빈 폴더입니다.
  **Claude Code 는 언제나 PM 폴더 자체에서 엽니다.** PM 폴더 안의 하위 폴더에서 열면 이 기능이 실리지 않습니다.
  그때는 `/pmcc-core:` 명령이 목록에 없고, 아무 알림도 뜨지 않습니다(2026-12-04 격리 맥에서 확인).
  제품 코드가 있는 폴더(저장소)에서도 아무 일도 하지 않습니다.
- 제품 코드를 고치는 일은 PM 폴더가 아니라 **그 제품 저장소 안에서 연 Claude Code** 에서 합니다.
  PM 폴더에서 고치면 그 저장소의 규칙이 꺼진 채로 작업됩니다.
- 플러그인 안의 파일을 일부만 지우지 마십시오. 부품을 끄고 싶으면 아래 「부품 끄고 켜기」를 보십시오.

## 준비물 확인

터미널을 엽니다. Finder 에서 `응용 프로그램 → 유틸리티 → 터미널` 입니다.
아래 명령은 한 줄씩 붙여 넣고 엔터를 누릅니다.

### Claude Code

```
claude --version
```

이렇게 숫자가 나오면 됩니다.

```
2.1.332 (Claude Code)
```

위의 숫자는 이 안내서를 만든 맥의 판번호입니다. 숫자가 달라도 됩니다.
로그인이 안 되어 있으면 `claude` 를 실행한 뒤 `/login` 을 입력합니다.

#### `command not found` 가 나오면: Claude Code 설치

`zsh: command not found: claude` 가 나오면 Claude Code 가 없는 것입니다. 아래 한 줄로 설치합니다.
이 명령은 [공식 설치 안내](https://code.claude.com/docs/ko/setup)의 맥 명령입니다.

```
curl -fsSL https://claude.ai/install.sh | bash
```

받는 동안에는 아무것도 보이지 않다가, 끝나면 이렇게 나옵니다(2026-12-04 격리 맥 실제 화면 · 판번호는 그때그때 다릅니다).

```
✔ Claude Code successfully installed!

  Version: 2.1.336

  Location: ~/.local/bin/claude


  Next: Run claude to get started

⚠ Setup notes:
  ● Native installation exists but ~/.local/bin is not in your PATH. Run:

    echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc


✅ Installation complete!
```

`Setup notes` 아래에 `not in your PATH` 가 나오면, 그 아래 적힌 명령을 그대로 한 번 입력합니다.
이 명령은 「새 터미널에서도 claude 를 찾아라」라고 적어 두는 것입니다. 아무것도 나오지 않으면 된 것입니다.

```
echo 'export PATH="$HOME/.local/bin:$PATH"' >> ~/.zshrc && source ~/.zshrc
```

그다음 터미널 창을 닫고 새로 연 뒤 `claude --version` 을 다시 입력합니다. 숫자가 나오면 됩니다.
이 명령을 넣지 않으면 새 터미널에서 다시 `command not found` 가 나옵니다(격리 맥에서 확인).
설치 중 오류가 나면 [공식 설치 문제 해결](https://code.claude.com/docs/ko/troubleshoot-install)에서 그 오류 글을 찾거나, 화면을 관리자에게 보내 주십시오.

### 파이썬(python3)

```
python3 --version
```

이렇게 나오면 됩니다(3.9 이상이면 됩니다).

```
Python 3.9.6
```

「명령어 라인 개발자 도구를 설치하겠습니까」 창이 뜨면 **설치** 를 누릅니다.
설치가 끝나면 같은 명령을 다시 입력해 위처럼 나오는지 봅니다.
창이 안 뜨고 `command not found` 가 나오면 아래 명령으로 설치 창을 직접 엽니다.

```
xcode-select --install
```

### git

```
git --version
```

이렇게 숫자가 나오면 됩니다(2026-12-04 시험용 맥 실제 화면 · 숫자는 달라도 됩니다).

```
git version 2.54.0 (Apple Git-157)
```

git 은 플러그인 저장소를 받을 때 씁니다. 위 파이썬과 같은 개발자 도구에 들어 있어서, 개발자 도구 설치 창이 뜨면 **설치** 를 누를 때 보통 함께 생깁니다.

### 저장소에 닿는지 확인

공유본 저장소 `udawon/pmcc-team-plugin` 은 **공개 저장소**입니다. GitHub 계정이나 로그인 없이 받을 수 있고, git 만 있으면 됩니다.
아래 명령은 내 맥에서 그 저장소에 닿는지 봅니다. 읽기만 하고 아무것도 받지 않습니다.

```
git ls-remote https://github.com/udawon/pmcc-team-plugin.git
```

글자와 숫자가 섞인 긴 묶음 뒤에 `HEAD` 와 `refs/heads/main` 이 적힌 줄이 나오면 됩니다. 로그인 없이 이렇게 나와야 정상입니다.
아이디를 묻는 줄(`Username for 'https://github.com':`)이 나오면 **Control 키와 C 를 함께 눌러 멈춥니다.**
공개 저장소는 아이디를 묻지 않습니다. 주소가 틀려도 이 줄이 나옵니다(없는 주소로 시험해 확인 · 2026-12-14).
명령 속 주소가 위와 글자 하나까지 같은지 확인하고 다시 넣어 보십시오. 그래도 나오면 화면을 관리자에게 보내 주십시오.

- 확인한 것: 저장소를 공개한 직후(2026-12-09)와 2026-12-14 에 관리자 맥에서 GitHub 로그인 정보를 쓰지 않게 막은 git 으로 이 명령을 넣었습니다.
  아이디를 묻지 않고 `HEAD` 와 `refs/heads/main` 두 줄이 나왔습니다. 명령 결과로 확인한 것이고, GitHub 로그인이 없는 다른 맥에서 사람이 직접 본 것은 아닙니다.

## 1단계: PM 폴더 만들기

```
mkdir -p ~/PM
```
```
cd ~/PM
```

아무것도 출력되지 않으면 성공입니다. 이후 명령은 모두 이 폴더에서 입력합니다.
Claude Code 도 언제나 이 폴더 자체에서 엽니다. 그 안의 하위 폴더에서 열면 이 기능이 실리지 않습니다.
폴더 이름은 `PM` 이 아니어도 됩니다. 이미 있는 제품 저장소 안에는 만들지 마십시오.

## 2단계: 플러그인 설치

PM 폴더에서 아래 두 줄을 한 줄씩 그대로 넣습니다. 첫 줄의 `udawon/pmcc-team-plugin` 이 공유본 저장소 주소입니다.

```
claude plugin marketplace add udawon/pmcc-team-plugin --scope project
```
```
claude plugin install pmcc-core@pmcc-team --scope project
```

**실제 화면**(2026-12-04 시험용 맥 · 실제 GitHub 주소 · 공개로 옮기기 전 · 로그인한 상태): 두 명령의 마지막 줄이 이렇게 나오면 성공입니다.

```
✔ Successfully added marketplace: pmcc-team (declared in project settings)
```
```
✔ Successfully installed plugin: pmcc-core@pmcc-team (scope: project)
```

공개한 직후(2026-12-09)에는 관리자 맥에서 설정을 비워 따로 띄운 Claude Code 로 두 명령을 넣었습니다. 둘 다 성공으로 끝났고, 설치 목록(`claude plugin list`)에 pmcc-core 가 켜져 있었습니다.
이때는 명령 결과로 확인했고, GitHub 로그인이 없는 다른 맥에서 사람이 직접 본 것은 아닙니다.

**`✔ Successfully …` 가 보여야 성공입니다.** `✘` 표시나 `Failed` 가 보이면 실패입니다. 실패 화면에 Error 라는 낱말이 없을 수도 있습니다.
실패하면 `✘ Failed to add marketplace: …` 로 시작하는 긴 글이 나옵니다(2026-12-04 실제 화면의 첫머리).
실패 글에 `authentication failed` 가 있으면 첫 줄의 저장소 주소가 글자 하나까지 맞는지 확인합니다.
[저장소 확인](#저장소에-닿는지-확인)을 다시 해 보고, 그래도 안 되면 화면을 관리자에게 보내 주십시오. 공개 저장소로 받을 때 이 글이 실제로 어떻게 나오는지는 아직 확인하지 못했습니다.
그 밖의 실패도 화면을 그대로 관리자에게 보내 주십시오.
`--scope project` 는 **이 PM 폴더에만** 설치한다는 뜻입니다. 다른 폴더의 Claude Code 에는 영향이 없습니다.

## 3단계: 처음 설정

```
claude
```

새 폴더에서 처음 열면 **이 폴더를 믿는지 묻는 창**이 먼저 뜹니다. 영어로 `Quick safety check` 로 시작합니다.

```
 Quick safety check: Is this a project you created or one you trust? (Like your own code, a
 well-known open source project, or work from your team). If not, take a moment to review what's in
 this folder first.

 Claude Code'll be able to read, edit, and execute files here.

 Trusting this folder loads .claude/settings.json.
 Security guide

 ❯ No, exit
   Yes, I trust this folder

 Enter to confirm · Esc to cancel
```

**처음 골라져 있는 것은 `No, exit` 입니다. 엔터만 누르면 Claude Code 가 꺼집니다.**
아래 화살표(↓)를 한 번 눌러 `❯` 표시를 `Yes, I trust this folder` 줄로 옮긴 뒤 엔터를 누릅니다.
PM 폴더는 내가 만든 폴더이니 믿어도 됩니다. 폴더마다 한 번만 묻습니다.

엔터를 먼저 눌러 꺼졌다면 이런 글이 나옵니다.

```
Claude Code didn't start because this folder isn't trusted.
Run claude again and choose Yes, or run it in another folder.
```

그때는 `claude` 를 다시 입력합니다. 같은 창이 다시 뜨니, 이번에는 아래 화살표 → 엔터 순서로 누릅니다.
(창의 글과 꺼진 뒤의 글은 2026-12-04 격리 맥의 실제 화면입니다.)

Claude Code 가 열리면 아래를 입력합니다.

```
/pmcc-core:setup
```

PM 이 `python3 …pm_setup.py` 명령을 실행해도 되는지 묻는 창이 뜹니다. 허락합니다. 이 안내서의 3·4·5단계에서는 이런 창이 여러 번 뜹니다.
`python3` 로 시작하고 `pmcc-core` 가 들어간 명령이면 이 플러그인의 도구입니다.

PM 이 세 가지를 묻습니다. 개발자인지 아닌지, 지식 노트 폴더(옵시디언 등) 위치, 팀 페르소나 아이디입니다.
노트 폴더가 없으면 「없음」이라고 답하면 됩니다. 답하고 나면 이런 글이 나옵니다.

```
PM 폴더 준비 끝: /Users/<내 이름>/PM
  새로 만든 것: issues/, issues/candidates/, issues/archive/, outbox/, .pmcc/state/, .pmcc/config.json
```

`/exit` 를 입력해 닫고, 같은 폴더에서 `claude` 를 다시 엽니다. **다시 열어야** 규칙과 자동 기록이 켜집니다.

## 4단계: 자가진단

다시 연 Claude Code 에 이렇게 입력합니다.

```
자가진단 돌려 줘
```

명령을 실행해도 되는지 묻는 창이 뜨면 허락합니다. PM 이 진단 도구를 돌리고, 마지막 줄에 이렇게 나오면 준비가 끝난 것입니다.

```
 요약: 결함 0 · 주의 1 · 정상 9
```

「주의 1」은 노트 폴더를 적지 않았을 때 나옵니다. 문제가 아닙니다.
「결함」이 1 이상이면 그 줄의 설명을 PM 에게 보여 주고 고쳐 달라고 하십시오.

## 5단계: 첫 이슈 맡기기

평소 말투로 할 일을 말합니다. 이 단계에서도 PM 이 이슈 만들기 같은 `python3` 명령을 실행해도 되는지 물을 수 있습니다. 허락합니다.
예를 들면 이렇습니다.

```
이 PM 폴더에 무엇이 들어 있는지 조사해 줘. 이슈로 만들어서 조사 담당에게 맡겨 줘.
```

이렇게 진행됩니다.

1. PM 이 `issues/ISS-<날짜>-<이름>.md` 이슈 파일을 만듭니다.
2. PM 이 조사 담당(`pmcc-core:scout`)에게 일을 맡기고, 바로 다음 대화를 받을 수 있게 돌아옵니다.
3. 담당이 끝나면 결과가 `outbox/ISS-<날짜>-<이름>/run-….md` 파일로 저장됩니다.
4. PM 이 그 결과를 읽고 이슈 파일의 「결과」 칸에 요약을 적습니다.

Finder 에서 PM 폴더의 `outbox` 를 열면 결과 파일을 직접 볼 수 있습니다.

## 6단계: 이슈 끝내기

PM 은 결과를 정리한 뒤에도 **이슈를 스스로 끝내지 않고** 확인을 청합니다. 결과를 보고 괜찮으면 이렇게 말합니다.

```
결과 확인했어. 이슈 끝내 줘.
```

PM 이 이슈를 done 으로 바꾸고, 보관 도구로 `issues/archive/<연-월>/` 에 옮긴 뒤 자가진단을 돌립니다.
보관 이동은 `mv` 대신 이 플러그인의 `python3` 도구로 하므로, 팀 설정 때문에 이동이 막히지 않습니다(허락 창은 뜰 수 있습니다).

## 다음 날 다시 쓸 때

터미널을 새로 열면 처음 위치가 PM 폴더가 아닙니다. 먼저 PM 폴더로 이동한 뒤 엽니다.

```
cd ~/PM
```
```
claude
```

다른 폴더에서 `claude` 를 열면 이 기능은 쉽니다(PM 폴더에서만 일합니다).
PM 폴더 안의 하위 폴더도 마찬가지입니다. 하위 폴더에서 열면 이 기능이 실리지 않습니다. `cd ~/PM` 으로 PM 폴더 자체로 돌아와서 엽니다.

## 새 판 받기

관리자가 새 판이 나왔다고 알리면 받습니다. 저절로 받아지지 않습니다.
(Claude Code 는 팀이 만든 장터의 새 판을 기본으로 자동으로 받지 않습니다 · 공식 문서.)

지금 쓰는 판은 PM 폴더의 터미널에서 이렇게 봅니다.

```
claude plugin list
```

`pmcc-core@pmcc-team` 아래 `Version: 0.1.5` 처럼 판번호가 보입니다.
판마다 바뀐 점은 [plugins/pmcc-core/CHANGELOG.md](plugins/pmcc-core/CHANGELOG.md) 에 있습니다.

받는 법입니다. Claude Code 가 열려 있으면 `/exit` 로 먼저 닫습니다. 그다음 터미널에서 한 줄씩 입력합니다.

```
cd ~/PM
```
```
claude plugin marketplace update pmcc-team
```
```
claude plugin update pmcc-core@pmcc-team --scope project
```

새 판을 받으면 두 명령의 마지막 줄이 이렇게 나옵니다(판번호는 그때그때 다릅니다).

```
✔ Successfully updated marketplace: pmcc-team
```
```
Checking for updates for plugin "pmcc-core@pmcc-team" at project scope…
✔ Plugin "pmcc-core" updated from 0.1.5 to 0.1.6 for scope project (/Users/<내 이름>/PM). Restart to apply changes.
```

이미 새 판이면 `✔ pmcc-core is already at the latest version (0.1.5).` 처럼 나옵니다. 할 일이 없습니다.
받은 뒤에는 `claude` 를 다시 엽니다. 다시 열어야 새 판이 켜집니다.

- 확인한 것: 실제 GitHub 주소로 받은 장터에서 두 명령이 `✔ Successfully updated marketplace: pmcc-team` 과 「이미 최신」 글을 내는 것(2026-12-04 시험용 맥 · 공개로 옮기기 전 · 로그인한 상태).
  판이 바뀌는 화면은 내 맥 안의 폴더 주소로 만든 장터에서 확인했습니다. 그 방식에서는 「read from its folder」라는 줄이 한 줄 더 나옵니다. 위 화면에서는 뺐습니다.
- 확인하지 못한 것: 공개 저장소에서 로그인 없이 새 판을 받는 화면(2026-12-09 에는 2단계 설치까지만 확인했습니다). GitHub 주소로 받은 장터에서 판이 실제로 바뀌는 화면(0.1.5 → 0.1.6). 다음 새 판을 낼 때 한 사람이 해 보고 이 글을 고칩니다.
- 받기가 `✘ Failed to update marketplace(s): …` 로 실패해도 이미 받은 판은 그대로 켜져 있습니다(2026-12-04 확인).
  [저장소 확인](#저장소에-닿는지-확인)을 해 보고, 그래도 안 되면 화면을 관리자에게 보내 주십시오.

## 앱의 Code 화면에서 쓰기

Claude 데스크톱 앱의 **Code** 탭에서 PM 과 일하는 길입니다. 아래 표시는 어디까지 확인했는지입니다.
「공식 문서」는 Claude Code 공식 문서로 확인한 것, 「다른 플러그인으로 봄」은 관리자 맥에서 이슈 추적기로 실제로 해 본 것(2026-12-01),
「아직 못 봄」은 pmcc-core 로 앱에서 해 본 사람이 아직 없다는 뜻입니다. 막히면 그 화면을 관리자에게 보내 주십시오.

**먼저 알아 둘 것**

- 앱의 Code 탭은 이 맥 안에서 도는 Claude Code 입니다. 세션을 열 때 환경(Environment)은 **Local** 을 고릅니다.
  Cloud 는 이 맥의 폴더 대신 저장소를 고르는 환경이라 PM 폴더를 쓸 수 없습니다(공식 문서). 이 맥에 사용자·로컬 범위로 설치한 플러그인은
  Cloud 세션에 실리지 않는다고 문서에 적혀 있습니다. 프로젝트 범위인 pmcc-core 가 Cloud 에서 어떻게 되는지는 아직 못 봤습니다.
- 앱만 쓰는 분도 **터미널이 필요한 단계**가 있습니다: 준비물 확인(Claude Code·파이썬·git)과 저장소 확인, 그리고 새 판 받기. 위 「준비물 확인」을 터미널에서 한 번 합니다.
- PM 폴더는 **홈 폴더 바로 아래**(`~/PM`)에 둡니다. 데스크톱·문서 폴더 아래 폴더에서 앱이 맥의 폴더 보호에 막힌 기록이 있습니다(어디까지 막히는지는 모릅니다).

**처음 한 번**

1. PM 폴더를 만듭니다. 1단계 명령을 터미널에 넣거나, Finder 에서 홈 폴더(내 이름 폴더)에 새 폴더 `PM` 을 만듭니다.
2. 앱의 Code 탭에서 새 세션을 엽니다. 입력 칸 아래 줄에서 환경은 **Local**, 프로젝트 폴더는 **PM 폴더**를 고릅니다(공식 문서).
   이 폴더를 믿겠냐고 물으면 허용합니다. 앱에도 이 단계가 있다는 것은 기록으로 확인했지만, 창 모양은 아직 못 봤습니다.
3. 장터를 추가하고 pmcc-core 를 설치합니다.
   - 입력 칸 옆 **+** 를 누르고 **Add plugins** 를 고릅니다. 메뉴에 **Plugins** 가 보이면 Plugins → **Browse plugins**, 그것도 없으면 **Manage plugins** 입니다(공식 문서).
   - 플러그인 화면 오른쪽 위의 **추가** 메뉴로 장터를 추가하고, 저장소 주소 `udawon/pmcc-team-plugin` 을 넣습니다(다른 플러그인으로 봄 · 메뉴 이름은 앱 판에 따라 다를 수 있습니다).
   - 목록에서 pmcc-core 를 골라 설치하고, 범위는 **이 프로젝트**를 고릅니다(공식 문서에 사용자·프로젝트·로컬 중에서 고른다고 적혀 있음 · pmcc-core 로는 아직 못 봄).
   - 터미널이 익숙하면 2단계의 두 줄을 PM 폴더에서 입력해도 됩니다. 앱의 Local 세션도 같은 설정 파일을 읽습니다(공식 문서 · 앱에서 실제로 실리는지는 아직 못 봄).
4. 입력 칸에 `/pmcc-core:setup` 을 넣습니다. 3단계와 같습니다.
5. 지금 세션을 닫고, **같은 PM 폴더로 새 세션**을 엽니다(환경 Local). 터미널의 「/exit 뒤 claude」와 같은 일입니다. 그다음 4단계 자가진단부터 그대로 합니다.

**다음 날 · 다시 열 때**

- 앱에서 같은 PM 폴더(환경 Local)로 새 세션을 엽니다. PM 폴더 안의 하위 폴더를 고르면 이 기능이 실리지 않습니다.

**세션 시작 알림이 접혀 보입니다**

- 세션을 열 때 나오는 점검 글(「[pmcc-core 점검] …」, 「‼ 안전 가드가 꺼져 있습니다」 등)을 앱은 **「Claude Code 알림 N개」** 한 줄로 접어 둡니다(다른 플러그인으로 봄).
- 문제가 있으면 PM 이 첫 답에서 알리도록 점검 글이 PM 에게 시킵니다. 앱에서 실제로 그렇게 말하는지는 아직 못 봤습니다. 접힌 알림을 펼쳐 보는 방법도 확인하지 못했습니다.
- 그러니 처음 설정한 뒤에는 「자가진단 돌려 줘」로 한 번 확인합니다(4단계).

**판번호와 업데이트**

- 앱의 Code 탭은 Claude Code 를 **따로 한 벌** 가지고 씁니다. 터미널의 `claude --version` 은 앱 쪽 판을 보여 주지 않습니다(공식 문서).
- 앱 쪽 판은 Local 세션 입력 칸에 `/status` 를 넣어 **Claude Code** 줄에서 봅니다(공식 문서).
- 앱의 Claude Code 를 새로 받으려면 메뉴 막대의 **Claude → Check for Updates…** 를 누르고 새 세션을 엽니다(공식 문서).
- pmcc-core 의 새 판은 위 「새 판 받기」의 터미널 명령으로 받습니다. 앱 화면에서 새 판을 받는 단추는 확인하지 못했습니다.

**아직 아무도 못 본 것**

- 앱에서 pmcc-core 가 실제로 도는 모습 · 담당(scout·builder·verifier)이 앱에서 도는지 · 앱의 폴더 신뢰 창 모양 · 파이썬이 없을 때 앱 화면.

## 부품 끄고 켜기

설정은 PM 에게 말로 시킵니다. 설정 파일(`.pmcc/config.json`)을 직접 열지 않습니다.
`.pmcc` 는 점으로 시작하는 숨김 폴더라 Finder 에 보이지 않고, 쉼표 하나만 틀려도 설정을 못 읽어 노트 폴더 보호가 꺼집니다.

```
종결 점검 꺼 줘.
```
```
지금 설정 보여 줘.
```

PM 이 설정 도구(`pm_config_set.py`)로 바꾸고 결과를 보여 줍니다. 이 도구는 파일이 깨지지 않게 확인한 뒤 씁니다.
허락 창이 뜨면 허락합니다(`python3` 로 시작하고 `pmcc-core` 가 들어간 명령).

안전장치(`safety_guard`)를 끄거나, 이미 정한 노트 폴더 위치를 바꾸거나 비울 때는 **이유도 함께 말합니다.**
예: 「노트 폴더를 옮겼어. 새 위치는 ~/Documents/새노트야. 위치 바꿔 줘.」
이유가 없으면 도구가 바꾸지 않습니다. 이유는 PM 폴더의 기록(`.pmcc/state/config_changes.jsonl`)에 남습니다.
안전장치를 꺼 두면 세션을 열 때마다 「‼ 안전 가드가 꺼져 있습니다」가 뜹니다.

바꾼 설정은 대부분 바로 적용됩니다. 헌법 주입과 세션 시작 알림은 Claude Code 를 다시 연 다음부터 적용됩니다.

끌 수 있는 것: 헌법 주입 · 세션 시작 알림 · 안전장치 · 종결 점검 · 보고 양식 점검 · 같은 발견 합치기.
이슈 · 담당에게 맡기기 · 결과 자동 기록 · 자가진단은 끌 수 없습니다. 그것을 끄면 이 방식 자체가 돌지 않습니다.

**플러그인 파일을 지워서 끄지 마십시오.** 특히 `hooks/run.py` 가 없어지면 모든 저장이 막힙니다.
안전장치가 플러그인 파일 삭제를 막지만, 안전장치를 꺼 두었다면 막지 못합니다.

## 되돌리기(지우기)

PM 폴더에서 아래 두 줄을 입력합니다.

```
claude plugin uninstall pmcc-core@pmcc-team --scope project
```
```
claude plugin marketplace remove pmcc-team
```

그다음 Finder 에서 PM 폴더를 휴지통으로 옮기면 끝입니다. 제품 저장소와 다른 폴더에는 아무것도 남지 않습니다.

## `~/.claude` 를 덮어쓰는 팀 설정 스크립트를 쓴다면

팀이 공용 설정을 `~/.claude` 에 덮어쓰는 스크립트를 쓰더라도, 이 안내서대로 `--scope project` 로 설치했다면 설치 기록은 PM 폴더의 `.claude/settings.json` 에 있으므로 **그 스크립트가 지우지 않습니다.**

- `--scope project` 없이 설치했다면 설치 기록이 `~/.claude/settings.json` 에 들어가므로 **그런 스크립트가 지울 수 있습니다.** 그때는 2단계를 다시 하십시오.
- 스크립트를 다시 돌린 뒤 플러그인이 그대로 켜지는지는 **아직 확인하지 않았습니다.** 다시 돌린 뒤 4단계 자가진단을 한 번 해 보십시오.

## 문제가 생기면

| 보이는 것 | 뜻 | 할 일 |
|---|---|---|
| `Claude Code didn't start because this folder isn't trusted.` | 폴더 신뢰 창에서 엔터만 눌러 `No, exit` 가 골라졌습니다 | `claude` 를 다시 입력하고 아래 화살표 → 엔터 |
| `/pmcc-core:setup` 이 명령 목록에 없음 · 다시 열었는데 아무 반응이 없음 | PM 폴더가 아닌 곳(PM 폴더 안의 하위 폴더 포함)에서 열었습니다 | `/exit` 로 닫고 `cd ~/PM` 한 뒤 `claude` 로 다시 엽니다 |
| 앱에서 세션을 열 때 「Claude Code 알림 N개」 | 세션 시작 점검 글이 접혀 있습니다(앱이 이렇게 보여 줍니다) | 「자가진단 돌려 줘」라고 해서 결함이 없는지 봅니다 |
| 세션을 열 때 「[pmcc-core 점검] 부품 문제 N건」 | 플러그인 파일이 빠졌거나 설정 파일이 깨졌습니다 | 그 글을 PM 에게 보여 주고, 안 되면 2단계를 다시 합니다 |
| 위임이 「미정산」 때문에 막혔다는 글 | 정리 안 한 결과가 3건 쌓였습니다 | 「정산해 줘」라고 하면 PM 이 정리합니다 |
| 위임이 「이슈ID」가 없어 막혔다는 글 | 이슈 없이 담당에게 맡기려 했습니다 | 「이슈부터 만들어 줘」라고 합니다 |
| 「‼ 안전 가드가 꺼져 있습니다」 | 설정에서 안전장치가 꺼져 있습니다 | 일부러 끈 것이 아니면 「안전장치 다시 켜 줘」라고 합니다 |
| 「설정 파일을 못 읽음 … 창고 보호가 꺼져 있습니다」 | 설정 파일이 깨졌습니다 | 「설정 파일 고쳐 줘」라고 하고 그 글을 PM 에게 보여 줍니다 |
| 이슈를 끝내려는데 이동이 막힘 | `mv` 를 쓰려 했습니다 | 「보관 도구로 옮겨 줘」라고 합니다 |
| 안전장치가 막았는데 잘못 막은 것 같음 | 오차단일 수 있습니다 | 「오차단 신고해 줘」라고 하면 기록이 남습니다 |
| 제품 저장소에서 아무 반응이 없음 | 정상입니다 | PM 폴더에서만 일합니다 |

## 알려진 한계

안전장치는 실수로 일어나는 일을 멈추는 **방지턱**입니다. 작정하고 돌아가는 것까지 막는 자물쇠가 아닙니다.
이번에 고치지 않은 틈과 아직 확인하지 못한 것은 [docs/known-limits.md](docs/known-limits.md) 에 쉬운 말로 적어 두었습니다.

## 이슈 추적기(따로 쓰는 플러그인)

이슈 추적기는 이 공유본에 들어 있지 않습니다. 공개 저장소에서 따로 받습니다. 공개 저장소라 GitHub 로그인이 필요 없습니다.
PM 방식 없이 어느 폴더에서나 맡긴 일을 이슈로 적어 두고, 오래 손대지 않은 일을 알려 주는 도구입니다. 쓰고 싶은 분만 설치합니다.
아무 폴더의 터미널에서 한 줄씩 입력합니다.

```
claude plugin marketplace add udawon/claude-issue-tracker
```
```
claude plugin install issue-tracker@claude-issue-tracker --scope user
```

설치·쓰는 법·새 판 받기·지우기는 그 저장소의 [설치 안내](https://github.com/udawon/claude-issue-tracker/blob/main/docs/install.md)가 정본입니다.
PM 폴더에서는 알림을 띄우지 않고, 이 도구로 이슈를 만들거나 바꾸지도 않습니다(보기만 됩니다). 그래서 pmcc-core 와 함께 켜도 이슈가 두 곳에 나뉘어 적히지 않습니다.
다만 PM 폴더에서 주로 일하면 다른 폴더의 오래된 이슈 알림을 못 봅니다. 일주일에 한 번쯤 `/issue-tracker:issues all` 을 입력해 봅니다.

## 관리자용

PMCC 원본이 바뀌면 이 공유본도 따라 바꿉니다. 만들기·동기화 비교·흔적 검사·시험 도구는 **이 저장소 밖**의 관리 폴더에 있고,
관리자 맥에만 둡니다(흔적 검사 목록과 원본 파일 목록을 공유하지 않으려고). 팀원은 몰라도 됩니다.
팀이 따로 쓰는 장터에 한 줄로 넣는 방법은 `docs/team-marketplace.md` 에 있습니다.
**새 판을 올릴 때는 `plugins/pmcc-core/.claude-plugin/plugin.json` 의 `version` 을 꼭 올립니다.**
판번호가 그대로면 팀원이 「새 판 받기」를 해도 `already at the latest version` 으로 끝나 옛 판에 머뭅니다.
