# pmcc-core

PM 과 대화하며 일하는 방식(PMCC)의 **바로 돌아가는 최소판** 플러그인입니다.
설치 방법과 처음 쓰는 순서는 저장소 맨 위의 `README.md`(설치 안내서)를 보십시오.

## 들어 있는 것

| 부품 | 하는 일 | 끌 수 있나 |
|---|---|---|
| 위임 관문 (`hooks/delegation_gate.py`) | 이슈ID 없는 위임·없는 담당 이름·미정산 3건 이상이면 위임을 막고, 위임 장부를 남긴다 | 아니오(기본 흐름) |
| 결과 저장 (`hooks/outbox_capture.py`) | 담당 보고를 `outbox/<이슈ID>/` 에 저장하고 「## 발견」을 후보로 쌓는다 | 아니오(기본 흐름) |
| 세션 점검 (`hooks/session_health.py`) | 세션 시작 때 빠진 부품·깨진 설정·꺼 둔 부품을 알린다 | 아니오 |
| 숫자 창구 (`lib/number_desk.py`) | 미정산·후보·사용자 차례 숫자를 한 곳에서 센다 | 아니오(관문이 쓴다) |
| 자가진단 (`tools/doctor.py`) | 흐름이 살아 있는지 한 명령으로 본다 | 아니오 |
| 설정 바꾸기 (`tools/pm_config_set.py`) | 부품 켜고 끄기·창고 위치를 깨지지 않게 바꾼다 | 아니오 |
| 이슈 보관 (`tools/archive_issue.py`) | 사용자가 확인한 끝난 이슈를 보관 폴더로 옮긴다(mv 대신) | 아니오 |
| 헌법 주입 (`hooks/session_context.py` + `CONSTITUTION.md` + `roles/`) | 세션 시작 때 팀용 작업 규칙을 넣는다 | 예 — `constitution` |
| 세션 시작 알림 (`hooks/session_backstop.py`) | 미정산·미처분 후보·결과 안 온 위임을 보여 준다 | 예 — `session_backstop` |
| 안전 가드 (`hooks/safety_guard.py`) | 위험한 명령·보호 파일(플러그인·후보·창고) 쓰기를 막는다 | 예 — `safety_guard` |
| 종결 점검 (`hooks/done_gate.py`) | 이슈를 끝낼 때 빠진 정산을 알린다 | 예 — `done_gate` |
| 출력 계약 점검 (`lib/report_contract.py`) | 담당 보고 양식을 결과 머리말에 적는다 | 예 — `report_contract` |
| 재등장 합치기 (`lib/cand_watch.py`) | 같은 발견이 다시 오면 기존 후보에 합친다 | 예 — `cand_watch` |
| 담당 `scout`·`builder`·`verifier` | 조사 · 구현 · 검증 | 항상 실림(안 부르면 그만) |
| 스킬 `setup`·`close-issue`·`verify`·`grill-me` | 처음 설정 · 이슈 끝내기 · 반증 맡기는 법 · 캐묻기 | 항상 실림 |

끄고 켜는 곳은 PM 폴더의 `.pmcc/config.json` 한 곳이고, 바꾸는 것은 설정 도구 `tools/pm_config_set.py` 로 합니다. **파일을 지워서 끄지 마십시오** — 자가진단이 결함으로 잡고,
안전 가드는 플러그인 파일 삭제를 막습니다. 안전 가드 끄기·창고 위치 바꾸기는 사유(`--reason`)가 있어야 하고, 설정 파일을 깨뜨리는 고치기는 막힙니다.
기록(결정·정정·안전장치 장부)은 `.pmcc/state/` 에 쌓입니다.

## PM 폴더에서만 일합니다

`.pmcc/config.json` 이 없는 폴더에서는 훅이 전부 쉽니다. 하위 폴더에서 연 세션은 위로 올라가 PM 폴더를 찾고, git 저장소 경계(`.git`)에서 멈춥니다. 제품 저장소에서 켜져 있어도 그 저장소에 `outbox/`·`issues/` 가 생기지 않습니다.
단 안내서대로 이 PM 폴더에만(`--scope project`) 설치하면, Claude Code 가 PM 폴더 자체에서 열 때만 이 플러그인을 싣습니다. 하위 폴더에서 열면 플러그인이 실리지 않아 위의 「위로 올라가 찾기」도 돌지 않습니다(2026-12-04 시험용 맥 확인).
PM 폴더는 `/pmcc-core:setup` 으로 만듭니다.

각 부품이 왜 있는지(어떤 사고에서 나왔는지, 빼면 무슨 일이 생기는지)는 저장소의 `docs/decisions/` 에 한 장씩 있습니다.
