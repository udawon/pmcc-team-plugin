# pmcc-core 빼 보기 결과 (관리용 knockout.py 가 만든다 · 공유 저장소 밖 — 손으로 고치지 않는다)

clean = 등록표에서도 뺌 · broken = 파일만 사라지고 등록은 남음 · config = 파일은 두고 설정으로 끔

| 뺀 것 | 분류 | 처음 끊긴 단계 | 끊긴 흐름 단계 | 잃는 보조 | 잃는 도구 | 비고 |
|---|---|---|---|---|---|---|
| (기준선 — 아무것도 안 뺌) | - | 없음 | - | - | - |  |
| config:constitution=false | 설정으로 끔 | 없음 | - | B2 | - |  |
| config:session_backstop=false | 설정으로 끔 | 없음 | - | B1 | - |  |
| config:safety_guard=false | 설정으로 끔 | 없음 | - | B5 | - |  |
| config:done_gate=false | 설정으로 끔 | 없음 | - | B6 | - |  |
| config:report_contract=false | 설정으로 끔 | 없음 | - | B8 | - |  |
| config:cand_watch=false | 설정으로 끔 | 없음 | - | B9 | - |  |
| hook:safety_guard:clean | 골라 쓰기 | 없음 | - | B5 | - |  |
| hook:safety_guard:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F7 자가진단 통과(결함 0) | F7 | B5 | - |  |
| hook:delegation_gate:clean | 필수 | F2 이슈ID 붙은 백그라운드 위임이 관문에 닿음 | F2 F3 F6 F7 | B3 B7 | - |  |
| hook:delegation_gate:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F3 위임 관문 통과 + 위임 장부 기록 | F3 F6 F7 | B3 B7 | - |  |
| hook:outbox_capture:clean | 필수 | F4 결과가 outbox/<ID>/ 에 저장 | F4 F5 F6 F7 | B1 B4 B6 B8 B9 | - |  |
| hook:outbox_capture:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F4 결과가 outbox/<ID>/ 에 저장 | F4 F5 F6 F7 | B1 B4 B6 B8 B9 | - |  |
| hook:done_gate:clean | 골라 쓰기 | 없음 | - | B6 | - |  |
| hook:done_gate:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F7 자가진단 통과(결함 0) | F7 | B6 | - |  |
| hook:session_backstop:clean | 골라 쓰기 | 없음 | - | B1 | - |  |
| hook:session_backstop:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F7 자가진단 통과(결함 0) | F7 | B1 | - |  |
| hook:session_context:clean | 골라 쓰기 | 없음 | - | B2 | - |  |
| hook:session_context:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F7 자가진단 통과(결함 0) | F7 | B2 | - |  |
| hook:session_health:clean | 필수 | F7 자가진단 통과(결함 0) | F7 | - | - |  |
| hook:session_health:broken | 깨진 설치 — 자가진단이 결함으로 잡음 | F7 자가진단 통과(결함 0) | F7 | - | - |  |
| lib:guard_ledger | 골라 쓰기 | 없음 | - | - | T3 |  |
| lib:number_desk | 필수 | F3 위임 관문 통과 + 위임 장부 기록 | F3 F6 F7 | B6 | T2 |  |
| lib:report_contract | 골라 쓰기 | 없음 | - | B8 | - |  |
| lib:cand_watch | 골라 쓰기 | 없음 | - | B9 | - |  |
| lib:delegation_watch | 필수 | F7 자가진단 통과(결함 0) | F7 | - | - |  |
| lib:secret_scan | 골라 쓰기 | 없음 | - | - | - |  |
| lib:decisions | 골라 쓰기 | 없음 | - | - | T1 T2 |  |
| lib:recommendation_log | 골라 쓰기 | 없음 | - | - | T1 T2 |  |
| lib:sealed_recs | 골라 쓰기 | 없음 | - | - | T1 T2 |  |
| lib:pm_config | 필수 | F3 위임 관문 통과 + 위임 장부 기록 | F3 F4 F5 F6 F7 | B1 B2 B3 B4 B5 B6 B7 B8 B9 | - |  |
| tool:doctor | 필수 | F7 자가진단 통과(결함 0) | F7 | - | - |  |
| tool:guard_misfire | 골라 쓰기 | 없음 | - | - | T3 |  |
| tool:decision_pending | 골라 쓰기 | 없음 | - | - | T1 |  |
| tool:new_issue | 골라 쓰기 | 없음 | - | - | - |  |
| tool:pm_setup | 골라 쓰기 | 없음 | - | - | - |  |
| tool:archive_issue | 필수 | F7 자가진단 통과(결함 0) | F7 | - | - |  |
| tool:pm_config_set | 골라 쓰기 | 없음 | - | - | - |  |
| agent:builder | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| agent:scout | 대체 가능 | F3 위임 관문 통과 + 위임 장부 기록 | F3 F6 | - | - | 대체: 녹화가 scout 에게 맡겨서 끊긴 것 — 담당이 하나라도 있으면 그 담당으로 흐름은 돈다(담당 이름은 자유) · 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| agent:verifier | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| skill:verify | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| skill:grill-me | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| skill:setup | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| skill:close-issue | 골라 쓰기 | 없음 | - | - | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| templates/issue.md | 골라 쓰기 | 없음 | - | - | - | 대체: 이슈 파일은 머리말에 status·id 만 있으면 훅이 읽는다 — 서식은 모양 안내일 뿐(재생 기준) · 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| CONSTITUTION.md | 골라 쓰기 | 없음 | - | B2 | - | 모델이 읽는 글 — 재생으로 효과를 못 봄 |
| hooks/hooks.json | 필수 | F2 이슈ID 붙은 백그라운드 위임이 관문에 닿음 | F2 F3 F4 F5 F6 F7 | B1 B2 B3 B4 B5 B6 B7 B8 B9 | - |  |
| .claude-plugin/plugin.json | 필수 | F7 자가진단 통과(결함 0) | F7 | B7 | - |  |
| hooks/run.py | 필수 | F1 이슈 파일 생성(저장이 막히지 않음) | F1 F3 F4 F5 F6 F7 | B1 B2 B3 B4 B5 B6 B7 B8 B9 | - |  |

단계 이름: F1 이슈 파일 생성(저장이 막히지 않음) · F2 이슈ID 붙은 백그라운드 위임이 관문에 닿음 · F3 위임 관문 통과 + 위임 장부 기록 · F4 결과가 outbox/<ID>/ 에 저장 · F5 「## 발견」이 후보로 적재(되던짐 보고면 쌓지 않고 표시) · F6 미정산 3건이면 다음 위임 차단 · F7 자가진단 통과(결함 0) · B1 세션 시작 표면화(미정산 알림) · B2 헌법 주입(세션 시작 훅) · B3 이슈ID 없는 위임 차단 · B4 전경 위임 결과도 이슈에 귀속 · B5 안전 가드: 후보 파일 삭제 명령 차단 · B6 종결 점검 경고(done_gate) · B7 없는 담당 이름 차단 · B8 출력 계약 점검이 결과 머리말에 남음 · B9 같은 발견이 다른 일감에서 다시 오면 새 카드 대신 「몇 번째」로 합침 · T1 결정 장부 등록·조회(grill-me 가 쓰는 도구) · T2 숫자 창구 작은 판 실행 · T3 오차단 신고 목록 실행
